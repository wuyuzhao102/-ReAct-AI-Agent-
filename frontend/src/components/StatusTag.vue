<template>
  <div class="status-tag" :class="`tone-${tone}`">
    <el-icon><component :is="icon" /></el-icon>
    <span>{{ text }}</span>
  </div>
</template>

<script setup>
defineProps({
  text: { type: String, required: true },
  tone: { type: String, default: 'neutral' },
  icon: { type: String, default: 'InfoFilled' },
})
</script>

<style scoped>
.status-tag {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 9px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 600;
  line-height: 1.6;
  white-space: nowrap;
}

.tone-success {
  background: var(--success-light);
  color: #15803d;
}

.tone-warning {
  background: var(--warning-light);
  color: #b45309;
}

.tone-danger {
  background: var(--danger-light);
  color: #b91c1c;
}

.tone-neutral {
  background: #f1f4f9;
  color: var(--text-sub);
}
</style>
