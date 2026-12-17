package com.coursemate.chat.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.coursemate.chat.entity.Message;
import org.apache.ibatis.annotations.Mapper;

/**
 * 消息表访问层。
 */
@Mapper
public interface MessageMapper extends BaseMapper<Message> {
}
