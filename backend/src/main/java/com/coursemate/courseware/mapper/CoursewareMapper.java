package com.coursemate.courseware.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.coursemate.courseware.entity.Courseware;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

import java.util.List;

/**
 * 课件表访问层；逻辑删除由 MyBatis-Plus 的 @TableLogic 统一处理。
 */
@Mapper
public interface CoursewareMapper extends BaseMapper<Courseware> {

    @Select("""
            SELECT id, user_id, file_name, file_path, file_size, course_name,
                   parse_status, parse_message, char_count, created_at, deleted
            FROM t_courseware
            WHERE user_id = #{userId}
              AND deleted = 0
              AND parse_status = 1
            ORDER BY id ASC
            """)
    List<Courseware> selectParsedForIndex(@Param("userId") Long userId);
}
