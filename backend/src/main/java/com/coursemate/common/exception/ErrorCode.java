package com.coursemate.common.exception;

/**
 * 全模块共用的业务错误码，数值与详细设计第九章保持一致。
 * 4000、5000 为骨架补充的参数校验与系统异常兜底码。
 */
public enum ErrorCode {

    SUCCESS(0, "ok"),

    UNAUTHORIZED(1001, "未登录，请先登录"),
    FORBIDDEN(1002, "无权限访问该资源"),
    TOKEN_INVALID(1003, "登录已过期或令牌无效，请重新登录"),
    LOGIN_FAILED(1004, "用户名或密码错误"),
    USERNAME_EXISTS(1005, "该用户名已被注册，请更换"),
    NOT_FOUND(1006, "资源不存在或无权访问"),

    FILE_TYPE_UNSUPPORTED(2001, "文件类型不支持"),
    FILE_TOO_LARGE(2002, "文件超过 10MB"),
    COURSEWARE_PARSE_FAILED(3001, "课件解析失败"),

    INVALID_PARAM(4000, "请求参数不正确"),
    AGENT_UNAVAILABLE(4001, "智能体服务暂不可用，请稍后重试"),

    SYSTEM_ERROR(5000, "服务暂时不可用，请稍后重试");

    private final int code;
    private final String message;

    ErrorCode(int code, String message) {
        this.code = code;
        this.message = message;
    }

    public int getCode() {
        return code;
    }

    public String getMessage() {
        return message;
    }
}
