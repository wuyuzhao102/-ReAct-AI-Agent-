package com.coursemate.graph.service;

import com.coursemate.graph.vo.GraphNodesVO;

/**
 * 知识图谱查询业务接口。
 */
public interface GraphService {

    GraphNodesVO listNodes(Long userId, Long coursewareId);
}
