<template>
  <section class="panel" :class="{ compact }">
    <header class="panel-head">
      <h2 class="section-title">{{ title }}</h2>
      <span v-if="meta" class="panel-meta">{{ meta }}</span>
    </header>
    <div class="panel-body">
      <slot />
    </div>
    <footer v-if="$slots.footer" class="panel-footer">
      <slot name="footer" />
    </footer>
  </section>
</template>

<script setup>
defineProps({
  title: { type: String, required: true },
  meta: { type: String, default: '' },
  compact: { type: Boolean, default: false },
})
</script>

<style scoped>
.panel {
  display: flex;
  flex-direction: column;
  min-height: 0;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-card);
  overflow: hidden;
}

.panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 16px;
  border-bottom: 1px solid var(--border-soft);
}

.panel-meta {
  font-size: 12px;
  color: var(--text-muted);
}

.panel-body {
  flex: 1;
  min-height: 0;
  padding: 16px;
  overflow-y: auto;
}

.compact .panel-body {
  padding: 12px;
}

.panel-footer {
  padding: 12px 16px;
  border-top: 1px solid var(--border-soft);
  background: #fafbfe;
}
</style>
