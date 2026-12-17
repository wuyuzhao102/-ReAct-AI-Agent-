package com.coursemate.archive.vo;

import com.coursemate.integration.agent.AgentTraceStep;

import java.time.LocalDateTime;
import java.util.List;

/**
 * 历史对话中的单条消息，trace 已从 trace_json 解析为结构化数组。
 */
public record MessageVO(
        Long id,
        String role,
        String content,
        List<AgentTraceStep> trace,
        LocalDateTime createdAt
) {
    public MessageVO {
        trace = trace == null ? List.of() : List.copyOf(trace);
    }
}
