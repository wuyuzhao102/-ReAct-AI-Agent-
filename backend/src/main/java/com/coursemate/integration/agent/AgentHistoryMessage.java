package com.coursemate.integration.agent;

/**
 * 转发给智能体的历史消息，仅包含角色与正文。
 */
public record AgentHistoryMessage(String role, String content) {
}
