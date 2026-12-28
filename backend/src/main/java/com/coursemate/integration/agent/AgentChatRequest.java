package com.coursemate.integration.agent;

import java.util.List;

/**
 * Java 业务层发往 /agent/chat 的请求体；history 为当前会话在本次提问之前的最近消息，
 * answerMode 为本次提问选择的回答模式（courseware / hybrid）。
 */
public record AgentChatRequest(
        Long userId,
        String sessionId,
        Long coursewareId,
        String question,
        List<AgentHistoryMessage> history,
        String answerMode
) {
    public static final String ANSWER_MODE_COURSEWARE = "courseware";
    public static final String ANSWER_MODE_HYBRID = "hybrid";

    public AgentChatRequest {
        history = history == null ? List.of() : List.copyOf(history);
        answerMode = answerMode == null || answerMode.isBlank() ? ANSWER_MODE_HYBRID : answerMode;
    }

    /** 兼容旧调用：未指定模式时默认课件+大模型知识，由智能体在未配置大模型时自动回退。 */
    public AgentChatRequest(Long userId,
                            String sessionId,
                            Long coursewareId,
                            String question,
                            List<AgentHistoryMessage> history) {
        this(userId, sessionId, coursewareId, question, history, ANSWER_MODE_HYBRID);
    }
}
