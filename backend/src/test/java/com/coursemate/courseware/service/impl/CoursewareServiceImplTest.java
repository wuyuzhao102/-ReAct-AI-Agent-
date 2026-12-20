package com.coursemate.courseware.service.impl;

import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.coursemate.common.api.PageResult;
import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import com.coursemate.courseware.entity.Courseware;
import com.coursemate.courseware.event.CoursewareUploadedEvent;
import com.coursemate.courseware.mapper.CoursewareMapper;
import com.coursemate.courseware.service.FileStorageService;
import com.coursemate.courseware.vo.CoursewareDownload;
import com.coursemate.courseware.vo.CoursewareVO;
import com.coursemate.integration.agent.AgentClient;
import com.coursemate.integration.agent.AgentRemoveCoursewareResponse;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.core.io.Resource;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.web.multipart.MultipartFile;

import java.nio.charset.StandardCharsets;
import java.time.LocalDateTime;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class CoursewareServiceImplTest {

    @Mock
    private CoursewareMapper coursewareMapper;

    @Mock
    private FileStorageService fileStorageService;

    @Mock
    private ApplicationEventPublisher eventPublisher;

    @Mock
    private AgentClient agentClient;

    private CoursewareServiceImpl coursewareService;

    @BeforeEach
    void setUp() {
        coursewareService = new CoursewareServiceImpl(
                coursewareMapper, fileStorageService, eventPublisher, agentClient);
    }

    @Test
    void uploadStoresFileAndInsertsParsingRecord() {
        when(fileStorageService.store(any(), eq(11L))).thenReturn("11/uuid.pdf");
        when(coursewareMapper.insert(any(Courseware.class))).thenAnswer(invocation -> {
            Courseware courseware = invocation.getArgument(0);
            courseware.setId(100L);
            return 1;
        });

        CoursewareVO vo = coursewareService.upload(pdf("高等数学.pdf"), "  高等数学  ", 11L);

        assertEquals(100L, vo.id());
        assertEquals("高等数学.pdf", vo.fileName());
        assertEquals("高等数学", vo.courseName());
        assertEquals(0, vo.parseStatus());
        ArgumentCaptor<Courseware> captor = ArgumentCaptor.forClass(Courseware.class);
        verify(coursewareMapper).insert(captor.capture());
        Courseware saved = captor.getValue();
        assertEquals(11L, saved.getUserId());
        assertEquals("11/uuid.pdf", saved.getFilePath());
        assertEquals(0, saved.getParseStatus());
        assertEquals(0, saved.getDeleted());
        assertNotNull(saved.getCreatedAt());
        ArgumentCaptor<CoursewareUploadedEvent> eventCaptor = ArgumentCaptor.forClass(CoursewareUploadedEvent.class);
        verify(eventPublisher).publishEvent(eventCaptor.capture());
        assertEquals(100L, eventCaptor.getValue().coursewareId());
        assertEquals("11/uuid.pdf", eventCaptor.getValue().filePath());
    }

    @Test
    void uploadRejectsUnsupportedExtension() {
        MockMultipartFile exe = new MockMultipartFile(
                "file", "setup.exe", "application/octet-stream", new byte[]{1});

        BizException exception = assertThrows(BizException.class,
                () -> coursewareService.upload(exe, null, 11L));

        assertEquals(ErrorCode.FILE_TYPE_UNSUPPORTED, exception.getErrorCode());
        verifyNoInteractions(fileStorageService, coursewareMapper);
    }

    @Test
    void uploadRejectsFileLargerThanLimit() {
        MultipartFile file = mock(MultipartFile.class);
        when(file.getOriginalFilename()).thenReturn("big.pdf");
        when(file.getSize()).thenReturn(10L * 1024 * 1024 + 1);

        BizException exception = assertThrows(BizException.class,
                () -> coursewareService.upload(file, null, 11L));

        assertEquals(ErrorCode.FILE_TOO_LARGE, exception.getErrorCode());
        verifyNoInteractions(fileStorageService, coursewareMapper);
    }

    @Test
    void uploadRejectsEmptyFile() {
        MockMultipartFile empty = new MockMultipartFile(
                "file", "empty.pdf", "application/pdf", new byte[0]);

        BizException exception = assertThrows(BizException.class,
                () -> coursewareService.upload(empty, null, 11L));

        assertEquals(ErrorCode.INVALID_PARAM, exception.getErrorCode());
        verifyNoInteractions(fileStorageService, coursewareMapper);
    }

    @Test
    void uploadRejectsExecutableContentWithCoursewareExtension() {
        MockMultipartFile disguised = new MockMultipartFile(
                "file", "伪装.pdf", "application/pdf", new byte[]{'M', 'Z', (byte) 0x90, 0});

        BizException exception = assertThrows(BizException.class,
                () -> coursewareService.upload(disguised, null, 11L));

        assertEquals(ErrorCode.FILE_TYPE_UNSUPPORTED, exception.getErrorCode());
        verifyNoInteractions(fileStorageService, coursewareMapper, eventPublisher);
    }

    @Test
    void uploadRejectsTooLongCourseName() {
        String tooLong = "课".repeat(65);

        BizException exception = assertThrows(BizException.class,
                () -> coursewareService.upload(pdf("a.pdf"), tooLong, 11L));

        assertEquals(ErrorCode.INVALID_PARAM, exception.getErrorCode());
        verifyNoInteractions(fileStorageService, coursewareMapper);
    }

    @Test
    void uploadDeletesStoredFileWhenInsertFails() {
        when(fileStorageService.store(any(), eq(11L))).thenReturn("11/uuid.pdf");
        when(coursewareMapper.insert(any(Courseware.class))).thenThrow(new IllegalStateException("db down"));

        assertThrows(IllegalStateException.class,
                () -> coursewareService.upload(pdf("a.pdf"), null, 11L));

        verify(fileStorageService).delete("11/uuid.pdf");
    }

    @Test
    void listReturnsMappedPageForCurrentUser() {
        when(coursewareMapper.selectPage(any(), any())).thenAnswer(invocation -> {
            Page<Courseware> requested = invocation.getArgument(0);
            requested.setRecords(List.of(existing(5L, 11L)));
            requested.setTotal(1);
            return requested;
        });

        PageResult<CoursewareVO> result = coursewareService.list(11L, 1, 10, null, null, null);

        assertEquals(1, result.total());
        assertEquals(1, result.page());
        assertEquals(10, result.size());
        assertEquals(1, result.list().size());
        assertEquals("高数.pdf", result.list().get(0).fileName());
    }

    @Test
    void listRejectsInvalidParseStatus() {
        BizException exception = assertThrows(BizException.class,
                () -> coursewareService.list(11L, 1, 10, null, 9, null));

        assertEquals(ErrorCode.INVALID_PARAM, exception.getErrorCode());
        verifyNoInteractions(coursewareMapper);
    }

    @Test
    void getDetailReturnsOwnedCourseware() {
        when(coursewareMapper.selectById(5L)).thenReturn(existing(5L, 11L));

        CoursewareVO vo = coursewareService.getDetail(5L, 11L);

        assertEquals(5L, vo.id());
        assertEquals("高数.pdf", vo.fileName());
    }

    @Test
    void getDetailRejectsOtherUsersCourseware() {
        when(coursewareMapper.selectById(5L)).thenReturn(existing(5L, 22L));

        BizException exception = assertThrows(BizException.class,
                () -> coursewareService.getDetail(5L, 11L));

        assertEquals(ErrorCode.FORBIDDEN, exception.getErrorCode());
    }

    @Test
    void getDetailReturnsNotFoundForMissingCourseware() {
        when(coursewareMapper.selectById(99L)).thenReturn(null);

        BizException exception = assertThrows(BizException.class,
                () -> coursewareService.getDetail(99L, 11L));

        assertEquals(ErrorCode.NOT_FOUND, exception.getErrorCode());
    }

    @Test
    void deleteUsesLogicDeleteForOwnedCourseware() {
        when(coursewareMapper.selectById(5L)).thenReturn(existing(5L, 11L));
        when(coursewareMapper.deleteById(5L)).thenReturn(1);
        when(agentClient.removeCourseware(5L, 11L))
                .thenReturn(new AgentRemoveCoursewareResponse(5L, true, true));

        coursewareService.delete(5L, 11L);

        verify(coursewareMapper).deleteById(5L);
        verify(agentClient).removeCourseware(5L, 11L);
        verify(fileStorageService, never()).delete(any());
    }

    @Test
    void deleteFailsWhenAgentIndexCannotBeRemoved() {
        when(coursewareMapper.selectById(5L)).thenReturn(existing(5L, 11L));
        when(coursewareMapper.deleteById(5L)).thenReturn(1);
        when(agentClient.removeCourseware(5L, 11L))
                .thenThrow(new BizException(ErrorCode.AGENT_UNAVAILABLE));

        BizException exception = assertThrows(BizException.class,
                () -> coursewareService.delete(5L, 11L));

        assertEquals(ErrorCode.AGENT_UNAVAILABLE, exception.getErrorCode());
        verify(agentClient).removeCourseware(5L, 11L);
    }

    @Test
    void deleteStillSucceedsWhenCoursewareIsNotIndexed() {
        when(coursewareMapper.selectById(5L)).thenReturn(existing(5L, 11L));
        when(coursewareMapper.deleteById(5L)).thenReturn(1);
        when(agentClient.removeCourseware(5L, 11L))
                .thenReturn(new AgentRemoveCoursewareResponse(5L, false, true));

        coursewareService.delete(5L, 11L);

        verify(coursewareMapper).deleteById(5L);
        verify(agentClient).removeCourseware(5L, 11L);
    }

    @Test
    void deleteRejectsOtherUsersCourseware() {
        when(coursewareMapper.selectById(5L)).thenReturn(existing(5L, 22L));

        BizException exception = assertThrows(BizException.class,
                () -> coursewareService.delete(5L, 11L));

        assertEquals(ErrorCode.FORBIDDEN, exception.getErrorCode());
        verify(coursewareMapper, never()).deleteById(any(Long.class));
        verifyNoInteractions(agentClient);
    }

    @Test
    void downloadReturnsFileNameAndResource() {
        Resource resource = new ByteArrayResource("abc".getBytes(StandardCharsets.UTF_8));
        when(coursewareMapper.selectById(5L)).thenReturn(existing(5L, 11L));
        when(fileStorageService.loadAsResource("11/x.pdf")).thenReturn(resource);

        CoursewareDownload download = coursewareService.download(5L, 11L);

        assertEquals("高数.pdf", download.fileName());
        assertSame(resource, download.resource());
    }

    @Test
    void downloadRejectsOtherUsersCourseware() {
        when(coursewareMapper.selectById(5L)).thenReturn(existing(5L, 22L));

        BizException exception = assertThrows(BizException.class,
                () -> coursewareService.download(5L, 11L));

        assertEquals(ErrorCode.FORBIDDEN, exception.getErrorCode());
        verifyNoInteractions(fileStorageService);
    }

    @Test
    void missingUserIdIsRejected() {
        BizException exception = assertThrows(BizException.class,
                () -> coursewareService.getDetail(5L, null));

        assertEquals(ErrorCode.UNAUTHORIZED, exception.getErrorCode());
        verifyNoInteractions(coursewareMapper, fileStorageService);
    }

    // ---------------- 测试数据 ----------------
    private static MockMultipartFile pdf(String name) {
        return new MockMultipartFile(
                "file", name, "application/pdf", "pdf-bytes".getBytes(StandardCharsets.UTF_8));
    }

    private static Courseware existing(Long id, Long userId) {
        Courseware courseware = new Courseware();
        courseware.setId(id);
        courseware.setUserId(userId);
        courseware.setFileName("高数.pdf");
        courseware.setFilePath("11/x.pdf");
        courseware.setFileSize(100);
        courseware.setCourseName("高等数学");
        courseware.setParseStatus(0);
        courseware.setDeleted(0);
        courseware.setCreatedAt(LocalDateTime.of(2026, 1, 1, 10, 0));
        return courseware;
    }
}
