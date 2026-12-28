import { describe, expect, it } from 'vitest'
import { renderMarkdown } from '../markdown'

describe('renderMarkdown', () => {
  it('渲染标题、列表与引用块', () => {
    const html = renderMarkdown('# 标题\n\n- 条目一\n- 条目二\n\n> 引用依据')
    expect(html).toContain('<h1>标题</h1>')
    expect(html).toContain('<li>条目一</li>')
    expect(html).toContain('<blockquote>')
  })

  it('将行内公式与块级公式交给 KaTeX', () => {
    const html = renderMarkdown('公式 $a^2+b^2=c^2$ 以及\n\n$$\\frac{1}{2}$$')
    expect(html).toContain('class="katex"')
    expect(html).toContain('katex-display')
    expect(html).not.toContain('$a^2')
  })

  it('保留 Markdown 表格与代码块', () => {
    const html = renderMarkdown('| 列 | 值 |\n| --- | --- |\n| A | 1 |\n\n```js\nconst a = 1\n```')
    expect(html).toContain('<table>')
    expect(html).toContain('<code class="language-js">')
  })

  it('转义原始 HTML，避免执行脚本', () => {
    const html = renderMarkdown('<script>alert(1)</script><img src=x onerror=alert(1)>')
    expect(html).not.toContain('<script>')
    expect(html).not.toContain('<img src=x')
    expect(html).toContain('&lt;script&gt;')
  })

  it('公式语法有误时保留原文并去掉公式定界符', () => {
    const html = renderMarkdown('结论 $\\notACommand{x}$ 成立')
    expect(html).toContain('<code class="math-fallback">\\notACommand{x}</code>')
    expect(html).not.toContain('katex-error')
  })

  it('清理旧笔记中残留的私用区字形与替换符', () => {
    const html = renderMarkdown('极限\uf065定义\ufffd与说明')
    expect(html).toContain('极限定义与说明')
    expect(html).not.toContain('\uf065')
    expect(html).not.toContain('\ufffd')
  })

  it('转义的美元符号按普通文本显示', () => {
    const html = renderMarkdown('价格 \\$5 与 \\$10')
    expect(html).toContain('$5')
    expect(html).toContain('$10')
    expect(html).not.toContain('katex')
  })

  it('空内容返回空字符串', () => {
    expect(renderMarkdown('')).toBe('')
  })
})
