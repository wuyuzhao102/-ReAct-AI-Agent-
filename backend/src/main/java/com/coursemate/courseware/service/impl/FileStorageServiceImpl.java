package com.coursemate.courseware.service.impl;

import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import com.coursemate.common.util.FileNameUtil;
import com.coursemate.courseware.service.FileStorageService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.io.FileSystemResource;
import org.springframework.core.io.Resource;
import org.springframework.stereotype.Service;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.UUID;

/**
 * 本地磁盘存储实现：存储根目录由 {@code app.upload.root} 指定（默认 uploads）。
 */
@Service
public class FileStorageServiceImpl implements FileStorageService {

    private static final Logger log = LoggerFactory.getLogger(FileStorageServiceImpl.class);

    private final Path rootDir;

    public FileStorageServiceImpl(@Value("${app.upload.root:uploads}") String uploadRoot) {
        this.rootDir = Paths.get(uploadRoot).toAbsolutePath().normalize();
    }

    @Override
    public String store(MultipartFile file, Long userId) {
        if (userId == null) {
            throw new BizException(ErrorCode.UNAUTHORIZED);
        }
        String extension = FileNameUtil.extensionOf(file.getOriginalFilename());
        String storedName = UUID.randomUUID().toString().replace("-", "") + extension;
        Path userDir = rootDir.resolve(String.valueOf(userId)).normalize();
        if (!userDir.startsWith(rootDir) || userDir.equals(rootDir)) {
            throw new BizException(ErrorCode.INVALID_PARAM, "用户编号不合法");
        }

        try {
            Files.createDirectories(userDir);
            Path target = userDir.resolve(storedName).normalize();
            if (!target.startsWith(userDir)) {
                throw new BizException(ErrorCode.INVALID_PARAM, "文件路径不合法");
            }
            file.transferTo(target);
            return rootDir.relativize(target).toString().replace('\\', '/');
        } catch (IOException | IllegalStateException exception) {
            throw new BizException(ErrorCode.SYSTEM_ERROR, "保存课件文件失败，请稍后重试");
        }
    }

    @Override
    public Resource loadAsResource(String relativePath) {
        Path path = resolveSafe(relativePath);
        if (!Files.isRegularFile(path)) {
            throw new BizException(ErrorCode.NOT_FOUND, "课件原件不存在，可能已被清理");
        }
        return new FileSystemResource(path);
    }

    @Override
    public void delete(String relativePath) {
        try {
            Files.deleteIfExists(resolveSafe(relativePath));
        } catch (IOException | RuntimeException exception) {
            log.warn("清理课件文件失败：{}", relativePath, exception);
        }
    }

    @Override
    public Path resolveAbsolutePath(String relativePath) {
        return resolveSafe(relativePath);
    }

    /** 解析相对路径并确认没有跳出存储根目录。 */
    private Path resolveSafe(String relativePath) {
        if (relativePath == null || relativePath.isBlank()) {
            throw new BizException(ErrorCode.NOT_FOUND, "课件存储路径缺失");
        }
        Path resolved = rootDir.resolve(relativePath).normalize();
        if (!resolved.startsWith(rootDir) || resolved.equals(rootDir)) {
            throw new BizException(ErrorCode.INVALID_PARAM, "文件路径不合法");
        }
        return resolved;
    }
}
