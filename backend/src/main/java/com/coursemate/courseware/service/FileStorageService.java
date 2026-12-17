package com.coursemate.courseware.service;

import org.springframework.core.io.Resource;
import org.springframework.web.multipart.MultipartFile;

import java.nio.file.Path;

/**
 * 课件原件的落盘与读取：按用户分目录存储，存储文件名使用 UUID，避免重名覆盖与路径穿越。
 */
public interface FileStorageService {

    /**
     * 保存上传文件并返回相对存储根目录的路径，例如 {@code 12/9f1c....pdf}。
     */
    String store(MultipartFile file, Long userId);

    /**
     * 按相对路径读取文件；不存在或路径非法时抛出业务异常。
     */
    Resource loadAsResource(String relativePath);

    /**
     * 删除文件；仅用于上传写库失败后的清理。
     */
    void delete(String relativePath);

    /**
     * 把存储相对路径解析为服务端绝对路径，供智能体解析服务读取同一份文件。
     */
    Path resolveAbsolutePath(String relativePath);
}
