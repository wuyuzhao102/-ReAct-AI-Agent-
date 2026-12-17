package com.coursemate.integration.agent;

/**
 * 智能体解析出的一个段落，对应 t_courseware_text 的一行。
 */
public record AgentParseParagraph(Integer seq, String section, String content) {
}
