package com.coursemate.archive.vo;

import com.coursemate.integration.agent.AgentTraceStep;

import java.time.LocalDateTime;
import java.util.List;

/**
 * 历史对话中的单条消息，trace 已从 trace_json 解析为结构化数组。
 * answerSource 从最终思考步骤的 sourceType 恢复，便于历史消息保持相同的来源徽章。
 */
public record MessageVO(
        Long id,
        String role,
        String content,
        List<AgentTraceStep> trace,
        LocalDateTime createdAt,
        String answerSource
) {
    public MessageVO {
        trace = trace == null ? List.of() : List.copyOf(trace);
    }

    public MessageVO(Long id,
                     String role,
                     String content,
                     List<AgentTraceStep> trace,
                     LocalDateTime createdAt) {
        this(id, role, content, trace, createdAt, null);
    }
}
