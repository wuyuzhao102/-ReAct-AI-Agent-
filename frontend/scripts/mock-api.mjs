// 仅用于本地前端走查的接口桩：模拟 Java 业务服务，按文档约定返回 { code, message, data }。
// 本文件在开发期由 scripts/dev-mock.mjs 导入，不会进入生产构建产物。
import http from 'node:http'

export const port = 8080

export const state = {
  users: [{ id: 1, username: 'student', password: 'student123', displayName: '伍宇钊' }],
  coursewares: [
    {
      id: 1,
      userId: 1,
      fileName: '高等数学（上）第一章 极限.pdf',
      courseName: '高等数学',
      fileSize: 2516582,
      parseStatus: 1,
      parseMessage: '',
      charCount: 4218,
      createdAt: '2026-11-28T14:20:00+08:00',
    },
    {
      id: 2,
      userId: 1,
      fileName: '概率论与数理统计 复习提纲.docx',
      courseName: '概率论',
      fileSize: 881234,
      parseStatus: 1,
      parseMessage: '',
      charCount: 2875,
      createdAt: '2026-11-27T09:15:00+08:00',
    },
    {
      id: 3,
      userId: 1,
      fileName: '马克思主义基本原理 第三讲.pdf',
      courseName: '马原',
      fileSize: 5976000,
      parseStatus: 0,
      parseMessage: '',
      charCount: null,
      createdAt: '2026-11-28T14:31:00+08:00',
    },
    {
      id: 4,
      userId: 1,
      fileName: '线性代数 扫描版讲义.pdf',
      courseName: '线性代数',
      fileSize: 8598323,
      parseStatus: 2,
      parseMessage: '未提取到文字（疑似扫描件）',
      charCount: null,
      createdAt: '2026-11-26T16:40:00+08:00',
    },
  ],
  notes: [
    {
      id: 47,
      userId: 1,
      conversationId: 128,
      coursewareId: 1,
      coursewareName: '高等数学（上）第一章 极限.pdf',
      title: '高数极限复习资料',
      content: [
        '# 高数极限复习资料',
        '',
        '## 课件依据',
        '',
        '> 两个重要极限：$\\lim_{x \\to 0} \\frac{\\sin x}{x} = 1$，$\\lim_{x \\to \\infty} (1+\\frac{1}{x})^x = e$。',
        '',
        '## 复习提纲',
        '',
        '- 极限的定义（ε-δ 语言）与几何意义',
        '- 两个重要极限及其变形使用',
        '- 洛必达法则的适用条件与常见陷阱',
        '',
        '## 配套练习',
        '',
        '| 题号 | 题目 | 参考答案 |',
        '| --- | --- | --- |',
        '| 1 | 两个重要极限分别是什么？ | $\\lim_{x \\to 0}\\frac{\\sin x}{x}=1$，$\\lim_{x \\to \\infty}(1+\\frac{1}{x})^x=e$ |',
        '| 2 | 洛必达法则的适用条件是什么？ | 0/0 或 ∞/∞ 型未定式，分子分母在去心邻域内可导且分母导数不为零 |',
      ].join('\n'),
      sources: ['1.2 两个重要极限', '1.3 洛必达法则', '1.4 等价无穷小替换'],
      keywords: ['两个重要极限', '洛必达法则'],
      createdAt: '2026-12-02T14:32:00+08:00',
    },
    {
      id: 46,
      userId: 1,
      conversationId: 120,
      coursewareId: 1,
      coursewareName: '高等数学（上）第一章 极限.pdf',
      title: '导数与微分要点',
      content: '## 导数与微分要点\n\n- 导数定义与几何意义\n- 基本求导公式\n- 复合函数求导链式法则',
      createdAt: '2026-11-28T20:10:00+08:00',
    },
    {
      id: 45,
      userId: 1,
      conversationId: 110,
      coursewareId: 2,
      coursewareName: '概率论与数理统计 复习提纲.docx',
      title: '概率论核心公式',
      content: '## 概率论核心公式\n\n- 条件概率 $P(A|B)=\\frac{P(AB)}{P(B)}$\n- 全概率公式\n- 贝叶斯公式',
      createdAt: '2026-11-27T18:00:00+08:00',
    },
  ],
  sessions: [
    {
      id: 128,
      sessionId: 'sess-128',
      userId: 1,
      coursewareId: 1,
      coursewareName: '高等数学（上）第一章 极限.pdf',
      title: '下周要考高数极限，帮我复习',
      messageCount: 2,
      createdAt: '2026-12-02T14:30:00+08:00',
      messages: [
        { id: 1, role: 'user', content: '下周要考高数极限，帮我复习，考试是 12-05', createdAt: '2026-12-02T14:30:00+08:00' },
        {
          id: 2,
          role: 'assistant',
          createdAt: '2026-12-02T14:32:00+08:00',
          content: '## 关于「高数极限」的复习资料\n\n### 一、课件里的依据\n\n> 两个重要极限：$\\lim_{x \\to 0}\\frac{\\sin x}{x}=1$\n\n### 二、配套练习\n\n1. 两个重要极限是什么？\n2. 洛必达法则适用条件是什么？',
          trace: [
            { step: 1, thought: '先检索学生自己的课件，拿到原文再作答。', action: '课件检索', observation: '找到以下课件原文：\n\n【1】《高等数学（上）第一章 极限.pdf》· 课件 1\n两个重要极限：lim(x→0) sin x / x = 1。' },
            { step: 2, thought: '已拿到课件原文，基于它出一组配套练习。', action: '习题生成', observation: '生成 3 道简答题及参考答案。' },
            { step: 3, thought: '用户提到了考试时间 2026-12-05，补一份倒排复习计划。', action: '备考计划', observation: '生成四阶段、共 4 天的备考计划。' },
            { step: 4, thought: '资料齐了，存进个人学习档案，方便考前回看。', action: '笔记归档', observation: '已归档：笔记 #47《高数极限复习资料》。' },
          ],
          finished: true,
        },
      ],
    },
    {
      id: 120,
      sessionId: 'sess-120',
      userId: 1,
      coursewareId: 1,
      coursewareName: '高等数学（上）第一章 极限.pdf',
      title: '导数与微分怎么复习',
      messageCount: 2,
      createdAt: '2026-11-28T20:00:00+08:00',
    },
  ],
  wrongQuestions: [
    {
      id: 12,
      userId: 1,
      coursewareId: 1,
      coursewareName: '高等数学（上）第一章 极限.pdf',
      question: '求 $\\lim_{x \\to 0} \\frac{\\sin 3x}{x}$。',
      answer: '$3$',
      analysis: '利用等价无穷小 $\\sin 3x \\sim 3x$，原式 $=\\lim_{x \\to 0}\\frac{3x}{x}=3$。',
      conversationId: 128,
      createdAt: '2026-12-01T10:20:00+08:00',
    },
  ],
  nodesByCourseware: {
    1: [
      { id: 1, name: '第一章 极限', parentId: null, masteryLevel: 2, accuracy: 80, questionCount: 5, wrongCount: 1, coursewareId: 1, section: '第一章', relatedConversationId: 128 },
      { id: 2, name: '极限的定义', parentId: 1, masteryLevel: 2, accuracy: 90, questionCount: 2, wrongCount: 0, coursewareId: 1, section: '1.1' },
      { id: 3, name: '两个重要极限', parentId: 1, masteryLevel: 1, accuracy: 60, questionCount: 5, wrongCount: 2, coursewareId: 1, section: '1.2', wrongQuestions: ['#12 求 lim(x→0) sin3x/x —— 等价无穷小未替换'] },
      { id: 4, name: '洛必达法则', parentId: 1, masteryLevel: 2, accuracy: 85, questionCount: 4, wrongCount: 0, coursewareId: 1, section: '1.3' },
      { id: 5, name: 'ε-δ 语言', parentId: 2, masteryLevel: 2, accuracy: 100, questionCount: 1, wrongCount: 0, coursewareId: 1, section: '1.1' },
      { id: 6, name: '无穷小比较', parentId: 2, masteryLevel: 0, questionCount: null, coursewareId: 1, section: '1.1' },
      { id: 7, name: '等价无穷小', parentId: 3, masteryLevel: 1, accuracy: 55, questionCount: 3, wrongCount: 1, coursewareId: 1, section: '1.4' },
      { id: 8, name: '0/0 型未定式', parentId: 3, masteryLevel: 2, accuracy: 90, coursewareId: 1, section: '1.2' },
      { id: 9, name: '夹逼准则', parentId: 6, masteryLevel: 0, coursewareId: 1, section: '1.1' },
      { id: 10, name: '泰勒展开（延伸）', parentId: 7, masteryLevel: 1, accuracy: 50, coursewareId: 1, section: '1.4' },
    ],
    2: [
      { id: 21, name: '概率论基础', parentId: null, masteryLevel: 1, accuracy: 70, coursewareId: 2, section: '第一章' },
      { id: 22, name: '条件概率', parentId: 21, masteryLevel: 2, accuracy: 88, coursewareId: 2, section: '1.1' },
      { id: 23, name: '全概率公式', parentId: 21, masteryLevel: 1, accuracy: 65, coursewareId: 2, section: '1.2' },
    ],
  },
}

