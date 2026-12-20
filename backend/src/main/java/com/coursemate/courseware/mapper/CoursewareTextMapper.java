package com.coursemate.courseware.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.coursemate.courseware.entity.CoursewareText;
import org.apache.ibatis.annotations.Delete;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

import java.util.List;

/**
 * 课件文本表访问层。
 */
@Mapper
public interface CoursewareTextMapper extends BaseMapper<CoursewareText> {

    @Delete("DELETE FROM t_courseware_text WHERE courseware_id = #{coursewareId}")
    int deleteByCoursewareId(@Param("coursewareId") Long coursewareId);

    @Select("""
            <script>
            SELECT id, courseware_id, seq, section, content
            FROM t_courseware_text
            WHERE courseware_id IN
            <foreach collection="coursewareIds" item="coursewareId" open="(" separator="," close=")">
              #{coursewareId}
            </foreach>
            ORDER BY courseware_id ASC, seq ASC, id ASC
            </script>
            """)
    List<CoursewareText> selectByCoursewareIds(@Param("coursewareIds") List<Long> coursewareIds);
}
