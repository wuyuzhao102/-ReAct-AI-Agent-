package com.coursemate.common.context;

import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;

/**
 * 当前请求的用户上下文，由 JWT 过滤器写入并在请求结束时清理。
 */
public final class UserContext {

    private static final ThreadLocal<Long> CURRENT_USER_ID = new ThreadLocal<>();

    private UserContext() {
    }

    public static void setUserId(Long userId) {
        if (userId == null) {
            throw new IllegalArgumentException("userId 缺失");
        }
        CURRENT_USER_ID.set(userId);
    }

    public static Long getUserId() {
        return CURRENT_USER_ID.get();
    }

    public static Long requireUserId() {
        Long userId = CURRENT_USER_ID.get();
        if (userId == null) {
            throw new BizException(ErrorCode.UNAUTHORIZED);
        }
        return userId;
    }

    public static void clear() {
        CURRENT_USER_ID.remove();
    }
}