function json(res, status, body) {
  const text = JSON.stringify(body)
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8' })
  res.end(text)
}

function ok(res, data) {
  json(res, 200, { code: 0, message: 'ok', data })
}

function makeTrace(question, examDate) {
  const steps = [
    { step: 1, thought: '用户问的是课程内容，先检索他自己的课件，拿到原文再作答。', action: '课件检索', observation: '找到以下课件原文（回答时请引用这里的依据）：\n\n【1】《高等数学（上）第一章 极限.pdf》· 课件 1\n1.2 两个重要极限：lim(x→0) sin x / x = 1；lim(x→∞) (1+1/x)^x = e。\n\n【2】《高等数学（上）第一章 极限.pdf》· 课件 1\n1.3 洛必达法则：0/0 或 ∞/∞ 型未定式，分子分母在去心邻域内可导且分母导数不为零。\n\n【3】《高等数学（上）第一章 极限.pdf》· 课件 1\n1.4 等价无穷小替换：sin x ~ x，tan x ~ x，1-cos x ~ x²/2。' },
    { step: 2, thought: '已拿到课件原文，基于它出一组配套练习。', action: '习题生成', observation: '## 配套练习\n\n1.「两个重要极限」这一节讲了什么？\n参考答案：lim(x→0) sin x / x = 1；lim(x→∞) (1+1/x)^x = e。\n\n2.「洛必达法则」的适用条件是什么？\n参考答案：0/0 或 ∞/∞ 型未定式，分子分母可导且分母导数不为零。\n\n3. 常用的等价无穷小有哪些？\n参考答案：sin x ~ x，tan x ~ x，1-cos x ~ x²/2。' },
  ]
  if (examDate) {
    steps.push({ step: 3, thought: '用户提到了考试时间，补一份倒排复习计划。', action: '备考计划', observation: '## 备考计划（共 7 天）\n\n阶段一：构建知识框架（3 天）\n阶段二：专题强化（2 天）\n阶段三：查漏补缺（2 天）' })
  }
  steps.push({ step: steps.length + 1, thought: '资料齐了，存进个人学习档案，方便考前回看。', action: '笔记归档', observation: '已归档：笔记 #47《高数极限复习资料》。' })
  return steps
}

