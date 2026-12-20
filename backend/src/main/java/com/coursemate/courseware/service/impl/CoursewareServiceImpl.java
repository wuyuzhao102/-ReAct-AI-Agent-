package com.coursemate.courseware.service.impl;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.core.metadata.IPage;
import com.baomidou.mybatisplus.core.toolkit.Wrappers;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.coursemate.common.api.PageParam;
import com.coursemate.common.api.PageResult;
import com.coursemate.common.constant.CommonConstants;
import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import com.coursemate.common.security.OwnershipGuard;
import com.coursemate.common.util.FileNameUtil;
import com.coursemate.courseware.entity.Courseware;
import com.coursemate.courseware.event.CoursewareUploadedEvent;
import com.coursemate.courseware.mapper.CoursewareMapper;
import com.coursemate.courseware.service.CoursewareService;
import com.coursemate.courseware.service.FileStorageService;
import com.coursemate.courseware.vo.CoursewareDownload;
import com.coursemate.courseware.vo.CoursewareVO;
import com.coursemate.integration.agent.AgentClient;
import com.coursemate.integration.agent.AgentRemoveCoursewareResponse;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.core.io.Resource;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.io.InputStream;
import java.time.LocalDateTime;
import java.util.List;

/**
 * 课件管理业务实现：上传校验与落盘、分页列表、归属校验、逻辑删除与原件下载。
 *
 * <p>解析任务由智能体服务（/agent/parse）异步执行并回写状态，本类只在下边界内把
 * 状态初始化为“解析中”，不直接改写解析结果。</p>
 */
@Service
public class CoursewareServiceImpl implements CoursewareService {

    private static final Logger log = LoggerFactory.getLogger(CoursewareServiceImpl.class);

    private static final long MAX_FILE_SIZE_BYTES = CommonConstants.MAX_FILE_SIZE_MB * 1024L * 1024L;
    private static final int MAX_FILE_NAME_LENGTH = 255;
    private static final int MAX_COURSE_NAME_LENGTH = 64;

    private static final int PARSE_STATUS_PARSING = 0;
    private static final int PARSE_STATUS_FAILED = 2;

    private final CoursewareMapper coursewareMapper;
    private final FileStorageService fileStorageService;
    private final ApplicationEventPublisher eventPublisher;
    private final AgentClient agentClient;

