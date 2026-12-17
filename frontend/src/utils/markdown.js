import MarkdownIt from 'markdown-it'
import katex from 'katex'

const md = new MarkdownIt({
  html: false,
  linkify: true,
  breaks: true,
  typographer: false,
})

// 行内公式 $...$（避免误伤 $5 这类金额：两侧不能紧贴数字）
const inlineMath = /\$(?!\s)([^$\n]+?)(?<!\s)\$/g
// 块级公式 $$...$$
const blockMath = /\$\$([\s\S]+?)\$\$/g

function renderMath(tex, displayMode) {
  try {
    return katex.renderToString(tex, {
      displayMode,
      throwOnError: false,
      strict: false,
      output: 'html',
    })
  } catch {
    return `<code>${escapeHtml(tex)}</code>`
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
  const { text, placeholders } = protectMath(String(source))
  return restoreMath(md.render(text), placeholders)
}

export function renderInlineMarkdown(source) {
  if (!source) return ''
  const { text, placeholders } = protectMath(String(source))
  return restoreMath(md.renderInline(text), placeholders)
}
