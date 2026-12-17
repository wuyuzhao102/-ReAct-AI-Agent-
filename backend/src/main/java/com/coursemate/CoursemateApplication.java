package com.coursemate;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.autoconfigure.security.servlet.UserDetailsServiceAutoConfiguration;

/**
 * CourseMate 业务服务启动类。鉴权统一走 JWT，关闭 Spring Security 默认内存用户。
 */
@SpringBootApplication(exclude = UserDetailsServiceAutoConfiguration.class)
public class CoursemateApplication {

    public static void main(String[] args) {
        SpringApplication.run(CoursemateApplication.class, args);
    }
}
