package com.coursemate.user.vo;

/**
 * 登录成功后的令牌与用户摘要。
 */
public record TokenVO(String token, String displayName, Long userId, String username) {
}
