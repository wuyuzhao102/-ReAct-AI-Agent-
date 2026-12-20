package com.coursemate.graph.service;

import com.coursemate.graph.vo.GraphNodesVO;
import com.coursemate.graph.vo.KnowledgeNodeVO;

/**
 * 知识图谱查询业务接口。
 */
public interface GraphService {

    GraphNodesVO listNodes(Long userId, Long coursewareId);

    KnowledgeNodeVO updateMastery(Long userId, Long nodeId, boolean mastered);
}
