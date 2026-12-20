package com.coursemate.graph.dto;

/**
 * 手动更新知识点掌握状态：true 表示标记已掌握，false 表示取消已掌握。
 */
public record MasteryUpdateRequest(Boolean mastered) {
}
