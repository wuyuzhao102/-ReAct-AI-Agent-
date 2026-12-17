package com.coursemate.chat.service.impl;

import com.baomidou.mybatisplus.core.toolkit.Wrappers;
import com.coursemate.archive.entity.Note;
import com.coursemate.archive.mapper.NoteMapper;
import com.coursemate.chat.entity.Conversation;
import com.coursemate.chat.entity.Message;
import com.coursemate.chat.mapper.ConversationMapper;
import com.coursemate.chat.mapper.MessageMapper;
import com.coursemate.chat.service.ChatPersistenceService;
import com.coursemate.chat.vo.ChatResponseVO;
import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import com.coursemate.integration.agent.AgentChatResponse;
import com.coursemate.integration.agent.AgentTraceStep;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Objects;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * 对话落库实现：创建或复用会话，保存用户/助手消息，并在智能体执行笔记归档时同步写入档案表。
 */
@Service
public class ChatPersistenceServiceImpl implements ChatPersistenceService {

    private static final Logger log = LoggerFactory.getLogger(ChatPersistenceServiceImpl.class);
    private static final int MAX_TITLE_LENGTH = 128;
    private static final Pattern NOTE_TITLE_PATTERN = Pattern.compile("《([^》]{1,128})》");
    private static final String ARCHIVE_ACTION = "笔记归档";

    private final ConversationMapper conversationMapper;
    private final MessageMapper messageMapper;
    private final NoteMapper noteMapper;
    private final ObjectMapper objectMapper;

    public ChatPersistenceServiceImpl(ConversationMapper conversationMapper,
                                      MessageMapper messageMapper,
                                      NoteMapper noteMapper,
                                      ObjectMapper objectMapper) {
        this.conversationMapper = conversationMapper;
        this.messageMapper = messageMapper;
        this.noteMapper = noteMapper;
        this.objectMapper = objectMapper;
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public ChatResponseVO saveExchange(Long userId,
                                       String sessionId,
                                       Long coursewareId,
                                       String question,
                                       AgentChatResponse agentResponse) {
        Conversation conversation = resolveConversation(userId, sessionId, coursewareId, question);
        List<AgentTraceStep> trace = agentResponse.trace();
        String answer = agentResponse.answer() == null ? "" : agentResponse.answer();
        LocalDateTime now = LocalDateTime.now();

        Message userMessage = new Message();
        userMessage.setConversationId(conversation.getId());
        userMessage.setRole("user");
        userMessage.setContent(question);
        userMessage.setCreatedAt(now);
        messageMapper.insert(userMessage);

        Message assistantMessage = new Message();
        assistantMessage.setConversationId(conversation.getId());
        assistantMessage.setRole("assistant");
        assistantMessage.setContent(answer);
        assistantMessage.setTraceJson(serializeTrace(trace, conversation.getId()));
        assistantMessage.setCreatedAt(now);
        messageMapper.insert(assistantMessage);

        saveArchivedNote(userId, conversation, question, answer, trace);

        String responseSessionId = conversation.getSessionId() != null && !conversation.getSessionId().isBlank()
                ? conversation.getSessionId()
                : String.valueOf(conversation.getId());
        return new ChatResponseVO(answer, trace, agentResponse.finished(), conversation.getId(), responseSessionId);
    }

    private Conversation resolveConversation(Long userId, String sessionId, Long coursewareId, String question) {
        Conversation existing = conversationMapper.selectBySessionId(sessionId);
        if (existing != null) {
            checkOwner(existing, userId);
            return existing;
        }

        Long numericId = parseNumericId(sessionId);
        if (numericId != null) {
            Conversation historical = conversationMapper.selectById(numericId);
            if (historical == null) {
                throw new BizException(ErrorCode.NOT_FOUND, "会话不存在或无权访问");
            }
            checkOwner(historical, userId);
            return historical;
        }

        Conversation created = new Conversation();
        created.setSessionId(sessionId);
        created.setUserId(userId);
        created.setCoursewareId(coursewareId);
        created.setTitle(trimTitle(question));
        created.setCreatedAt(LocalDateTime.now());
        try {
            conversationMapper.insert(created);
            return created;
        } catch (DuplicateKeyException exception) {
            // 同一会话并发首次提问时，另一线程已插入；重新读取并校验归属。
            Conversation concurrent = conversationMapper.selectBySessionId(sessionId);
            if (concurrent == null) {
                throw new BizException(ErrorCode.SYSTEM_ERROR, "创建会话失败，请稍后重试");
            }
            checkOwner(concurrent, userId);
            return concurrent;
        }
    }

    private static void checkOwner(Conversation conversation, Long userId) {
        if (!Objects.equals(conversation.getUserId(), userId)) {
            throw new BizException(ErrorCode.NOT_FOUND, "会话不存在或无权访问");
        }
    }

    private static Long parseNumericId(String sessionId) {
        if (!sessionId.matches("\\d{1,18}")) {
            return null;
        }
        try {
            return Long.valueOf(sessionId);
        } catch (NumberFormatException exception) {
            return null;
        }
    }

    private void saveArchivedNote(Long userId,
                                  Conversation conversation,
                                  String question,
                                  String answer,
                                  List<AgentTraceStep> trace) {
        AgentTraceStep archiveStep = trace.stream()
                .filter(step -> ARCHIVE_ACTION.equals(step.action()))
                .findFirst()
                .orElse(null);
        if (archiveStep == null) {
            return;
        }
        String content = answer.isBlank() ? safeText(archiveStep.observation()) : answer;
        if (content.isBlank()) {
            return;
        }

        Note note = new Note();
        note.setUserId(userId);
        note.setConversationId(conversation.getId());
        note.setTitle(extractNoteTitle(archiveStep.observation(), question));
        note.setContent(content);
        note.setCreatedAt(LocalDateTime.now());
        note.setDeleted(0);
        noteMapper.insert(note);
    }

    private static String extractNoteTitle(String observation, String question) {
        if (observation != null) {
            Matcher matcher = NOTE_TITLE_PATTERN.matcher(observation);
            if (matcher.find()) {
                return trimTitle(matcher.group(1));
            }
        }
        return trimTitle("复习资料：" + question);
    }

    private static String trimTitle(String raw) {
        String normalized = raw == null ? "未命名对话" : raw.replaceAll("\\s+", " ").trim();
        if (normalized.isEmpty()) {
            normalized = "未命名对话";
        }
        return normalized.length() <= MAX_TITLE_LENGTH ? normalized : normalized.substring(0, MAX_TITLE_LENGTH);
    }

    private String serializeTrace(List<AgentTraceStep> trace, Long conversationId) {
        try {
            return objectMapper.writeValueAsString(trace == null ? List.of() : trace);
        } catch (JsonProcessingException exception) {
            log.error("序列化思考轨迹失败，conversationId={}", conversationId, exception);
            throw new BizException(ErrorCode.SYSTEM_ERROR, "保存对话记录失败，请稍后重试");
        }
    }

    private static String safeText(String value) {
        return value == null ? "" : value.trim();
    }
}
