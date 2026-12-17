<template>
  <div class="markdown-body" v-html="html" />
</template>

<script setup>
import { computed } from 'vue'
import { renderMarkdown } from '../utils/markdown'

const props = defineProps({
  content: { type: String, default: '' },
})

const html = computed(() => renderMarkdown(props.content))
</script>

<style>
.markdown-body {
  color: var(--text-main);
  font-size: 13.5px;
  line-height: 1.8;
  word-break: break-word;
}

.markdown-body > :first-child {
  margin-top: 0;
}

.markdown-body > :last-child {
  margin-bottom: 0;
}

.markdown-body h1,
.markdown-body h2,
.markdown-body h3,
.markdown-body h4 {
  margin: 18px 0 8px;
  font-weight: 700;
  line-height: 1.45;
}

.markdown-body h1 {
  font-size: 19px;
}

.markdown-body h2 {
  font-size: 16px;
  padding-left: 10px;
  border-left: 3px solid var(--primary);
}

.markdown-body h3 {
  font-size: 14.5px;
  padding-left: 10px;
  border-left: 3px solid var(--primary);
}

.markdown-body p {
  margin: 8px 0;
}

.markdown-body ul,
.markdown-body ol {
  margin: 8px 0;
  padding-left: 22px;
}

.markdown-body li {
  margin: 4px 0;
}

.markdown-body blockquote {
  margin: 10px 0;
  padding: 10px 14px;
  background: #f2f7ff;
  border-left: 3px solid var(--primary);
  border-radius: 0 8px 8px 0;
  color: var(--text-sub);
}

.markdown-body blockquote p {
  margin: 0;
}

.markdown-body code {
  font-family: var(--font-mono);
  font-size: 12.5px;
  padding: 1px 5px;
  border-radius: 4px;
  background: #f2f4f8;
  color: #33415c;
}

.markdown-body pre {
  margin: 12px 0;
  padding: 12px 14px;
  border-radius: 8px;
  background: #f5f7fb;
  border: 1px solid var(--border-soft);
  overflow-x: auto;
}

.markdown-body pre code {
  padding: 0;
  background: transparent;
}

.markdown-body table {
  width: 100%;
  margin: 12px 0;
  border-collapse: collapse;
  font-size: 13px;
}

.markdown-body th,
.markdown-body td {
  padding: 7px 10px;
  border: 1px solid var(--border);
  text-align: left;
}

.markdown-body th {
  background: #f5f8fd;
  font-weight: 600;
}

.markdown-body img {
  max-width: 100%;
  border-radius: 8px;
}

.markdown-body a {
  color: var(--primary);
}

.markdown-body .katex-display {
  margin: 12px 0;
  overflow-x: auto;
  overflow-y: hidden;
}
</style>
