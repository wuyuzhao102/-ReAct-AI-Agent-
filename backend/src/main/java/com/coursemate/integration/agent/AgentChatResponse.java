package com.coursemate.integration.agent;

import java.util.List;

/**
 * /agent/chat 的响应体。
 */
public record AgentChatResponse(String answer, List<AgentTraceStep> trace, Boolean finished) {

    public AgentChatResponse {
        trace = trace == null ? List.of() : List.copyOf(trace);
        finished = finished == null ? Boolean.TRUE : finished;
    }
}
