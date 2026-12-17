package com.coursemate.user.controller;

import com.coursemate.common.api.ApiResponse;
import com.coursemate.common.context.UserContext;
import com.coursemate.user.dto.ChangePasswordRequest;
import com.coursemate.user.dto.LoginRequest;
import com.coursemate.user.dto.RegisterRequest;
import com.coursemate.user.service.UserService;
import com.coursemate.user.vo.CurrentUserVO;
import com.coursemate.user.vo.TokenVO;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.security.SecurityRequirement;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * 用户管理接口：注册、登录、修改密码、获取当前用户。
 */
@Tag(name = "用户管理", description = "注册、登录、修改密码与当前用户信息")
@RestController
@RequestMapping("/api/auth")
public class UserController {

    private final UserService userService;

    public UserController(UserService userService) {
        this.userService = userService;
    }

    @Operation(summary = "注册", description = "校验用户名唯一并对密码做 BCrypt 加密，返回新用户 ID。")
    @PostMapping("/register")
    public ApiResponse<Long> register(@Valid @RequestBody RegisterRequest request) {
        return ApiResponse.ok(userService.register(request));
    }

    @Operation(summary = "登录", description = "校验用户名和密码，成功后签发 JWT。")
    @PostMapping("/login")
    public ApiResponse<TokenVO> login(@Valid @RequestBody LoginRequest request) {
        return ApiResponse.ok(userService.login(request));
    }

    @Operation(summary = "修改密码", description = "校验当前密码后更新密码，需要 JWT。")
    @SecurityRequirement(name = "bearerAuth")
    @PostMapping("/password")
    public ApiResponse<Void> changePassword(@Valid @RequestBody ChangePasswordRequest request) {
        userService.changePassword(UserContext.requireUserId(), request);
        return ApiResponse.ok();
    }

    @Operation(summary = "获取当前用户", description = "从 JWT 取得当前用户 ID 并返回用户信息。")
    @SecurityRequirement(name = "bearerAuth")
    @GetMapping("/me")
    public ApiResponse<CurrentUserVO> currentUser() {
        return ApiResponse.ok(userService.getCurrentUser(UserContext.requireUserId()));
    }
}
