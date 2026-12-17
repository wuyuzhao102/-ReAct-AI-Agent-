package com.coursemate.graph.service.impl;

import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import com.coursemate.courseware.entity.Courseware;
import com.coursemate.courseware.mapper.CoursewareMapper;
import com.coursemate.graph.mapper.KnowledgeNodeMapper;
import com.coursemate.graph.service.GraphService;
import com.coursemate.graph.vo.GraphNodesVO;
import com.coursemate.graph.vo.KnowledgeNodeVO;
import org.springframework.stereotype.Service;

import java.util.List;

/**
 * 知识图谱查询实现：指定课件时先校验归属，未指定时返回当前用户全部课件的节点。
 */
@Service
public class GraphServiceImpl implements GraphService {

    private final KnowledgeNodeMapper knowledgeNodeMapper;
    private final CoursewareMapper coursewareMapper;

    public GraphServiceImpl(KnowledgeNodeMapper knowledgeNodeMapper, CoursewareMapper coursewareMapper) {
        this.knowledgeNodeMapper = knowledgeNodeMapper;
        this.coursewareMapper = coursewareMapper;
    }

    @Override
    public GraphNodesVO listNodes(Long userId, Long coursewareId) {
        if (userId == null) {
            throw new BizException(ErrorCode.UNAUTHORIZED);
        }
        if (coursewareId != null) {
            Courseware courseware = coursewareMapper.selectById(coursewareId);
            if (courseware == null || !userId.equals(courseware.getUserId())) {
                throw new BizException(ErrorCode.NOT_FOUND, "课件不存在或无权访问");
            }
        }
        List<KnowledgeNodeVO> nodes = knowledgeNodeMapper.selectNodes(userId, coursewareId);
        return new GraphNodesVO(nodes, nodes.size());
    }
}
