package com.coursemate.archive.controller;

import com.coursemate.archive.dto.WrongQuestionCreateRequest;
import com.coursemate.archive.service.ArchiveService;
import com.coursemate.archive.vo.NoteVO;
import com.coursemate.archive.vo.SessionVO;
import com.coursemate.archive.vo.WrongQuestionVO;
import com.coursemate.common.api.ApiResponse;
import com.coursemate.common.api.PageResult;
import com.coursemate.common.context.UserContext;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.security.SecurityRequirement;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.time.LocalDate;

/**
 * 学习档案接口：笔记、历史对话与错题。
 */
@Tag(name = "学习档案", description = "笔记、历史对话与错题查询")
@SecurityRequirement(name = "bearerAuth")
@RestController
@RequestMapping("/api/archive")
public class ArchiveController {

    private final ArchiveService archiveService;

    public ArchiveController(ArchiveService archiveService) {
        this.archiveService = archiveService;
    }

    @Operation(summary = "笔记列表", description = "分页返回本人笔记，支持关键词、课件与时间范围筛选。")
    @GetMapping("/notes")
    public ApiResponse<PageResult<NoteVO>> listNotes(
            @RequestParam(required = false) Integer page,
            @RequestParam(required = false) Integer size,
            @RequestParam(required = false) Long coursewareId,
            @RequestParam(required = false) String keyword,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate startDate,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate endDate) {
        return ApiResponse.ok(archiveService.pageNotes(
                UserContext.requireUserId(), page, size, coursewareId, keyword, startDate, endDate));
    }

    @Operation(summary = "笔记详情", description = "校验归属后返回正文、来源会话与来源课件。")
    @GetMapping("/notes/{id}")
    public ApiResponse<NoteVO> getNote(@PathVariable Long id) {
        return ApiResponse.ok(archiveService.getNote(id, UserContext.requireUserId()));
    }

    @Operation(summary = "删除笔记", description = "逻辑删除本人笔记。")
    @DeleteMapping("/notes/{id}")
    public ApiResponse<Void> deleteNote(@PathVariable Long id) {
        archiveService.deleteNote(id, UserContext.requireUserId());
        return ApiResponse.ok();
    }

    @Operation(summary = "历史对话列表", description = "分页返回本人会话，含首问标题、消息数与课件信息。")
    @GetMapping("/sessions")
    public ApiResponse<PageResult<SessionVO>> listSessions(
            @RequestParam(required = false) Integer page,
            @RequestParam(required = false) Integer size,
            @RequestParam(required = false) Long coursewareId,
            @RequestParam(required = false) String keyword,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate startDate,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate endDate) {
        return ApiResponse.ok(archiveService.pageSessions(
                UserContext.requireUserId(), page, size, coursewareId, keyword, startDate, endDate));
    }

    @Operation(summary = "历史对话详情", description = "按会话主键或 sessionId 查询本人会话，返回完整消息与 trace。")
    @GetMapping("/sessions/{id}")
    public ApiResponse<SessionVO> getSession(@PathVariable String id) {
        return ApiResponse.ok(archiveService.getSession(id, UserContext.requireUserId()));
    }

    @Operation(summary = "错题列表", description = "分页返回本人错题，支持关键词、课件与时间范围筛选。")
    @GetMapping("/wrong-questions")
    public ApiResponse<PageResult<WrongQuestionVO>> listWrongQuestions(
            @RequestParam(required = false) Integer page,
            @RequestParam(required = false) Integer size,
            @RequestParam(required = false) Long coursewareId,
            @RequestParam(required = false) String keyword,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate startDate,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate endDate) {
        return ApiResponse.ok(archiveService.pageWrongQuestions(
                UserContext.requireUserId(), page, size, coursewareId, keyword, startDate, endDate));
    }

    @Operation(summary = "录入错题", description = "手动录入错题，可关联本人课件。")
    @PostMapping("/wrong-questions")
    public ApiResponse<WrongQuestionVO> createWrongQuestion(@Valid @RequestBody WrongQuestionCreateRequest request) {
        return ApiResponse.ok(archiveService.createWrongQuestion(UserContext.requireUserId(), request));
    }
}
