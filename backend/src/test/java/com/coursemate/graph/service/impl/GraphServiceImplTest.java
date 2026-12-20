package com.coursemate.graph.service.impl;

import com.baomidou.mybatisplus.core.MybatisConfiguration;
import com.baomidou.mybatisplus.core.metadata.TableInfoHelper;
import com.coursemate.archive.entity.WrongQuestion;
import com.coursemate.archive.mapper.WrongQuestionMapper;
import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import com.coursemate.courseware.entity.Courseware;
import com.coursemate.courseware.mapper.CoursewareMapper;
import com.coursemate.graph.entity.KnowledgeNode;
import com.coursemate.graph.mapper.KnowledgeNodeMapper;
import com.coursemate.graph.vo.GraphNodesVO;
import com.coursemate.graph.vo.KnowledgeNodeVO;
import org.apache.ibatis.builder.MapperBuilderAssistant;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.math.BigDecimal;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.isNull;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class GraphServiceImplTest {

    @Mock
    private KnowledgeNodeMapper knowledgeNodeMapper;

    @Mock
    private CoursewareMapper coursewareMapper;

    @Mock
    private WrongQuestionMapper wrongQuestionMapper;

    private GraphServiceImpl graphService;

    @BeforeAll
    static void initTableInfo() {
        MapperBuilderAssistant assistant = new MapperBuilderAssistant(new MybatisConfiguration(), "");
        TableInfoHelper.initTableInfo(assistant, KnowledgeNode.class);
    }

    @BeforeEach
    void setUp() {
        graphService = new GraphServiceImpl(knowledgeNodeMapper, coursewareMapper, wrongQuestionMapper);
    }

    @Test
    void listNodesReturnsOwnedCoursewareNodes() {
        Courseware courseware = new Courseware();
        courseware.setId(5L);
        courseware.setUserId(1L);
        when(coursewareMapper.selectById(5L)).thenReturn(courseware);
        KnowledgeNodeVO node = new KnowledgeNodeVO();
        node.setId(10L);
        node.setName("第一章 极限");
        node.setMasteryLevel(0);
        when(knowledgeNodeMapper.selectNodes(1L, 5L)).thenReturn(List.of(node));
        when(wrongQuestionMapper.selectNodeLinks(1L, 5L)).thenReturn(List.of());

        GraphNodesVO result = graphService.listNodes(1L, 5L);

        assertEquals(1, result.total());
        assertEquals("第一章 极限", result.list().get(0).getName());
    }

    @Test
    void listNodesWithoutCoursewareDoesNotLookupCourseware() {
        when(knowledgeNodeMapper.selectNodes(1L, null)).thenReturn(List.of());

        GraphNodesVO result = graphService.listNodes(1L, null);

        assertEquals(0, result.total());
        verifyNoInteractions(coursewareMapper);
    }

    @Test
    void listNodesRejectsOtherUsersCourseware() {
        Courseware courseware = new Courseware();
        courseware.setId(5L);
        courseware.setUserId(2L);
        when(coursewareMapper.selectById(5L)).thenReturn(courseware);

        BizException exception = assertThrows(BizException.class, () -> graphService.listNodes(1L, 5L));

        assertEquals(ErrorCode.NOT_FOUND, exception.getErrorCode());
        verifyNoInteractions(knowledgeNodeMapper, wrongQuestionMapper);
    }

    @Test
    void listNodesAggregatesWrongQuestionsToSectionAndRoot() {
        Courseware courseware = new Courseware();
        courseware.setId(5L);
        courseware.setUserId(1L);
        when(coursewareMapper.selectById(5L)).thenReturn(courseware);

        KnowledgeNodeVO root = new KnowledgeNodeVO();
        root.setId(1L);
        root.setCoursewareId(5L);
        root.setName("高等数学");
        root.setMasteryLevel(0);
        KnowledgeNodeVO section = new KnowledgeNodeVO();
        section.setId(2L);
        section.setCoursewareId(5L);
        section.setParentId(1L);
        section.setName("第一章 极限");
        section.setMasteryLevel(0);
        when(knowledgeNodeMapper.selectNodes(1L, 5L)).thenReturn(List.of(root, section));

        WrongQuestion wrongQuestion = new WrongQuestion();
        wrongQuestion.setId(12L);
        wrongQuestion.setKnowledgeNodeId(2L);
        wrongQuestion.setQuestion("求极限 lim sin3x/x");
        when(wrongQuestionMapper.selectNodeLinks(1L, 5L)).thenReturn(List.of(wrongQuestion));

        GraphNodesVO result = graphService.listNodes(1L, 5L);

        assertEquals(2, result.total());
        assertEquals(1, section.getWrongCount());
        assertEquals(1, section.getQuestionCount());
        assertEquals(1, section.getMasteryLevel());
        assertEquals(0, section.getAccuracy().compareTo(new java.math.BigDecimal("0.00")));
        assertEquals("第一章 极限", section.getSection());
        assertEquals(1, section.getWrongQuestions().size());
        assertEquals(1, root.getWrongCount());
        assertEquals(1, root.getQuestionCount());
        assertEquals(1, root.getMasteryLevel());
        assertEquals(1, root.getWrongQuestions().size());
    }

    @Test
    void updateMasteryMarksOwnedNodeAsMastered() {
        Courseware courseware = new Courseware();
        courseware.setId(5L);
        courseware.setUserId(1L);
        courseware.setFileName("高数.pdf");
        KnowledgeNode node = new KnowledgeNode();
        node.setId(10L);
        node.setCoursewareId(5L);
        node.setName("第一章 极限");
        node.setParentId(1L);
        when(knowledgeNodeMapper.selectById(10L)).thenReturn(node);
        when(coursewareMapper.selectById(5L)).thenReturn(courseware);

        KnowledgeNodeVO result = graphService.updateMastery(1L, 10L, true);

        assertEquals(2, result.getMasteryLevel());
        assertEquals(0, result.getAccuracy().compareTo(new BigDecimal("100.00")));
        assertEquals("高数.pdf", result.getCoursewareName());
        verify(knowledgeNodeMapper).update(isNull(), any());
    }

    @Test
    void updateMasteryRejectsOtherUsersNode() {
        Courseware courseware = new Courseware();
        courseware.setId(5L);
        courseware.setUserId(2L);
        KnowledgeNode node = new KnowledgeNode();
        node.setId(10L);
        node.setCoursewareId(5L);
        when(knowledgeNodeMapper.selectById(10L)).thenReturn(node);
        when(coursewareMapper.selectById(5L)).thenReturn(courseware);

        BizException exception = assertThrows(
                BizException.class, () -> graphService.updateMastery(1L, 10L, true));

        assertEquals(ErrorCode.NOT_FOUND, exception.getErrorCode());
        verifyNoInteractions(wrongQuestionMapper);
    }

    @Test
    void listNodesKeepsManualMasteredStateWithHistoricalWrongQuestions() {
        Courseware courseware = new Courseware();
        courseware.setId(5L);
        courseware.setUserId(1L);
        when(coursewareMapper.selectById(5L)).thenReturn(courseware);
        KnowledgeNodeVO node = new KnowledgeNodeVO();
        node.setId(2L);
        node.setCoursewareId(5L);
        node.setName("第一章 极限");
        node.setMasteryLevel(2);
        node.setAccuracy(new BigDecimal("100.00"));
        when(knowledgeNodeMapper.selectNodes(1L, 5L)).thenReturn(List.of(node));
        WrongQuestion wrongQuestion = new WrongQuestion();
        wrongQuestion.setId(12L);
        wrongQuestion.setKnowledgeNodeId(2L);
        wrongQuestion.setQuestion("历史错题");
        when(wrongQuestionMapper.selectNodeLinks(1L, 5L)).thenReturn(List.of(wrongQuestion));

        graphService.listNodes(1L, 5L);

        assertEquals(2, node.getMasteryLevel());
        assertEquals(0, node.getAccuracy().compareTo(new BigDecimal("100.00")));
        assertEquals(1, node.getWrongCount());
    }
}
