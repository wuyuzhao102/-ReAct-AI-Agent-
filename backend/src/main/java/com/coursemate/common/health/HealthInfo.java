package com.coursemate.common.health;

/**
 * 健康检查返回数据，字段与详细设计 9.2.5 保持一致。
 */
public record HealthInfo(String status, String service, String version) {
}
