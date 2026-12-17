package com.coursemate.graph.service.impl;

import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import com.coursemate.courseware.entity.Courseware;
import com.coursemate.courseware.mapper.CoursewareMapper;
import com.coursemate.graph.mapper.KnowledgeNodeMapper;
import com.coursemate.graph.vo.GraphNodesVO;
import com.coursemate.graph.vo.KnowledgeNodeVO;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class GraphServiceImplTest {

    @Mock
    private KnowledgeNodeMapper knowledgeNodeMapper;

    @Mock
    private CoursewareMapper coursewareMapper;

    private GraphServiceImpl graphService;

    @BeforeEach
    void setUp() {
        graphService = new GraphServiceImpl(knowledgeNodeMapper, coursewareMapper);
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
        when(knowledgeNodeMapper.selectNodes(1L, 5L)).thenReturn(List.of(node));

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
        verifyNoInteractions(knowledgeNodeMapper);
    }
}
