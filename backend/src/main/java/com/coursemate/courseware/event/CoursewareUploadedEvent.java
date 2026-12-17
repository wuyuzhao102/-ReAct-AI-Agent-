package com.coursemate.courseware.event;

/**
 * 课件上传事务提交后触发的解析事件。
 */
public record CoursewareUploadedEvent(
        Long coursewareId,
        Long userId,
        String filePath,
        String fileName,
        String courseName
) {
}
