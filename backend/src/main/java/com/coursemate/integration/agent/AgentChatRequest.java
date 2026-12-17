package com.coursemate.integration.agent;

/**
 * Java 业务层发往 /agent/chat 的请求体。
 */
public record AgentChatRequest(Long userId, String sessionId, Long coursewareId, String question) {
}
