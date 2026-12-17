package com.coursemate.common.security;

import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

class OwnershipGuardTest {

    @Test
    void sameOwnerPasses() {
        assertDoesNotThrow(() -> OwnershipGuard.checkOwner(3L, 3L));
    }

    @Test
    void differentOwnerIsForbidden() {
        BizException exception = assertThrows(BizException.class, () -> OwnershipGuard.checkOwner(3L, 4L));

        assertEquals(ErrorCode.FORBIDDEN, exception.getErrorCode());
    }
}
