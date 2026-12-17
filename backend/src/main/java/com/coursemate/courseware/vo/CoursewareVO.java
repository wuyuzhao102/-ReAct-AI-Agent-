package com.coursemate.courseware.vo;

import java.time.LocalDateTime;

/**
 * 课件对外展示信息，字段名与前端归一化逻辑保持一致。
 */
public record CoursewareVO(
        Long id,
        String fileName,
        String courseName,
        Integer fileSize,
        Integer parseStatus,
        String parseMessage,
        Integer charCount,
        LocalDateTime createdAt
) {
}
