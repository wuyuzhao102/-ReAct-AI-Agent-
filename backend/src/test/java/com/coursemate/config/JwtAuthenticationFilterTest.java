package com.coursemate.config;

import com.coursemate.common.context.UserContext;
import com.coursemate.common.util.JwtUtil;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;
import org.springframework.security.core.context.SecurityContextHolder;

import java.util.concurrent.atomic.AtomicReference;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;

class JwtAuthenticationFilterTest {

    private static final String TEST_SECRET = "coursemate-test-secret-0123456789abcdef";

    private final JwtUtil jwtUtil = new JwtUtil(new JwtProperties(TEST_SECRET, 24));
    private final JwtAuthenticationFilter filter = new JwtAuthenticationFilter(jwtUtil);

    @AfterEach
    void clearSecurityContext() {
        UserContext.clear();
        SecurityContextHolder.clearContext();
    }

    @Test
    void validTokenInjectsUserDuringRequestAndCleansAfterward() throws Exception {
        String token = jwtUtil.generate(7L, "huangbocheng");
        MockHttpServletRequest request = new MockHttpServletRequest("GET", "/api/protected");
        request.addHeader("Authorization", "Bearer " + token);
        AtomicReference<Long> requestUserId = new AtomicReference<>();

        filter.doFilter(request, new MockHttpServletResponse(), (servletRequest, servletResponse) ->
                requestUserId.set(UserContext.requireUserId()));

        assertEquals(7L, requestUserId.get());
        assertNull(UserContext.getUserId());
    }

    @Test
    void invalidTokenMarksRequestWithoutInjectingUser() throws Exception {
        MockHttpServletRequest request = new MockHttpServletRequest("GET", "/api/protected");
        request.addHeader("Authorization", "Bearer invalid-token");

        filter.doFilter(request, new MockHttpServletResponse(), (servletRequest, servletResponse) -> {
        });

        assertEquals(Boolean.TRUE, request.getAttribute(JwtAuthenticationFilter.AUTH_ERROR_ATTRIBUTE));
        assertNull(UserContext.getUserId());
        assertNull(SecurityContextHolder.getContext().getAuthentication());
    }
}
