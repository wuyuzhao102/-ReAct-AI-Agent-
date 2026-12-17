package com.coursemate.user.service.impl;

import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import com.coursemate.common.util.JwtUtil;
import com.coursemate.config.JwtProperties;
import com.coursemate.user.dto.ChangePasswordRequest;
import com.coursemate.user.dto.LoginRequest;
import com.coursemate.user.dto.RegisterRequest;
import com.coursemate.user.entity.User;
import com.coursemate.user.mapper.UserMapper;
import com.coursemate.user.vo.CurrentUserVO;
import com.coursemate.user.vo.TokenVO;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;

import java.time.LocalDateTime;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class UserServiceImplTest {

    private static final String TEST_SECRET = "coursemate-test-secret-0123456789abcdef";

    @Mock
    private UserMapper userMapper;

    private final PasswordEncoder passwordEncoder = new BCryptPasswordEncoder(4);
    private UserServiceImpl userService;

    @BeforeEach
    void setUp() {
        JwtUtil jwtUtil = new JwtUtil(new JwtProperties(TEST_SECRET, 24));
        userService = new UserServiceImpl(userMapper, passwordEncoder, jwtUtil);
    }

    @Test
    void registerTrimsUsernameAndEncryptsPassword() {
        when(userMapper.selectByUsername("alice")).thenReturn(null);
        when(userMapper.insert(any(User.class))).thenAnswer(invocation -> {
            User user = invocation.getArgument(0);
            user.setId(11L);
            return 1;
        });

        Long userId = userService.register(new RegisterRequest(" alice ", "secret123", " 小艾 "));

        assertEquals(11L, userId);
        ArgumentCaptor<User> captor = ArgumentCaptor.forClass(User.class);
        verify(userMapper).insert(captor.capture());
        User saved = captor.getValue();
        assertEquals("alice", saved.getUsername());
        assertEquals("小艾", saved.getDisplayName());
        assertNotEquals("secret123", saved.getPasswordHash());
        assertTrue(passwordEncoder.matches("secret123", saved.getPasswordHash()));
        assertNotNull(saved.getCreatedAt());
        assertEquals(0, saved.getDeleted());
    }

    @Test
    void registerWithoutDisplayNameStoresNull() {
        when(userMapper.selectByUsername("alice")).thenReturn(null);
        when(userMapper.insert(any(User.class))).thenAnswer(invocation -> {
            User user = invocation.getArgument(0);
            user.setId(12L);
            return 1;
        });

        userService.register(new RegisterRequest("alice", "secret123", "   "));

        ArgumentCaptor<User> captor = ArgumentCaptor.forClass(User.class);
        verify(userMapper).insert(captor.capture());
        assertNull(captor.getValue().getDisplayName());
    }

    @Test
    void registerRejectsExistingUsername() {
        when(userMapper.selectByUsername("alice")).thenReturn(activeUser(1L, "alice", "小艾", "secret123"));

        BizException exception = assertThrows(BizException.class,
                () -> userService.register(new RegisterRequest("alice", "secret123", "小艾")));

        assertEquals(ErrorCode.USERNAME_EXISTS, exception.getErrorCode());
        verify(userMapper, never()).insert(any(User.class));
    }

    @Test
    void registerTranslatesDuplicateKeyException() {
        when(userMapper.selectByUsername("alice")).thenReturn(null);
        when(userMapper.insert(any(User.class))).thenThrow(new DuplicateKeyException("duplicate username"));

        BizException exception = assertThrows(BizException.class,
                () -> userService.register(new RegisterRequest("alice", "secret123", "小艾")));

        assertEquals(ErrorCode.USERNAME_EXISTS, exception.getErrorCode());
    }

    @Test
    void loginReturnsTokenAndUserSummary() {
        when(userMapper.selectByUsername("alice")).thenReturn(activeUser(5L, "alice", "小艾", "secret123"));

        TokenVO result = userService.login(new LoginRequest(" alice ", "secret123"));

        assertNotNull(result.token());
        assertEquals(5L, result.userId());
        assertEquals("alice", result.username());
        assertEquals("小艾", result.displayName());
        var claims = new JwtUtil(new JwtProperties(TEST_SECRET, 24)).parse(result.token());
        assertEquals("5", claims.getSubject());
        assertEquals("alice", claims.get("username", String.class));
    }

    @Test
    void loginRejectsWrongPasswordWithUnifiedMessage() {
        when(userMapper.selectByUsername("alice")).thenReturn(activeUser(5L, "alice", "小艾", "secret123"));

        BizException exception = assertThrows(BizException.class,
                () -> userService.login(new LoginRequest("alice", "wrong-password")));

        assertEquals(ErrorCode.LOGIN_FAILED, exception.getErrorCode());
        assertEquals("用户名或密码错误", exception.getMessage());
    }

    @Test
    void loginRejectsUnknownAndDeletedUsers() {
        when(userMapper.selectByUsername("nobody")).thenReturn(null);
        User deleted = activeUser(6L, "deleted", "已注销", "secret123");
        deleted.setDeleted(1);
        when(userMapper.selectByUsername("deleted")).thenReturn(deleted);

        BizException unknown = assertThrows(BizException.class,
                () -> userService.login(new LoginRequest("nobody", "secret123")));
        BizException removed = assertThrows(BizException.class,
                () -> userService.login(new LoginRequest("deleted", "secret123")));

        assertEquals(ErrorCode.LOGIN_FAILED, unknown.getErrorCode());
        assertEquals(ErrorCode.LOGIN_FAILED, removed.getErrorCode());
    }

    @Test
    void changePasswordRejectsWrongOldPassword() {
        User user = activeUser(8L, "alice", "小艾", "secret123");
        when(userMapper.selectById(8L)).thenReturn(user);

        BizException exception = assertThrows(BizException.class,
                () -> userService.changePassword(8L, new ChangePasswordRequest("wrong-password", "newSecret456")));

        assertEquals(ErrorCode.LOGIN_FAILED, exception.getErrorCode());
        assertEquals("旧密码不正确", exception.getMessage());
        verify(userMapper, never()).updateById(any(User.class));
    }

    @Test
    void changePasswordStoresNewHash() {
        User user = activeUser(8L, "alice", "小艾", "secret123");
        when(userMapper.selectById(8L)).thenReturn(user);
        when(userMapper.updateById(any(User.class))).thenReturn(1);

        userService.changePassword(8L, new ChangePasswordRequest("secret123", "newSecret456"));

        ArgumentCaptor<User> captor = ArgumentCaptor.forClass(User.class);
        verify(userMapper).updateById(captor.capture());
        String newHash = captor.getValue().getPasswordHash();
        assertFalse(passwordEncoder.matches("secret123", newHash));
        assertTrue(passwordEncoder.matches("newSecret456", newHash));
    }

    @Test
    void changePasswordRejectsMissingUser() {
        when(userMapper.selectById(99L)).thenReturn(null);

        BizException exception = assertThrows(BizException.class,
                () -> userService.changePassword(99L, new ChangePasswordRequest("secret123", "newSecret456")));

        assertEquals(ErrorCode.UNAUTHORIZED, exception.getErrorCode());
    }

    @Test
    void currentUserReturnsProfile() {
        when(userMapper.selectById(8L)).thenReturn(activeUser(8L, "alice", "小艾", "secret123"));

        CurrentUserVO result = userService.getCurrentUser(8L);

        assertEquals(8L, result.id());
        assertEquals("alice", result.username());
        assertEquals("小艾", result.displayName());
    }

    @Test
    void currentUserRejectsMissingUser() {
        when(userMapper.selectById(99L)).thenReturn(null);

        BizException exception = assertThrows(BizException.class, () -> userService.getCurrentUser(99L));

        assertEquals(ErrorCode.UNAUTHORIZED, exception.getErrorCode());
    }

    private User activeUser(Long id, String username, String displayName, String rawPassword) {
        User user = new User();
        user.setId(id);
        user.setUsername(username);
        user.setDisplayName(displayName);
        user.setPasswordHash(passwordEncoder.encode(rawPassword));
        user.setCreatedAt(LocalDateTime.now());
        user.setDeleted(0);
        return user;
    }
}
