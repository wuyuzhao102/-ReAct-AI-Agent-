package com.coursemate.common.context;

import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

class UserContextTest {

    @AfterEach
    void clearContext() {
        UserContext.clear();
    }

    @Test
    void missingUserRaisesUnauthorized() {
        BizException exception = assertThrows(BizException.class, UserContext::requireUserId);

        assertEquals(ErrorCode.UNAUTHORIZED, exception.getErrorCode());
    }

    @Test
    void storedUserCanBeReadAndRemoved() {
        UserContext.setUserId(9L);

        assertEquals(9L, UserContext.requireUserId());

        UserContext.clear();
        assertThrows(BizException.class, UserContext::requireUserId);
    }
}
