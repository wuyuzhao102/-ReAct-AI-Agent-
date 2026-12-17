package com.coursemate.common.constant;

import java.util.Set;

/**
 * 详细设计 9.1 定义的跨模块常量，避免在业务代码中散落魔法数字。
 */
public final class CommonConstants {

    public static final int MAX_REACT_STEPS = 8;
    public static final int AGENT_TIMEOUT_SECONDS = 120;
    public static final int MAX_FILE_SIZE_MB = 10;
    public static final Set<String> ALLOWED_EXTENSIONS = Set.of(".pdf", ".doc", ".docx");
    public static final int JWT_EXPIRE_HOURS = 24;
    public static final int DEFAULT_PAGE_SIZE = 10;
    public static final int MAX_PAGE_SIZE = 100;
    public static final int DEFAULT_TOP_K = 3;
    public static final String LOGIN_PATH_PREFIX = "/api/auth";
    public static final String UPLOAD_ROOT = "uploads/";

    private CommonConstants() {
    }
}
