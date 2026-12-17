package com.coursemate.integration.agent;

/**
 * 智能体提交给业务层的归档草稿；笔记最终由 Java 端写入数据库并生成真实编号。
 */
public record AgentArchiveDraft(String title, String content) {
}
