package com.coursemate.integration.agent;

/**
 * /agent/parse 的响应体；parseStatus 为 1 表示完成，2 表示失败。
 */
public record AgentParseResponse(
        Long coursewareId,
        Integer parseStatus,
        String parseMessage,
        Integer charCount,
        Boolean indexed,
        Boolean finished
) {
}
