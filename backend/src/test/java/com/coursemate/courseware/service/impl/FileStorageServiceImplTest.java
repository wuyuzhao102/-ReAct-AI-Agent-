package com.coursemate.courseware.service.impl;

import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.core.io.Resource;
import org.springframework.mock.web.MockMultipartFile;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

class FileStorageServiceImplTest {

    @TempDir
    Path tempDir;

    private FileStorageServiceImpl storage;

    @BeforeEach
    void setUp() {
        storage = new FileStorageServiceImpl(tempDir.toString());
    }

    @Test
    void storeWritesFileUnderUserDirectoryWithUuidName() throws Exception {
        MockMultipartFile file = new MockMultipartFile(
                "file", "C:\\fake\\高等数学.PDF", "application/pdf",
                "hello".getBytes(StandardCharsets.UTF_8));

        String relativePath = storage.store(file, 7L);

        assertTrue(relativePath.startsWith("7/"));
        assertTrue(relativePath.endsWith(".pdf"));
        assertFalse(relativePath.contains("高等数学"));
        Path saved = tempDir.resolve(relativePath);
        assertTrue(Files.isRegularFile(saved));
        assertEquals("hello", Files.readString(saved, StandardCharsets.UTF_8));
    }

    @Test
    void loadAsResourceReadsStoredContent() throws Exception {
        MockMultipartFile file = new MockMultipartFile(
                "file", "lecture.docx", "application/octet-stream",
                "content".getBytes(StandardCharsets.UTF_8));
        String relativePath = storage.store(file, 1L);

        Resource resource = storage.loadAsResource(relativePath);

        assertTrue(resource.exists());
        try (var input = resource.getInputStream()) {
            assertEquals("content", new String(input.readAllBytes(), StandardCharsets.UTF_8));
        }
    }

    @Test
    void loadRejectsPathTraversal() {
        BizException exception = assertThrows(BizException.class,
                () -> storage.loadAsResource("../secret.txt"));

        assertEquals(ErrorCode.INVALID_PARAM, exception.getErrorCode());
    }

    @Test
    void loadMissingFileReturnsNotFound() {
        BizException exception = assertThrows(BizException.class,
                () -> storage.loadAsResource("3/missing.pdf"));

        assertEquals(ErrorCode.NOT_FOUND, exception.getErrorCode());
    }

    @Test
    void deleteRemovesStoredFile() {
        MockMultipartFile file = new MockMultipartFile(
                "file", "lecture.pdf", "application/pdf",
                "content".getBytes(StandardCharsets.UTF_8));
        String relativePath = storage.store(file, 1L);

        storage.delete(relativePath);

        assertFalse(Files.exists(tempDir.resolve(relativePath)));
    }
}
