package com.coursemate.common.security;

import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

import java.net.InetAddress;
import java.net.UnknownHostException;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;

/**
 * 内部接口访问控制：配置了 INTERNAL_API_TOKEN 时校验请求头；未配置时仅允许本机回环调用。
 */
@Component
public class InternalAccessGuard {

    public static final String TOKEN_HEADER = "X-Internal-Token";

    private final String configuredToken;

    public InternalAccessGuard(@Value("${app.internal.token:}") String configuredToken) {
        this.configuredToken = configuredToken == null ? "" : configuredToken.trim();
    }

    public void requireAllowed(HttpServletRequest request) {
        if (configuredToken.isBlank()) {
            if (isLoopback(request.getRemoteAddr())) {
                return;
            }
            throw new BizException(ErrorCode.FORBIDDEN, "内部接口仅允许本机访问");
        }

        String provided = request.getHeader(TOKEN_HEADER);
        if (provided == null || !MessageDigest.isEqual(
                configuredToken.getBytes(StandardCharsets.UTF_8),
                provided.getBytes(StandardCharsets.UTF_8))) {
            throw new BizException(ErrorCode.FORBIDDEN, "内部接口凭证无效");
        }
    }

    private static boolean isLoopback(String remoteAddress) {
        if (remoteAddress == null || remoteAddress.isBlank()) {
            return false;
        }
        try {
            return InetAddress.getByName(remoteAddress).isLoopbackAddress();
        } catch (UnknownHostException exception) {
            return false;
        }
    }
}
