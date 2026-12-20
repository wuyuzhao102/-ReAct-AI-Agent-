package com.coursemate.chat.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.coursemate.chat.entity.Message;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

import java.util.List;

/**
 * 消息表访问层。
 */
@Mapper
public interface MessageMapper extends BaseMapper<Message> {

    /**
     * 按时间倒序读取会话最近的消息，调用方再按时间正序还原后传给智能体。
     */
    @Select("""
            SELECT id, conversation_id, role, content, trace_json, created_at
            FROM t_message
            WHERE conversation_id = #{conversationId}
            ORDER BY created_at DESC, id DESC
            LIMIT #{limit}
            """)
    List<Message> selectRecentByConversationId(@Param("conversationId") Long conversationId,
                                               @Param("limit") int limit);
}
