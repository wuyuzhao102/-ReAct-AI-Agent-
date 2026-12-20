-- CourseMate 业务库建表脚本
-- 依据《软件详细设计说明书-v3》第八章（8 张业务表、表 8-1 索引）
-- 目标环境：MySQL 8.0，字符集 utf8mb4，排序规则 utf8mb4_unicode_ci

CREATE DATABASE IF NOT EXISTS coursemate
    DEFAULT CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE coursemate;

SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS t_user (
    id            BIGINT       NOT NULL AUTO_INCREMENT COMMENT '用户主键',
    username      VARCHAR(64)  NOT NULL COMMENT '登录名，唯一',
    password_hash VARCHAR(100) NOT NULL COMMENT 'BCrypt 哈希，不可逆',
    display_name  VARCHAR(64)  DEFAULT NULL COMMENT '展示昵称',
    created_at    DATETIME     NOT NULL COMMENT '注册时间',
    deleted       TINYINT      NOT NULL DEFAULT 0 COMMENT '逻辑删除：0否1是',
    PRIMARY KEY (id),
    UNIQUE KEY uk_username (username)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4
  COLLATE = utf8mb4_unicode_ci
  COMMENT = '用户表';

CREATE TABLE IF NOT EXISTS t_courseware (
    id            BIGINT       NOT NULL AUTO_INCREMENT COMMENT '课件主键',
    user_id       BIGINT       NOT NULL COMMENT '所属用户ID',
    file_name     VARCHAR(255) NOT NULL COMMENT '原始文件名',
    file_path     VARCHAR(512) NOT NULL COMMENT '服务端相对路径',
    file_size     INT          NOT NULL COMMENT '文件字节数',
    course_name   VARCHAR(64)  DEFAULT NULL COMMENT '所属课程名',
    parse_status  TINYINT      NOT NULL DEFAULT 0 COMMENT '0解析中/1完成/2失败/3删除',
    parse_message VARCHAR(255) DEFAULT NULL COMMENT '失败原因',
    char_count    INT          DEFAULT NULL COMMENT '正文字数',
    created_at    DATETIME     NOT NULL COMMENT '上传时间',
    deleted       TINYINT      NOT NULL DEFAULT 0 COMMENT '逻辑删除',
    PRIMARY KEY (id),
    KEY idx_user_created (user_id, created_at),
    CONSTRAINT fk_cw_user FOREIGN KEY (user_id) REFERENCES t_user (id)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4
  COLLATE = utf8mb4_unicode_ci
  COMMENT = '课件表';

CREATE TABLE IF NOT EXISTS t_courseware_text (
    id            BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
    courseware_id BIGINT       NOT NULL COMMENT '所属课件ID',
    seq           INT          NOT NULL COMMENT '段落序号',
    section       VARCHAR(128) DEFAULT NULL COMMENT '所属小节标题',
    content       TEXT         NOT NULL COMMENT '清洗后的段落正文',
    PRIMARY KEY (id),
    KEY idx_courseware_seq (courseware_id, seq),
    CONSTRAINT fk_cwt_courseware FOREIGN KEY (courseware_id) REFERENCES t_courseware (id)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4
  COLLATE = utf8mb4_unicode_ci
  COMMENT = '课件文本表';

CREATE TABLE IF NOT EXISTS t_conversation (
    id            BIGINT       NOT NULL AUTO_INCREMENT COMMENT '会话主键',
    session_id    VARCHAR(64)  NOT NULL COMMENT '前端会话编号',
    user_id       BIGINT       NOT NULL COMMENT '所属用户ID',
    courseware_id BIGINT       DEFAULT NULL COMMENT '本次对话依据的课件ID',
    title         VARCHAR(128) DEFAULT NULL COMMENT '会话标题（取首问摘要）',
    created_at    DATETIME     NOT NULL COMMENT '创建时间',
    PRIMARY KEY (id),
    UNIQUE KEY uk_session_id (session_id),
    KEY idx_user_created (user_id, created_at),
    CONSTRAINT fk_conv_user FOREIGN KEY (user_id) REFERENCES t_user (id),
    CONSTRAINT fk_conv_courseware FOREIGN KEY (courseware_id) REFERENCES t_courseware (id)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4
  COLLATE = utf8mb4_unicode_ci
  COMMENT = '会话表';

CREATE TABLE IF NOT EXISTS t_message (
    id              BIGINT      NOT NULL AUTO_INCREMENT COMMENT '主键',
    conversation_id BIGINT      NOT NULL COMMENT '所属会话ID',
    role            VARCHAR(16) NOT NULL COMMENT '消息角色：user/assistant',
    content         MEDIUMTEXT  NOT NULL COMMENT 'Markdown 原文',
    trace_json      MEDIUMTEXT  DEFAULT NULL COMMENT '思考轨迹 JSON（仅 assistant）',
    created_at      DATETIME    NOT NULL COMMENT '发送时间',
    PRIMARY KEY (id),
    KEY idx_conversation (conversation_id),
    CONSTRAINT fk_msg_conversation FOREIGN KEY (conversation_id) REFERENCES t_conversation (id)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4
  COLLATE = utf8mb4_unicode_ci
  COMMENT = '消息表';

CREATE TABLE IF NOT EXISTS t_note (
    id              BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
    user_id         BIGINT       NOT NULL COMMENT '所属用户ID',
    conversation_id BIGINT       DEFAULT NULL COMMENT '来源会话ID',
    title           VARCHAR(128) NOT NULL COMMENT '笔记标题',
    content         MEDIUMTEXT   NOT NULL COMMENT 'Markdown 原文',
    created_at      DATETIME     NOT NULL COMMENT '归档时间',
    deleted         TINYINT      NOT NULL DEFAULT 0 COMMENT '逻辑删除',
    PRIMARY KEY (id),
    KEY idx_user_created (user_id, created_at),
    CONSTRAINT fk_note_user FOREIGN KEY (user_id) REFERENCES t_user (id),
    CONSTRAINT fk_note_conversation FOREIGN KEY (conversation_id) REFERENCES t_conversation (id)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4
  COLLATE = utf8mb4_unicode_ci
  COMMENT = '笔记表';

CREATE TABLE IF NOT EXISTS t_knowledge_node (
    id            BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
    courseware_id BIGINT       NOT NULL COMMENT '所属课件ID',
    name          VARCHAR(128) NOT NULL COMMENT '知识点名称',
    parent_id     BIGINT       DEFAULT NULL COMMENT '父节点ID，自关联形成树',
    mastery_level TINYINT      DEFAULT 0 COMMENT '掌握度：0未涉及/1薄弱/2已掌握',
    accuracy      DECIMAL(5,2) DEFAULT NULL COMMENT '练习正确率（百分比）',
    PRIMARY KEY (id),
    KEY idx_courseware_parent (courseware_id, parent_id),
    CONSTRAINT fk_kn_courseware FOREIGN KEY (courseware_id) REFERENCES t_courseware (id),
    CONSTRAINT fk_kn_parent FOREIGN KEY (parent_id) REFERENCES t_knowledge_node (id)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4
  COLLATE = utf8mb4_unicode_ci
  COMMENT = '知识点表';

CREATE TABLE IF NOT EXISTS t_wrong_question (
    id                BIGINT      NOT NULL AUTO_INCREMENT COMMENT '主键',
    user_id           BIGINT      NOT NULL COMMENT '所属用户ID',
    courseware_id     BIGINT      DEFAULT NULL COMMENT '来源课件ID',
    knowledge_node_id BIGINT      DEFAULT NULL COMMENT '关联知识点ID',
    question          TEXT        NOT NULL COMMENT '题目内容',
    answer            TEXT        DEFAULT NULL COMMENT '正确答案',
    analysis          TEXT        DEFAULT NULL COMMENT '解析',
    created_at        DATETIME    NOT NULL COMMENT '录入时间',
    PRIMARY KEY (id),
    KEY idx_user_courseware (user_id, courseware_id),
    KEY idx_wrong_knowledge_node (knowledge_node_id),
    CONSTRAINT fk_wq_user FOREIGN KEY (user_id) REFERENCES t_user (id),
    CONSTRAINT fk_wq_courseware FOREIGN KEY (courseware_id) REFERENCES t_courseware (id),
    CONSTRAINT fk_wq_knowledge_node FOREIGN KEY (knowledge_node_id) REFERENCES t_knowledge_node (id)
) ENGINE = InnoDB
  DEFAULT CHARSET = utf8mb4
  COLLATE = utf8mb4_unicode_ci
  COMMENT = '错题表';
