package com.coursemate.user.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

/**
 * 修改密码请求。
 */
public record ChangePasswordRequest(
        @NotBlank(message = "请输入当前密码")
        @Size(min = 6, max = 32, message = "当前密码长度需为 6~32 位")
        String oldPassword,

        @NotBlank(message = "请输入新密码")
        @Size(min = 6, max = 32, message = "新密码长度需为 6~32 位")
        String newPassword
) {
}
