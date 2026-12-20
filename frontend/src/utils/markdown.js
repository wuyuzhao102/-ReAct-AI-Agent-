import MarkdownIt from 'markdown-it'
import katex from 'katex'

const md = new MarkdownIt({
  html: false,
  linkify: true,
  breaks: true,
  typographer: false,
})

// 旧笔记里可能残留 PDF 私用区字形、替换符或不可见控制字符，渲染前统一清理。
const UNREADABLE_CHARS = /[\u007f-\u009f\ue000-\uf8ff\ufffd\u{f0000}-\u{ffffd}\u{100000}-\u{10fffd}]/gu

// 行内公式 $...$（忽略转义的 \$，公式内部允许转义字符）
const inlineMath = /(?<!\\)\$(?!\s)((?:\\.|[^$\n\\])+?)(?<!\s)(?<!\\)\$/g
// 块级公式 $$...$$
const blockMath = /(?<!\\)\$\$([\s\S]+?)(?<!\\)\$\$/g

function renderMath(tex, displayMode) {
  try {
    return katex.renderToString(tex, {
      displayMode,
      // 解析失败时交给下面的代码分支保留原文，避免 KaTeX 把错误信息混进笔记正文。
      throwOnError: true,
      strict: false,
      output: 'html',
    })
  } catch {
    return `<code class="math-fallback">${escapeHtml(tex)}</code>`
  }
}

function escapeHtml(text) {
  return String(text)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

function protectMath(source) {
  const placeholders = []
  const stash = (html) => {
    const token = `@@MATH_${placeholders.length}@@`
    placeholders.push(html)
    return token
  }

  let text = source.replace(blockMath, (_, tex) => stash(renderMath(tex.trim(), true)))
  text = text.replace(inlineMath, (_, tex) => stash(renderMath(tex.trim(), false)))
  return { text, placeholders }
}

function restoreMath(html, placeholders) {
  return html.replace(/@@MATH_(\d+)@@/g, (_, index) => placeholders[Number(index)] ?? '')
}

/**
 * 将智能体/笔记中的 Markdown 渲染为安全 HTML（不解析原始 HTML），公式由 KaTeX 输出。
 */
export function renderMarkdown(source) {
  if (!source) return ''
  const normalized = String(source).replace(UNREADABLE_CHARS, '')
  const { text, placeholders } = protectMath(normalized)
  return restoreMath(md.render(text), placeholders)
}

export function renderInlineMarkdown(source) {
  if (!source) return ''
  const normalized = String(source).replace(UNREADABLE_CHARS, '')
  const { text, placeholders } = protectMath(normalized)
  return restoreMath(md.renderInline(text), placeholders)
}
