package com.coursemate.integration.agent;

import com.coursemate.common.constant.CommonConstants;
import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * 智能体服务连接配置，地址与超时均可通过环境变量覆盖。
 */
@ConfigurationProperties(prefix = "app.agent")
public record AgentProperties(String baseUrl, Integer timeoutSeconds) {

    public AgentProperties {
        if (baseUrl == null || baseUrl.isBlank()) {
            baseUrl = "http://localhost:8000";
        }
        if (timeoutSeconds == null) {
            timeoutSeconds = CommonConstants.AGENT_TIMEOUT_SECONDS;
        }
        if (timeoutSeconds <= 0) {
            throw new IllegalArgumentException("app.agent.timeout-seconds 必须为正数");
        }
    }
}
