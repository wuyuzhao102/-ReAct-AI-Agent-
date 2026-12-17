package com.coursemate.user.service;

import com.coursemate.user.dto.ChangePasswordRequest;
import com.coursemate.user.dto.LoginRequest;
import com.coursemate.user.dto.RegisterRequest;
import com.coursemate.user.vo.CurrentUserVO;
import com.coursemate.user.vo.TokenVO;

/**
 * 用户管理业务接口。
 */
public interface UserService {

    Long register(RegisterRequest request);

    TokenVO login(LoginRequest request);

    void changePassword(Long userId, ChangePasswordRequest request);

    CurrentUserVO getCurrentUser(Long userId);
}
