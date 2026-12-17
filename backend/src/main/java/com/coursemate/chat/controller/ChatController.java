package com.coursemate.chat.controller;

import com.coursemate.chat.dto.ChatRequest;
import com.coursemate.chat.service.ChatService;
import com.coursemate.chat.vo.ChatResponseVO;
import com.coursemate.common.api.ApiResponse;
import com.coursemate.common.context.UserContext;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.security.SecurityRequirement;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * 对话网关接口，业务层唯一的智能体调用出口。
 */
@Tag(name = "智能对话", description = "转发智能体 /agent/chat 并保存会话与消息")
@SecurityRequirement(name = "bearerAuth")
@RestController
@RequestMapping("/api/chat")
public class ChatController {

    private final ChatService chatService;

    public ChatController(ChatService chatService) {
        this.chatService = chatService;
    }

    @Operation(summary = "发送消息", description = "校验身份与课件归属后转发智能体，返回回答、思考轨迹和会话信息。")
    @PostMapping("/send")
    public ApiResponse<ChatResponseVO> send(@Valid @RequestBody ChatRequest request) {
        return ApiResponse.ok(chatService.send(request, UserContext.requireUserId()));
    }
}
