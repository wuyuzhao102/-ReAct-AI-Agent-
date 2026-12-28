package com.coursemate.chat.service.impl;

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
import com.coursemate.integration.agent.AgentArchiveDraft;
import com.coursemate.integration.agent.AgentChatResponse;
import com.coursemate.integration.agent.AgentHistoryMessage;
import com.coursemate.integration.agent.AgentTraceStep;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Objects;

/**
 * 对话落库实现：创建或复用会话，保存用户/助手消息，并作为唯一写入方落库归档笔记。
 *
 * <p>智能体只提交归档草稿并返回“等待业务层保存”的观察；本类写入 t_note 后再把真实笔记编号
 * 回填到 trace 与回答中。保存失败时显式写“归档失败”，不声称成功。</p>
 */
@Service
public class ChatPersistenceServiceImpl implements ChatPersistenceService {

    private static final Logger log = LoggerFactory.getLogger(ChatPersistenceServiceImpl.class);
    private static final int MAX_TITLE_LENGTH = 128;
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
        ArchiveOutcome archiveOutcome = applyArchiveDraft(userId, conversation, agentResponse);
        String answer = archiveOutcome.answer();
        List<AgentTraceStep> trace = archiveOutcome.trace();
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

        String responseSessionId = conversation.getSessionId() != null && !conversation.getSessionId().isBlank()
                ? conversation.getSessionId()
                : String.valueOf(conversation.getId());
        return new ChatResponseVO(answer, trace, agentResponse.finished(), conversation.getId(),
                responseSessionId, archiveOutcome.noteId(), agentResponse.answerSource());
    }

    @Override
    public List<AgentHistoryMessage> listRecentMessages(Long userId, String sessionId, int limit) {
        if (userId == null) {
            throw new BizException(ErrorCode.UNAUTHORIZED);
        }
        String normalizedSessionId = sessionId == null ? "" : sessionId.trim();
        if (normalizedSessionId.isEmpty() || limit <= 0) {
            return List.of();
        }

        Conversation conversation = findConversationForHistory(userId, normalizedSessionId);
        if (conversation == null || conversation.getId() == null) {
            return List.of();
        }
        List<Message> recent = messageMapper.selectRecentByConversationId(conversation.getId(), limit);
        if (recent == null || recent.isEmpty()) {
            return List.of();
        }
        List<Message> chronological = new ArrayList<>(recent);
        Collections.reverse(chronological);
        return chronological.stream()
                .map(message -> new AgentHistoryMessage(message.getRole(), message.getContent()))
                .toList();
    }

    private Conversation findConversationForHistory(Long userId, String sessionId) {
        Conversation existing = conversationMapper.selectBySessionId(sessionId);
        if (existing != null) {
            checkOwner(existing, userId);
            return existing;
        }
        Long numericId = parseNumericId(sessionId);
        if (numericId == null) {
            // 新的 UUID 会话尚未创建，第一条消息没有可携带的历史。
            return null;
        }
        Conversation historical = conversationMapper.selectById(numericId);
        if (historical == null) {
            throw new BizException(ErrorCode.NOT_FOUND, "会话不存在或无权访问");
        }
        checkOwner(historical, userId);
        return historical;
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
        created.setTitle(trimTitle(question, "未命名对话"));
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

    private ArchiveOutcome applyArchiveDraft(Long userId, Conversation conversation, AgentChatResponse agentResponse) {
        List<AgentTraceStep> trace = new ArrayList<>(agentResponse.trace());
        String answer = agentResponse.answer() == null ? "" : agentResponse.answer();
        AgentArchiveDraft draft = agentResponse.archive();

        if (draft == null) {
            return correctUnownedFakeArchive(trace, answer);
        }

        String title = trimTitle(draft.title(), "未命名笔记");
        String content = draft.content() == null ? "" : draft.content().trim();
        if (content.isEmpty()) {
            return patchArchiveTrace(trace, answer, title, null, "笔记内容为空");
        }

        try {
            Note note = new Note();
            note.setUserId(userId);
            note.setConversationId(conversation.getId());
            note.setTitle(title);
            note.setContent(content);
            note.setCreatedAt(LocalDateTime.now());
            note.setDeleted(0);
            noteMapper.insert(note);
            return patchArchiveTrace(trace, answer, title, note.getId(), null);
        } catch (RuntimeException exception) {
            // 捕获写入异常后本事务仍可继续提交消息，但 trace 必须明确记录归档失败。
            log.error("保存归档笔记失败，conversationId={}", conversation.getId(), exception);
            return patchArchiveTrace(trace, answer, title, null, "笔记保存失败，请稍后重试");
        }
    }

    private ArchiveOutcome patchArchiveTrace(List<AgentTraceStep> trace,
                                             String answer,
                                             String title,
                                             Long noteId,
                                             String failureReason) {
        String observation = noteId != null
                ? "已归档：笔记 #" + noteId + "《" + title + "》"
                : "归档失败：" + failureReason + "，笔记未保存。";
        List<AgentTraceStep> patched = new ArrayList<>(trace);
        String oldObservation = null;
        int index = findArchiveStep(patched);
        if (index >= 0) {
            AgentTraceStep step = patched.get(index);
            oldObservation = step.observation();
            patched.set(index, new AgentTraceStep(step.step(), step.thought(), step.action(), observation,
                    step.sourceType()));
        } else {
            patched.add(new AgentTraceStep(patched.size() + 1, "业务层保存笔记", ARCHIVE_ACTION, observation));
        }
        return new ArchiveOutcome(patched, replaceObservation(answer, oldObservation, observation), noteId);
    }

    /**
     * 兼容旧版智能体：没有收到归档草稿却声称“已归档”的观察必须改成明确的失败。
     */
    private ArchiveOutcome correctUnownedFakeArchive(List<AgentTraceStep> trace, String answer) {
        List<AgentTraceStep> patched = new ArrayList<>();
        String patchedAnswer = answer;
        for (AgentTraceStep step : trace) {
            String observation = step.observation();
            if (ARCHIVE_ACTION.equals(step.action()) && isFakeSuccess(observation)) {
                String failure = "归档失败：未收到业务层可保存的归档内容，笔记未保存。";
                patched.add(new AgentTraceStep(step.step(), step.thought(), step.action(), failure,
                        step.sourceType()));
                patchedAnswer = replaceObservation(patchedAnswer, observation, failure);
            } else {
                patched.add(step);
            }
        }
        return new ArchiveOutcome(patched, patchedAnswer, null);
    }

    private static int findArchiveStep(List<AgentTraceStep> trace) {
        int fallback = -1;
        for (int i = 0; i < trace.size(); i++) {
            AgentTraceStep step = trace.get(i);
            if (!ARCHIVE_ACTION.equals(step.action())) {
                continue;
            }
            String observation = step.observation() == null ? "" : step.observation();
            if (observation.contains("等待业务层") || observation.contains("待业务层")) {
                return i;
            }
            if (fallback < 0 && !observation.contains("已提交过")) {
                fallback = i;
            }
        }
        return fallback;
    }

    private static boolean isFakeSuccess(String observation) {
        if (observation == null) {
            return false;
        }
        String normalized = observation.trim();
        return normalized.startsWith("已归档") || normalized.contains("已归档：笔记");
    }

    private static String replaceObservation(String answer, String oldObservation, String newObservation) {
        if (answer == null || oldObservation == null || oldObservation.isBlank()
                || oldObservation.equals(newObservation)) {
            return answer;
        }
        return answer.replace(oldObservation, newObservation);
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

    private static String trimTitle(String raw, String fallback) {
        String normalized = raw == null ? "" : raw.replaceAll("\\s+", " ").trim();
        if (normalized.isEmpty()) {
            normalized = fallback;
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

    private record ArchiveOutcome(List<AgentTraceStep> trace, String answer, Long noteId) {
    }
}
