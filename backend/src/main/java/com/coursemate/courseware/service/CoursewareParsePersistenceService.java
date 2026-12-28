package com.coursemate.courseware.service;

import com.baomidou.mybatisplus.core.toolkit.Wrappers;
import com.coursemate.archive.entity.WrongQuestion;
import com.coursemate.archive.mapper.WrongQuestionMapper;
import com.coursemate.common.util.FileNameUtil;
import com.coursemate.courseware.entity.Courseware;
import com.coursemate.courseware.entity.CoursewareText;
import com.coursemate.courseware.event.CoursewareUploadedEvent;
import com.coursemate.courseware.mapper.CoursewareMapper;
import com.coursemate.courseware.mapper.CoursewareTextMapper;
import com.coursemate.graph.entity.KnowledgeNode;
import com.coursemate.graph.mapper.KnowledgeNodeMapper;
import com.coursemate.integration.agent.AgentParseParagraph;
import com.coursemate.integration.agent.AgentParseResponse;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * 解析结果持久化边界：课件状态、段落文本与知识点树在同一事务内提交，失败整体回滚。
 */
@Service
public class CoursewareParsePersistenceService {

    private static final int PARSE_STATUS_SUCCESS = 1;
    private static final int PARSE_STATUS_FAILED = 2;
    private static final int MAX_MESSAGE_LENGTH = 255;
    private static final int MAX_NODE_NAME_LENGTH = 128;
    private static final int MAX_SECTION_LENGTH = 128;
    private static final String DEFAULT_FAILURE_MESSAGE = "课件解析失败，请稍后重试";

    private final CoursewareMapper coursewareMapper;
    private final CoursewareTextMapper coursewareTextMapper;
    private final KnowledgeNodeMapper knowledgeNodeMapper;
    private final WrongQuestionMapper wrongQuestionMapper;

    public CoursewareParsePersistenceService(CoursewareMapper coursewareMapper,
                                             CoursewareTextMapper coursewareTextMapper,
                                             KnowledgeNodeMapper knowledgeNodeMapper,
                                             WrongQuestionMapper wrongQuestionMapper) {
        this.coursewareMapper = coursewareMapper;
        this.coursewareTextMapper = coursewareTextMapper;
        this.knowledgeNodeMapper = knowledgeNodeMapper;
        this.wrongQuestionMapper = wrongQuestionMapper;
    }

    /**
     * 写入解析成功结果；课件已被删除或不属于事件用户时返回 false，且不写入任何派生数据。
     */
    @Transactional(rollbackFor = Exception.class)
    public boolean applySuccess(CoursewareUploadedEvent event, AgentParseResponse response) {
        int updated = coursewareMapper.update(null, Wrappers.<Courseware>lambdaUpdate()
                .eq(Courseware::getId, event.coursewareId())
                .eq(Courseware::getUserId, event.userId())
                .eq(Courseware::getDeleted, 0)
                .set(Courseware::getParseStatus, PARSE_STATUS_SUCCESS)
                .set(Courseware::getParseMessage, null)
                .set(Courseware::getCharCount, response.charCount() == null ? 0 : Math.max(0, response.charCount())));
        if (updated != 1) {
            return false;
        }

        replaceParagraphs(event.coursewareId(), response.paragraphs());
        rebuildKnowledgeNodes(event, response.sections(), response.paragraphs());
        return true;
    }

    @Transactional(rollbackFor = Exception.class)
    public void applyFailure(CoursewareUploadedEvent event, String message) {
        String safeMessage = truncate(message, MAX_MESSAGE_LENGTH);
        if (safeMessage == null) {
            safeMessage = DEFAULT_FAILURE_MESSAGE;
        }
        coursewareMapper.update(null, Wrappers.<Courseware>lambdaUpdate()
                .eq(Courseware::getId, event.coursewareId())
                .eq(Courseware::getUserId, event.userId())
                .eq(Courseware::getDeleted, 0)
                .set(Courseware::getParseStatus, PARSE_STATUS_FAILED)
                .set(Courseware::getParseMessage, safeMessage)
                .set(Courseware::getCharCount, null));
    }

