package com.coursemate.chat.vo;

import com.coursemate.integration.agent.AgentTraceStep;

import java.util.List;

/**
 * 对话接口响应，包含智能体回答、思考轨迹与持久化后的会话标识。
 */
public record ChatResponseVO(
        String answer,
        List<AgentTraceStep> trace,
        Boolean finished,
        Long conversationId,
        String sessionId
) {
    public ChatResponseVO {
        trace = trace == null ? List.of() : List.copyOf(trace);
        finished = finished == null ? Boolean.TRUE : finished;
    }
}
