package com.coursemate.integration.agent;

import com.coursemate.common.api.ApiResponse;
import com.coursemate.common.security.InternalAccessGuard;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

/**
 * 供智能体服务只读拉取课件索引的内部接口，不向浏览器暴露。
 */
@Tag(name = "内部智能体接口", description = "业务层向智能体提供只读索引快照")
@RestController
@RequestMapping("/api/internal/agent")
public class InternalAgentController {

    private final AgentIndexService agentIndexService;
    private final InternalAccessGuard internalAccessGuard;

    public InternalAgentController(AgentIndexService agentIndexService, InternalAccessGuard internalAccessGuard) {
        this.agentIndexService = agentIndexService;
        this.internalAccessGuard = internalAccessGuard;
    }

    @Operation(summary = "课件索引快照", description = "返回指定用户已解析课件的段落，供智能体重启后重建内存索引。")
    @GetMapping("/courseware-index")
    public ApiResponse<List<AgentIndexCoursewareVO>> coursewareIndex(
            @RequestParam Long userId,
            HttpServletRequest request) {
        internalAccessGuard.requireAllowed(request);
        return ApiResponse.ok(agentIndexService.listUserIndex(userId));
    }
}
