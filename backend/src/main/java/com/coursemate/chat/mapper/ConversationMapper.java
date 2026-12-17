package com.coursemate.chat.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.coursemate.chat.entity.Conversation;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

/**
 * 会话表访问层。
 */
@Mapper
public interface ConversationMapper extends BaseMapper<Conversation> {

    @Select("""
            SELECT id, session_id, user_id, courseware_id, title, created_at
            FROM t_conversation
            WHERE session_id = #{sessionId}
            LIMIT 1
            """)
    Conversation selectBySessionId(@Param("sessionId") String sessionId);
}
