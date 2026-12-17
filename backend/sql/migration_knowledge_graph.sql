-- 已有数据库升级脚本：为错题增加知识点关联（只需执行一次）
USE coursemate;

ALTER TABLE t_wrong_question
    ADD COLUMN knowledge_node_id BIGINT DEFAULT NULL COMMENT '关联知识点ID' AFTER courseware_id,
    ADD KEY idx_wrong_knowledge_node (knowledge_node_id),
    ADD CONSTRAINT fk_wq_knowledge_node FOREIGN KEY (knowledge_node_id) REFERENCES t_knowledge_node (id);
