package com.coursemate.user.vo;

/**
 * 当前登录用户信息，字段与详细设计 9.2.2 保持一致。
 */
public record CurrentUserVO(Long id, String username, String displayName) {
}
