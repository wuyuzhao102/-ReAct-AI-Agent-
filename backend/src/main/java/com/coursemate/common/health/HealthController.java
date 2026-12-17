package com.coursemate.common.health;

import com.coursemate.common.api.ApiResponse;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * 业务服务健康检查，供部署与前后端联调时确认进程存活。
 */
@Tag(name = "基础信息", description = "服务健康检查")
@RestController
@RequestMapping("/api")
public class HealthController {

    private final String version;

    public HealthController(@Value("${app.version:0.1.0}") String version) {
        this.version = version;
    }

    @Operation(summary = "健康检查", description = "返回服务状态、服务标识与版本。")
    @GetMapping("/health")
    public ApiResponse<HealthInfo> health() {
        return ApiResponse.ok(new HealthInfo("ok", "coursemate-backend", version));
    }
}
