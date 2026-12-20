package com.coursemate.courseware.service;

import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import com.coursemate.courseware.event.CoursewareUploadedEvent;
import com.coursemate.integration.agent.AgentClient;
import com.coursemate.integration.agent.AgentParseRequest;
import com.coursemate.integration.agent.AgentParseResponse;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

/**
 * 课件解析处理器：调用智能体 /agent/parse，并把成功或失败结果交给事务持久化服务。
 *
 * <p>解析失败与智能体不可用都转成“解析失败 + 可读原因”，不向异步线程抛出未处理异常。</p>
 */
@Service
public class CoursewareParseProcessor {

    private static final Logger log = LoggerFactory.getLogger(CoursewareParseProcessor.class);
    private static final int PARSE_STATUS_SUCCESS = 1;
    private static final int PARSE_STATUS_FAILED = 2;
    private static final int MAX_MESSAGE_LENGTH = 255;
    private static final String DEFAULT_FAILURE_MESSAGE = "课件解析失败，请稍后重试";
    private static final String AGENT_UNAVAILABLE_MESSAGE = "智能体服务暂不可用，课件解析未完成，请稍后重试";

    private final AgentClient agentClient;
    private final FileStorageService fileStorageService;
    private final CoursewareParsePersistenceService persistenceService;

    public CoursewareParseProcessor(AgentClient agentClient,
                                    FileStorageService fileStorageService,
                                    CoursewareParsePersistenceService persistenceService) {
        this.agentClient = agentClient;
        this.fileStorageService = fileStorageService;
        this.persistenceService = persistenceService;
    }

    public void process(CoursewareUploadedEvent event) {
        try {
            String absolutePath = fileStorageService.resolveAbsolutePath(event.filePath()).toString();
            AgentParseResponse response = agentClient.parse(new AgentParseRequest(
                    event.coursewareId(), event.userId(), absolutePath, event.fileName()));

            if (response.coursewareId() != null
                    && !event.coursewareId().equals(response.coursewareId())) {
                applyFailure(event, "解析结果与课件编号不一致");
                return;
            }
            if (Integer.valueOf(PARSE_STATUS_SUCCESS).equals(response.parseStatus())
                    && Boolean.TRUE.equals(response.finished())) {
                boolean updated = persistenceService.applySuccess(event, response);
                if (!updated) {
                    // 用户在解析期间删除课件时，结果直接丢弃；但解析接口可能刚把课件
                    // 写进了智能体内存索引，需要再通知一次清理，避免已删除课件仍能被检索到。
                    log.info("课件 {} 已删除或不存在，忽略本次解析回写并清理智能体索引", event.coursewareId());
                    clearStaleAgentIndex(event);
                }
                return;
            }

            String message = truncate(response.parseMessage(), MAX_MESSAGE_LENGTH);
            applyFailure(event, message == null ? DEFAULT_FAILURE_MESSAGE : message);
        } catch (BizException exception) {
            log.warn("课件 {} 解析调用失败：{}", event.coursewareId(), exception.getErrorCode());
            String message = exception.getErrorCode() == ErrorCode.AGENT_UNAVAILABLE
                    ? AGENT_UNAVAILABLE_MESSAGE
                    : exception.getMessage();
            applyFailure(event, message);
        } catch (RuntimeException exception) {
            log.error("课件 {} 解析过程出现未预期异常", event.coursewareId(), exception);
            applyFailure(event, "保存解析结果失败，请稍后重试");
        }
    }

    private void applyFailure(CoursewareUploadedEvent event, String message) {
        try {
            persistenceService.applyFailure(event, message);
        } catch (RuntimeException exception) {
            log.error("回写课件 {} 解析失败状态时出错", event.coursewareId(), exception);
        }
    }

    private void clearStaleAgentIndex(CoursewareUploadedEvent event) {
        try {
            agentClient.removeCourseware(event.coursewareId(), event.userId());
        } catch (RuntimeException exception) {
            // 课件已经删除，清理索引失败只记录日志，不在异步线程里继续抛异常。
            log.warn("课件 {} 已删除但清理智能体索引失败", event.coursewareId(), exception);
        }
    }

    private static String truncate(String value, int maxLength) {
        if (value == null) {
            return null;
        }
        String trimmed = value.trim();
        if (trimmed.isEmpty()) {
            return null;
        }
        return trimmed.length() <= maxLength ? trimmed : trimmed.substring(0, maxLength);
    }
}
