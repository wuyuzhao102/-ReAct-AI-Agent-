package com.coursemate.chat.service;

import com.coursemate.chat.vo.ChatResponseVO;
import com.coursemate.integration.agent.AgentChatResponse;
import com.coursemate.integration.agent.AgentHistoryMessage;

import java.util.List;

/**
 * 对话持久化边界：会话、用户消息、助手消息与归档笔记在同一事务内保存。
 */
public interface ChatPersistenceService {

    ChatResponseVO saveExchange(Long userId,
                                String sessionId,
                                Long coursewareId,
                                String question,
                                AgentChatResponse agentResponse);

    /**
     * 读取当前用户指定会话最近的 limit 条消息，按时间正序返回；
     * 新会话尚无记录时返回空列表，已有会话归属不符时抛出业务异常。
     */
    List<AgentHistoryMessage> listRecentMessages(Long userId, String sessionId, int limit);
}
