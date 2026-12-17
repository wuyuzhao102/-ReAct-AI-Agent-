package com.coursemate.common.util;

import com.coursemate.config.JwtProperties;
import io.jsonwebtoken.Claims;
import io.jsonwebtoken.JwtException;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.security.Keys;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;

import javax.crypto.SecretKey;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.Date;

/**
 * JWT 签发与校验。未配置环境变量时生成进程级临时密钥，保证本地骨架可直接启动。
 */
@Component
public class JwtUtil {

    private static final Logger log = LoggerFactory.getLogger(JwtUtil.class);
    private static final int MIN_SECRET_BYTES = 32;

    private final SecretKey signingKey;
    private final long expireHours;

    public JwtUtil(JwtProperties properties) {
        String secret = properties.secret();
        if (secret == null || secret.isBlank()) {
            byte[] randomBytes = new byte[MIN_SECRET_BYTES];
            new SecureRandom().nextBytes(randomBytes);
            this.signingKey = Keys.hmacShaKeyFor(randomBytes);
            log.warn("JWT_SECRET 未配置，已生成本次进程临时密钥；服务重启后已签发令牌将失效");
        } else {
            byte[] secretBytes = secret.getBytes(StandardCharsets.UTF_8);
            if (secretBytes.length < MIN_SECRET_BYTES) {
                throw new IllegalArgumentException("JWT_SECRET 至少需要 32 个字节");
            }
            this.signingKey = Keys.hmacShaKeyFor(secretBytes);
        }
        this.expireHours = properties.expireHours();
    }

    public String generate(Long userId, String username) {
        if (userId == null) {
            throw new IllegalArgumentException("userId 缺失");
        }
        Instant now = Instant.now();
        return Jwts.builder()
                .subject(String.valueOf(userId))
                .claim("username", username == null ? "" : username)
                .issuedAt(Date.from(now))
                .expiration(Date.from(now.plus(expireHours, ChronoUnit.HOURS)))
                .signWith(signingKey)
                .compact();
    }

    public Claims parse(String token) {
        return Jwts.parser()
                .verifyWith(signingKey)
                .build()
                .parseSignedClaims(token)
                .getPayload();
    }

    public Long getUserId(Claims claims) {
        return Long.valueOf(claims.getSubject());
    }

    public String getUsername(Claims claims) {
        return claims.get("username", String.class);
    }

    public boolean isValid(String token) {
        try {
            parse(token);
            return true;
        } catch (JwtException | IllegalArgumentException exception) {
            return false;
        }
    }

    public long getExpireHours() {
        return expireHours;
    }
}
