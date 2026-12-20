package com.coursemate.common.security;

import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockHttpServletRequest;

import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

class InternalAccessGuardTest {

    @Test
    void withoutTokenAllowsLoopbackOnly() {
        InternalAccessGuard guard = new InternalAccessGuard("");
        MockHttpServletRequest loopback = new MockHttpServletRequest();
        loopback.setRemoteAddr("127.0.0.1");
        MockHttpServletRequest remote = new MockHttpServletRequest();
        remote.setRemoteAddr("10.0.0.8");

        assertDoesNotThrow(() -> guard.requireAllowed(loopback));
        BizException exception = assertThrows(BizException.class, () -> guard.requireAllowed(remote));
        assertEquals(ErrorCode.FORBIDDEN, exception.getErrorCode());
    }

    @Test
    void configuredTokenRequiresMatchingHeader() {
        InternalAccessGuard guard = new InternalAccessGuard("internal-secret");
        MockHttpServletRequest allowed = new MockHttpServletRequest();
        allowed.setRemoteAddr("10.0.0.8");
        allowed.addHeader(InternalAccessGuard.TOKEN_HEADER, "internal-secret");
        MockHttpServletRequest denied = new MockHttpServletRequest();
        denied.setRemoteAddr("10.0.0.8");
        denied.addHeader(InternalAccessGuard.TOKEN_HEADER, "wrong");

        assertDoesNotThrow(() -> guard.requireAllowed(allowed));
        BizException exception = assertThrows(BizException.class, () -> guard.requireAllowed(denied));
        assertEquals(ErrorCode.FORBIDDEN, exception.getErrorCode());
    }
}
