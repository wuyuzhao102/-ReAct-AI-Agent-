// 与后端 WrongQuestionCreateRequest 的校验上限保持一致，避免前端先于服务端拒绝合法内容。
const QUESTION_MAX = 5000
const ANSWER_MAX = 10000
const ANALYSIS_MAX = 10000

const QUESTION_WORDS = ['题目', '题干', '原题', '问题', '试题']
const ANSWER_WORDS = ['参考答案', '正确答案', '标准答案', '最终答案', '答案', '答']
const ANALYSIS_WORDS = ['详细解析', '解析', '详解', '解题思路', '解题过程', '解答', '分析', '错因', '易错点', '解']

// 长词优先，避免「参考答案」只被匹配成「答案」。
function wordsPattern(words) {
  return [...words].sort((a, b) => b.length - a.length).join('|')
}

const SECTION_WORDS = wordsPattern([...QUESTION_WORDS, ...ANSWER_WORDS, ...ANALYSIS_WORDS])
// 标签和冒号之间可能夹着括号备注，如「参考答案（课件「例 6」）：」，这段备注不应阻断标签识别。
const LABEL_NOTE = `(?:[（(][^）)\\n]{0,60}[）)])?`
const SECTION_LABEL = `(?:【[ \\t]*(${SECTION_WORDS})[ \\t]*】|(${SECTION_WORDS})[ \\t]*${LABEL_NOTE}[ \\t]*(?:\\*\\*|__)?[ \\t]*[:：]|(${SECTION_WORDS})[ \\t]*${LABEL_NOTE}[ \\t]*(?:\\*\\*|__)?[ \\t]*(?=\\r?$))`
const LINE_SECTION_RE = new RegExp(
  `^[ \\t]*(?:#{1,6}[ \\t]*)?(?:[-*•][ \\t]+)?(?:(?:\\d{1,3}[.、．)）]|（\\d{1,3}）|\\(\\d{1,3}\\))[ \\t]*)?(?:\\*\\*|__)?${SECTION_LABEL}[ \\t]*(?:\\*\\*|__)?[ \\t]*`,
  'gm',
)
const INLINE_SECTION_RE = new RegExp(
  `(?:^|[\\s；;。])(?:【[ \\t]*(${SECTION_WORDS})[ \\t]*】|(${SECTION_WORDS})[ \\t]*${LABEL_NOTE}[ \\t]*(?:\\*\\*|__)?[ \\t]*[:：])[ \\t]*(?:\\*\\*|__)?[ \\t]*`,
  'g',
)

const ZERO_WIDTH_RE = /[\u200b-\u200d\ufeff]/g
const OPTION_MARK_RE = /(^|[\s，,；;])([A-H])[ \t]*[.．、)）][ \t]*/g
const SENTENCE_END_RE = /[。！？；;!?.]$/
const COLON_END_RE = /[:：]$/
const BLOCK_START_RE = /^(?:#{1,6}[ \t]|[-*•][ \t]|>[ \t]|\||```)/
const LIST_START_RE = /^(?:[A-H][.．、)）]|[（(]\d{1,3}[）)]|\d{1,3}[.、．)）](?:[ \t]|$))/
const PUNCT_START_RE = /^[)\]）】》,.;:!?，。、；：！？+\-−=×·/（(【\[]/
const FRAGMENT_TAIL_RE = /(?:[=+\-−/×·(（\[]|→[^\s，。；、]{1,10})$/
const BARE_LABEL_RE = new RegExp(
  `^(?:\\*\\*|__)?[ \\t]*(?:【[ \\t]*(?:${SECTION_WORDS})[ \\t]*】|(?:${SECTION_WORDS})[ \\t]*${LABEL_NOTE}[ \\t]*(?:\\*\\*|__)?)[ \\t]*[:：]?$`,
)

function sectionKind(word) {
  if (QUESTION_WORDS.includes(word)) return 'question'
  if (ANSWER_WORDS.includes(word)) return 'answer'
  return 'analysis'
}

// 标签整段被加粗包裹（如 **答案：B**）时，字段末尾会残留落单的 ** 或 __，这里只清理首尾成不了对的标记。
function stripDanglingEmphasis(text) {
  let out = text
  for (const mark of ['**', '__']) {
    for (;;) {
      const count = out.split(mark).length - 1
      if (count % 2 === 0) break
      if (out.endsWith(mark)) out = out.slice(0, -mark.length).trimEnd()
      else if (out.startsWith(mark)) out = out.slice(mark.length).trimStart()
      else break
    }
  }
  return out
}

// 把「A. … B. … C. … D. …」挤在同一行的选项拆成逐行，便于阅读和后续编辑。
function splitInlineOptions(line) {
  const marks = Array.from(line.matchAll(OPTION_MARK_RE))
  if (marks.length < 3) return line
  const letters = marks.map((match) => match[2])
  const ordered = letters.every((letter, index) => index === 0 || letter.charCodeAt(0) === letters[index - 1].charCodeAt(0) + 1)
  if (!ordered) return line

  const pieces = []
  let cursor = 0
  for (const match of marks) {
    const letterPos = match.index + match[1].length
    pieces.push(line.slice(cursor, letterPos).trim())
    cursor = letterPos
  }
  pieces.push(line.slice(cursor).trim())
  return pieces.filter(Boolean).join('\n')
}

// 统一选项标记写法：A、 / A) / A． 一律改成 A.
function normalizeOptionLine(line) {
  const match = line.match(/^([ \t]*)([A-H])[ \t]*[.、．)）][ \t]*/)
  if (!match) return line
  return `${match[1]}${match[2]}. ${line.slice(match[0].length)}`.replace(/\.\s+$/, '.')
}

function normalizeOptions(text) {
  const lines = []
  for (const line of text.split('\n')) {
    for (const item of splitInlineOptions(line).split('\n')) lines.push(item)
  }
  // 至少出现两个选项才按选项整理，避免把题干里「A、B 两点…」误改成「A. B 两点…」。
  const optionLetters = new Set(
    lines
      .map((line) => line.match(/^([ \t]*)([A-H])[ \t]*[.．、)）][ \t]*/))
      .filter(Boolean)
      .map((match) => match[2]),
  )
  if (optionLetters.size < 2) return lines.join('\n')
  const normalized = lines.map(normalizeOptionLine)
  const compact = []
  for (let index = 0; index < normalized.length; index += 1) {
    const line = normalized[index]
    // 题干和选项之间原本可能夹着空行，整理选项时去掉，让 A/B/C/D 紧跟题干对齐。
    if (line === '' && /^[ \t]*[A-H][.．、)）]/.test(normalized[index + 1] ?? '')) continue
    compact.push(line)
  }
  return compact.join('\n')
}

