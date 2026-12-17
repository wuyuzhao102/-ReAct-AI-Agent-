package com.coursemate.graph.vo;

import java.util.List;

/**
 * 知识图谱节点列表响应。
 */
public record GraphNodesVO(List<KnowledgeNodeVO> list, long total) {
}
