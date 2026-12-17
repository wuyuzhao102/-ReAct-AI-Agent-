package com.coursemate.integration.agent;

import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.client.RestClientResponseException;

/**
 * 智能体服务 HTTP 调用封装，统一把连接失败、超时与异常响应转换为 4001。
 */
@Component
public class AgentClient {

    private static final Logger log = LoggerFactory.getLogger(AgentClient.class);

    private final RestClient restClient;

    public AgentClient(@Qualifier("agentRestClient") RestClient restClient) {
        this.restClient = restClient;
    }

    public AgentChatResponse chat(AgentChatRequest request) {
        return post("/agent/chat", request, AgentChatResponse.class, "对话");
    }

    public AgentParseResponse parse(AgentParseRequest request) {
        return post("/agent/parse", request, AgentParseResponse.class, "解析");
    }

    public AgentRemoveCoursewareResponse removeCourseware(Long coursewareId, Long userId) {
        AgentRemoveCoursewareResponse response;
        try {
            response = restClient.delete()
                    .uri("/agent/courseware/{coursewareId}?userId={userId}", coursewareId, userId)
                    .accept(MediaType.APPLICATION_JSON)
                    .retrieve()
                    .body(AgentRemoveCoursewareResponse.class);
        } catch (RestClientResponseException exception) {
            log.warn("智能体移除索引接口返回异常状态：{}", exception.getStatusCode().value());
            throw new BizException(ErrorCode.AGENT_UNAVAILABLE);
        } catch (ResourceAccessException exception) {
            log.warn("智能体移除索引接口连接失败或超时：{}", exception.getClass().getSimpleName());
            throw new BizException(ErrorCode.AGENT_UNAVAILABLE);
        } catch (RestClientException exception) {
            log.warn("智能体移除索引接口调用失败：{}", exception.getClass().getSimpleName());
            throw new BizException(ErrorCode.AGENT_UNAVAILABLE);
        }
        if (response == null) {
            log.warn("智能体移除索引接口返回空响应");
            throw new BizException(ErrorCode.AGENT_UNAVAILABLE);
        }
        return response;
    }

    private <T> T post(String path, Object request, Class<T> responseType, String actionName) {
        T response;
        try {
            response = restClient.post()
                    .uri(path)
                    .contentType(MediaType.APPLICATION_JSON)
                    .accept(MediaType.APPLICATION_JSON)
                    .body(request)
                    .retrieve()
                    .body(responseType);
        } catch (RestClientResponseException exception) {
            log.warn("智能体{}接口返回异常状态：{}", actionName, exception.getStatusCode().value());
            throw new BizException(ErrorCode.AGENT_UNAVAILABLE);
        } catch (ResourceAccessException exception) {
            log.warn("智能体{}接口连接失败或超时：{}", actionName, exception.getClass().getSimpleName());
            throw new BizException(ErrorCode.AGENT_UNAVAILABLE);
        } catch (RestClientException exception) {
            log.warn("智能体{}接口调用失败：{}", actionName, exception.getClass().getSimpleName());
            throw new BizException(ErrorCode.AGENT_UNAVAILABLE);
        }
        if (response == null) {
            log.warn("智能体{}接口返回空响应", actionName);
            throw new BizException(ErrorCode.AGENT_UNAVAILABLE);
        }
        return response;
    }
}
