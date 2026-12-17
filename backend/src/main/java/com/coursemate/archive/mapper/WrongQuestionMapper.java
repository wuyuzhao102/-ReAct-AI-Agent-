package com.coursemate.archive.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.coursemate.archive.entity.WrongQuestion;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

import java.util.List;

/**
 * 错题表访问层。
 */
@Mapper
public interface WrongQuestionMapper extends BaseMapper<WrongQuestion> {

    @Select("""
            <script>
            SELECT id, knowledge_node_id, question
            FROM t_wrong_question
            WHERE user_id = #{userId}
              AND knowledge_node_id IS NOT NULL
              <if test="coursewareId != null">
                AND courseware_id = #{coursewareId}
              </if>
            ORDER BY created_at DESC, id DESC
            </script>
            """)
    List<WrongQuestion> selectNodeLinks(@Param("userId") Long userId,
                                        @Param("coursewareId") Long coursewareId);
}
