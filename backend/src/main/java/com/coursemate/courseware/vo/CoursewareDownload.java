package com.coursemate.courseware.vo;

import org.springframework.core.io.Resource;

/**
 * 下载课件原件所需的信息：原始文件名与文件内容。
 */
public record CoursewareDownload(String fileName, Resource resource) {
}
