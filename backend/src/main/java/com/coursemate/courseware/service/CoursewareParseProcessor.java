package com.coursemate.courseware.service;

import com.baomidou.mybatisplus.core.toolkit.Wrappers;
import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import com.coursemate.common.util.FileNameUtil;
import com.coursemate.courseware.entity.Courseware;
import com.coursemate.courseware.event.CoursewareUploadedEvent;
import com.coursemate.courseware.mapper.CoursewareMapper;
import com.coursemate.graph.entity.KnowledgeNode;
import com.coursemate.graph.mapper.KnowledgeNodeMapper;
import com.coursemate.integration.agent.AgentClient;
import com.coursemate.integration.agent.AgentParseRequest;
import com.coursemate.integration.agent.AgentParseResponse;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

/**
 * 课件解析处理器：调用智能体 /agent/parse，并把解析状态、失败原因与字数回写业务表。
 *
 * <p>解析失败与智能体不可用都转成“解析失败 + 可读原因”，不向异步线程抛出未处理异常。</p>
 */
@Service
public class CoursewareParseProcessor {

    private static final Logger log = LoggerFactory.getLogger(CoursewareParseProcessor.class);
    private static final int PARSE_STATUS_SUCCESS = 1;
    private static final int PARSE_STATUS_FAILED = 2;
    private static final int MAX_MESSAGE_LENGTH = 255;
    private static final int MAX_NODE_NAME_LENGTH = 128;
    private static final String DEFAULT_FAILURE_MESSAGE = "课件解析失败，请稍后重试";
    private static final String AGENT_UNAVAILABLE_MESSAGE = "智能体服务暂不可用，课件解析未完成，请稍后重试";

    private final AgentClient agentClient;
    private final FileStorageService fileStorageService;
    private final CoursewareMapper coursewareMapper;
    private final KnowledgeNodeMapper knowledgeNodeMapper;

    public CoursewareParseProcessor(AgentClient agentClient,
                                    FileStorageService fileStorageService,
                                    CoursewareMapper coursewareMapper,
                                    KnowledgeNodeMapper knowledgeNodeMapper) {
        this.agentClient = agentClient;
        this.fileStorageService = fileStorageService;
        this.coursewareMapper = coursewareMapper;
        this.knowledgeNodeMapper = knowledgeNodeMapper;
    }

    public void process(CoursewareUploadedEvent event) {
        int status = PARSE_STATUS_FAILED;
        String message;
        int charCount = 0;

        try {
            String absolutePath = fileStorageService.resolveAbsolutePath(event.filePath()).toString();
            AgentParseResponse response = agentClient.parse(new AgentParseRequest(
                    event.coursewareId(), event.userId(), absolutePath, event.fileName()));

            if (response.coursewareId() != null
                    && !event.coursewareId().equals(response.coursewareId())) {
                message = "解析结果与课件编号不一致";
            } else if (Integer.valueOf(PARSE_STATUS_SUCCESS).equals(response.parseStatus())
                    && Boolean.TRUE.equals(response.finished())) {
                status = PARSE_STATUS_SUCCESS;
                charCount = response.charCount() == null ? 0 : Math.max(0, response.charCount());
                message = null;
            } else {
                message = truncate(response.parseMessage(), MAX_MESSAGE_LENGTH);
                if (message == null || message.isBlank()) {
                    message = DEFAULT_FAILURE_MESSAGE;
                }
            }
        } catch (BizException exception) {
            log.warn("课件 {} 解析调用失败：{}", event.coursewareId(), exception.getErrorCode());
            message = exception.getErrorCode() == ErrorCode.AGENT_UNAVAILABLE
                    ? AGENT_UNAVAILABLE_MESSAGE
                    : truncate(exception.getMessage(), MAX_MESSAGE_LENGTH);
        } catch (RuntimeException exception) {
            log.error("课件 {} 解析过程出现未预期异常", event.coursewareId(), exception);
            message = DEFAULT_FAILURE_MESSAGE;
        }

        if (status == PARSE_STATUS_SUCCESS) {
            // 先落根知识点再回写完成状态，前端轮询到“已完成”时图谱节点已经可查。
            ensureRootKnowledgeNode(event);
        }
        int updated = updateParseResult(event, status, message, charCount);
        if (updated != 1) {
            // 用户在解析期间删除课件时，这里自然更新不到记录，结果直接丢弃。
            log.info("课件 {} 已删除或不存在，忽略本次解析回写", event.coursewareId());
        }
    }

    private int updateParseResult(CoursewareUploadedEvent event, int status, String message, int charCount) {
        try {
            return coursewareMapper.update(null, Wrappers.<Courseware>lambdaUpdate()
                    .eq(Courseware::getId, event.coursewareId())
                    .eq(Courseware::getUserId, event.userId())
                    .eq(Courseware::getDeleted, 0)
                    .set(Courseware::getParseStatus, status)
                    .set(Courseware::getParseMessage, message)
                    .set(Courseware::getCharCount, status == PARSE_STATUS_SUCCESS ? charCount : null));
        } catch (RuntimeException exception) {
            log.error("回写课件 {} 解析状态失败", event.coursewareId(), exception);
            return 0;
        }
    }

    /**
     * 当前智能体解析接口只返回字数，先为每份成功解析的课件建立根节点；
     * 后续接入小节级知识提取时再补充子节点。
     */
    private void ensureRootKnowledgeNode(CoursewareUploadedEvent event) {
        try {
            Long nodeCount = knowledgeNodeMapper.selectCount(Wrappers.<KnowledgeNode>lambdaQuery()
                    .eq(KnowledgeNode::getCoursewareId, event.coursewareId()));
            if (nodeCount != null && nodeCount > 0) {
                return;
            }
            String name = event.courseName() == null || event.courseName().isBlank()
                    ? FileNameUtil.baseName(event.fileName())
                    : event.courseName().trim();
            if (name == null || name.isBlank()) {
                name = "未命名课件";
            }
            if (name.length() > MAX_NODE_NAME_LENGTH) {
                name = name.substring(0, MAX_NODE_NAME_LENGTH);
            }

            KnowledgeNode node = new KnowledgeNode();
            node.setCoursewareId(event.coursewareId());
            node.setName(name);
            node.setParentId(null);
            node.setMasteryLevel(0);
            node.setAccuracy(null);
            knowledgeNodeMapper.insert(node);
        } catch (RuntimeException exception) {
            log.error("为课件 {} 生成根知识点失败", event.coursewareId(), exception);
        }
    }

    private static String truncate(String value, int maxLength) {
        if (value == null) {
            return null;
        }
        String trimmed = value.trim();
        if (trimmed.isEmpty()) {
            return null;
        }
        return trimmed.length() <= maxLength ? trimmed : trimmed.substring(0, maxLength);
    }
}
