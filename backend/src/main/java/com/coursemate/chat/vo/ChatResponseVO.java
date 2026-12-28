package com.coursemate.chat.vo;

import com.coursemate.integration.agent.AgentTraceStep;

import java.util.List;

/**
 * 对话接口响应，包含智能体回答、思考轨迹、持久化后的会话标识、归档笔记真实编号与回答来源类型。
 */
public record ChatResponseVO(
        String answer,
        List<AgentTraceStep> trace,
        Boolean finished,
        Long conversationId,
        String sessionId,
        Long archiveNoteId,
        String answerSource
) {
    public ChatResponseVO {
        trace = trace == null ? List.of() : List.copyOf(trace);
        finished = finished == null ? Boolean.TRUE : finished;
    }

    public ChatResponseVO(String answer,
                          List<AgentTraceStep> trace,
                          Boolean finished,
                          Long conversationId,
                          String sessionId) {
        this(answer, trace, finished, conversationId, sessionId, null, null);
    }

    public ChatResponseVO(String answer,
                          List<AgentTraceStep> trace,
                          Boolean finished,
                          Long conversationId,
                          String sessionId,
                          Long archiveNoteId) {
        this(answer, trace, finished, conversationId, sessionId, archiveNoteId, null);
    }
}
