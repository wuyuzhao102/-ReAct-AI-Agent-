package com.coursemate.courseware.controller;

import com.coursemate.common.api.PageResult;
import com.coursemate.common.context.UserContext;
import com.coursemate.common.exception.GlobalExceptionHandler;
import com.coursemate.courseware.service.CoursewareService;
import com.coursemate.courseware.vo.CoursewareDownload;
import com.coursemate.courseware.vo.CoursewareVO;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import java.nio.charset.StandardCharsets;
import java.time.LocalDateTime;
import java.util.List;

import static org.hamcrest.Matchers.containsString;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.delete;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.multipart;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@ExtendWith(MockitoExtension.class)
class CoursewareControllerTest {

    @Mock
    private CoursewareService coursewareService;

    private MockMvc mockMvc;

    @BeforeEach
    void setUp() {
        mockMvc = MockMvcBuilders.standaloneSetup(new CoursewareController(coursewareService))
                .setControllerAdvice(new GlobalExceptionHandler())
                .build();
    }

    @AfterEach
    void clearUserContext() {
        UserContext.clear();
    }

    @Test
    void uploadReturnsCoursewareMetadata() throws Exception {
        UserContext.setUserId(11L);
        when(coursewareService.upload(any(), eq("高等数学"), eq(11L))).thenReturn(vo());

        MockMultipartFile file = new MockMultipartFile(
                "file", "高等数学.pdf", "application/pdf", "hello".getBytes(StandardCharsets.UTF_8));

        mockMvc.perform(multipart("/api/courseware/upload").file(file).param("courseName", "高等数学"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(0))
                .andExpect(jsonPath("$.data.id").value(12))
                .andExpect(jsonPath("$.data.fileName").value("高等数学.pdf"))
                .andExpect(jsonPath("$.data.parseStatus").value(0));

        verify(coursewareService).upload(any(), eq("高等数学"), eq(11L));
    }

    @Test
    void uploadWithoutLoginReturnsUnauthorizedCode() throws Exception {
        MockMultipartFile file = new MockMultipartFile(
                "file", "a.pdf", "application/pdf", "x".getBytes(StandardCharsets.UTF_8));

        mockMvc.perform(multipart("/api/courseware/upload").file(file))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(1001));
    }

    @Test
    void listReturnsPageResult() throws Exception {
        UserContext.setUserId(11L);
        when(coursewareService.list(11L, 1, 10, "高等数学", null, null))
                .thenReturn(new PageResult<>(List.of(vo()), 1, 1, 10));

        mockMvc.perform(get("/api/courseware/list")
                        .param("page", "1")
                        .param("size", "10")
                        .param("courseName", "高等数学"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(0))
                .andExpect(jsonPath("$.data.total").value(1))
                .andExpect(jsonPath("$.data.list[0].fileName").value("高等数学.pdf"));
    }

    @Test
    void detailReturnsMetadata() throws Exception {
        UserContext.setUserId(11L);
        when(coursewareService.getDetail(12L, 11L)).thenReturn(vo());

        mockMvc.perform(get("/api/courseware/12"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(0))
                .andExpect(jsonPath("$.data.id").value(12));
    }

    @Test
    void deleteReturnsSuccess() throws Exception {
        UserContext.setUserId(11L);

        mockMvc.perform(delete("/api/courseware/12"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.code").value(0));

        verify(coursewareService).delete(12L, 11L);
    }

    @Test
    void downloadReturnsFileWithAttachmentHeader() throws Exception {
        UserContext.setUserId(11L);
        byte[] bytes = "pdf-content".getBytes(StandardCharsets.UTF_8);
        when(coursewareService.download(12L, 11L))
                .thenReturn(new CoursewareDownload("高等数学.pdf", new ByteArrayResource(bytes)));

        mockMvc.perform(get("/api/courseware/12/download"))
                .andExpect(status().isOk())
                .andExpect(header().string("Content-Disposition", containsString("attachment")))
                .andExpect(header().string("Content-Disposition", containsString("UTF-8")))
                .andExpect(content().bytes(bytes));
    }

    private static CoursewareVO vo() {
        return new CoursewareVO(
                12L,
                "高等数学.pdf",
                "高等数学",
                1024,
                0,
                null,
                null,
                LocalDateTime.of(2026, 1, 2, 9, 30)
        );
    }
}
