package com.coursemate.graph.vo;

import java.math.BigDecimal;
import java.util.List;

/**
 * 知识图谱节点。section、questionCount 等为前端可选的展示字段，当前表结构未存储时返回空值。
 */
public class KnowledgeNodeVO {

    private Long id;
    private Long coursewareId;
    private String coursewareName;
    private String name;
    private Long parentId;
    private Integer masteryLevel;
    private BigDecimal accuracy;
    private String section;
    private Integer questionCount;
    private Integer wrongCount;
    private List<String> wrongQuestions = List.of();
    private Long relatedConversationId;

    public Long getId() {
        return id;
    }

    public void setId(Long id) {
        this.id = id;
    }

    public Long getCoursewareId() {
        return coursewareId;
    }

    public void setCoursewareId(Long coursewareId) {
        this.coursewareId = coursewareId;
    }

    public String getCoursewareName() {
        return coursewareName;
    }

    public void setCoursewareName(String coursewareName) {
        this.coursewareName = coursewareName;
    }

    public String getName() {
        return name;
    }

    public void setName(String name) {
        this.name = name;
    }

    public Long getParentId() {
        return parentId;
    }

    public void setParentId(Long parentId) {
        this.parentId = parentId;
    }

    public Integer getMasteryLevel() {
        return masteryLevel;
    }

    public void setMasteryLevel(Integer masteryLevel) {
        this.masteryLevel = masteryLevel;
    }

    public BigDecimal getAccuracy() {
        return accuracy;
    }

    public void setAccuracy(BigDecimal accuracy) {
        this.accuracy = accuracy;
    }

    public String getSection() {
        return section;
    }

    public void setSection(String section) {
        this.section = section;
    }

    public Integer getQuestionCount() {
        return questionCount;
    }

    public void setQuestionCount(Integer questionCount) {
        this.questionCount = questionCount;
    }

    public Integer getWrongCount() {
        return wrongCount;
    }

    public void setWrongCount(Integer wrongCount) {
        this.wrongCount = wrongCount;
    }

    public List<String> getWrongQuestions() {
        return wrongQuestions;
    }

    public void setWrongQuestions(List<String> wrongQuestions) {
        this.wrongQuestions = wrongQuestions == null ? List.of() : List.copyOf(wrongQuestions);
    }

    public Long getRelatedConversationId() {
        return relatedConversationId;
    }

    public void setRelatedConversationId(Long relatedConversationId) {
        this.relatedConversationId = relatedConversationId;
    }
}
