package com.coursemate.config;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

/**
 * 启动时补齐旧版数据库缺失的字段（幂等）。
 *
 * 背景：部分成员本地库是早期 schema.sql 建的，后来新增了 t_wrong_question.knowledge_node_id，
 * 没执行 migration_knowledge_graph.sql 时，知识图谱查询会抛 Unknown column，
 * 前端只看到“服务暂时不可用”。这里在启动时检查系统库并按需 ALTER，避免手工迁移漏掉。
 */
@Component
public class SchemaMigrationRunner implements ApplicationRunner {

    private static final Logger log = LoggerFactory.getLogger(SchemaMigrationRunner.class);

    private static final String TABLE_EXISTS_SQL = """
            SELECT COUNT(*) FROM information_schema.TABLES
            WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't_wrong_question'
            """;

    private static final String COLUMN_EXISTS_SQL = """
            SELECT COUNT(*) FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 't_wrong_question'
              AND COLUMN_NAME = 'knowledge_node_id'
            """;

    private static final String ADD_KNOWLEDGE_NODE_COLUMN_SQL = """
            ALTER TABLE t_wrong_question
                ADD COLUMN knowledge_node_id BIGINT DEFAULT NULL COMMENT '关联知识点ID' AFTER courseware_id,
                ADD KEY idx_wrong_knowledge_node (knowledge_node_id),
                ADD CONSTRAINT fk_wq_knowledge_node FOREIGN KEY (knowledge_node_id)
                    REFERENCES t_knowledge_node (id)
            """;

    private final JdbcTemplate jdbcTemplate;

    public SchemaMigrationRunner(JdbcTemplate jdbcTemplate) {
        this.jdbcTemplate = jdbcTemplate;
    }

    @Override
    public void run(ApplicationArguments args) {
        try {
            // 全新库由 schema.sql 建表时已带该列；表都不存在时说明还没建库，交给后续接口报错
            if (count(TABLE_EXISTS_SQL) == 0) {
                return;
            }
            if (count(COLUMN_EXISTS_SQL) > 0) {
                return;
            }
            jdbcTemplate.execute(ADD_KNOWLEDGE_NODE_COLUMN_SQL);
            log.info("已为旧版数据库补齐 t_wrong_question.knowledge_node_id");
        } catch (Exception exception) {
            // 迁移失败不阻断启动；接口再报错时由统一异常处理记录具体原因
            log.warn("检查/补齐 t_wrong_question.knowledge_node_id 失败: {}", exception.getMessage());
        }
    }

    private int count(String sql) {
        Integer value = jdbcTemplate.queryForObject(sql, Integer.class);
        return value == null ? 0 : value;
    }
}
