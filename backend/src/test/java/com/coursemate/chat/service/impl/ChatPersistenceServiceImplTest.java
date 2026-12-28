package com.coursemate.chat.service.impl;

import com.coursemate.archive.entity.Note;
import com.coursemate.archive.mapper.NoteMapper;
import com.coursemate.chat.entity.Conversation;
import com.coursemate.chat.entity.Message;
import com.coursemate.chat.mapper.ConversationMapper;
import com.coursemate.chat.mapper.MessageMapper;
import com.coursemate.chat.vo.ChatResponseVO;
import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import com.coursemate.integration.agent.AgentArchiveDraft;
import com.coursemate.integration.agent.AgentChatResponse;
import com.coursemate.integration.agent.AgentHistoryMessage;
import com.coursemate.integration.agent.AgentTraceStep;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class ChatPersistenceServiceImplTest {

    @Mock
    private ConversationMapper conversationMapper;

    @Mock
    private MessageMapper messageMapper;

    @Mock
    private NoteMapper noteMapper;

    private ChatPersistenceServiceImpl service;

    @BeforeEach
    void setUp() {
        service = new ChatPersistenceServiceImpl(conversationMapper, messageMapper, noteMapper, new ObjectMapper());
    }

    @Test
    void newSessionIsCreatedWithTwoMessagesAndTraceJson() {
        when(conversationMapper.selectBySessionId("sess-1")).thenReturn(null);
        when(conversationMapper.insert(any(Conversation.class))).thenAnswer(invocation -> {
            Conversation conversation = invocation.getArgument(0);
            conversation.setId(128L);
            return 1;
        });
        List<AgentTraceStep> trace = List.of(
                new AgentTraceStep(1, "先检索", "课件检索", "命中原文"),
                new AgentTraceStep(2, "整理回答", null, null, "courseware"));

        ChatResponseVO result = service.saveExchange(
                1L, "sess-1", 5L, "极限怎么复习",
                new AgentChatResponse("## 回答", trace, true, null, "courseware"));

        assertEquals(128L, result.conversationId());
        assertEquals("sess-1", result.sessionId());
        assertEquals("## 回答", result.answer());
        assertTrue(result.finished());
        assertEquals(2, result.trace().size());
        assertEquals("courseware", result.answerSource());

        ArgumentCaptor<Conversation> conversationCaptor = ArgumentCaptor.forClass(Conversation.class);
        verify(conversationMapper).insert(conversationCaptor.capture());
        Conversation conversation = conversationCaptor.getValue();
        assertEquals(1L, conversation.getUserId());
        assertEquals(5L, conversation.getCoursewareId());
        assertEquals("sess-1", conversation.getSessionId());
        assertEquals("极限怎么复习", conversation.getTitle());

        ArgumentCaptor<Message> messageCaptor = ArgumentCaptor.forClass(Message.class);
        verify(messageMapper, times(2)).insert(messageCaptor.capture());
        List<Message> messages = messageCaptor.getAllValues();
        assertEquals("user", messages.get(0).getRole());
        assertEquals("极限怎么复习", messages.get(0).getContent());
        assertEquals("assistant", messages.get(1).getRole());
        assertEquals("## 回答", messages.get(1).getContent());
        assertEquals(128L, messages.get(1).getConversationId());
        assertTrue(messages.get(1).getTraceJson().contains("课件检索"));
        assertTrue(messages.get(1).getTraceJson().contains("\"sourceType\":\"courseware\""));
        verifyNoInteractions(noteMapper);
    }

    @Test
    void existingSessionReusesConversationAndArchivesDraftWithRealId() {
        Conversation existing = conversation(128L, 1L, "sess-1");
        when(conversationMapper.selectBySessionId("sess-1")).thenReturn(existing);
        when(noteMapper.insert(any(Note.class))).thenAnswer(invocation -> {
            Note note = invocation.getArgument(0);
            note.setId(47L);
            return 1;
        });
        String pending = "已提交归档请求：笔记《极限复习提纲》，等待业务层保存。";
        List<AgentTraceStep> trace = List.of(
                new AgentTraceStep(1, "先检索", "课件检索", "命中原文"),
                new AgentTraceStep(2, "归档", "笔记归档", pending));
        String answer = "## 笔记正文\n\n> " + pending;
        AgentChatResponse response = new AgentChatResponse(
                answer, trace, true, new AgentArchiveDraft("极限复习提纲", "## 笔记正文"));

        ChatResponseVO result = service.saveExchange(1L, "sess-1", 5L, "问题", response);

        assertEquals(128L, result.conversationId());
        assertEquals("sess-1", result.sessionId());
        assertEquals(47L, result.archiveNoteId());
        assertTrue(result.answer().contains("已归档：笔记 #47《极限复习提纲》"));
        assertFalse(result.answer().contains(pending));
        assertEquals("已归档：笔记 #47《极限复习提纲》", result.trace().get(1).observation());
        verify(conversationMapper, never()).insert(any(Conversation.class));
        verify(messageMapper, times(2)).insert(any(Message.class));

        ArgumentCaptor<Note> noteCaptor = ArgumentCaptor.forClass(Note.class);
        verify(noteMapper).insert(noteCaptor.capture());
        Note note = noteCaptor.getValue();
        assertEquals(1L, note.getUserId());
        assertEquals(128L, note.getConversationId());
        assertEquals("极限复习提纲", note.getTitle());
        assertEquals("## 笔记正文", note.getContent());
        assertEquals(0, note.getDeleted());
    }

    @Test
    void failedNoteWriteIsExplicitInTraceAndAnswer() {
        Conversation existing = conversation(128L, 1L, "sess-1");
        when(conversationMapper.selectBySessionId("sess-1")).thenReturn(existing);
        when(noteMapper.insert(any(Note.class))).thenThrow(new IllegalStateException("db down"));
        String pending = "已提交归档请求：笔记《失败笔记》，等待业务层保存。";
        List<AgentTraceStep> trace = List.of(
                new AgentTraceStep(1, "归档", "笔记归档", pending));
        AgentChatResponse response = new AgentChatResponse(
                "> " + pending, trace, true, new AgentArchiveDraft("失败笔记", "笔记内容"));

        ChatResponseVO result = service.saveExchange(1L, "sess-1", 5L, "问题", response);

        assertNull(result.archiveNoteId());
        assertTrue(result.trace().get(0).observation().startsWith("归档失败："));
        assertTrue(result.answer().contains("归档失败："));
        assertFalse(result.trace().get(0).observation().contains("已归档"));
        verify(messageMapper, times(2)).insert(any(Message.class));
    }

    @Test
    void legacyFakeArchiveWithoutDraftIsCorrectedToFailure() {
        when(conversationMapper.selectBySessionId("sess-1")).thenReturn(conversation(128L, 1L, "sess-1"));
        String fake = "已归档：笔记 #1《假笔记》";
        List<AgentTraceStep> trace = List.of(
                new AgentTraceStep(1, "归档", "笔记归档", fake));
        AgentChatResponse response = new AgentChatResponse("> " + fake, trace, true);

        ChatResponseVO result = service.saveExchange(1L, "sess-1", 5L, "问题", response);

        assertNull(result.archiveNoteId());
        assertTrue(result.trace().get(0).observation().startsWith("归档失败："));
        assertTrue(result.answer().contains("归档失败："));
        verifyNoInteractions(noteMapper);
        verify(messageMapper, times(2)).insert(any(Message.class));
    }

    @Test
    void otherUsersSessionIsRejectedWithoutWrites() {
        when(conversationMapper.selectBySessionId("sess-1")).thenReturn(conversation(128L, 2L, "sess-1"));

        BizException exception = assertThrows(BizException.class,
                () -> service.saveExchange(1L, "sess-1", null, "问题",
                        new AgentChatResponse("回答", List.of(), true)));

        assertEquals(ErrorCode.NOT_FOUND, exception.getErrorCode());
        verifyNoInteractions(messageMapper, noteMapper);
    }

    @Test
    void numericSessionIdResolvesHistoricalConversationById() {
        Conversation existing = conversation(128L, 1L, "sess-1");
        when(conversationMapper.selectBySessionId("128")).thenReturn(null);
        when(conversationMapper.selectById(128L)).thenReturn(existing);

        ChatResponseVO result = service.saveExchange(
                1L, "128", null, "继续问", new AgentChatResponse("回答", List.of(), true));

        assertEquals(128L, result.conversationId());
        assertEquals("sess-1", result.sessionId());
        verify(conversationMapper, never()).insert(any(Conversation.class));
        verify(messageMapper, times(2)).insert(any(Message.class));
    }

    @Test
    void missingNumericSessionIsRejected() {
        when(conversationMapper.selectBySessionId("128")).thenReturn(null);
        when(conversationMapper.selectById(128L)).thenReturn(null);

        BizException exception = assertThrows(BizException.class,
                () -> service.saveExchange(1L, "128", null, "问题",
                        new AgentChatResponse("回答", List.of(), true)));

        assertEquals(ErrorCode.NOT_FOUND, exception.getErrorCode());
        verifyNoInteractions(messageMapper, noteMapper);
    }

    @Test
    void listRecentMessagesReturnsChronologicalHistoryWithLimit() {
        when(conversationMapper.selectBySessionId("sess-1")).thenReturn(conversation(128L, 1L, "sess-1"));
        Message newest = message(4L, "assistant", "上一轮回答");
        Message older = message(3L, "user", "上一轮问题");
        when(messageMapper.selectRecentByConversationId(128L, 10)).thenReturn(List.of(newest, older));

        List<AgentHistoryMessage> history = service.listRecentMessages(1L, "sess-1", 10);

        assertEquals(List.of(
                new AgentHistoryMessage("user", "上一轮问题"),
                new AgentHistoryMessage("assistant", "上一轮回答")
        ), history);
        verify(messageMapper).selectRecentByConversationId(128L, 10);
    }

    @Test
    void listRecentMessagesRejectsOtherUsersSession() {
        when(conversationMapper.selectBySessionId("sess-1")).thenReturn(conversation(128L, 2L, "sess-1"));

        BizException exception = assertThrows(BizException.class,
                () -> service.listRecentMessages(1L, "sess-1", 10));

        assertEquals(ErrorCode.NOT_FOUND, exception.getErrorCode());
        verifyNoInteractions(messageMapper);
    }

    @Test
    void listRecentMessagesReturnsEmptyForNewUuidSession() {
        when(conversationMapper.selectBySessionId("new-session-uuid")).thenReturn(null);

        List<AgentHistoryMessage> history = service.listRecentMessages(1L, "new-session-uuid", 10);

        assertTrue(history.isEmpty());
        verify(conversationMapper, never()).insert(any(Conversation.class));
        verifyNoInteractions(messageMapper);
    }

    @Test
    void listRecentMessagesResolvesNumericHistoryId() {
        when(conversationMapper.selectBySessionId("128")).thenReturn(null);
        when(conversationMapper.selectById(128L)).thenReturn(conversation(128L, 1L, "sess-1"));
        when(messageMapper.selectRecentByConversationId(128L, 6))
                .thenReturn(List.of(message(2L, "assistant", "回答")));

        List<AgentHistoryMessage> history = service.listRecentMessages(1L, "128", 6);

        assertEquals(List.of(new AgentHistoryMessage("assistant", "回答")), history);
        verify(messageMapper).selectRecentByConversationId(128L, 6);
    }

    private static Message message(Long id, String role, String content) {
        Message message = new Message();
        message.setId(id);
        message.setRole(role);
        message.setContent(content);
        return message;
    }

    private static Conversation conversation(Long id, Long userId, String sessionId) {
        Conversation conversation = new Conversation();
        conversation.setId(id);
        conversation.setUserId(userId);
        conversation.setSessionId(sessionId);
        conversation.setTitle("历史会话");
        return conversation;
    }
}
