package com.coursemate.courseware.listener;

import com.coursemate.courseware.event.CoursewareUploadedEvent;
import com.coursemate.courseware.service.CoursewareParseProcessor;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Component;
import org.springframework.transaction.event.TransactionPhase;
import org.springframework.transaction.event.TransactionalEventListener;

/**
 * 监听课件上传事件：事务提交后在单线程解析池中异步调用智能体解析服务。
 */
@Component
public class CoursewareParseListener {

    private final CoursewareParseProcessor parseProcessor;

    public CoursewareParseListener(CoursewareParseProcessor parseProcessor) {
        this.parseProcessor = parseProcessor;
    }

    @Async("parseExecutor")
    @TransactionalEventListener(phase = TransactionPhase.AFTER_COMMIT, fallbackExecution = true)
    public void onCoursewareUploaded(CoursewareUploadedEvent event) {
        parseProcessor.process(event);
    }
}
