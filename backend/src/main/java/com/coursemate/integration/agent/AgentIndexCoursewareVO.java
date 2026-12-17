package com.coursemate.integration.agent;

import java.util.List;

/**
 * 某份已解析课件的索引重建数据。
 */
public record AgentIndexCoursewareVO(
        Long coursewareId,
        Long userId,
        String fileName,
        List<AgentIndexParagraphVO> paragraphs
) {
    public AgentIndexCoursewareVO {
        paragraphs = paragraphs == null ? List.of() : List.copyOf(paragraphs);
    }
}
