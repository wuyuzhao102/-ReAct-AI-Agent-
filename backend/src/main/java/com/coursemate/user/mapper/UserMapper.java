package com.coursemate.user.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.coursemate.user.entity.User;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

/**
 * 用户表访问层。按用户名查重时连同逻辑删除记录一起读取，避免唯一索引冲突。
 */
@Mapper
public interface UserMapper extends BaseMapper<User> {

    @Select("""
            SELECT id, username, password_hash, display_name, created_at, deleted
            FROM t_user
            WHERE username = #{username}
            LIMIT 1
            """)
    User selectByUsername(@Param("username") String username);
}
