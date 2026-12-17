package com.coursemate.archive.mapper;

import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.coursemate.archive.vo.NoteVO;
import com.coursemate.archive.vo.SessionVO;
import com.coursemate.archive.vo.WrongQuestionVO;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

import java.time.LocalDateTime;

/**
 * 学习档案复合查询：笔记/会话/错题与课件、会话做必要关联，所有 SQL 均带 userId 条件。
 */
@Mapper
public interface ArchiveQueryMapper {

    @Select("""
            <script>
            SELECT n.id, n.title, n.conversation_id, n.created_at,
                   c.courseware_id, cw.file_name AS courseware_name
            FROM t_note n
            LEFT JOIN t_conversation c ON c.id = n.conversation_id
            LEFT JOIN t_courseware cw ON cw.id = c.courseware_id
            WHERE n.user_id = #{userId}
              AND n.deleted = 0
              <if test="coursewareId != null">
                AND c.courseware_id = #{coursewareId}
              </if>
              <if test="keyword != null and keyword != ''">
                AND (n.title LIKE CONCAT('%', #{keyword}, '%')
                     OR n.content LIKE CONCAT('%', #{keyword}, '%'))
              </if>
              <if test="startTime != null">
                AND n.created_at &gt;= #{startTime}
              </if>
              <if test="endTime != null">
                AND n.created_at &lt; #{endTime}
              </if>
            ORDER BY n.created_at DESC, n.id DESC
            </script>
            """)
    Page<NoteVO> selectNotePage(Page<NoteVO> page,
                                @Param("userId") Long userId,
                                @Param("coursewareId") Long coursewareId,
                                @Param("keyword") String keyword,
                                @Param("startTime") LocalDateTime startTime,
                                @Param("endTime") LocalDateTime endTime);

    @Select("""
            SELECT n.id, n.title, n.content, n.conversation_id, n.created_at,
                   c.courseware_id, cw.file_name AS courseware_name
            FROM t_note n
            LEFT JOIN t_conversation c ON c.id = n.conversation_id
            LEFT JOIN t_courseware cw ON cw.id = c.courseware_id
            WHERE n.id = #{id}
              AND n.user_id = #{userId}
              AND n.deleted = 0
            LIMIT 1
            """)
    NoteVO selectNoteDetail(@Param("id") Long id, @Param("userId") Long userId);

    @Select("""
            <script>
            SELECT c.id, c.session_id, c.title, c.courseware_id, c.created_at,
                   cw.file_name AS courseware_name, cw.course_name AS course_name,
                   (SELECT COUNT(*) FROM t_message m WHERE m.conversation_id = c.id) AS message_count
            FROM t_conversation c
            LEFT JOIN t_courseware cw ON cw.id = c.courseware_id
            WHERE c.user_id = #{userId}
              <if test="coursewareId != null">
                AND c.courseware_id = #{coursewareId}
              </if>
              <if test="keyword != null and keyword != ''">
                AND (c.title LIKE CONCAT('%', #{keyword}, '%')
                     OR cw.file_name LIKE CONCAT('%', #{keyword}, '%'))
              </if>
              <if test="startTime != null">
                AND c.created_at &gt;= #{startTime}
              </if>
              <if test="endTime != null">
                AND c.created_at &lt; #{endTime}
              </if>
            ORDER BY c.created_at DESC, c.id DESC
            </script>
            """)
    Page<SessionVO> selectSessionPage(Page<SessionVO> page,
                                      @Param("userId") Long userId,
                                      @Param("coursewareId") Long coursewareId,
                                      @Param("keyword") String keyword,
                                      @Param("startTime") LocalDateTime startTime,
                                      @Param("endTime") LocalDateTime endTime);

    @Select("""
            SELECT c.id, c.session_id, c.title, c.courseware_id, c.created_at,
                   cw.file_name AS courseware_name, cw.course_name AS course_name,
                   (SELECT COUNT(*) FROM t_message m WHERE m.conversation_id = c.id) AS message_count
            FROM t_conversation c
            LEFT JOIN t_courseware cw ON cw.id = c.courseware_id
            WHERE c.id = #{id}
              AND c.user_id = #{userId}
            LIMIT 1
            """)
    SessionVO selectSessionDetailById(@Param("id") Long id, @Param("userId") Long userId);

    @Select("""
            SELECT c.id, c.session_id, c.title, c.courseware_id, c.created_at,
                   cw.file_name AS courseware_name, cw.course_name AS course_name,
                   (SELECT COUNT(*) FROM t_message m WHERE m.conversation_id = c.id) AS message_count
            FROM t_conversation c
            LEFT JOIN t_courseware cw ON cw.id = c.courseware_id
            WHERE c.session_id = #{sessionId}
              AND c.user_id = #{userId}
            LIMIT 1
            """)
    SessionVO selectSessionDetailBySessionId(@Param("sessionId") String sessionId,
                                             @Param("userId") Long userId);

    @Select("""
            <script>
            SELECT w.id, w.courseware_id, w.knowledge_node_id, w.question, w.answer, w.analysis, w.created_at,
                   cw.file_name AS courseware_name,
                   kn.name AS knowledge_node_name
            FROM t_wrong_question w
            LEFT JOIN t_courseware cw ON cw.id = w.courseware_id
            LEFT JOIN t_knowledge_node kn ON kn.id = w.knowledge_node_id
            WHERE w.user_id = #{userId}
              <if test="coursewareId != null">
                AND w.courseware_id = #{coursewareId}
              </if>
              <if test="keyword != null and keyword != ''">
                AND (w.question LIKE CONCAT('%', #{keyword}, '%')
                     OR w.answer LIKE CONCAT('%', #{keyword}, '%')
                     OR w.analysis LIKE CONCAT('%', #{keyword}, '%'))
              </if>
              <if test="startTime != null">
                AND w.created_at &gt;= #{startTime}
              </if>
              <if test="endTime != null">
                AND w.created_at &lt; #{endTime}
              </if>
            ORDER BY w.created_at DESC, w.id DESC
            </script>
            """)
    Page<WrongQuestionVO> selectWrongQuestionPage(Page<WrongQuestionVO> page,
                                                  @Param("userId") Long userId,
                                                  @Param("coursewareId") Long coursewareId,
                                                  @Param("keyword") String keyword,
                                                  @Param("startTime") LocalDateTime startTime,
                                                  @Param("endTime") LocalDateTime endTime);
}
