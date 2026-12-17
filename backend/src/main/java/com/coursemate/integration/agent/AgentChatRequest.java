package com.coursemate.integration.agent;

import java.util.List;

/**
 * Java 业务层发往 /agent/chat 的请求体；history 为当前会话在本次提问之前的最近消息。
 */
public record AgentChatRequest(
        Long userId,
        String sessionId,
        Long coursewareId,
        String question,
        List<AgentHistoryMessage> history
) {
    public AgentChatRequest {
        history = history == null ? List.of() : List.copyOf(history);
    }
}
