package com.coursemate.integration.agent;

import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import com.coursemate.courseware.entity.Courseware;
import com.coursemate.courseware.entity.CoursewareText;
import com.coursemate.courseware.mapper.CoursewareMapper;
import com.coursemate.courseware.mapper.CoursewareTextMapper;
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
class AgentIndexServiceTest {

    @Mock
    private CoursewareMapper coursewareMapper;

    @Mock
    private CoursewareTextMapper coursewareTextMapper;

    private AgentIndexService service;

    @BeforeEach
    void setUp() {
        service = new AgentIndexService(coursewareMapper, coursewareTextMapper);
    }

    @Test
    void listUserIndexGroupsParagraphsByCourseware() {
        Courseware first = courseware(10L, 1L, "高数.pdf");
        Courseware second = courseware(11L, 1L, "线代.pdf");
        when(coursewareMapper.selectParsedForIndex(1L)).thenReturn(List.of(first, second));
        when(coursewareTextMapper.selectByCoursewareIds(List.of(10L, 11L))).thenReturn(List.of(
                text(10L, 1, "第一章 极限", "极限的定义"),
                text(10L, 2, "1.1 极限", "两个重要极限"),
                text(11L, 1, "第一章 行列式", "行列式的定义")
        ));

        List<AgentIndexCoursewareVO> result = service.listUserIndex(1L);

        assertEquals(2, result.size());
        assertEquals(10L, result.get(0).coursewareId());
        assertEquals("高数.pdf", result.get(0).fileName());
        assertEquals(2, result.get(0).paragraphs().size());
        assertEquals("极限的定义", result.get(0).paragraphs().get(0).content());
        assertEquals("1.1 极限", result.get(0).paragraphs().get(1).section());
        assertEquals(1, result.get(1).paragraphs().size());
    }

    @Test
    void listUserIndexReturnsEmptyWithoutParsedCourseware() {
        when(coursewareMapper.selectParsedForIndex(2L)).thenReturn(List.of());

        List<AgentIndexCoursewareVO> result = service.listUserIndex(2L);

        assertEquals(List.of(), result);
        verifyNoInteractions(coursewareTextMapper);
    }

    @Test
    void listUserIndexRejectsInvalidUserId() {
        BizException exception = assertThrows(BizException.class, () -> service.listUserIndex(0L));

        assertEquals(ErrorCode.INVALID_PARAM, exception.getErrorCode());
        verifyNoInteractions(coursewareMapper, coursewareTextMapper);
    }

    private static Courseware courseware(Long id, Long userId, String fileName) {
        Courseware courseware = new Courseware();
        courseware.setId(id);
        courseware.setUserId(userId);
        courseware.setFileName(fileName);
        return courseware;
    }

    private static CoursewareText text(Long coursewareId, int seq, String section, String content) {
        CoursewareText text = new CoursewareText();
        text.setCoursewareId(coursewareId);
        text.setSeq(seq);
        text.setSection(section);
        text.setContent(content);
        return text;
    }
}
