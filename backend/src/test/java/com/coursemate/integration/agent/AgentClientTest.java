package com.coursemate.integration.agent;

import com.coursemate.common.exception.BizException;
import com.coursemate.common.exception.ErrorCode;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.content;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withStatus;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

class AgentClientTest {

    private MockRestServiceServer server;
    private AgentClient agentClient;

    @BeforeEach
    void setUp() {
        RestClient.Builder builder = RestClient.builder().baseUrl("http://agent.test");
        server = MockRestServiceServer.bindTo(builder).build();
        agentClient = new AgentClient(builder.build());
    }

    @Test
    void chatSendsCamelCaseContractAndParsesTrace() {
        server.expect(requestTo("http://agent.test/agent/chat"))
                .andExpect(method(HttpMethod.POST))
                .andExpect(content().json("""
                        {
                          "userId":1,
                          "sessionId":"sess-1",
                          "coursewareId":2,
                          "question":"极限怎么复习",
                          "history":[
                            {"role":"user","content":"上一轮问题"},
                            {"role":"assistant","content":"上一轮回答"}
                          ],
                          "answerMode":"courseware"
                        }
                        """, true))
                .andRespond(withSuccess("""
                        {
                          "answer": "## 回答",
                          "trace": [
                            {"step":1,"thought":"先检索","action":"课件检索","observation":"命中原文"}
                          ],
                          "finished": true,
                          "archive": {"title":"极限复习提纲","content":"## 笔记正文"},
                          "answerSource": "courseware_plus_general"
                        }
                        """, MediaType.APPLICATION_JSON));

        AgentChatResponse response = agentClient.chat(new AgentChatRequest(
                1L, "sess-1", 2L, "极限怎么复习",
                java.util.List.of(
                        new AgentHistoryMessage("user", "上一轮问题"),
                        new AgentHistoryMessage("assistant", "上一轮回答")),
                "courseware"));

        assertEquals("## 回答", response.answer());
        assertTrue(response.finished());
        assertEquals(1, response.trace().size());
        assertEquals("课件检索", response.trace().get(0).action());
        assertEquals("极限复习提纲", response.archive().title());
        assertEquals("## 笔记正文", response.archive().content());
        assertEquals("courseware_plus_general", response.answerSource());
        server.verify();
    }

    @Test
    void parseSendsAbsolutePathAndParsesResult() {
        server.expect(requestTo("http://agent.test/agent/parse"))
                .andExpect(method(HttpMethod.POST))
                .andExpect(content().json("""
                        {"coursewareId":10,"userId":1,"filePath":"F:/uploads/1/a.pdf","fileName":"高数.pdf"}
                        """, true))
                .andRespond(withSuccess("""
                        {
                          "coursewareId": 10,
                          "parseStatus": 1,
                          "parseMessage": null,
                          "charCount": 1234,
                          "indexed": true,
                          "finished": true,
                          "sections": ["第一章 极限", "1.1 极限的定义"],
                          "paragraphs": [
                            {"seq": 1, "section": "第一章 极限", "content": "极限的定义"},
                            {"seq": 2, "section": "1.1 极限的定义", "content": "两个重要极限"}
                          ]
                        }
                        """, MediaType.APPLICATION_JSON));

        AgentParseResponse response = agentClient.parse(
                new AgentParseRequest(10L, 1L, "F:/uploads/1/a.pdf", "高数.pdf"));

        assertEquals(10L, response.coursewareId());
        assertEquals(1, response.parseStatus());
        assertEquals(1234, response.charCount());
        assertEquals(2, response.sections().size());
        assertEquals("第一章 极限", response.sections().get(0));
        assertEquals(2, response.paragraphs().size());
        assertEquals("1.1 极限的定义", response.paragraphs().get(1).section());
        assertEquals("两个重要极限", response.paragraphs().get(1).content());
        server.verify();
    }

    @Test
    void removeCoursewareSendsDeleteWithUserQueryParam() {
        server.expect(requestTo("http://agent.test/agent/courseware/10?userId=1"))
                .andExpect(method(HttpMethod.DELETE))
                .andRespond(withSuccess("""
                        {"coursewareId": 10, "removed": true, "finished": true}
                        """, MediaType.APPLICATION_JSON));

        AgentRemoveCoursewareResponse response = agentClient.removeCourseware(10L, 1L);

        assertEquals(10L, response.coursewareId());
        assertTrue(response.removed());
        assertTrue(response.finished());
        server.verify();
    }

    @Test
    void removeCoursewareNonSuccessStatusBecomesAgentUnavailable() {
        server.expect(requestTo("http://agent.test/agent/courseware/10?userId=1"))
                .andExpect(method(HttpMethod.DELETE))
                .andRespond(withStatus(HttpStatus.INTERNAL_SERVER_ERROR));

        BizException exception = assertThrows(BizException.class,
                () -> agentClient.removeCourseware(10L, 1L));

        assertEquals(ErrorCode.AGENT_UNAVAILABLE, exception.getErrorCode());
        server.verify();
    }

    @Test
    void nonSuccessStatusBecomesAgentUnavailable() {
        server.expect(requestTo("http://agent.test/agent/parse"))
                .andRespond(withStatus(HttpStatus.INTERNAL_SERVER_ERROR));

        BizException exception = assertThrows(BizException.class,
                () -> agentClient.parse(new AgentParseRequest(10L, 1L, "F:/uploads/1/a.pdf", "a.pdf")));

        assertEquals(ErrorCode.AGENT_UNAVAILABLE, exception.getErrorCode());
        server.verify();
    }
}
