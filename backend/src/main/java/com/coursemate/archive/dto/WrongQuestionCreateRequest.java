package com.coursemate.archive.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Positive;
import jakarta.validation.constraints.Size;

/**
 * 手动录入错题的请求。
 */
public record WrongQuestionCreateRequest(
        @Positive(message = "课件编号不合法")
        Long coursewareId,

        @NotBlank(message = "请填写题目内容")
        @Size(max = 5000, message = "题目内容最多 5000 个字符")
        String question,

        @Size(max = 10000, message = "参考答案最多 10000 个字符")
        String answer,

        @Size(max = 10000, message = "解析最多 10000 个字符")
        String analysis
) {
}
