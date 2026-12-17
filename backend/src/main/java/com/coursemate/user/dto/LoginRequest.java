package com.coursemate.user.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

/**
 * 登录请求。
 */
public record LoginRequest(
        @NotBlank(message = "请输入用户名")
        @Size(min = 4, max = 32, message = "用户名长度需为 4~32 位")
        String username,

        @NotBlank(message = "请输入密码")
        @Size(min = 6, max = 32, message = "密码长度需为 6~32 位")
        String password
) {
}