let nextCoursewareId = 100

function parseBody(req) {
  return new Promise((resolve) => {
    const chunks = []
    req.on('data', (chunk) => chunks.push(chunk))
    req.on('end', () => resolve(Buffer.concat(chunks)))
  })
}

export async function handle(req, res) {
  const url = new URL(req.url, 'http://localhost')
  const path = url.pathname
  const method = req.method

  // CORS 供本地走查脚本跨端口调用；走查完成后访问同源 /api 时同样可用
  res.setHeader('Access-Control-Allow-Origin', '*')
  res.setHeader('Access-Control-Allow-Headers', 'Authorization, Content-Type')
  if (method === 'OPTIONS') {
    res.writeHead(204)
    res.end()
    return
  }

  if (method === 'POST' && path === '/api/auth/login') {
    const body = JSON.parse((await parseBody(req)).toString('utf8') || '{}')
    const user = state.users.find((u) => u.username === body.username && u.password === body.password)
    if (!user) return json(res, 200, { code: 1004, message: '用户名或密码错误', data: null })
    return ok(res, { token: `mock-jwt-${user.id}`, userId: user.id, username: user.username, displayName: user.displayName })
  }

  if (method === 'POST' && path === '/api/auth/register') {
    const body = JSON.parse((await parseBody(req)).toString('utf8') || '{}')
    if (state.users.some((u) => u.username === body.username)) {
      return json(res, 200, { code: 1005, message: '该用户名已被注册，请更换', data: null })
    }
    const user = { id: state.users.length + 1, username: body.username, password: body.password, displayName: body.displayName || body.username }
    state.users.push(user)
    return ok(res, user.id)
  }

  if (method === 'POST' && path === '/api/auth/password') {
    const body = JSON.parse((await parseBody(req)).toString('utf8') || '{}')
    const user = state.users.find((u) => u.username === 'student')
    if (user && body.oldPassword === user.password) {
      user.password = body.newPassword
      return ok(res, null)
    }
    return json(res, 200, { code: 1004, message: '旧密码不正确', data: null })
  }

  if (method === 'GET' && path === '/api/auth/me') {
    return ok(res, { id: 1, username: 'student', displayName: '伍宇钊' })
  }

  if (method === 'GET' && path === '/api/health') {
    return ok(res, { status: 'ok', service: 'backend-mock', version: '1.0.0' })
  }

  if (method === 'GET' && path === '/api/courseware/list') {
    const pageNo = Math.max(1, Number(url.searchParams.get('page') || 1) || 1)
    const pageSize = Math.max(1, Number(url.searchParams.get('size') || 10) || 10)
    const keyword = (url.searchParams.get('keyword') || '').trim().toLowerCase()
    const courseName = (url.searchParams.get('courseName') || '').trim()
    const statusRaw = url.searchParams.get('parseStatus')
    const parseStatus = statusRaw === null || statusRaw === '' ? null : Number(statusRaw)
    let list = state.coursewares.filter((item) => {
      if (keyword && !item.fileName.toLowerCase().includes(keyword)) return false
      if (courseName && !(item.courseName || '').includes(courseName)) return false
      if (parseStatus !== null && Number(item.parseStatus) !== parseStatus) return false
      return true
    })
    list = list.slice().sort((a, b) => {
      const ta = new Date(a.createdAt).getTime()
      const tb = new Date(b.createdAt).getTime()
      return tb - ta || b.id - a.id
    })
    const total = list.length
    const start = (pageNo - 1) * pageSize
    return ok(res, { list: list.slice(start, start + pageSize), total, page: pageNo, size: pageSize })
  }

  const cwMatch = path.match(/^\/api\/courseware\/(\d+)$/)
  if (cwMatch && method === 'GET') {
    const item = state.coursewares.find((c) => String(c.id) === cwMatch[1])
    if (!item) return json(res, 200, { code: 1006, message: '资源不存在或无权访问', data: null })
    return ok(res, item)
  }
  if (cwMatch && method === 'DELETE') {
    state.coursewares = state.coursewares.filter((c) => String(c.id) !== cwMatch[1])
    return ok(res, null)
  }

  const downloadMatch = path.match(/^\/api\/courseware\/(\d+)\/download$/)
  if (downloadMatch && method === 'GET') {
    res.writeHead(200, {
      'Content-Type': 'application/pdf',
      'Content-Disposition': 'attachment; filename="courseware.pdf"',
    })
    res.end('%PDF-1.4 mock')
    return
  }

  if (method === 'POST' && path === '/api/courseware/upload') {
    const raw = await parseBody(req)
    // 只取 Content-Disposition 中的文件名，走查期间不真正落盘。
    const match = raw.toString('utf8').match(/filename="([^"]+)"/)
    const fileName = match ? match[1] : '新课件.pdf'
    const item = {
      id: ++nextCoursewareId,
      userId: 1,
      fileName,
      courseName: '高等数学',
      fileSize: raw.length,
      parseStatus: 0,
      parseMessage: '',
      charCount: null,
      createdAt: new Date().toISOString(),
    }
    state.coursewares.unshift(item)
    setTimeout(() => {
      item.parseStatus = 1
      item.charCount = 2048
      // 解析完成后由课件小节生成知识点，模拟真实后端的图谱数据写入。
      const base = state.nodesByCourseware[1]
      if (base) {
        state.nodesByCourseware[item.id] = base.map((node) => ({
          ...node,
          id: node.id + item.id * 100,
          parentId: node.parentId === null ? null : node.parentId + item.id * 100,
          coursewareId: item.id,
        }))
      }
    }, 2500)
    return ok(res, item)
  }

  if (method === 'GET' && path === '/api/graph/nodes') {
    const coursewareId = url.searchParams.get('coursewareId')
    const nodes = state.nodesByCourseware[coursewareId] || []
    const cw = state.coursewares.find((c) => String(c.id) === String(coursewareId))
    const list = nodes.map((node) => ({ ...node, coursewareName: cw?.fileName || '' }))
    const total = list.length
    const mastered = list.filter((n) => n.masteryLevel === 2).length
    const weak = list.filter((n) => n.masteryLevel === 1).length
    return ok(res, { list, total })
  }

  if (method === 'POST' && path === '/api/chat/send') {
    const body = JSON.parse((await parseBody(req)).toString('utf8') || '{}')
    const question = body.question || ''
    const examDate = /(\d{1,2})[-/月](\d{1,2})/.test(question)
    if (question.includes('触发安全阀')) {
      return ok(res, {
        answer: '### ⚠️ 本次回答未完成\n\n已达到最大思考轮次（8 轮）。\n\n以下是已经拿到的内容：\n\n已检索到部分课件原文。',
        trace: makeTrace(question, false),
        finished: false,
      })
    }
    const trace = makeTrace(question, examDate)

    let session = state.sessions.find(
      (item) => String(item.sessionId || '') === String(body.sessionId) || String(item.id) === String(body.sessionId),
    )
    if (!session) {
      const id = state.sessions.reduce((max, item) => Math.max(max, Number(item.id) || 0), 0) + 1
      const courseware = state.coursewares.find((item) => String(item.id) === String(body.coursewareId))
      session = {
        id,
        sessionId: String(body.sessionId),
        userId: 1,
        coursewareId: body.coursewareId ?? null,
        coursewareName: courseware?.fileName || '',
        title: question.slice(0, 40),
        messageCount: 0,
        createdAt: new Date().toISOString(),
        messages: [],
      }
      state.sessions.unshift(session)
    }
    const archivedStep = trace.find((step) => step.action === '笔记归档')
    let archivedNote = null
    if (archivedStep) {
      archivedNote = state.notes.find((note) => String(note.conversationId) === String(session.id))
      if (!archivedNote) {
        const id = state.notes.reduce((max, note) => Math.max(max, Number(note.id) || 0), 0) + 1
        archivedNote = {
          id,
          userId: 1,
          conversationId: session.id,
          coursewareId: session.coursewareId,
          coursewareName: session.coursewareName,
          title: '高数极限复习资料',
          content: '',
          sources: ['1.2 两个重要极限', '1.3 洛必达法则'],
          createdAt: new Date().toISOString(),
        }
        state.notes.unshift(archivedNote)
      }
    }
    const noteId = archivedNote?.id ?? null
    if (archivedStep && archivedNote) {
      archivedStep.observation = `已归档：笔记 #${archivedNote.id}《${archivedNote.title}》。`
    }
    const answer = [
      `## 关于「${question.slice(0, 40)}」的复习资料`,
      '',
      '### 一、课件里的依据',
      '',
      '> 两个重要极限：$\\lim_{x \\to 0} \\frac{\\sin x}{x} = 1$，$\\lim_{x \\to \\infty}(1+\\frac{1}{x})^x=e$。',
      '',
      '### 二、复习提纲',
      '',
      '- 极限的定义（ε-δ 语言）与几何意义',
      '- 两个重要极限及其变形使用',
      '- 洛必达法则的适用条件与常见陷阱',
      '',
      '### 三、配套练习',
      '',
      '1.「两个重要极限」这一节讲了什么？',
      '2.「洛必达法则」的适用条件是什么？',
      '',
      '### 四、归档',
      '',
      `> 已归档：笔记 #${noteId}《高数极限复习资料》`,
      '',
      '> 当前由**规则引擎**驱动（未接入大模型）。',
    ].join('\n')
    if (archivedNote) archivedNote.content = answer
    const now = new Date().toISOString()
    session.messages.push(
      { id: session.messages.length + 1, role: 'user', content: question, createdAt: now },
      { id: session.messages.length + 2, role: 'assistant', content: answer, trace, finished: true, createdAt: now },
    )
    session.messageCount = session.messages.length
    return ok(res, {
      answer,
      trace,
      finished: true,
      conversationId: session.id,
      sessionId: session.sessionId || String(session.id),
    })
  }

  if (method === 'GET' && path === '/api/archive/notes') {
    const keyword = (url.searchParams.get('keyword') || '').toLowerCase()
    const filtered = state.notes.filter((n) => !keyword || n.title.toLowerCase().includes(keyword) || n.content.toLowerCase().includes(keyword))
    return ok(res, { list: filtered, total: filtered.length, page: 1, size: 10 })
  }
  const noteMatch = path.match(/^\/api\/archive\/notes\/(\d+)$/)
  if (noteMatch && method === 'GET') {
    const item = state.notes.find((n) => String(n.id) === noteMatch[1])
    if (!item) return json(res, 200, { code: 1006, message: '笔记不存在或无权访问', data: null })
    return ok(res, item)
  }
  if (noteMatch && method === 'DELETE') {
    state.notes = state.notes.filter((n) => String(n.id) !== noteMatch[1])
    return ok(res, null)
  }

  if (method === 'GET' && path === '/api/archive/sessions') {
    const list = state.sessions.map(({ messages, ...rest }) => rest)
    return ok(res, { list, total: list.length, page: 1, size: 10 })
  }
  const sessionMatch = path.match(/^\/api\/archive\/sessions\/([^/]+)$/)
  if (sessionMatch && method === 'GET') {
    const item = state.sessions.find(
      (s) => String(s.id) === sessionMatch[1] || String(s.sessionId || '') === sessionMatch[1],
    )
    if (!item) return json(res, 200, { code: 1006, message: '会话不存在或无权访问', data: null })
    return ok(res, item)
  }

  if (method === 'GET' && path === '/api/archive/wrong-questions') {
    return ok(res, { list: state.wrongQuestions, total: state.wrongQuestions.length, page: 1, size: 10 })
  }

  if (method === 'POST' && path === '/api/archive/wrong-questions') {
    const body = JSON.parse((await parseBody(req)).toString('utf8') || '{}')
    const question = String(body.question || '').trim()
    if (!question) return json(res, 400, { code: 1007, message: '请填写题目内容', data: null })
    const courseware = state.coursewares.find((c) => String(c.id) === String(body.coursewareId))
    const item = {
      id: state.wrongQuestions.reduce((max, q) => Math.max(max, Number(q.id) || 0), 0) + 1,
      userId: 1,
      coursewareId: courseware?.id ?? null,
      coursewareName: courseware?.fileName || '',
      question,
      answer: String(body.answer || '').trim(),
      analysis: String(body.analysis || '').trim(),
      conversationId: null,
      createdAt: new Date().toISOString(),
    }
    state.wrongQuestions.unshift(item)
    return ok(res, item)
  }

  json(res, 404, { code: 404, message: `未实现的接口：${method} ${path}`, data: null })
}

export function createMockServer() {
  return http.createServer((req, res) => handle(req, res).catch((error) => {
    json(res, 500, { code: 500, message: error.message, data: null })
  }))
}
