package com.coursemate.chat.service;

import com.coursemate.chat.dto.ChatRequest;
import com.coursemate.chat.vo.ChatResponseVO;

/**
 * 对话网关业务接口：校验课件归属、调用智能体并保存会话消息。
 */
public interface ChatService {

    ChatResponseVO send(ChatRequest request, Long userId);
}
