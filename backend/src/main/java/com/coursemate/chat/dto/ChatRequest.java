package com.coursemate.chat.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Positive;
import jakarta.validation.constraints.Size;

/**
 * 发起对话请求。userId 不从前端接收，统一由 JWT 上下文确定。
 */
public record ChatRequest(
        @NotBlank(message = "请提供会话编号")
        @Size(max = 64, message = "会话编号最多 64 个字符")
        @Pattern(regexp = "^[A-Za-z0-9_-]+$", message = "会话编号格式不正确")
        String sessionId,

        @Positive(message = "课件编号不合法")
        Long coursewareId,

        @NotBlank(message = "请输入问题内容")
        @Size(max = 2000, message = "问题内容最多 2000 个字符")
        String question,

        @Pattern(regexp = "^(courseware|hybrid)$", message = "回答模式不合法")
        String answerMode
) {
    /** 兼容旧调用：未指定模式时由业务层默认使用 hybrid。 */
    public ChatRequest(String sessionId, Long coursewareId, String question) {
        this(sessionId, coursewareId, question, null);
    }
}
