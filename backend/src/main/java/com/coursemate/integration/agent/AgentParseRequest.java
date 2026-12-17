package com.coursemate.integration.agent;

/**
 * Java 业务层发往 /agent/parse 的请求体。
 */
public record AgentParseRequest(Long coursewareId, Long userId, String filePath, String fileName) {
}
