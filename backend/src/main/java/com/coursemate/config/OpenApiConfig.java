package com.coursemate.config;

import io.swagger.v3.oas.models.Components;
import io.swagger.v3.oas.models.OpenAPI;
import io.swagger.v3.oas.models.info.Info;
import io.swagger.v3.oas.models.security.SecurityScheme;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/**
 * Swagger / OpenAPI 基础信息，业务接口后续按模块补充注解。
 */
@Configuration
public class OpenApiConfig {

    @Bean
    public OpenAPI courseMateOpenApi() {
        return new OpenAPI()
                .info(new Info()
                        .title("CourseMate 业务服务")
                        .version("0.1.0")
                        .description("校园课程学习助手业务层接口，统一前缀 /api。"))
                .components(new Components()
                        .addSecuritySchemes("bearerAuth", new SecurityScheme()
                                .type(SecurityScheme.Type.HTTP)
                                .scheme("bearer")
                                .bearerFormat("JWT")
                                .description("登录后获得的 JWT，格式为 Bearer <token>")));
    }
}
