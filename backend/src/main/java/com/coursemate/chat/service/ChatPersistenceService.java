package com.coursemate.chat.service;

import com.coursemate.chat.vo.ChatResponseVO;
import com.coursemate.integration.agent.AgentChatResponse;

/**
 * 对话持久化边界：会话、用户消息、助手消息与归档笔记在同一事务内保存。
 */
public interface ChatPersistenceService {

    ChatResponseVO saveExchange(Long userId,
                                String sessionId,
                                Long coursewareId,
                                String question,
                                AgentChatResponse agentResponse);
}
