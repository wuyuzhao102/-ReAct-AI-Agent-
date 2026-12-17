// 浏览器走查：使用本机 Edge，按设计文档把 5 个页面真实点一遍并截图。
import { chromium } from 'playwright'
import fs from 'node:fs'
import path from 'node:path'

const BASE = process.env.WALK_BASE || 'http://127.0.0.1:5173'
const OUT = path.resolve(process.env.WALK_OUT || '../_share/walkthrough')
fs.mkdirSync(OUT, { recursive: true })

const browser = await chromium.launch({ channel: 'msedge', headless: true })
const context = await browser.newContext({ viewport: { width: 1440, height: 900 } })
const page = await context.newPage()

const consoleErrors = []
const failedRequests = []
page.on('console', (msg) => {
  if (msg.type() === 'error') consoleErrors.push(msg.text())
})
page.on('pageerror', (err) => consoleErrors.push(`pageerror: ${err.message}`))
page.on('response', (res) => {
  if (res.url().startsWith(BASE) && res.status() >= 400) failedRequests.push(`${res.status()} ${res.url()}`)
})

async function shot(name) {
  await page.screenshot({ path: path.join(OUT, `${name}.png`), fullPage: false })
}

try {
  await page.goto(`${BASE}/login`, { waitUntil: 'networkidle' })
  await shot('01-login')

  // 登录
  await page.getByPlaceholder('请输入用户名（4~32 位）').fill('student')
  await page.getByPlaceholder('请输入密码').fill('student123')
  await page.getByRole('button', { name: /登\s*录/ }).click()
  await page.waitForURL('**/courseware', { timeout: 8000 })
  await page.waitForSelector('.courseware-table tbody tr')
  await shot('02-courseware')

  // 筛选 + 查看详情
  await Promise.all([
    page.waitForResponse((res) => res.url().includes('/api/courseware/list') && res.url().includes('keyword=')),
    page.getByPlaceholder('搜索课件名称').fill('极限'),
  ])
  await page.waitForTimeout(200)
  const filteredRows = await page.locator('.courseware-table tbody tr').count()
  await Promise.all([
    page.waitForResponse((res) => res.url().includes('/api/courseware/list') && !res.url().includes('keyword=')),
    page.getByPlaceholder('搜索课件名称').fill(''),
  ])
  await page.waitForTimeout(200)
  const rowCount = await page.locator('.courseware-table tbody tr').count()
  await page.locator('.courseware-table tbody tr', { hasText: '已完成' }).first().getByRole('button', { name: '提问' }).click()
  await page.waitForURL('**/chat**', { timeout: 8000 })
  await page.waitForSelector('.chat-main')
  await shot('03-chat-empty')

  // 发起对话
  await page.getByLabel('输入复习问题').fill('下周要考高数极限，帮我复习，考试是 12-05')
  await page.getByRole('button', { name: '发送' }).click()
  await page.waitForSelector('.assistant-row .trust-badge', { timeout: 8000 })
  await page.waitForTimeout(300)
  await shot('04-chat-answer')
  const collapsedText = await page.locator('.trace-panel').first().innerText()
  await page.locator('.trace-panel .trace-head').first().click()
  await page.waitForTimeout(250)
  const expandedText = await page.locator('.trace-panel').first().innerText()
  await page.waitForTimeout(250)
  await shot('05-chat-trace-expanded')
  const katexCount = await page.locator('.katex').count()
  const noteLinkVisible = await page.locator('.note-link').count()

  // 档案页
  await page.locator('.note-link').first().click()
  await page.waitForURL('**/archive**', { timeout: 8000 })
  await page.waitForSelector('.list-item')
  await page.waitForSelector('.detail-head', { timeout: 8000 })
  await page.waitForTimeout(300)
  await shot('06-archive-notes')
  const notesCount = await page.locator('.list-item').count()

  await page.getByRole('tab', { name: /历史对话/ }).click()
  await page.waitForTimeout(600)
  await shot('07-archive-sessions')
  const sessionTitle = await page.locator('.detail-title-row h2').innerText()

  await page.getByRole('tab', { name: /错题本/ }).click()
  await page.waitForTimeout(500)
  await shot('08-archive-wrong')

  // 知识图谱页
  await page.getByRole('link', { name: /知识图谱/ }).click()
  await page.waitForURL('**/graph', { timeout: 8000 })
  await page.waitForSelector('.graph-node', { timeout: 8000 })
  await page.waitForTimeout(700)
  await shot('09-graph')
  const graphNodes = await page.locator('.graph-node').count()
  await page.locator('.graph-node').nth(2).click()
  await page.waitForTimeout(200)
  const detailPaneText = await page.locator('.graph-side').innerText()
  await page.locator('.zoom-controls .zoom-btn').first().click()
  await page.waitForTimeout(200)
  const zoomedTransform = await page.locator('.graph-stage').evaluate((el) => el.style.transform)

  // 针对此点提问跳转
  await page.getByRole('button', { name: '针对此点提问' }).click()
  await page.waitForURL('**/chat**', { timeout: 8000 })
  await page.waitForTimeout(400)
  const prefilled = await page.getByLabel('输入复习问题').inputValue()
  await shot('10-chat-prefilled')

  // 未完成态：服务端返回 finished=false 时展示黄色警示条与中止原因
  await page.getByLabel('输入复习问题').fill('触发安全阀')
  await page.getByRole('button', { name: '发送' }).click()
  await page.waitForSelector('.abort-banner', { timeout: 8000 })
  await page.waitForTimeout(300)
  const abortText = await page.locator('.abort-banner').innerText()
  await shot('12-chat-unfinished')

  // 窄一点检查 1280 无横向滚动
  await page.setViewportSize({ width: 1280, height: 800 })
  await page.waitForTimeout(300)
  const overflow = await page.evaluate(() => ({
    doc: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    body: document.body.scrollWidth - document.body.clientWidth,
  }))
  await shot('11-chat-1280')

  // 课件页上传校验（用不符合格式的文件触发提示）
  await page.goto(`${BASE}/courseware`, { waitUntil: 'networkidle' })
  await page.waitForSelector('.upload-zone')
  const fileInput = page.locator('input[type=file]')
  await fileInput.setInputFiles({ name: 'notes.txt', mimeType: 'text/plain', buffer: Buffer.from('hello') })
  await page.waitForTimeout(300)
  const warningText = await page.locator('.el-message').first().innerText().catch(() => '')

  // 上传一份合法 PDF，观察进入列表并轮询为已完成
  const beforeRows = await page.locator('.courseware-table tbody tr').count()
  await fileInput.setInputFiles({ name: '课堂讲义 第一章.pdf', mimeType: 'application/pdf', buffer: Buffer.from('%PDF-1.4 demo') })
  await page.waitForSelector(`.courseware-table tbody tr:has-text("课堂讲义 第一章.pdf")`, { timeout: 8000 })
  await page.waitForTimeout(5200)
  const uploadedRowText = await page.locator('.courseware-table tbody tr', { hasText: '课堂讲义 第一章.pdf' }).innerText()
  const afterRows = await page.locator('.courseware-table tbody tr').count()
  await shot('13-courseware-uploaded')

  // 退出后访问受保护页面应跳转登录
  await page.getByRole('button', { name: /退出登录/ }).click()
  await page.waitForURL('**/login**', { timeout: 8000 })
  await page.goto(`${BASE}/archive`)
  await page.waitForURL('**/login**', { timeout: 8000 })
  const guardUrl = page.url()

  console.log(JSON.stringify({
    ok: true,
    rowCount,
    filteredRows,
    collapsedText: collapsedText.replace(/\s+/g, ' ').slice(0, 80),
    expandedHasAction: expandedText.includes('课件检索') && expandedText.includes('行动'),
    katexCount,
    noteLinkVisible,
    notesCount,
    sessionTitle,
    graphNodes,
    detailHasMastery: detailPaneText.includes('掌握情况'),
    zoomedTransform,
    prefilled,
    abortShown: abortText.includes('本次回答未完成') && abortText.includes('最大思考轮次'),
    overflow,
    warningText,
    uploadAdded: afterRows === beforeRows + 1,
    uploadParsed: uploadedRowText.includes('已完成'),
    guardUrl,
    consoleErrors,
    failedRequests,
  }, null, 2))
} catch (error) {
  await shot('error-state')
  console.error('WALK_FAILED:', error.message)
  console.error(JSON.stringify({ consoleErrors, failedRequests }, null, 2))
  process.exitCode = 1
} finally {
  await browser.close()
}
