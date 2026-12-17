package com.coursemate.courseware.controller;

import com.coursemate.common.api.ApiResponse;
import com.coursemate.common.api.PageResult;
import com.coursemate.common.context.UserContext;
import com.coursemate.courseware.service.CoursewareService;
import com.coursemate.courseware.vo.CoursewareDownload;
import com.coursemate.courseware.vo.CoursewareVO;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.security.SecurityRequirement;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.core.io.Resource;
import org.springframework.http.ContentDisposition;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;

import java.nio.charset.StandardCharsets;

/**
 * 课件管理接口：上传、列表、详情、删除与原件下载。用户身份一律取自 JWT 上下文。
 */
@Tag(name = "课件管理", description = "课件上传、列表、详情、删除与原件下载")
@SecurityRequirement(name = "bearerAuth")
@RestController
@RequestMapping("/api/courseware")
public class CoursewareController {

    private final CoursewareService coursewareService;

    public CoursewareController(CoursewareService coursewareService) {
        this.coursewareService = coursewareService;
    }

    @Operation(summary = "上传课件", description = "校验扩展名（.pdf/.doc/.docx）、大小（≤10MB）与非空后落盘并记录元数据，初始状态为解析中。")
    @PostMapping(value = "/upload", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public ApiResponse<CoursewareVO> upload(
            @RequestParam("file") MultipartFile file,
            @RequestParam(value = "courseName", required = false) String courseName) {
        return ApiResponse.ok(coursewareService.upload(file, courseName, UserContext.requireUserId()));
    }

    @Operation(summary = "课件列表", description = "按当前用户分页查询，按上传时间倒序，可按课程名、解析状态与文件名筛选。")
    @GetMapping("/list")
    public ApiResponse<PageResult<CoursewareVO>> list(
            @RequestParam(required = false) Integer page,
            @RequestParam(required = false) Integer size,
            @RequestParam(required = false) String courseName,
            @RequestParam(required = false) Integer parseStatus,
            @RequestParam(required = false) String keyword) {
        return ApiResponse.ok(coursewareService.list(
                UserContext.requireUserId(), page, size, courseName, parseStatus, keyword));
    }

    @Operation(summary = "课件详情", description = "校验归属后返回课件元数据与解析状态。")
    @GetMapping("/{id}")
    public ApiResponse<CoursewareVO> detail(@PathVariable Long id) {
        return ApiResponse.ok(coursewareService.getDetail(id, UserContext.requireUserId()));
    }

    @Operation(summary = "删除课件", description = "逻辑删除本人课件，删除后不再出现在列表与检索中。")
    @DeleteMapping("/{id}")
    public ApiResponse<Void> delete(@PathVariable Long id) {
        coursewareService.delete(id, UserContext.requireUserId());
        return ApiResponse.ok();
    }

    @Operation(summary = "下载课件原件", description = "校验归属后以附件形式返回本人上传的课件原件。")
    @GetMapping("/{id}/download")
    public ResponseEntity<Resource> download(@PathVariable Long id) {
        CoursewareDownload download = coursewareService.download(id, UserContext.requireUserId());
        ContentDisposition disposition = ContentDisposition.attachment()
                .filename(download.fileName(), StandardCharsets.UTF_8)
                .build();
        return ResponseEntity.ok()
                .header(HttpHeaders.CONTENT_DISPOSITION, disposition.toString())
                .contentType(MediaType.APPLICATION_OCTET_STREAM)
                .body(download.resource());
    }
}
