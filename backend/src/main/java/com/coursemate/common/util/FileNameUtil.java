package com.coursemate.common.util;

import java.util.Locale;

/**
 * 文件名处理工具：只取基础名、规范扩展名，避免浏览器上传的路径与大小写带来问题。
 */
public final class FileNameUtil {

    private FileNameUtil() {
    }

    /** 去掉浏览器可能带上的目录部分，只保留文件名本身。 */
    public static String baseName(String rawName) {
        if (rawName == null) {
            return "";
        }
        String name = rawName.trim();
        int slash = Math.max(name.lastIndexOf('/'), name.lastIndexOf('\\'));
        if (slash >= 0) {
            name = name.substring(slash + 1);
        }
        return name.trim();
    }

    /** 返回带点的小写扩展名（例如 ".pdf"）；没有扩展名时返回空串。 */
    public static String extensionOf(String rawName) {
        String name = baseName(rawName);
        int dot = name.lastIndexOf('.');
        if (dot <= 0 || dot == name.length() - 1) {
            return "";
        }
        return name.substring(dot).toLowerCase(Locale.ROOT);
    }
}
