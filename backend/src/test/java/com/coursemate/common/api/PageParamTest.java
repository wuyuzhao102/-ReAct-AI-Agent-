package com.coursemate.common.api;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

class PageParamTest {

    @Test
    void missingValuesUseDefaults() {
        PageParam param = PageParam.normalize(null, null);

        assertEquals(1, param.page());
        assertEquals(10, param.size());
    }

    @Test
    void invalidValuesAreNormalized() {
        PageParam param = PageParam.normalize(0, -5);

        assertEquals(1, param.page());
        assertEquals(10, param.size());
    }

    @Test
    void pageSizeIsCappedAtOneHundred() {
        PageParam param = PageParam.normalize(2, 999);

        assertEquals(2, param.page());
        assertEquals(100, param.size());
    }
}
