package com.coursemate.graph.controller;

import com.coursemate.common.api.ApiResponse;
import com.coursemate.common.context.UserContext;
import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import com.coursemate.graph.dto.MasteryUpdateRequest;
import com.coursemate.graph.service.GraphService;
import com.coursemate.graph.vo.GraphNodesVO;
import com.coursemate.graph.vo.KnowledgeNodeVO;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.security.SecurityRequirement;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/**
 * 知识图谱接口：按课件或当前用户全部课件返回知识点节点。
 */
@Tag(name = "知识图谱", description = "课件知识点节点查询")
@SecurityRequirement(name = "bearerAuth")
@RestController
@RequestMapping("/api/graph")
public class GraphController {

    private final GraphService graphService;

    public GraphController(GraphService graphService) {
        this.graphService = graphService;
    }

    @Operation(summary = "知识点节点列表", description = "校验课件归属后返回知识点节点；coursewareId 省略时返回当前用户全部课件节点。")
    @GetMapping("/nodes")
    public ApiResponse<GraphNodesVO> listNodes(@RequestParam(required = false) Long coursewareId) {
        return ApiResponse.ok(graphService.listNodes(UserContext.requireUserId(), coursewareId));
    }

    @Operation(summary = "更新知识点掌握状态", description = "手动标记知识点为已掌握，或取消已掌握状态。")
    @PutMapping("/nodes/{id}/mastery")
    public ApiResponse<KnowledgeNodeVO> updateMastery(@PathVariable Long id,
                                                      @RequestBody MasteryUpdateRequest request) {
        if (request == null || request.mastered() == null) {
            throw new BizException(ErrorCode.INVALID_PARAM, "请提供 mastered 状态");
        }
        return ApiResponse.ok(graphService.updateMastery(
                UserContext.requireUserId(), id, request.mastered()));
    }
}
