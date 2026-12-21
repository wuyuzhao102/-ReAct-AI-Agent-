package com.coursemate.archive.service.impl;

import com.baomidou.mybatisplus.core.MybatisConfiguration;
import com.baomidou.mybatisplus.core.metadata.TableInfoHelper;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.coursemate.archive.dto.WrongQuestionCreateRequest;
import com.coursemate.archive.entity.Note;
import com.coursemate.archive.entity.WrongQuestion;
import com.coursemate.archive.mapper.ArchiveQueryMapper;
import com.coursemate.archive.mapper.NoteMapper;
import com.coursemate.archive.mapper.WrongQuestionMapper;
import com.coursemate.archive.vo.MessageVO;
import com.coursemate.archive.vo.NoteVO;
import com.coursemate.archive.vo.SessionVO;
import com.coursemate.archive.vo.WrongQuestionVO;
import com.coursemate.chat.entity.Message;
import com.coursemate.chat.mapper.MessageMapper;
import com.coursemate.common.api.PageResult;
import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import com.coursemate.courseware.entity.Courseware;
import com.coursemate.courseware.mapper.CoursewareMapper;
import com.coursemate.graph.entity.KnowledgeNode;
import com.coursemate.graph.mapper.KnowledgeNodeMapper;
import com.coursemate.integration.agent.AgentTraceStep;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.apache.ibatis.builder.MapperBuilderAssistant;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.ArgumentMatchers.isNull;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class ArchiveServiceImplTest {

    @Mock
    private ArchiveQueryMapper archiveQueryMapper;

    @Mock
    private NoteMapper noteMapper;

    @Mock
    private WrongQuestionMapper wrongQuestionMapper;

    @Mock
    private MessageMapper messageMapper;

    @Mock
    private CoursewareMapper coursewareMapper;

    @Mock
    private KnowledgeNodeMapper knowledgeNodeMapper;

    private ArchiveServiceImpl archiveService;

    @BeforeAll
    static void initTableInfo() {
        MapperBuilderAssistant assistant = new MapperBuilderAssistant(new MybatisConfiguration(), "");
        TableInfoHelper.initTableInfo(assistant, Note.class);
        TableInfoHelper.initTableInfo(assistant, Message.class);
    }

    @BeforeEach
    void setUp() {
        archiveService = new ArchiveServiceImpl(
                archiveQueryMapper, noteMapper, wrongQuestionMapper, messageMapper,
                coursewareMapper, knowledgeNodeMapper, new ObjectMapper());
    }

    @Test
    void pageNotesNormalizesPageAndEnrichesSources() {
        when(archiveQueryMapper.selectNotePage(any(), eq(1L), isNull(), isNull(), isNull(), isNull()))
                .thenAnswer(invocation -> {
                    Page<NoteVO> page = invocation.getArgument(0);
                    NoteVO note = new NoteVO();
                    note.setId(5L);
                    note.setTitle("极限笔记");
                    note.setCoursewareName("高数.pdf");
                    page.setRecords(List.of(note));
                    page.setTotal(1);
                    return page;
                });

        PageResult<NoteVO> result = archiveService.pageNotes(1L, 0, 999, null, null, null, null);

        assertEquals(1, result.page());
        assertEquals(100, result.size());
        assertEquals(1, result.total());
        assertEquals("极限笔记", result.list().get(0).getTitle());
        assertEquals(List.of("高数.pdf"), result.list().get(0).getSources());
    }

    @Test
    void pageNotesRejectsReversedDateRange() {
        LocalDate start = LocalDate.of(2026, 2, 1);
        LocalDate end = LocalDate.of(2026, 1, 31);

        BizException exception = assertThrows(BizException.class,
                () -> archiveService.pageNotes(1L, 1, 10, null, null, start, end));

        assertEquals(ErrorCode.INVALID_PARAM, exception.getErrorCode());
        verifyNoInteractions(archiveQueryMapper);
    }

    @Test
    void getNoteReturnsNotFoundForOtherUserOrMissingRow() {
        when(archiveQueryMapper.selectNoteDetail(5L, 1L)).thenReturn(null);

        BizException exception = assertThrows(BizException.class, () -> archiveService.getNote(5L, 1L));

        assertEquals(ErrorCode.NOT_FOUND, exception.getErrorCode());
        assertEquals("笔记不存在或无权访问", exception.getMessage());
    }

    @Test
    void deleteNoteLogicDeletesOwnedNote() {
        when(noteMapper.delete(any())).thenReturn(1);

        archiveService.deleteNote(5L, 1L);

        verify(noteMapper).delete(any());
    }

    @Test
    void deleteNoteRejectsOtherUserOrMissingRow() {
        when(noteMapper.delete(any())).thenReturn(0);

        BizException exception = assertThrows(BizException.class, () -> archiveService.deleteNote(5L, 1L));

        assertEquals(ErrorCode.NOT_FOUND, exception.getErrorCode());
    }

    @Test
    void getSessionBySessionIdReturnsMessagesWithParsedTrace() throws Exception {
        SessionVO session = session(128L, "sess-1");
        when(archiveQueryMapper.selectSessionDetailBySessionId("sess-1", 1L)).thenReturn(session);
        String traceJson = new ObjectMapper().writeValueAsString(
                List.of(new AgentTraceStep(1, "先检索", "课件检索", "命中原文"),
                        new AgentTraceStep(2, "补充通用知识", null, null, "general_knowledge")));
        Message message = new Message();
        message.setId(10L);
        message.setRole("assistant");
        message.setContent("回答");
        message.setTraceJson(traceJson);
        message.setCreatedAt(LocalDateTime.of(2026, 1, 1, 10, 0));
        when(messageMapper.selectList(any())).thenReturn(List.of(message));

        SessionVO result = archiveService.getSession("sess-1", 1L);

        assertEquals(128L, result.getId());
        assertEquals(1, result.getMessages().size());
        MessageVO messageVO = result.getMessages().get(0);
        assertEquals("assistant", messageVO.role());
        assertEquals("课件检索", messageVO.trace().get(0).action());
        assertEquals("general_knowledge", messageVO.answerSource());
    }

    @Test
    void getSessionByNumericIdFallsBackToPrimaryKey() {
        SessionVO session = session(128L, "sess-1");
        when(archiveQueryMapper.selectSessionDetailBySessionId("128", 1L)).thenReturn(null);
        when(archiveQueryMapper.selectSessionDetailById(128L, 1L)).thenReturn(session);
        when(messageMapper.selectList(any())).thenReturn(List.of());

        SessionVO result = archiveService.getSession("128", 1L);

        assertEquals(128L, result.getId());
        assertTrue(result.getMessages().isEmpty());
    }

    @Test
    void getSessionReturnsNotFoundForOtherUser() {
        when(archiveQueryMapper.selectSessionDetailBySessionId("sess-x", 1L)).thenReturn(null);

        BizException exception = assertThrows(BizException.class, () -> archiveService.getSession("sess-x", 1L));

        assertEquals(ErrorCode.NOT_FOUND, exception.getErrorCode());
        assertEquals("会话不存在或无权访问", exception.getMessage());
    }

    @Test
    void createWrongQuestionPersistsOwnedCoursewareReference() {
        Courseware courseware = new Courseware();
        courseware.setId(5L);
        courseware.setUserId(1L);
        courseware.setFileName("高数.pdf");
        when(coursewareMapper.selectById(5L)).thenReturn(courseware);
        KnowledgeNode root = node(100L, 5L, null, "高数.pdf");
        KnowledgeNode section = node(101L, 5L, 100L, "第一章 极限");
        when(knowledgeNodeMapper.selectByCoursewareId(5L)).thenReturn(List.of(root, section));
        when(wrongQuestionMapper.insert(any())).thenAnswer(invocation -> {
            WrongQuestion question = invocation.getArgument(0);
            question.setId(33L);
            return 1;
        });

        WrongQuestionVO result = archiveService.createWrongQuestion(1L,
                new WrongQuestionCreateRequest(5L, "  求极限  ", "  3  ", "  ", null));

        assertEquals(33L, result.getId());
        assertEquals("高数.pdf", result.getCoursewareName());
        assertEquals(101L, result.getKnowledgeNodeId());
        assertEquals("第一章 极限", result.getKnowledgeNodeName());
        assertEquals("求极限", result.getQuestion());
        assertEquals("3", result.getAnswer());
        assertEquals(null, result.getAnalysis());
        ArgumentCaptor<WrongQuestion> captor = ArgumentCaptor.forClass(WrongQuestion.class);
        verify(wrongQuestionMapper).insert(captor.capture());
        assertEquals(1L, captor.getValue().getUserId());
        assertEquals(5L, captor.getValue().getCoursewareId());
        assertEquals(101L, captor.getValue().getKnowledgeNodeId());

        ArgumentCaptor<KnowledgeNode> updatedCaptor = ArgumentCaptor.forClass(KnowledgeNode.class);
        verify(knowledgeNodeMapper, org.mockito.Mockito.times(2)).updateById(updatedCaptor.capture());
        assertTrue(updatedCaptor.getAllValues().stream().allMatch(node -> node.getMasteryLevel() == 1));
        assertTrue(updatedCaptor.getAllValues().stream()
                .allMatch(node -> node.getAccuracy().compareTo(new java.math.BigDecimal("0.00")) == 0));
    }

    @Test
    void createWrongQuestionUsesExplicitKnowledgeNodeAndDerivesCourseware() {
        Courseware courseware = new Courseware();
        courseware.setId(5L);
        courseware.setUserId(1L);
        courseware.setFileName("高数.pdf");
        KnowledgeNode root = node(100L, 5L, null, "高数.pdf");
        KnowledgeNode section = node(102L, 5L, 100L, "洛必达法则");
        when(knowledgeNodeMapper.selectById(102L)).thenReturn(section);
        when(coursewareMapper.selectById(5L)).thenReturn(courseware);
        when(knowledgeNodeMapper.selectByCoursewareId(5L)).thenReturn(List.of(root, section));
        when(wrongQuestionMapper.insert(any())).thenAnswer(invocation -> {
            WrongQuestion question = invocation.getArgument(0);
            question.setId(34L);
            return 1;
        });

        WrongQuestionVO result = archiveService.createWrongQuestion(1L,
                new WrongQuestionCreateRequest(null, "题目", null, null, 102L));

        assertEquals(5L, result.getCoursewareId());
        assertEquals(102L, result.getKnowledgeNodeId());
        assertEquals("高数.pdf", result.getCoursewareName());
    }

    @Test
    void createWrongQuestionRejectsOtherUsersCourseware() {
        Courseware courseware = new Courseware();
        courseware.setId(5L);
        courseware.setUserId(2L);
        when(coursewareMapper.selectById(5L)).thenReturn(courseware);

        BizException exception = assertThrows(BizException.class,
                () -> archiveService.createWrongQuestion(1L,
                        new WrongQuestionCreateRequest(5L, "题目", null, null, null)));

        assertEquals(ErrorCode.NOT_FOUND, exception.getErrorCode());
        verifyNoInteractions(wrongQuestionMapper);
    }

    private static KnowledgeNode node(Long id, Long coursewareId, Long parentId, String name) {
        KnowledgeNode node = new KnowledgeNode();
        node.setId(id);
        node.setCoursewareId(coursewareId);
        node.setParentId(parentId);
        node.setName(name);
        node.setMasteryLevel(0);
        return node;
    }

    private static SessionVO session(Long id, String sessionId) {
        SessionVO session = new SessionVO();
        session.setId(id);
        session.setSessionId(sessionId);
        session.setTitle("历史会话");
        return session;
    }
}
