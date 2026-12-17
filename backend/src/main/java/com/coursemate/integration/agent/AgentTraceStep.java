package com.coursemate.integration.agent;

/**
 * 智能体思考轨迹的一步，与 Python 侧 TraceStep 契约一致。
 */
public record AgentTraceStep(Integer step, String thought, String action, String observation) {
}
