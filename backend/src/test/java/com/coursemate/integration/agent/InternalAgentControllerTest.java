package com.coursemate.integration.agent;

import com.coursemate.common.exception.GlobalExceptionHandler;
import com.coursemate.common.security.InternalAccessGuard;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import java.util.List;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@ExtendWith(MockitoExtension.class)
class InternalAgentControllerTest {

    @Mock
    private AgentIndexService agentIndexService;

    @Mock
    private InternalAccessGuard internalAccessGuard;

    private MockMvc mockMvc;

    @BeforeEach
    void setUp() {
        mockMvc = MockMvcBuilders.standaloneSetup(
                        new InternalAgentController(agentIndexService, internalAccessGuard))
                .setControllerAdvice(new GlobalExceptionHandler())
                .build();
    }

    @Test
    void coursewareIndexReturnsUserSnapshot() throws Exception {
        when(agentIndexService.listUserIndex(1L)).thenReturn(List.of(new AgentIndexCoursewareVO(
                10L, 1L, "高数.pdf",
                List.of(new AgentIndexParagraphVO(1, "第一章 极限", "极限的定义")))));

        mockMvc.perform(get("/api/internal/agent/courseware-index").param("userId", "1"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(0))
                .andExpect(jsonPath("$.data[0].coursewareId").value(10))
                .andExpect(jsonPath("$.data[0].paragraphs[0].content").value("极限的定义"));

        verify(internalAccessGuard).requireAllowed(any());
    }
}
