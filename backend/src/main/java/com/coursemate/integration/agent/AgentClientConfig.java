package com.coursemate.integration.agent;

import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.web.client.RestClient;

/**
 * 智能体 HTTP 客户端配置。连接超时固定为 5 秒，读取超时取 app.agent.timeout-seconds。
 */
@Configuration
@EnableConfigurationProperties(AgentProperties.class)
public class AgentClientConfig {

    private static final int CONNECT_TIMEOUT_MILLIS = 5000;

    @Bean
    public RestClient agentRestClient(AgentProperties properties) {
        SimpleClientHttpRequestFactory requestFactory = new SimpleClientHttpRequestFactory();
        requestFactory.setConnectTimeout(CONNECT_TIMEOUT_MILLIS);
        requestFactory.setReadTimeout(properties.timeoutSeconds() * 1000);
        return RestClient.builder()
                .baseUrl(properties.baseUrl())
                .requestFactory(requestFactory)
                .build();
    }
}
