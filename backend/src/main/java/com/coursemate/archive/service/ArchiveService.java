package com.coursemate.archive.service;

import com.coursemate.archive.dto.WrongQuestionCreateRequest;
import com.coursemate.archive.vo.NoteVO;
import com.coursemate.archive.vo.SessionVO;
import com.coursemate.archive.vo.WrongQuestionVO;
import com.coursemate.common.api.PageResult;

import java.time.LocalDate;

/**
 * 学习档案业务接口：笔记、历史会话与错题的查询、删除和录入。
 */
public interface ArchiveService {

    PageResult<NoteVO> pageNotes(Long userId, Integer page, Integer size, Long coursewareId,
                                 String keyword, LocalDate startDate, LocalDate endDate);

    NoteVO getNote(Long id, Long userId);

    void deleteNote(Long id, Long userId);

    PageResult<SessionVO> pageSessions(Long userId, Integer page, Integer size, Long coursewareId,
                                       String keyword, LocalDate startDate, LocalDate endDate);

    SessionVO getSession(String id, Long userId);

    PageResult<WrongQuestionVO> pageWrongQuestions(Long userId, Integer page, Integer size, Long coursewareId,
                                                    String keyword, LocalDate startDate, LocalDate endDate);

    WrongQuestionVO createWrongQuestion(Long userId, WrongQuestionCreateRequest request);
}
