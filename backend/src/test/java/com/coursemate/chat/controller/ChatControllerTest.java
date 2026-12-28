package com.coursemate.chat.controller;

import com.coursemate.chat.dto.ChatRequest;
import com.coursemate.chat.service.ChatService;
import com.coursemate.chat.vo.ChatResponseVO;
import com.coursemate.common.context.UserContext;
import com.coursemate.common.exception.GlobalExceptionHandler;
import com.coursemate.integration.agent.AgentTraceStep;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@ExtendWith(MockitoExtension.class)
class ChatControllerTest {

    @Mock
    private ChatService chatService;

    private MockMvc mockMvc;

    @BeforeEach
    void setUp() {
        mockMvc = MockMvcBuilders.standaloneSetup(new ChatController(chatService))
                .setControllerAdvice(new GlobalExceptionHandler())
                .build();
    }

    @AfterEach
    void clearContext() {
        UserContext.clear();
    }

    @Test
    void sendIgnoresUserIdFromBodyAndUsesCurrentUser() throws Exception {
        UserContext.setUserId(7L);
        when(chatService.send(any(ChatRequest.class), eq(7L))).thenReturn(new ChatResponseVO(
                "回答", List.of(new AgentTraceStep(1, "检索", "课件检索", "命中")), true, 128L, "sess-1",
                null, "courseware_plus_general"));

        mockMvc.perform(post("/api/chat/send")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"userId":999,"sessionId":"sess-1","coursewareId":5,"question":"极限怎么复习","answerMode":"courseware"}
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(0))
                .andExpect(jsonPath("$.data.answer").value("回答"))
                .andExpect(jsonPath("$.data.trace[0].action").value("课件检索"))
                .andExpect(jsonPath("$.data.conversationId").value(128))
                .andExpect(jsonPath("$.data.sessionId").value("sess-1"))
                .andExpect(jsonPath("$.data.answerSource").value("courseware_plus_general"));

        ArgumentCaptor<ChatRequest> captor = ArgumentCaptor.forClass(ChatRequest.class);
        verify(chatService).send(captor.capture(), eq(7L));
        assertEquals("sess-1", captor.getValue().sessionId());
        assertEquals(5L, captor.getValue().coursewareId());
        assertEquals("courseware", captor.getValue().answerMode());
    }

    @Test
    void blankQuestionIsRejected() throws Exception {
        UserContext.setUserId(7L);

        mockMvc.perform(post("/api/chat/send")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"sessionId":"sess-1","question":"   "}
                                """))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.code").value(4000))
                .andExpect(jsonPath("$.message").value("请输入问题内容"));
    }

    @Test
    void invalidSessionIdIsRejected() throws Exception {
        UserContext.setUserId(7L);

        mockMvc.perform(post("/api/chat/send")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"sessionId":"bad session id","question":"问题"}
                                """))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.code").value(4000))
                .andExpect(jsonPath("$.message").value("会话编号格式不正确"));
    }

    @Test
    void invalidAnswerModeIsRejected() throws Exception {
        UserContext.setUserId(7L);

        mockMvc.perform(post("/api/chat/send")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"sessionId":"sess-1","question":"问题","answerMode":"unknown"}
                                """))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.code").value(4000))
                .andExpect(jsonPath("$.message").value("回答模式不合法"));
    }
}
