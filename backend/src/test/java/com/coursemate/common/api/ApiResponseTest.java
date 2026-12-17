package com.coursemate.common.api;

import com.coursemate.common.exception.ErrorCode;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;

class ApiResponseTest {

    @Test
    void successResponseCarriesData() {
        ApiResponse<String> response = ApiResponse.ok("result");

        assertEquals(0, response.code());
        assertEquals("ok", response.message());
        assertEquals("result", response.data());
    }

    @Test
    void failureResponseUsesErrorCode() {
        ApiResponse<Void> response = ApiResponse.fail(ErrorCode.NOT_FOUND);

        assertEquals(1006, response.code());
        assertEquals("资源不存在或无权访问", response.message());
        assertNull(response.data());
    }

    @Test
    void pageResultKeepsPageMetadata() {
        PageResult<String> page = new PageResult<>(List.of("a", "b"), 12L, 1L, 10L);

        assertEquals(List.of("a", "b"), page.list());
        assertEquals(12L, page.total());
        assertEquals(1L, page.page());
        assertEquals(10L, page.size());
    }
}
