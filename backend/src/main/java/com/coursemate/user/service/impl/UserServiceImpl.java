package com.coursemate.user.service.impl;

import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import com.coursemate.common.util.JwtUtil;
import com.coursemate.user.dto.ChangePasswordRequest;
import com.coursemate.user.dto.LoginRequest;
import com.coursemate.user.dto.RegisterRequest;
import com.coursemate.user.entity.User;
import com.coursemate.user.mapper.UserMapper;
import com.coursemate.user.service.UserService;
import com.coursemate.user.vo.CurrentUserVO;
import com.coursemate.user.vo.TokenVO;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.Objects;

/**
 * 用户注册、登录、改密与当前用户查询的业务实现。
 */
@Service
public class UserServiceImpl implements UserService {

    private static final int USERNAME_MIN_LENGTH = 4;
    private static final int USERNAME_MAX_LENGTH = 32;
    private static final int DISPLAY_NAME_MAX_LENGTH = 32;
    private static final int DELETED_FLAG = 1;

    private final UserMapper userMapper;
    private final PasswordEncoder passwordEncoder;
    private final JwtUtil jwtUtil;

    public UserServiceImpl(UserMapper userMapper, PasswordEncoder passwordEncoder, JwtUtil jwtUtil) {
        this.userMapper = userMapper;
        this.passwordEncoder = passwordEncoder;
        this.jwtUtil = jwtUtil;
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public Long register(RegisterRequest request) {
        String username = normalizeUsername(request.username());
        if (userMapper.selectByUsername(username) != null) {
            throw new BizException(ErrorCode.USERNAME_EXISTS);
        }

        User user = new User();
        user.setUsername(username);
        user.setPasswordHash(passwordEncoder.encode(request.password()));
        user.setDisplayName(normalizeDisplayName(request.displayName()));
        user.setCreatedAt(LocalDateTime.now());
        user.setDeleted(0);

        try {
            userMapper.insert(user);
        } catch (DuplicateKeyException exception) {
            // 并发注册可能同时通过前置查重，由数据库唯一索引兜底。
            throw new BizException(ErrorCode.USERNAME_EXISTS);
        }
        return user.getId();
    }

    @Override
    public TokenVO login(LoginRequest request) {
        String username = normalizeUsername(request.username());
        User user = userMapper.selectByUsername(username);
        if (user == null
                || Objects.equals(user.getDeleted(), DELETED_FLAG)
                || !passwordEncoder.matches(request.password(), user.getPasswordHash())) {
            // 用户不存在、已删除与密码错误统一提示，避免账号枚举。
            throw new BizException(ErrorCode.LOGIN_FAILED);
        }

        String token = jwtUtil.generate(user.getId(), user.getUsername());
        return new TokenVO(token, user.getDisplayName(), user.getId(), user.getUsername());
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void changePassword(Long userId, ChangePasswordRequest request) {
        User user = requireUser(userId);
        if (!passwordEncoder.matches(request.oldPassword(), user.getPasswordHash())) {
            throw new BizException(ErrorCode.LOGIN_FAILED, "旧密码不正确");
        }

        user.setPasswordHash(passwordEncoder.encode(request.newPassword()));
        int updated = userMapper.updateById(user);
        if (updated != 1) {
            throw new BizException(ErrorCode.UNAUTHORIZED);
        }
    }

    @Override
    public CurrentUserVO getCurrentUser(Long userId) {
        User user = requireUser(userId);
        return new CurrentUserVO(user.getId(), user.getUsername(), user.getDisplayName());
    }

    private User requireUser(Long userId) {
        if (userId == null) {
            throw new BizException(ErrorCode.UNAUTHORIZED);
        }
        User user = userMapper.selectById(userId);
        if (user == null) {
            throw new BizException(ErrorCode.UNAUTHORIZED);
        }
        return user;
    }

    private String normalizeUsername(String rawUsername) {
        String username = rawUsername == null ? "" : rawUsername.trim();
        if (username.length() < USERNAME_MIN_LENGTH || username.length() > USERNAME_MAX_LENGTH) {
            throw new BizException(ErrorCode.INVALID_PARAM, "用户名长度需为 4~32 位");
        }
        return username;
    }

    private String normalizeDisplayName(String rawDisplayName) {
        if (rawDisplayName == null) {
            return null;
        }
        String displayName = rawDisplayName.trim();
        if (displayName.isEmpty()) {
            return null;
        }
        if (displayName.length() > DISPLAY_NAME_MAX_LENGTH) {
            throw new BizException(ErrorCode.INVALID_PARAM, "昵称最多 32 个字符");
        }
        return displayName;
    }
}
