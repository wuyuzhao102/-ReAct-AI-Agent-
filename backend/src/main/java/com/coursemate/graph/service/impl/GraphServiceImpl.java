package com.coursemate.graph.service.impl;

import com.baomidou.mybatisplus.core.toolkit.Wrappers;
import com.coursemate.archive.entity.WrongQuestion;
import com.coursemate.archive.mapper.WrongQuestionMapper;
import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import com.coursemate.courseware.entity.Courseware;
import com.coursemate.courseware.mapper.CoursewareMapper;
import com.coursemate.graph.entity.KnowledgeNode;
import com.coursemate.graph.mapper.KnowledgeNodeMapper;
import com.coursemate.graph.service.GraphService;
import com.coursemate.graph.vo.GraphNodesVO;
import com.coursemate.graph.vo.KnowledgeNodeVO;
import org.springframework.stereotype.Service;

import java.math.BigDecimal;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * 知识图谱查询实现：校验课件归属，把错题按知识点汇总到节点及祖先节点。
 */
@Service
public class GraphServiceImpl implements GraphService {

    private final KnowledgeNodeMapper knowledgeNodeMapper;
    private final CoursewareMapper coursewareMapper;
    private final WrongQuestionMapper wrongQuestionMapper;

    public GraphServiceImpl(KnowledgeNodeMapper knowledgeNodeMapper,
                            CoursewareMapper coursewareMapper,
                            WrongQuestionMapper wrongQuestionMapper) {
        this.knowledgeNodeMapper = knowledgeNodeMapper;
        this.coursewareMapper = coursewareMapper;
        this.wrongQuestionMapper = wrongQuestionMapper;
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
        if (nodes.isEmpty()) {
            return new GraphNodesVO(nodes, 0);
        }

        List<WrongQuestion> linkedQuestions = wrongQuestionMapper.selectNodeLinks(userId, coursewareId);
        Map<Long, List<WrongQuestion>> directQuestions = new HashMap<>();
        for (WrongQuestion question : linkedQuestions) {
            directQuestions.computeIfAbsent(question.getKnowledgeNodeId(), key -> new ArrayList<>()).add(question);
        }

        Map<Long, List<KnowledgeNodeVO>> children = new HashMap<>();
        for (KnowledgeNodeVO node : nodes) {
            if (node.getParentId() != null) {
                children.computeIfAbsent(node.getParentId(), key -> new ArrayList<>()).add(node);
            }
        }

        Map<Long, List<WrongQuestion>> aggregated = new HashMap<>();
        Set<Long> visiting = new HashSet<>();
        for (KnowledgeNodeVO node : nodes) {
            if (node.getParentId() == null) {
                aggregate(node, children, directQuestions, visiting, aggregated);
            }
        }
        for (KnowledgeNodeVO node : nodes) {
            if (!aggregated.containsKey(node.getId())) {
                aggregate(node, children, directQuestions, visiting, aggregated);
            }
        }
        return new GraphNodesVO(nodes, nodes.size());
    }

    @Override
    public KnowledgeNodeVO updateMastery(Long userId, Long nodeId, boolean mastered) {
        if (userId == null) {
            throw new BizException(ErrorCode.UNAUTHORIZED);
        }
        if (nodeId == null || nodeId <= 0) {
            throw new BizException(ErrorCode.INVALID_PARAM, "知识点编号不合法");
        }
        KnowledgeNode node = knowledgeNodeMapper.selectById(nodeId);
        if (node == null || node.getCoursewareId() == null) {
            throw new BizException(ErrorCode.NOT_FOUND, "知识点不存在或无权访问");
        }
        Courseware courseware = coursewareMapper.selectById(node.getCoursewareId());
        if (courseware == null || !userId.equals(courseware.getUserId())) {
            throw new BizException(ErrorCode.NOT_FOUND, "知识点不存在或无权访问");
        }

        int level = mastered ? 2 : 0;
        BigDecimal accuracy = mastered ? new BigDecimal("100.00") : null;
        // Lambda update 显式 set null，取消已掌握时才能一并清掉原正确率。
        knowledgeNodeMapper.update(null, Wrappers.<KnowledgeNode>lambdaUpdate()
                .eq(KnowledgeNode::getId, nodeId)
                .set(KnowledgeNode::getMasteryLevel, level)
                .set(KnowledgeNode::getAccuracy, accuracy));

        KnowledgeNodeVO vo = new KnowledgeNodeVO();
        vo.setId(node.getId());
        vo.setCoursewareId(node.getCoursewareId());
        vo.setCoursewareName(courseware.getFileName());
        vo.setName(node.getName());
        vo.setParentId(node.getParentId());
        vo.setMasteryLevel(level);
        vo.setAccuracy(accuracy);
        return vo;
    }

    /**
     * 后序遍历节点树，子节点的错题向上汇总；以 visited 防止异常数据形成环时无限递归。
     */
    private List<WrongQuestion> aggregate(KnowledgeNodeVO node,
                                          Map<Long, List<KnowledgeNodeVO>> children,
                                          Map<Long, List<WrongQuestion>> directQuestions,
                                          Set<Long> visiting,
                                          Map<Long, List<WrongQuestion>> aggregated) {
        if (node.getId() != null && aggregated.containsKey(node.getId())) {
            return aggregated.get(node.getId());
        }
        if (node.getId() != null && !visiting.add(node.getId())) {
            return List.of();
        }

        List<WrongQuestion> all = new ArrayList<>(directQuestions.getOrDefault(node.getId(), List.of()));
        for (KnowledgeNodeVO child : children.getOrDefault(node.getId(), List.of())) {
            all.addAll(aggregate(child, children, directQuestions, visiting, aggregated));
        }

        if (node.getId() != null) {
            visiting.remove(node.getId());
            aggregated.put(node.getId(), all);
        }

        node.setQuestionCount(all.size());
        node.setWrongCount(all.size());
        node.setWrongQuestions(all.stream().map(GraphServiceImpl::formatWrongQuestion).toList());
        if (!all.isEmpty()) {
            // 手动标记“已掌握”优先展开展示；后续新增错题会把该节点重新写回薄弱。
            if (!Integer.valueOf(2).equals(node.getMasteryLevel())) {
                node.setMasteryLevel(1);
                node.setAccuracy(BigDecimal.ZERO.setScale(2));
            } else if (node.getAccuracy() == null) {
                node.setAccuracy(new BigDecimal("100.00"));
            }
        } else if (node.getMasteryLevel() == null) {
            node.setMasteryLevel(0);
        }
        if (node.getParentId() != null) {
            node.setSection(node.getName());
        }
        return all;
    }

    private static String formatWrongQuestion(WrongQuestion question) {
        String questionText = question.getQuestion() == null ? "" : question.getQuestion().replaceAll("\\s+", " ").trim();
        if (questionText.length() > 100) {
            questionText = questionText.substring(0, 100) + "…";
        }
        return "#" + question.getId() + " " + questionText;
    }
}
