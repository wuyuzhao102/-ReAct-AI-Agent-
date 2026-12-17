package com.coursemate.common.api;

import com.coursemate.common.constant.CommonConstants;

/**
 * 规整后的分页参数：页码从 1 开始，单页条数不超过 100。
 */
public record PageParam(int page, int size) {

    public static PageParam normalize(Integer page, Integer size) {
        int normalizedPage = page == null || page < 1 ? 1 : page;
        int normalizedSize = size == null || size < 1
                ? CommonConstants.DEFAULT_PAGE_SIZE
                : Math.min(size, CommonConstants.MAX_PAGE_SIZE);
        return new PageParam(normalizedPage, normalizedSize);
    }
}
