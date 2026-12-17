package com.coursemate.courseware.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.coursemate.courseware.entity.CoursewareText;
import org.apache.ibatis.annotations.Delete;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

/**
 * 课件文本表访问层。
 */
@Mapper
public interface CoursewareTextMapper extends BaseMapper<CoursewareText> {

    @Delete("DELETE FROM t_courseware_text WHERE courseware_id = #{coursewareId}")
    int deleteByCoursewareId(@Param("coursewareId") Long coursewareId);
}
