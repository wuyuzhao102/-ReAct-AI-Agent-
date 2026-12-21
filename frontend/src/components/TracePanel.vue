<template>
  <section class="trace-panel" :class="{ open: expanded }">
    <button
      class="trace-head"
      type="button"
      :aria-expanded="expanded"
      @click="expanded = !expanded"
    >
      <span class="trace-dot" />
      <span class="trace-title">思考轨迹</span>
      <span class="trace-count">共 {{ steps.length }} 轮</span>
      <span class="trace-hint">{{ expanded ? '点击折叠' : '点击展开' }}</span>
      <el-icon class="trace-chevron"><component :is="expanded ? 'ArrowUp' : 'ArrowDown'" /></el-icon>
    </button>

    <div v-if="expanded" class="trace-body">
      <div v-if="sourceMeta" class="trace-source">
        <span class="trace-source-label">回答来源</span>
        <span class="trace-source-pill" :class="sourceMeta.tone">{{ sourceMeta.label }}</span>
      </div>
      <div v-if="!steps.length" class="trace-empty">本轮没有返回可展示的思考步骤。</div>
      <ol v-else class="trace-list">
        <li v-for="(step, index) in steps" :key="step.step ?? index" class="trace-step">
          <span class="trace-node" aria-hidden="true" />
          <div class="step-grid">
            <div class="step-row">
              <span class="step-label thought">思考</span>
              <p class="step-text">{{ step.thought || '（本轮未记录思考内容）' }}</p>
            </div>
            <div v-if="step.action" class="step-row">
              <span class="step-label action">行动</span>
              <code class="step-text action-code">{{ step.action }}</code>
            </div>
            <div v-if="step.observation" class="step-row">
              <span class="step-label observation">观察</span>
              <p class="step-text observation-text">{{ truncate(step.observation, 220) }}</p>
            </div>
          </div>
        </li>
      </ol>
    </div>
  </section>
</template>

<script setup>
import { computed, ref } from 'vue'
import { truncate } from '../utils/format'
import { answerSourceMeta, traceAnswerSource } from '../utils/answerSource'

const props = defineProps({
  trace: { type: Array, default: () => [] },
  defaultExpanded: { type: Boolean, default: false },
})

const expanded = ref(props.defaultExpanded)
const steps = computed(() => (Array.isArray(props.trace) ? props.trace : []))
const sourceCode = computed(() => traceAnswerSource(props.trace))
const sourceMeta = computed(() => (sourceCode.value ? answerSourceMeta(sourceCode.value) : null))
</script>

<style scoped>
.trace-panel {
  margin: 14px 0 4px;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: #fbfcfe;
  overflow: hidden;
}

.trace-head {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 10px 14px;
  border: none;
  background: transparent;
  cursor: pointer;
  color: var(--text-main);
  text-align: left;
  min-height: 40px;
}

.trace-head:hover {
  background: #f4f7fd;
}

.trace-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--primary);
  box-shadow: 0 0 0 3px var(--primary-light);
}

.trace-title {
  font-size: 13px;
  font-weight: 600;
}

.trace-count {
  font-size: 12.5px;
  color: var(--primary);
  font-weight: 600;
}

.trace-hint {
  font-size: 12px;
  color: var(--text-muted);
}

.trace-chevron {
  margin-left: auto;
  font-size: 12px;
  color: var(--text-muted);
}

.trace-body {
  padding: 4px 16px 14px;
  border-top: 1px solid var(--border-soft);
}

.trace-source {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 0 0;
}

.trace-source-label {
  font-size: 12px;
  font-weight: 700;
  color: var(--text-muted);
}

.trace-source-pill {
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11.5px;
  font-weight: 600;
}

.trace-source-pill.trusted {
  background: var(--success-light);
  color: #15803d;
}

.trace-source-pill.mixed {
  background: var(--primary-light);
  color: var(--primary);
}

.trace-source-pill.general {
  background: var(--warning-light);
  color: #92400e;
}

.trace-source-pill.caution {
  background: #f1f4f9;
  color: var(--text-sub);
}

.trace-empty {
  padding: 10px 0 4px;
  font-size: 12.5px;
  color: var(--text-muted);
}

.trace-list {
  list-style: none;
  margin: 10px 0 0;
  padding: 0;
}

.trace-step {
  position: relative;
  display: flex;
  gap: 12px;
  padding: 0 0 14px;
}

.trace-step:last-child {
  padding-bottom: 2px;
}

.trace-step::before {
  content: '';
  position: absolute;
  left: 4px;
  top: 12px;
  bottom: 0;
  width: 1px;
  background: #dfe6f2;
}

.trace-step:last-child::before {
  display: none;
}

.trace-node {
  position: relative;
  z-index: 1;
  flex: 0 0 9px;
  width: 9px;
  height: 9px;
  margin-top: 5px;
  border-radius: 50%;
  border: 2px solid var(--primary);
  background: #fff;
}

.step-grid {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.step-row {
  display: flex;
  align-items: flex-start;
  gap: 10px;
}

.step-label {
  flex: 0 0 34px;
  font-size: 12px;
  font-weight: 700;
  line-height: 1.7;
}

.step-label.thought {
  color: var(--primary);
}

.step-label.action {
  color: var(--success);
}

.step-label.observation {
  color: var(--warning);
}

.step-text {
  margin: 0;
  font-size: 12.5px;
  line-height: 1.75;
  color: var(--text-sub);
  min-width: 0;
  overflow-wrap: anywhere;
}

.action-code {
  font-family: var(--font-mono);
  font-size: 12px;
  padding: 1px 6px;
  border-radius: 4px;
  background: #eef8f1;
  color: #1b6b3a;
}

.observation-text {
  white-space: pre-wrap;
}
</style>
