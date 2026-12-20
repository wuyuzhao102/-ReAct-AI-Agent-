package com.coursemate.graph.mapper;

import com.baomidou.mybatisplus.core.mapper.BaseMapper;
import com.coursemate.graph.entity.KnowledgeNode;
import com.coursemate.graph.vo.KnowledgeNodeVO;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

import java.util.List;

/**
 * 知识点表访问层。图谱查询按课件所属用户与逻辑删除状态过滤。
 */
@Mapper
public interface KnowledgeNodeMapper extends BaseMapper<KnowledgeNode> {

    @Select("""
            <script>
            SELECT kn.id,
                   kn.courseware_id,
                   cw.file_name AS courseware_name,
                   kn.name,
                   kn.parent_id,
                   kn.mastery_level,
                   kn.accuracy
            FROM t_knowledge_node kn
            JOIN t_courseware cw ON cw.id = kn.courseware_id
            WHERE cw.user_id = #{userId}
              AND cw.deleted = 0
              <if test="coursewareId != null">
                AND kn.courseware_id = #{coursewareId}
              </if>
            ORDER BY kn.courseware_id ASC, kn.parent_id ASC, kn.id ASC
            </script>
            """)
    List<KnowledgeNodeVO> selectNodes(@Param("userId") Long userId,
                                      @Param("coursewareId") Long coursewareId);

    @Select("""
            SELECT id, courseware_id, name, parent_id, mastery_level, accuracy
            FROM t_knowledge_node
            WHERE courseware_id = #{coursewareId}
            ORDER BY parent_id IS NULL DESC, id ASC
            """)
    List<KnowledgeNode> selectByCoursewareId(@Param("coursewareId") Long coursewareId);
}