    public CoursewareServiceImpl(CoursewareMapper coursewareMapper,
                                 FileStorageService fileStorageService,
                                 ApplicationEventPublisher eventPublisher,
                                 AgentClient agentClient) {
        this.coursewareMapper = coursewareMapper;
        this.fileStorageService = fileStorageService;
        this.eventPublisher = eventPublisher;
        this.agentClient = agentClient;
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public CoursewareVO upload(MultipartFile file, String courseName, Long userId) {
        requireUserId(userId);
        validateFile(file);
        String normalizedCourseName = normalizeCourseName(courseName);

        String storedPath = fileStorageService.store(file, userId);
        try {
            Courseware courseware = new Courseware();
            courseware.setUserId(userId);
            courseware.setFileName(FileNameUtil.baseName(file.getOriginalFilename()));
            courseware.setFilePath(storedPath);
            courseware.setFileSize((int) file.getSize());
            courseware.setCourseName(normalizedCourseName);
            courseware.setParseStatus(PARSE_STATUS_PARSING);
            courseware.setDeleted(0);
            courseware.setCreatedAt(LocalDateTime.now());
            coursewareMapper.insert(courseware);
            eventPublisher.publishEvent(new CoursewareUploadedEvent(
                    courseware.getId(), userId, storedPath, courseware.getFileName(), normalizedCourseName));
            return toVO(courseware);
        } catch (RuntimeException exception) {
            // 写库失败时把刚落盘的文件删掉，避免留下无人引用的孤儿文件
            fileStorageService.delete(storedPath);
            throw exception;
        }
    }

    @Override
    public PageResult<CoursewareVO> list(Long userId, Integer page, Integer size,
                                         String courseName, Integer parseStatus, String keyword) {
        requireUserId(userId);
        PageParam pageParam = PageParam.normalize(page, size);
        if (parseStatus != null
                && (parseStatus < PARSE_STATUS_PARSING || parseStatus > PARSE_STATUS_FAILED)) {
            throw new BizException(ErrorCode.INVALID_PARAM, "解析状态只能是 0、1 或 2");
        }
        String courseFilter = trimToNull(courseName);
        String keywordFilter = trimToNull(keyword);

        LambdaQueryWrapper<Courseware> query = Wrappers.lambdaQuery(Courseware.class)
                .eq(Courseware::getUserId, userId)
                .like(courseFilter != null, Courseware::getCourseName, courseFilter)
                .like(keywordFilter != null, Courseware::getFileName, keywordFilter)
                .eq(parseStatus != null, Courseware::getParseStatus, parseStatus)
                .orderByDesc(Courseware::getCreatedAt)
                .orderByDesc(Courseware::getId);

        IPage<Courseware> result = coursewareMapper.selectPage(
                new Page<>(pageParam.page(), pageParam.size()), query);
        List<CoursewareVO> list = result.getRecords().stream()
                .map(CoursewareServiceImpl::toVO)
                .toList();
        return new PageResult<>(list, result.getTotal(), pageParam.page(), pageParam.size());
    }

    @Override
    public CoursewareVO getDetail(Long id, Long userId) {
        return toVO(requireOwnedCourseware(id, userId));
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void delete(Long id, Long userId) {
        Courseware courseware = requireOwnedCourseware(id, userId);
        int deleted = coursewareMapper.deleteById(courseware.getId());
        if (deleted != 1) {
            throw new BizException(ErrorCode.NOT_FOUND);
        }
        // 先逻辑删除再通知智能体移除索引；调用失败时抛异常回滚数据库删除，
        // 避免出现“课件已删但对话仍能检索到”的不一致。
        AgentRemoveCoursewareResponse response = agentClient.removeCourseware(courseware.getId(), userId);
        if (Boolean.FALSE.equals(response.removed())) {
            log.info("课件 {} 不在智能体索引中，无需移除", courseware.getId());
        }
    }

    @Override
    public CoursewareDownload download(Long id, Long userId) {
        Courseware courseware = requireOwnedCourseware(id, userId);
        Resource resource = fileStorageService.loadAsResource(courseware.getFilePath());
        return new CoursewareDownload(courseware.getFileName(), resource);
    }

    // ---------------- 内部方法 ----------------
    private void validateFile(MultipartFile file) {
        if (file == null) {
            throw new BizException(ErrorCode.INVALID_PARAM, "请选择要上传的课件文件");
        }
        String originalName = FileNameUtil.baseName(file.getOriginalFilename());
        if (originalName.isEmpty()) {
            throw new BizException(ErrorCode.INVALID_PARAM, "文件名不能为空");
        }
        if (originalName.length() > MAX_FILE_NAME_LENGTH) {
            throw new BizException(ErrorCode.INVALID_PARAM, "文件名最多 255 个字符");
        }
        String extension = FileNameUtil.extensionOf(originalName);
        if (!CommonConstants.ALLOWED_EXTENSIONS.contains(extension)) {
            throw new BizException(ErrorCode.FILE_TYPE_UNSUPPORTED, "仅支持 .pdf / .doc / .docx 格式的课件");
        }
        if (file.getSize() > MAX_FILE_SIZE_BYTES) {
            throw new BizException(ErrorCode.FILE_TOO_LARGE);
        }
        if (file.isEmpty()) {
            throw new BizException(ErrorCode.INVALID_PARAM, "课件文件内容为空");
        }
        rejectExecutableContent(file);
    }

    /**
     * 仅检查扩展名会放过把 .exe 改名成 .pdf 的文件，因此再读取文件头拒绝常见可执行格式。
     * 不在此处强校验 PDF/Word 魔数，避免对旧版 WPS 等兼容格式误判；解析阶段会继续校验文档内容。
     */
    private static void rejectExecutableContent(MultipartFile file) {
        byte[] header = new byte[4];
        int read;
        try (InputStream input = file.getInputStream()) {
            read = input.read(header);
        } catch (IOException exception) {
            throw new BizException(ErrorCode.SYSTEM_ERROR, "读取课件文件失败，请重新选择文件");
        }
        boolean pe = read >= 2 && header[0] == 'M' && header[1] == 'Z';
        boolean elf = read >= 4 && header[0] == 0x7F && header[1] == 'E' && header[2] == 'L' && header[3] == 'F';
        boolean javaClass = read >= 4 && (header[0] & 0xFF) == 0xCA && (header[1] & 0xFF) == 0xFE
                && (header[2] & 0xFF) == 0xBA && (header[3] & 0xFF) == 0xBE;
        boolean script = read >= 2 && header[0] == '#' && header[1] == '!';
        if (pe || elf || javaClass || script) {
            throw new BizException(ErrorCode.FILE_TYPE_UNSUPPORTED, "文件内容不是有效的课件格式，请上传 PDF 或 Word 文档");
        }
    }

    private String normalizeCourseName(String courseName) {
        String normalized = trimToNull(courseName);
        if (normalized != null && normalized.length() > MAX_COURSE_NAME_LENGTH) {
            throw new BizException(ErrorCode.INVALID_PARAM, "课程名最多 64 个字符");
        }
        return normalized;
    }

    private Courseware requireOwnedCourseware(Long id, Long userId) {
        requireUserId(userId);
        if (id == null) {
            throw new BizException(ErrorCode.INVALID_PARAM, "课件编号不能为空");
        }
        Courseware courseware = coursewareMapper.selectById(id);
        if (courseware == null) {
            throw new BizException(ErrorCode.NOT_FOUND);
        }
        OwnershipGuard.checkOwner(courseware.getUserId(), userId);
        return courseware;
    }

    private static void requireUserId(Long userId) {
        if (userId == null) {
            throw new BizException(ErrorCode.UNAUTHORIZED);
        }
    }

    private static String trimToNull(String value) {
        if (value == null) {
            return null;
        }
        String trimmed = value.trim();
        return trimmed.isEmpty() ? null : trimmed;
    }

    private static CoursewareVO toVO(Courseware courseware) {
        return new CoursewareVO(
                courseware.getId(),
                courseware.getFileName(),
                courseware.getCourseName(),
                courseware.getFileSize(),
                courseware.getParseStatus(),
                courseware.getParseMessage(),
                courseware.getCharCount(),
                courseware.getCreatedAt()
        );
    }
}
