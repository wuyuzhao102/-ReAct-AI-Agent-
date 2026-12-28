package com.coursemate.integration.agent;

import java.util.List;

/**
 * /agent/chat 的响应体。archive 是待业务层保存的归档草稿，智能体不再声称已经落库。
 * answerSource 为回答来源类型，原样透传给前端用于来源徽章。
 */
public record AgentChatResponse(
        String answer,
        List<AgentTraceStep> trace,
        Boolean finished,
        AgentArchiveDraft archive,
        String answerSource
) {
    public AgentChatResponse {
        trace = trace == null ? List.of() : List.copyOf(trace);
        finished = finished == null ? Boolean.TRUE : finished;
    }

    public AgentChatResponse(String answer, List<AgentTraceStep> trace, Boolean finished) {
        this(answer, trace, finished, null, null);
    }

    public AgentChatResponse(String answer, List<AgentTraceStep> trace, Boolean finished, AgentArchiveDraft archive) {
        this(answer, trace, finished, archive, null);
    }
}
