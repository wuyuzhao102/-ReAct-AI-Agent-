package com.coursemate.integration.agent;

import java.util.List;

/**
 * /agent/parse 的响应体；parseStatus 为 1 表示完成，2 表示失败。
 * sections 为按出现顺序去重的小节标题，paragraphs 为带小节归属的段落列表。
 */
public record AgentParseResponse(
        Long coursewareId,
        Integer parseStatus,
        String parseMessage,
        Integer charCount,
        Boolean indexed,
        Boolean finished,
        List<String> sections,
        List<AgentParseParagraph> paragraphs
) {
    public AgentParseResponse {
        sections = sections == null ? List.of() : List.copyOf(sections);
        paragraphs = paragraphs == null ? List.of() : List.copyOf(paragraphs);
    }
}
