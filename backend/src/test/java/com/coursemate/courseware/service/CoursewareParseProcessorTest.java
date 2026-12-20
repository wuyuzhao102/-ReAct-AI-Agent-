package com.coursemate.courseware.service;

import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import com.coursemate.courseware.event.CoursewareUploadedEvent;
import com.coursemate.integration.agent.AgentClient;
import com.coursemate.integration.agent.AgentParseParagraph;
import com.coursemate.integration.agent.AgentParseRequest;
import com.coursemate.integration.agent.AgentParseResponse;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.nio.file.Path;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class CoursewareParseProcessorTest {

    @Mock
    private AgentClient agentClient;

    @Mock
    private FileStorageService fileStorageService;

    @Mock
    private CoursewareParsePersistenceService persistenceService;

    private CoursewareParseProcessor processor;

    @BeforeEach
    void setUp() {
        processor = new CoursewareParseProcessor(agentClient, fileStorageService, persistenceService);
    }

    @Test
    void successfulParseDelegatesSectionsAndParagraphsToPersistence() {
        when(fileStorageService.resolveAbsolutePath("1/uuid.pdf"))
                .thenReturn(Path.of("F:/uploads/1/uuid.pdf"));
        AgentParseResponse response = new AgentParseResponse(
                10L, 1, null, 1234, true, true,
                List.of("第一章 极限"),
                List.of(new AgentParseParagraph(1, "第一章 极限", "极限的定义")));
        when(agentClient.parse(any())).thenReturn(response);
        when(persistenceService.applySuccess(any(), eq(response))).thenReturn(true);

        CoursewareUploadedEvent event = new CoursewareUploadedEvent(
                10L, 1L, "1/uuid.pdf", "高数.pdf", "高等数学");
        processor.process(event);

        ArgumentCaptor<AgentParseRequest> requestCaptor = ArgumentCaptor.forClass(AgentParseRequest.class);
        verify(agentClient).parse(requestCaptor.capture());
        assertEquals(10L, requestCaptor.getValue().coursewareId());
        assertEquals("F:/uploads/1/uuid.pdf".replace('/', '\\'), requestCaptor.getValue().filePath());
        verify(persistenceService).applySuccess(event, response);
    }

    @Test
    void deletedCoursewareDuringParseCleansAgentIndex() {
        when(fileStorageService.resolveAbsolutePath("1/uuid.pdf"))
                .thenReturn(Path.of("F:/uploads/1/uuid.pdf"));
        AgentParseResponse response = new AgentParseResponse(
                10L, 1, null, 1234, true, true,
                List.of("第一章 极限"),
                List.of(new AgentParseParagraph(1, "第一章 极限", "极限的定义")));
        when(agentClient.parse(any())).thenReturn(response);
        when(persistenceService.applySuccess(any(), eq(response))).thenReturn(false);
        CoursewareUploadedEvent event = new CoursewareUploadedEvent(
                10L, 1L, "1/uuid.pdf", "高数.pdf", "高等数学");

        processor.process(event);

        verify(agentClient).removeCourseware(10L, 1L);
    }

    @Test
    void failedParseDelegatesFailureMessage() {
        when(fileStorageService.resolveAbsolutePath("1/uuid.pdf"))
                .thenReturn(Path.of("F:/uploads/1/uuid.pdf"));
        when(agentClient.parse(any())).thenReturn(
                new AgentParseResponse(10L, 2, "未提取到文字（疑似扫描件）", 0, false, true, List.of(), List.of()));
        CoursewareUploadedEvent event = new CoursewareUploadedEvent(
                10L, 1L, "1/uuid.pdf", "扫描件.pdf", null);

        processor.process(event);

        verify(persistenceService).applyFailure(event, "未提取到文字（疑似扫描件）");
    }

    @Test
    void agentUnavailableDelegatesFailureMessage() {
        when(fileStorageService.resolveAbsolutePath("1/uuid.pdf"))
                .thenReturn(Path.of("F:/uploads/1/uuid.pdf"));
        when(agentClient.parse(any())).thenThrow(new BizException(ErrorCode.AGENT_UNAVAILABLE));
        CoursewareUploadedEvent event = new CoursewareUploadedEvent(
                10L, 1L, "1/uuid.pdf", "高数.pdf", null);

        processor.process(event);

        verify(persistenceService).applyFailure(eq(event), any());
    }

    @Test
    void mismatchedCoursewareIdDelegatesFailure() {
        when(fileStorageService.resolveAbsolutePath("1/uuid.pdf"))
                .thenReturn(Path.of("F:/uploads/1/uuid.pdf"));
        when(agentClient.parse(any())).thenReturn(
                new AgentParseResponse(99L, 1, null, 123, true, true, List.of(), List.of()));
        CoursewareUploadedEvent event = new CoursewareUploadedEvent(
                10L, 1L, "1/uuid.pdf", "高数.pdf", null);

        processor.process(event);

        verify(persistenceService).applyFailure(event, "解析结果与课件编号不一致");
    }
}
