package com.coursemate.courseware.service;

import com.baomidou.mybatisplus.core.MybatisConfiguration;
import com.baomidou.mybatisplus.core.metadata.TableInfoHelper;
import com.coursemate.archive.entity.WrongQuestion;
import com.coursemate.archive.mapper.WrongQuestionMapper;
import com.coursemate.courseware.entity.Courseware;
import com.coursemate.courseware.entity.CoursewareText;
import com.coursemate.courseware.event.CoursewareUploadedEvent;
import com.coursemate.courseware.mapper.CoursewareMapper;
import com.coursemate.courseware.mapper.CoursewareTextMapper;
import com.coursemate.graph.entity.KnowledgeNode;
import com.coursemate.graph.mapper.KnowledgeNodeMapper;
import com.coursemate.integration.agent.AgentParseParagraph;
import com.coursemate.integration.agent.AgentParseResponse;
import org.apache.ibatis.builder.MapperBuilderAssistant;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.math.BigDecimal;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.isNull;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class CoursewareParsePersistenceServiceTest {

    @Mock
    private CoursewareMapper coursewareMapper;

    @Mock
    private CoursewareTextMapper coursewareTextMapper;

    @Mock
    private KnowledgeNodeMapper knowledgeNodeMapper;

    @Mock
    private WrongQuestionMapper wrongQuestionMapper;

    private CoursewareParsePersistenceService service;

    @BeforeAll
    static void initTableInfo() {
        MapperBuilderAssistant assistant = new MapperBuilderAssistant(new MybatisConfiguration(), "");
        TableInfoHelper.initTableInfo(assistant, Courseware.class);
        TableInfoHelper.initTableInfo(assistant, CoursewareText.class);
        TableInfoHelper.initTableInfo(assistant, KnowledgeNode.class);
        TableInfoHelper.initTableInfo(assistant, WrongQuestion.class);
    }

    @BeforeEach
    void setUp() {
        service = new CoursewareParsePersistenceService(
                coursewareMapper, coursewareTextMapper, knowledgeNodeMapper, wrongQuestionMapper);
    }

    @Test
    void applySuccessReplacesParagraphsAndBuildsRootWithSectionNodes() {
        when(coursewareMapper.update(isNull(), any())).thenReturn(1);
        when(knowledgeNodeMapper.selectByCoursewareId(10L)).thenReturn(List.of());
        when(knowledgeNodeMapper.insert(any(KnowledgeNode.class))).thenAnswer(invocation -> {
            KnowledgeNode node = invocation.getArgument(0);
            node.setId(node.getParentId() == null ? 100L : 200L + Math.abs(node.getName().hashCode() % 100));
            return 1;
        });
        AgentParseResponse response = new AgentParseResponse(
                10L, 1, null, 120, true, true,
                List.of("第一章 极限", "1.1 极限的定义"),
                List.of(
                        new AgentParseParagraph(1, "第一章 极限", "极限的定义"),
                        new AgentParseParagraph(2, "1.1 极限的定义", "两个重要极限")
                ));
        CoursewareUploadedEvent event = new CoursewareUploadedEvent(
                10L, 1L, "1/uuid.pdf", "高数.pdf", "高等数学");

        boolean result = service.applySuccess(event, response);

        assertTrue(result);
        verify(coursewareTextMapper).deleteByCoursewareId(10L);
        ArgumentCaptor<CoursewareText> textCaptor = ArgumentCaptor.forClass(CoursewareText.class);
        verify(coursewareTextMapper, times(2)).insert(textCaptor.capture());
        List<CoursewareText> rows = textCaptor.getAllValues();
        assertEquals(1, rows.get(0).getSeq());
        assertEquals("第一章 极限", rows.get(0).getSection());
        assertEquals("极限的定义", rows.get(0).getContent());
        assertEquals(2, rows.get(1).getSeq());
        assertEquals("1.1 极限的定义", rows.get(1).getSection());
        assertEquals(10L, rows.get(1).getCoursewareId());

        ArgumentCaptor<KnowledgeNode> nodeCaptor = ArgumentCaptor.forClass(KnowledgeNode.class);
        verify(knowledgeNodeMapper, times(3)).insert(nodeCaptor.capture());
        List<KnowledgeNode> nodes = nodeCaptor.getAllValues();
        assertEquals("高等数学", nodes.get(0).getName());
        assertNull(nodes.get(0).getParentId());
        assertEquals(10L, nodes.get(0).getCoursewareId());
        assertEquals(0, nodes.get(0).getMasteryLevel());
        assertEquals("第一章 极限", nodes.get(1).getName());
        assertEquals(100L, nodes.get(1).getParentId());
        assertEquals("1.1 极限的定义", nodes.get(2).getName());
        assertEquals(100L, nodes.get(2).getParentId());
    }

    @Test
    void applySuccessSkipsAllWritesWhenCoursewareWasDeleted() {
        when(coursewareMapper.update(isNull(), any())).thenReturn(0);

        boolean result = service.applySuccess(
                new CoursewareUploadedEvent(10L, 1L, "1/uuid.pdf", "高数.pdf", null),
                new AgentParseResponse(10L, 1, null, 100, true, true, List.of(), List.of()));

        assertFalse(result);
        verifyNoInteractions(coursewareTextMapper, knowledgeNodeMapper);
    }

    @Test
    void applyFailureWritesReadableReasonWithoutTouchingTextOrGraph() {
        when(coursewareMapper.update(isNull(), any())).thenReturn(1);

        service.applyFailure(
                new CoursewareUploadedEvent(10L, 1L, "1/uuid.pdf", "高数.pdf", null),
                "x".repeat(300));

        verify(coursewareMapper).update(isNull(), any());
        verifyNoInteractions(coursewareTextMapper, knowledgeNodeMapper);
    }

    @Test
    void reparseReusesExistingRootAndSectionNodes() {
        when(coursewareMapper.update(isNull(), any())).thenReturn(1);
        KnowledgeNode root = new KnowledgeNode();
        root.setId(100L);
        root.setCoursewareId(10L);
        root.setName("旧课件名");
        root.setParentId(null);
        root.setMasteryLevel(1);
        root.setAccuracy(BigDecimal.ZERO.setScale(2));
        KnowledgeNode existingChild = new KnowledgeNode();
        existingChild.setId(101L);
        existingChild.setCoursewareId(10L);
        existingChild.setName("第一章 极限");
        existingChild.setParentId(100L);
        existingChild.setMasteryLevel(1);
        when(knowledgeNodeMapper.selectByCoursewareId(10L)).thenReturn(List.of(root, existingChild));
        when(knowledgeNodeMapper.insert(any(KnowledgeNode.class))).thenAnswer(invocation -> {
            KnowledgeNode node = invocation.getArgument(0);
            node.setId(102L);
            return 1;
        });
        AgentParseResponse response = new AgentParseResponse(
                10L, 1, null, 100, true, true,
                List.of("第一章 极限", "新小节"),
                List.of());

        service.applySuccess(
                new CoursewareUploadedEvent(10L, 1L, "1/uuid.pdf", "高数.pdf", "高等数学"), response);

        ArgumentCaptor<KnowledgeNode> updated = ArgumentCaptor.forClass(KnowledgeNode.class);
        verify(knowledgeNodeMapper).updateById(updated.capture());
        assertEquals("高等数学", updated.getValue().getName());
        assertEquals(1, updated.getValue().getMasteryLevel());
        ArgumentCaptor<KnowledgeNode> inserted = ArgumentCaptor.forClass(KnowledgeNode.class);
        verify(knowledgeNodeMapper, times(1)).insert(inserted.capture());
        assertEquals("新小节", inserted.getValue().getName());
        assertEquals(100L, inserted.getValue().getParentId());
        verify(knowledgeNodeMapper, never()).deleteById(any(Long.class));
    }

    @Test
    void reparseMovesWrongQuestionsThenDeletesStaleSectionNodes() {
        when(coursewareMapper.update(isNull(), any())).thenReturn(1);
        KnowledgeNode root = new KnowledgeNode();
        root.setId(100L);
        root.setCoursewareId(10L);
        root.setName("高等数学");
        root.setParentId(null);
        KnowledgeNode stale = new KnowledgeNode();
        stale.setId(101L);
        stale.setCoursewareId(10L);
        stale.setName("lim 𝑥→+∞");
        stale.setParentId(100L);
        when(knowledgeNodeMapper.selectByCoursewareId(10L)).thenReturn(List.of(root, stale));
        AgentParseResponse response = new AgentParseResponse(
                10L, 1, null, 100, true, true, List.of("1.1 极限的定义"), List.of());

        service.applySuccess(
                new CoursewareUploadedEvent(10L, 1L, "1/uuid.pdf", "高数.pdf", "高等数学"), response);

        verify(wrongQuestionMapper).update(isNull(), any());
        verify(knowledgeNodeMapper).deleteById(101L);
        verify(knowledgeNodeMapper).insert(any(KnowledgeNode.class));
    }
}
