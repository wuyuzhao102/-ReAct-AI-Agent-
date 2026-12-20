package com.coursemate.graph.controller;

import com.coursemate.common.context.UserContext;
import com.coursemate.common.exception.GlobalExceptionHandler;
import com.coursemate.graph.service.GraphService;
import com.coursemate.graph.vo.GraphNodesVO;
import com.coursemate.graph.vo.KnowledgeNodeVO;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import java.util.List;

import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@ExtendWith(MockitoExtension.class)
class GraphControllerTest {

    @Mock
    private GraphService graphService;

    private MockMvc mockMvc;

    @BeforeEach
    void setUp() {
        mockMvc = MockMvcBuilders.standaloneSetup(new GraphController(graphService))
                .setControllerAdvice(new GlobalExceptionHandler())
                .build();
    }

    @AfterEach
    void clearContext() {
        UserContext.clear();
    }

    @Test
    void listNodesReturnsGraphEnvelope() throws Exception {
        UserContext.setUserId(1L);
        KnowledgeNodeVO node = new KnowledgeNodeVO();
        node.setId(10L);
        node.setName("第一章 极限");
        node.setCoursewareId(5L);
        when(graphService.listNodes(1L, 5L)).thenReturn(new GraphNodesVO(List.of(node), 1));

        mockMvc.perform(get("/api/graph/nodes").param("coursewareId", "5"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(0))
                .andExpect(jsonPath("$.data.total").value(1))
                .andExpect(jsonPath("$.data.list[0].name").value("第一章 极限"));
    }

    @Test
    void updateMasteryReturnsUpdatedNode() throws Exception {
        UserContext.setUserId(1L);
        KnowledgeNodeVO node = new KnowledgeNodeVO();
        node.setId(10L);
        node.setName("第一章 极限");
        node.setCoursewareId(5L);
        node.setMasteryLevel(2);
        when(graphService.updateMastery(1L, 10L, true)).thenReturn(node);

        mockMvc.perform(put("/api/graph/nodes/10/mastery")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"mastered\":true}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(0))
                .andExpect(jsonPath("$.data.id").value(10))
                .andExpect(jsonPath("$.data.masteryLevel").value(2));
    }
}
