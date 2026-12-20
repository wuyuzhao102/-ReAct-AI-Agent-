package com.coursemate.integration.agent;

import java.util.List;

/**
 * /agent/chat 的响应体。archive 是待业务层保存的归档草稿，智能体不再声称已经落库。
 */
public record AgentChatResponse(
        String answer,
        List<AgentTraceStep> trace,
        Boolean finished,
        AgentArchiveDraft archive
) {
    public AgentChatResponse {
        trace = trace == null ? List.of() : List.copyOf(trace);
        finished = finished == null ? Boolean.TRUE : finished;
    }

    public AgentChatResponse(String answer, List<AgentTraceStep> trace, Boolean finished) {
        this(answer, trace, finished, null);
    }
}
