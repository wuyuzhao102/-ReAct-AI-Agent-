package com.coursemate.chat.service.impl;

import com.coursemate.chat.dto.ChatRequest;
import com.coursemate.chat.service.ChatPersistenceService;
import com.coursemate.chat.service.ChatService;
import com.coursemate.chat.vo.ChatResponseVO;
import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import com.coursemate.courseware.entity.Courseware;
import com.coursemate.courseware.mapper.CoursewareMapper;
import com.coursemate.integration.agent.AgentChatRequest;
import com.coursemate.integration.agent.AgentChatResponse;
import com.coursemate.integration.agent.AgentClient;
import com.coursemate.integration.agent.AgentHistoryMessage;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Locale;
import java.util.Objects;

/**
 * 对话网关实现：先做身份与课件校验，再调用智能体，最后委托事务服务落库。
 */
@Service
public class ChatServiceImpl implements ChatService {

    private static final int PARSE_STATUS_PARSING = 0;
    private static final int PARSE_STATUS_DONE = 1;
    private static final int MAX_HISTORY_MESSAGES = 10;
    private static final String ANSWER_MODE_COURSEWARE = AgentChatRequest.ANSWER_MODE_COURSEWARE;
    private static final String ANSWER_MODE_HYBRID = AgentChatRequest.ANSWER_MODE_HYBRID;

    private final AgentClient agentClient;
    private final ChatPersistenceService chatPersistenceService;
    private final CoursewareMapper coursewareMapper;

    public ChatServiceImpl(AgentClient agentClient,
                           ChatPersistenceService chatPersistenceService,
                           CoursewareMapper coursewareMapper) {
        this.agentClient = agentClient;
        this.chatPersistenceService = chatPersistenceService;
        this.coursewareMapper = coursewareMapper;
    }

    @Override
    public ChatResponseVO send(ChatRequest request, Long userId) {
        requireUserId(userId);
        String sessionId = normalizeSessionId(request.sessionId());
        String question = normalizeQuestion(request.question());
        String answerMode = normalizeAnswerMode(request.answerMode());
        validateCourseware(request.coursewareId(), userId);

        List<AgentHistoryMessage> history = chatPersistenceService.listRecentMessages(
                userId, sessionId, MAX_HISTORY_MESSAGES);
        AgentChatResponse response = agentClient.chat(new AgentChatRequest(
                userId, sessionId, request.coursewareId(), question, history, answerMode));
        return chatPersistenceService.saveExchange(userId, sessionId, request.coursewareId(), question, response);
    }

    private void validateCourseware(Long coursewareId, Long userId) {
        if (coursewareId == null) {
            return;
        }
        Courseware courseware = coursewareMapper.selectById(coursewareId);
        if (courseware == null || !Objects.equals(courseware.getUserId(), userId)) {
            throw new BizException(ErrorCode.NOT_FOUND, "课件不存在或无权访问");
        }
        if (Objects.equals(courseware.getParseStatus(), PARSE_STATUS_PARSING)) {
            throw new BizException(ErrorCode.INVALID_PARAM, "课件仍在解析中，请稍后再提问");
        }
        if (!Objects.equals(courseware.getParseStatus(), PARSE_STATUS_DONE)) {
            throw new BizException(ErrorCode.COURSEWARE_PARSE_FAILED, "课件解析失败，暂时不能提问");
        }
    }

    private static String normalizeAnswerMode(String answerMode) {
        if (answerMode == null || answerMode.isBlank()) {
            return ANSWER_MODE_HYBRID;
        }
        String mode = answerMode.trim().toLowerCase(Locale.ROOT);
        if (!ANSWER_MODE_COURSEWARE.equals(mode) && !ANSWER_MODE_HYBRID.equals(mode)) {
            throw new BizException(ErrorCode.INVALID_PARAM, "回答模式不合法");
        }
        return mode;
    }

    private static void requireUserId(Long userId) {
        if (userId == null) {
            throw new BizException(ErrorCode.UNAUTHORIZED);
        }
    }

    private static String normalizeSessionId(String sessionId) {
        String normalized = sessionId == null ? "" : sessionId.trim();
        if (normalized.isEmpty()) {
            throw new BizException(ErrorCode.INVALID_PARAM, "请提供会话编号");
        }
        return normalized;
    }

    private static String normalizeQuestion(String question) {
        String normalized = question == null ? "" : question.trim();
        if (normalized.isEmpty()) {
            throw new BizException(ErrorCode.INVALID_PARAM, "请输入问题内容");
        }
        return normalized;
    }
}