function startsWithSectionLabel(line) {
  LINE_SECTION_RE.lastIndex = 0
  const matched = LINE_SECTION_RE.test(line)
  LINE_SECTION_RE.lastIndex = 0
  return matched
}

// 网页/公式（MathJax）复制会把一句话拆成每个 token 一行并夹零宽字符，这里判断两行之间是否该断开。
function isHardBreak(prevLine, nextLine, hadBlank) {
  if (startsWithSectionLabel(nextLine)) return true
  if (BLOCK_START_RE.test(nextLine) || LIST_START_RE.test(nextLine)) return true
  if (SENTENCE_END_RE.test(prevLine) || COLON_END_RE.test(prevLine)) return true
  if (/^#{1,6}[ \t]/.test(prevLine) || prevLine.startsWith('|') || prevLine.startsWith('```')) return true
  if (BARE_LABEL_RE.test(prevLine)) return true
  if (!hadBlank) return false
  const prevLooksFragment = prevLine.length <= 14 || FRAGMENT_TAIL_RE.test(prevLine)
  const nextLooksFragment = PUNCT_START_RE.test(nextLine)
  return !(prevLooksFragment || nextLooksFragment)
}

function joinFragment(left, right) {
  if (!left) return right
  if (/[（(\[【{]$/.test(left)) return left + right
  if (/^[)\]）】》,.;:!?，。、；：！？=+\-−×·/]/.test(right)) return left + right
  return `${left} ${right}`
}

function reflowFragmentedLines(text) {
  let out = ''
  let hadBlank = false
  for (const rawLine of text.split('\n')) {
    const line = rawLine.trim()
    if (!line) {
      if (out) hadBlank = true
      continue
    }
    if (!out) {
      out = line
      hadBlank = false
      continue
    }
    const prevLine = out.slice(out.lastIndexOf('\n') + 1)
    if (isHardBreak(prevLine, line, hadBlank)) out += (hadBlank ? '\n\n' : '\n') + line
    else out = joinFragment(out, line)
    hadBlank = false
  }
  return out
}

/**
 * 统一错题文本格式：换行符、空白、LaTeX 分隔符与选择题选项写法。
 * 解析和保存共用同一套规范，保证复制出去的文本再粘贴回来能被原样识别。
 */
export function normalizeWrongQuestionText(input = '', { options = false } = {}) {
  let text = String(input ?? '')
    .replace(/\r\n?/g, '\n')
    .replace(ZERO_WIDTH_RE, '')
    .replace(/[\u00a0\u3000]/g, ' ')
    // 统一成前端 Markdown 渲染器认识的 $...$ / $$...$$，并跳过公式里的换行标记 \\[4pt]
    .replace(/(?<!\\)\\\[([\s\S]*?)(?<!\\)\\\]/g, (_, body) => `$$${body.trim()}$$`)
    .replace(/(?<!\\)\\\(([\s\S]*?)(?<!\\)\\\)/g, (_, body) => `$${body.trim()}$`)
    .split('\n')
    .map((line) => line.replace(/[ \t]+$/, ''))
    .join('\n')
    .replace(/\n{3,}/g, '\n\n')
    .trim()

  text = stripDanglingEmphasis(text)
  text = reflowFragmentedLines(text)
  if (options) text = normalizeOptions(text)
  return text.trim()
}

function normalizeField(kind, text) {
  return normalizeWrongQuestionText(text, { options: kind === 'question' })
}

function parseSections(raw, matches) {
  const result = { question: '', answer: '', analysis: '' }
  if (!matches.length) return result

  const firstWord = matches[0][1] || matches[0][2] || matches[0][3]
  const firstKind = sectionKind(firstWord)
  const prefix = raw.slice(0, matches[0].index).trim()
  if (prefix && firstKind !== 'question') result.question = normalizeField('question', prefix)

  matches.forEach((match, index) => {
    const word = match[1] || match[2] || match[3]
    if (!word) return
    const kind = sectionKind(word)
    const contentStart = match.index + match[0].length
    const contentEnd = index + 1 < matches.length ? matches[index + 1].index : raw.length
    const content = normalizeField(kind, raw.slice(contentStart, contentEnd))
    if (!content) return
    // 同一栏出现多次（如「解：…」后面又跟「易错点：…」）时，保留后出现段落的标签，避免语义丢失。
    const segment = result[kind] ? `${word}：${content}` : content
    result[kind] = result[kind] ? `${result[kind]}\n\n${segment}` : segment
  })

  return result
}

/**
 * 从整段粘贴内容中拆分题目、答案和解析，并顺手把格式规范化。
 * 识别失败时把整段文本作为题目，避免用户粘贴后还要重新清空输入。
 */
export function parseWrongQuestionText(input = '') {
  const raw = normalizeWrongQuestionText(input)
  const empty = { question: '', answer: '', analysis: '' }
  if (!raw) return empty

  const lineMatches = Array.from(raw.matchAll(LINE_SECTION_RE))
  let parsed = parseSections(raw, lineMatches)
  if (lineMatches.length < 2) {
    const inlineMatches = Array.from(raw.matchAll(INLINE_SECTION_RE))
    if (inlineMatches.length > lineMatches.length) {
      parsed = parseSections(raw, inlineMatches)
    }
  }

  if (!parsed.question && !parsed.answer && !parsed.analysis) {
    return { ...empty, question: normalizeField('question', raw) }
  }
  return parsed
}

/**
 * 生成错题录入可识别的标准文本：题目 / 答案 / 解析 三个标签各占一行。
 * 复制到剪贴板后粘贴进「错题本 → 录入错题」，会自动拆回三栏。
 */
export function formatWrongQuestionText(record = {}) {
  const blocks = []
  const question = normalizeField('question', record.question)
  const answer = normalizeField('answer', record.answer)
  const analysis = normalizeField('analysis', record.analysis)
  if (question) blocks.push(`题目：\n${question}`)
  if (answer) blocks.push(`答案：\n${answer}`)
  if (analysis) blocks.push(`解析：\n${analysis}`)
  return blocks.join('\n\n')
}

/**
 * 整理错题录入表单为接口载荷，字段名与后端实体保持一致。
 * 题目是错题本的核心信息，空题目不应发出请求。
 */
export function buildWrongQuestionPayload(form = {}) {
  const question = normalizeField('question', form.question)
  const answer = normalizeField('answer', form.answer)
  const analysis = normalizeField('analysis', form.analysis)

  if (!question) throw new Error('请填写题目内容')
  if (question.length > QUESTION_MAX) throw new Error(`题目内容请控制在 ${QUESTION_MAX} 字以内`)
  if (answer.length > ANSWER_MAX) throw new Error(`参考答案请控制在 ${ANSWER_MAX} 字以内`)
  if (analysis.length > ANALYSIS_MAX) throw new Error(`解析请控制在 ${ANALYSIS_MAX} 字以内`)

  let coursewareId = null
  if (form.coursewareId !== '' && form.coursewareId !== null && form.coursewareId !== undefined) {
    const parsed = Number(form.coursewareId)
    coursewareId = Number.isFinite(parsed) ? parsed : null
  }

  const payload = { question, answer, analysis, coursewareId }
  if (form.knowledgeNodeId !== '' && form.knowledgeNodeId !== null && form.knowledgeNodeId !== undefined) {
    const parsed = Number(form.knowledgeNodeId)
    if (Number.isFinite(parsed)) payload.knowledgeNodeId = parsed
  }
  return payload
}

export const WRONG_QUESTION_LIMITS = {
  question: QUESTION_MAX,
  answer: ANSWER_MAX,
  analysis: ANALYSIS_MAX,
}
