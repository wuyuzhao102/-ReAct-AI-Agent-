package com.coursemate.config;

import com.coursemate.common.constant.CommonConstants;
import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * JWT 配置；密钥只从环境变量或本地被忽略的配置文件读取。
 */
@ConfigurationProperties(prefix = "app.jwt")
public record JwtProperties(String secret, Integer expireHours) {

    public JwtProperties {
        if (expireHours == null) {
            expireHours = CommonConstants.JWT_EXPIRE_HOURS;
        }
        if (expireHours <= 0) {
            throw new IllegalArgumentException("app.jwt.expire-hours 必须为正数");
        }
    }
}
