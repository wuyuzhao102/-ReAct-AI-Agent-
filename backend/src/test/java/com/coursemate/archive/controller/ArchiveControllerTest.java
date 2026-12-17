package com.coursemate.archive.controller;

import com.coursemate.archive.service.ArchiveService;
import com.coursemate.archive.vo.NoteVO;
import com.coursemate.archive.vo.SessionVO;
import com.coursemate.common.api.PageResult;
import com.coursemate.common.context.UserContext;
import com.coursemate.common.exception.GlobalExceptionHandler;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.List;

import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@ExtendWith(MockitoExtension.class)
class ArchiveControllerTest {

    @Mock
    private ArchiveService archiveService;

    private MockMvc mockMvc;

    @BeforeEach
    void setUp() {
        mockMvc = MockMvcBuilders.standaloneSetup(new ArchiveController(archiveService))
                .setControllerAdvice(new GlobalExceptionHandler())
                .build();
    }

    @AfterEach
    void clearContext() {
        UserContext.clear();
    }

    @Test
    void listNotesPassesFiltersAndReturnsPage() throws Exception {
        UserContext.setUserId(1L);
        NoteVO note = new NoteVO();
        note.setId(5L);
        note.setTitle("极限笔记");
        note.setCoursewareName("高数.pdf");
        when(archiveService.pageNotes(1L, 2, 10, 5L, "极限",
                LocalDate.of(2026, 1, 1), LocalDate.of(2026, 1, 31)))
                .thenReturn(new PageResult<>(List.of(note), 1, 2, 10));

        mockMvc.perform(get("/api/archive/notes")
                        .param("page", "2")
                        .param("size", "10")
                        .param("coursewareId", "5")
                        .param("keyword", "极限")
                        .param("startDate", "2026-01-01")
                        .param("endDate", "2026-01-31"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(0))
                .andExpect(jsonPath("$.data.total").value(1))
                .andExpect(jsonPath("$.data.list[0].title").value("极限笔记"));
    }

    @Test
    void sessionDetailAcceptsSessionIdString() throws Exception {
        UserContext.setUserId(1L);
        SessionVO session = new SessionVO();
        session.setId(128L);
        session.setSessionId("sess-1");
        session.setTitle("历史会话");
        when(archiveService.getSession("sess-1", 1L)).thenReturn(session);

        mockMvc.perform(get("/api/archive/sessions/sess-1"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(0))
                .andExpect(jsonPath("$.data.id").value(128))
                .andExpect(jsonPath("$.data.sessionId").value("sess-1"));
    }

    @Test
    void deleteNoteUsesCurrentUser() throws Exception {
        UserContext.setUserId(1L);

        mockMvc.perform(delete("/api/archive/notes/5"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(0));

        verify(archiveService).deleteNote(5L, 1L);
    }

    @Test
    void createWrongQuestionRejectsBlankQuestion() throws Exception {
        UserContext.setUserId(1L);

        mockMvc.perform(post("/api/archive/wrong-questions")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"question":"   ","answer":"3"}
                                """))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.code").value(4000))
                .andExpect(jsonPath("$.message").value("请填写题目内容"));
    }

    @Test
    void createWrongQuestionPassesCurrentUser() throws Exception {
        UserContext.setUserId(1L);

        mockMvc.perform(post("/api/archive/wrong-questions")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"coursewareId":5,"question":"求极限","answer":"3","analysis":"等价无穷小"}
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(0));

        verify(archiveService).createWrongQuestion(eq(1L), org.mockito.ArgumentMatchers.any());
    }
}
