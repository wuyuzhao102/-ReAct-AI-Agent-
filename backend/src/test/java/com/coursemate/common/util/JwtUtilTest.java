package com.coursemate.common.util;

import com.coursemate.config.JwtProperties;
import io.jsonwebtoken.Claims;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

class JwtUtilTest {

    private static final String TEST_SECRET = "coursemate-test-secret-0123456789abcdef";

    private final JwtUtil jwtUtil = new JwtUtil(new JwtProperties(TEST_SECRET, 24));

    @Test
    void generatedTokenContainsUserIdAndUsername() {
        String token = jwtUtil.generate(7L, "huangbocheng");

        Claims claims = jwtUtil.parse(token);

        assertEquals(7L, jwtUtil.getUserId(claims));
        assertEquals("huangbocheng", jwtUtil.getUsername(claims));
        assertTrue(jwtUtil.isValid(token));
    }

    @Test
    void tamperedTokenIsRejected() {
        String token = jwtUtil.generate(7L, "huangbocheng");
        char last = token.charAt(token.length() - 1);
        String tampered = token.substring(0, token.length() - 1) + (last == 'a' ? 'b' : 'a');

        assertFalse(jwtUtil.isValid(tampered));
    }

    @Test
    void shortSecretIsRejected() {
        assertThrows(IllegalArgumentException.class, () -> new JwtUtil(new JwtProperties("short", 24)));
    }

    @Test
    void missingExpireHoursUsesDefault() {
        JwtProperties properties = new JwtProperties(TEST_SECRET, null);

        assertEquals(24, properties.expireHours());
    }
}
