package com.coursemate.courseware.service;

import com.baomidou.mybatisplus.core.MybatisConfiguration;
import com.baomidou.mybatisplus.core.metadata.TableInfoHelper;
import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import com.coursemate.courseware.event.CoursewareUploadedEvent;
import com.coursemate.courseware.mapper.CoursewareMapper;
import com.coursemate.graph.entity.KnowledgeNode;
import com.coursemate.graph.mapper.KnowledgeNodeMapper;
import com.coursemate.integration.agent.AgentClient;
import com.coursemate.integration.agent.AgentParseRequest;
import com.coursemate.integration.agent.AgentParseResponse;
import org.apache.ibatis.builder.MapperBuilderAssistant;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.nio.file.Path;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.isNull;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class CoursewareParseProcessorTest {

    @Mock
    private AgentClient agentClient;

    @Mock
    private FileStorageService fileStorageService;

    @Mock
    private CoursewareMapper coursewareMapper;

    @Mock
    private KnowledgeNodeMapper knowledgeNodeMapper;

    private CoursewareParseProcessor processor;

    @BeforeAll
    static void initTableInfo() {
        MapperBuilderAssistant assistant = new MapperBuilderAssistant(new MybatisConfiguration(), "");
        TableInfoHelper.initTableInfo(assistant, com.coursemate.courseware.entity.Courseware.class);
        TableInfoHelper.initTableInfo(assistant, KnowledgeNode.class);
    }

    @BeforeEach
    void setUp() {
        processor = new CoursewareParseProcessor(
                agentClient, fileStorageService, coursewareMapper, knowledgeNodeMapper);
    }

    @Test
    void successfulParseWritesRootNodeAndUpdatesCourseware() {
        when(fileStorageService.resolveAbsolutePath("1/uuid.pdf"))
                .thenReturn(Path.of("F:/uploads/1/uuid.pdf"));
        when(agentClient.parse(any())).thenReturn(
                new AgentParseResponse(10L, 1, null, 1234, true, true));
        when(knowledgeNodeMapper.selectCount(any())).thenReturn(0L);
        when(coursewareMapper.update(isNull(), any())).thenReturn(1);

        processor.process(new CoursewareUploadedEvent(10L, 1L, "1/uuid.pdf", "高数.pdf", "高等数学"));

        ArgumentCaptor<AgentParseRequest> requestCaptor = ArgumentCaptor.forClass(AgentParseRequest.class);
        verify(agentClient).parse(requestCaptor.capture());
        assertEquals(10L, requestCaptor.getValue().coursewareId());
        assertEquals("F:/uploads/1/uuid.pdf".replace('/', '\\'), requestCaptor.getValue().filePath());

        ArgumentCaptor<KnowledgeNode> nodeCaptor = ArgumentCaptor.forClass(KnowledgeNode.class);
        verify(knowledgeNodeMapper).insert(nodeCaptor.capture());
        KnowledgeNode node = nodeCaptor.getValue();
        assertEquals(10L, node.getCoursewareId());
        assertEquals("高等数学", node.getName());
        assertEquals(0, node.getMasteryLevel());
        verify(coursewareMapper).update(isNull(), any());
    }

    @Test
    void failedParseDoesNotCreateNode() {
        when(fileStorageService.resolveAbsolutePath("1/uuid.pdf"))
                .thenReturn(Path.of("F:/uploads/1/uuid.pdf"));
        when(agentClient.parse(any())).thenReturn(
                new AgentParseResponse(10L, 2, "未提取到文字（疑似扫描件）", 0, false, true));
        when(coursewareMapper.update(isNull(), any())).thenReturn(1);

        processor.process(new CoursewareUploadedEvent(10L, 1L, "1/uuid.pdf", "扫描件.pdf", null));

        verify(knowledgeNodeMapper, never()).insert(any());
        verify(coursewareMapper).update(isNull(), any());
    }

    @Test
    void agentUnavailableIsRecordedAsFailure() {
        when(fileStorageService.resolveAbsolutePath("1/uuid.pdf"))
                .thenReturn(Path.of("F:/uploads/1/uuid.pdf"));
        when(agentClient.parse(any())).thenThrow(new BizException(ErrorCode.AGENT_UNAVAILABLE));
        when(coursewareMapper.update(isNull(), any())).thenReturn(1);

        processor.process(new CoursewareUploadedEvent(10L, 1L, "1/uuid.pdf", "高数.pdf", null));

        verify(knowledgeNodeMapper, never()).insert(any());
        verify(coursewareMapper).update(isNull(), any());
    }

    @Test
    void mismatchedCoursewareIdIsTreatedAsFailure() {
        when(fileStorageService.resolveAbsolutePath("1/uuid.pdf"))
                .thenReturn(Path.of("F:/uploads/1/uuid.pdf"));
        when(agentClient.parse(any())).thenReturn(
                new AgentParseResponse(99L, 1, null, 123, true, true));
        when(coursewareMapper.update(isNull(), any())).thenReturn(1);

        processor.process(new CoursewareUploadedEvent(10L, 1L, "1/uuid.pdf", "高数.pdf", null));

        verify(knowledgeNodeMapper, never()).insert(any());
        verify(coursewareMapper).update(isNull(), any());
    }
}
