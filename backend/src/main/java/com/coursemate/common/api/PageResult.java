package com.coursemate.common.api;

import java.util.List;

/**
 * 列表接口统一分页结构。
 */
public record PageResult<T>(List<T> list, long total, long page, long size) {

    public PageResult {
        list = list == null ? List.of() : List.copyOf(list);
    }
}
