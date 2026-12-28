package com.coursemate.chat.service.impl;

import com.coursemate.chat.dto.ChatRequest;
import com.coursemate.chat.service.ChatPersistenceService;
import com.coursemate.chat.vo.ChatResponseVO;
import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import com.coursemate.courseware.entity.Courseware;
import com.coursemate.courseware.mapper.CoursewareMapper;
import com.coursemate.integration.agent.AgentChatRequest;
import com.coursemate.integration.agent.AgentChatResponse;
import com.coursemate.integration.agent.AgentClient;
import com.coursemate.integration.agent.AgentHistoryMessage;
import com.coursemate.integration.agent.AgentTraceStep;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class ChatServiceImplTest {

    @Mock
    private AgentClient agentClient;

    @Mock
    private ChatPersistenceService chatPersistenceService;

    @Mock
    private CoursewareMapper coursewareMapper;

    private ChatServiceImpl chatService;

    @BeforeEach
    void setUp() {
        chatService = new ChatServiceImpl(agentClient, chatPersistenceService, coursewareMapper);
    }

    @Test
    void sendUsesAuthenticatedUserAndPassesRecentHistoryToAgent() {
        when(coursewareMapper.selectById(5L)).thenReturn(courseware(5L, 1L, 1));
        List<AgentHistoryMessage> history = List.of(
                new AgentHistoryMessage("user", "上一轮问题"),
                new AgentHistoryMessage("assistant", "上一轮回答"));
        when(chatPersistenceService.listRecentMessages(1L, "sess-1", 10)).thenReturn(history);
        AgentTraceStep traceStep = new AgentTraceStep(1, "检索", "课件检索", "命中");
        AgentChatResponse agentResponse = new AgentChatResponse("回答", List.of(traceStep), true);
        when(agentClient.chat(any())).thenReturn(agentResponse);
        ChatResponseVO expected = new ChatResponseVO("回答", List.of(traceStep), true, 128L, "sess-1");
        when(chatPersistenceService.saveExchange(eq(1L), eq("sess-1"), eq(5L), eq("极限怎么复习"), eq(agentResponse)))
                .thenReturn(expected);

        ChatResponseVO result = chatService.send(new ChatRequest(" sess-1 ", 5L, " 极限怎么复习 "), 1L);

        assertSame(expected, result);
        verify(chatPersistenceService).listRecentMessages(1L, "sess-1", 10);
        ArgumentCaptor<AgentChatRequest> captor = ArgumentCaptor.forClass(AgentChatRequest.class);
        verify(agentClient).chat(captor.capture());
        assertEquals(1L, captor.getValue().userId());
        assertEquals("sess-1", captor.getValue().sessionId());
        assertEquals(5L, captor.getValue().coursewareId());
        assertEquals("极限怎么复习", captor.getValue().question());
        assertEquals(history, captor.getValue().history());
        assertEquals("hybrid", captor.getValue().answerMode());
    }

    @Test
    void sendPassesSelectedAnswerModeToAgent() {
        when(chatPersistenceService.listRecentMessages(1L, "sess-mode", 10)).thenReturn(List.of());
        AgentChatResponse agentResponse = new AgentChatResponse("回答", List.of(), true);
        when(agentClient.chat(any())).thenReturn(agentResponse);
        when(chatPersistenceService.saveExchange(1L, "sess-mode", null, "问题", agentResponse))
                .thenReturn(new ChatResponseVO("回答", List.of(), true, 130L, "sess-mode"));

        chatService.send(new ChatRequest("sess-mode", null, "问题", "courseware"), 1L);

        ArgumentCaptor<AgentChatRequest> captor = ArgumentCaptor.forClass(AgentChatRequest.class);
        verify(agentClient).chat(captor.capture());
        assertEquals("courseware", captor.getValue().answerMode());
    }

    @Test
    void sendRejectsUnknownAnswerModeBeforeCallingAgent() {
        BizException exception = assertThrows(BizException.class,
                () -> chatService.send(new ChatRequest("sess-mode", null, "问题", "unknown"), 1L));

        assertEquals(ErrorCode.INVALID_PARAM, exception.getErrorCode());
        verifyNoInteractions(agentClient, chatPersistenceService, coursewareMapper);
    }

    @Test
    void sendWithoutCoursewareSkipsCoursewareLookupAndSendsEmptyHistory() {
        when(chatPersistenceService.listRecentMessages(1L, "sess-2", 10)).thenReturn(List.of());
        AgentChatResponse agentResponse = new AgentChatResponse("回答", List.of(), true);
        when(agentClient.chat(any())).thenReturn(agentResponse);
        when(chatPersistenceService.saveExchange(1L, "sess-2", null, "问题", agentResponse))
                .thenReturn(new ChatResponseVO("回答", List.of(), true, 129L, "sess-2"));

        chatService.send(new ChatRequest("sess-2", null, "问题"), 1L);

        verifyNoInteractions(coursewareMapper);
        ArgumentCaptor<AgentChatRequest> captor = ArgumentCaptor.forClass(AgentChatRequest.class);
        verify(agentClient).chat(captor.capture());
        assertEquals(List.of(), captor.getValue().history());
    }

    @Test
    void sendRejectsOtherUsersSessionBeforeCallingAgent() {
        when(chatPersistenceService.listRecentMessages(1L, "sess-other", 10))
                .thenThrow(new BizException(ErrorCode.NOT_FOUND, "会话不存在或无权访问"));

        BizException exception = assertThrows(BizException.class,
                () -> chatService.send(new ChatRequest("sess-other", null, "问题"), 1L));

        assertEquals(ErrorCode.NOT_FOUND, exception.getErrorCode());
        verifyNoInteractions(agentClient, coursewareMapper);
    }

    @Test
    void sendRejectsCoursewareStillParsing() {
        when(coursewareMapper.selectById(5L)).thenReturn(courseware(5L, 1L, 0));

        BizException exception = assertThrows(BizException.class,
                () -> chatService.send(new ChatRequest("sess-1", 5L, "问题"), 1L));

        assertEquals(ErrorCode.INVALID_PARAM, exception.getErrorCode());
        verifyNoInteractions(agentClient, chatPersistenceService);
    }

    @Test
    void sendRejectsFailedCourseware() {
        when(coursewareMapper.selectById(5L)).thenReturn(courseware(5L, 1L, 2));

        BizException exception = assertThrows(BizException.class,
                () -> chatService.send(new ChatRequest("sess-1", 5L, "问题"), 1L));

        assertEquals(ErrorCode.COURSEWARE_PARSE_FAILED, exception.getErrorCode());
        verifyNoInteractions(agentClient, chatPersistenceService);
    }

    @Test
    void sendRejectsOtherUsersCourseware() {
        when(coursewareMapper.selectById(5L)).thenReturn(courseware(5L, 2L, 1));

        BizException exception = assertThrows(BizException.class,
                () -> chatService.send(new ChatRequest("sess-1", 5L, "问题"), 1L));

        assertEquals(ErrorCode.NOT_FOUND, exception.getErrorCode());
        verifyNoInteractions(agentClient, chatPersistenceService);
    }

    @Test
    void sendRejectsMissingCourseware() {
        when(coursewareMapper.selectById(5L)).thenReturn(null);

        BizException exception = assertThrows(BizException.class,
                () -> chatService.send(new ChatRequest("sess-1", 5L, "问题"), 1L));

        assertEquals(ErrorCode.NOT_FOUND, exception.getErrorCode());
    }

    @Test
    void sendRejectsMissingUser() {
        BizException exception = assertThrows(BizException.class,
                () -> chatService.send(new ChatRequest("sess-1", null, "问题"), null));

        assertEquals(ErrorCode.UNAUTHORIZED, exception.getErrorCode());
        verifyNoInteractions(agentClient, chatPersistenceService, coursewareMapper);
    }

    private static Courseware courseware(Long id, Long userId, int parseStatus) {
        Courseware courseware = new Courseware();
        courseware.setId(id);
        courseware.setUserId(userId);
        courseware.setParseStatus(parseStatus);
        return courseware;
    }
}
