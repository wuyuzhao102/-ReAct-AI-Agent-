package com.coursemate.integration.agent;

/**
 * DELETE /agent/courseware/{id} 的响应体；removed 为 false 表示索引里本就没有这份课件。
 */
public record AgentRemoveCoursewareResponse(
        Long coursewareId,
        Boolean removed,
        Boolean finished
) {
}
