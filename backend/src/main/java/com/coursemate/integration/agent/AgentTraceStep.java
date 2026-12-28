package com.coursemate.integration.agent;

/**
 * 智能体思考轨迹的一步，与 Python 侧 TraceStep 契约一致。
 * sourceType 仅最终步骤有值：courseware / courseware_plus_general / general_knowledge / none。
 */
public record AgentTraceStep(Integer step, String thought, String action, String observation, String sourceType) {
    public AgentTraceStep(Integer step, String thought, String action, String observation) {
        this(step, thought, action, observation, null);
    }
}