    private void replaceParagraphs(Long coursewareId, List<AgentParseParagraph> paragraphs) {
        coursewareTextMapper.deleteByCoursewareId(coursewareId);
        int fallbackSeq = 1;
        for (AgentParseParagraph paragraph : paragraphs) {
            if (paragraph == null || paragraph.content() == null || paragraph.content().isBlank()) {
                continue;
            }
            int seq = paragraph.seq() != null && paragraph.seq() > 0 ? paragraph.seq() : fallbackSeq;
            fallbackSeq++;

            CoursewareText row = new CoursewareText();
            row.setCoursewareId(coursewareId);
            row.setSeq(seq);
            row.setSection(truncate(paragraph.section(), MAX_SECTION_LENGTH));
            row.setContent(paragraph.content().trim());
            coursewareTextMapper.insert(row);
        }
    }

    private void rebuildKnowledgeNodes(CoursewareUploadedEvent event,
                                       List<String> sections,
                                       List<AgentParseParagraph> paragraphs) {
        List<KnowledgeNode> existing = new ArrayList<>(knowledgeNodeMapper.selectByCoursewareId(event.coursewareId()));
        KnowledgeNode root = existing.stream()
                .filter(node -> node.getParentId() == null)
                .findFirst()
                .orElse(null);
        String rootName = rootName(event);

        if (root == null) {
            root = new KnowledgeNode();
            root.setCoursewareId(event.coursewareId());
            root.setName(rootName);
            root.setParentId(null);
            root.setMasteryLevel(0);
            root.setAccuracy(null);
            knowledgeNodeMapper.insert(root);
            existing.add(root);
        } else if (!rootName.equals(root.getName())) {
            root.setName(rootName);
            knowledgeNodeMapper.updateById(root);
        }

        Map<String, KnowledgeNode> childrenByName = new LinkedHashMap<>();
        Long rootId = root.getId();
        for (KnowledgeNode node : existing) {
            if (rootId != null && rootId.equals(node.getParentId()) && node.getName() != null) {
                childrenByName.putIfAbsent(node.getName(), node);
            }
        }

        Set<String> sectionNames = new LinkedHashSet<>();
        for (String section : sections) {
            String normalized = truncate(section, MAX_SECTION_LENGTH);
            if (normalized != null) {
                sectionNames.add(normalized);
            }
        }
        for (AgentParseParagraph paragraph : paragraphs) {
            String normalized = truncate(paragraph == null ? null : paragraph.section(), MAX_SECTION_LENGTH);
            if (normalized != null) {
                sectionNames.add(normalized);
            }
        }

        for (String sectionName : sectionNames) {
            if (childrenByName.containsKey(sectionName)) {
                continue;
            }
            KnowledgeNode child = new KnowledgeNode();
            child.setCoursewareId(event.coursewareId());
            child.setName(sectionName);
            child.setParentId(rootId);
            child.setMasteryLevel(0);
            child.setAccuracy(null);
            knowledgeNodeMapper.insert(child);
        }

        // 重新解析可能修正旧版分节产生的噪声节点：错题先归回根节点，再删除失效小节。
        for (KnowledgeNode node : existing) {
            if (rootId == null || !rootId.equals(node.getParentId()) || node.getId() == null
                    || node.getName() == null || sectionNames.contains(node.getName())) {
                continue;
            }
            wrongQuestionMapper.update(null, Wrappers.<WrongQuestion>lambdaUpdate()
                    .eq(WrongQuestion::getCoursewareId, event.coursewareId())
                    .eq(WrongQuestion::getKnowledgeNodeId, node.getId())
                    .set(WrongQuestion::getKnowledgeNodeId, rootId));
            knowledgeNodeMapper.deleteById(node.getId());
        }
    }

    private static String rootName(CoursewareUploadedEvent event) {
        String name = event.courseName() != null && !event.courseName().isBlank()
                ? event.courseName().trim()
                : FileNameUtil.baseName(event.fileName());
        if (name == null || name.isBlank()) {
            name = "未命名课件";
        }
        return truncate(name, MAX_NODE_NAME_LENGTH);
    }

    private static String truncate(String value, int maxLength) {
        if (value == null) {
            return null;
        }
        String trimmed = value.trim();
        if (trimmed.isEmpty()) {
            return null;
        }
        return trimmed.length() <= maxLength ? trimmed : trimmed.substring(0, maxLength);
    }
}
