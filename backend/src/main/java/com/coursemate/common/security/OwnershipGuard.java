package com.coursemate.common.security;

import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;

/**
 * 资源归属校验，所有按 id 读取或修改用户数据的场景都必须调用。
 */
public final class OwnershipGuard {

    private OwnershipGuard() {
    }

    public static void checkOwner(Long resourceUserId, Long currentUserId) {
        if (resourceUserId == null || currentUserId == null || !resourceUserId.equals(currentUserId)) {
            throw new BizException(ErrorCode.FORBIDDEN);
        }
    }
}
