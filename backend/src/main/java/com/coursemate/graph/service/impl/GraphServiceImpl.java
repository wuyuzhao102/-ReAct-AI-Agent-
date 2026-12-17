package com.coursemate.graph.service.impl;

import com.coursemate.archive.entity.WrongQuestion;
import com.coursemate.archive.mapper.WrongQuestionMapper;
import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import com.coursemate.courseware.entity.Courseware;
import com.coursemate.courseware.mapper.CoursewareMapper;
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
            // 当前只有错题录入数据，没有“答对”记录，因此有错题的知识点判定为薄弱、正确率记 0。
            node.setMasteryLevel(1);
            node.setAccuracy(BigDecimal.ZERO.setScale(2));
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
