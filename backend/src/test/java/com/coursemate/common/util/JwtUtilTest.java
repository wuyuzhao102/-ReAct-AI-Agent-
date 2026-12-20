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
        // Base64url 末尾字符的有效位可能不足 6 位，只改最后一个字符不一定改变解码结果。
        // 在载荷中部改一个字符，确保签名字节一定变化。
        int index = token.indexOf('.') + 2;
        char original = token.charAt(index);
        String tampered = token.substring(0, index) + (original == 'a' ? 'b' : 'a') + token.substring(index + 1);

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
