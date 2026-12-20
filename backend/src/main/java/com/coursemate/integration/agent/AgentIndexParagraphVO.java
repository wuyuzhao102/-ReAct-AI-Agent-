package com.coursemate.integration.agent;

/**
 * 业务层提供给智能体重建检索索引的段落数据。
 */
public record AgentIndexParagraphVO(Integer seq, String section, String content) {
}
