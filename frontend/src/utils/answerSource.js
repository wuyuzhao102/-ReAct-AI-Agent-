export const ANSWER_SOURCE = Object.freeze({
  COURSEWARE: 'courseware',
  COURSEWARE_GENERAL: 'courseware_plus_general',
  GENERAL: 'general_knowledge',
  NONE: 'none',
  UNKNOWN: 'unknown',
})

const SOURCE_ALIASES = {
  courseware: ANSWER_SOURCE.COURSEWARE,
  courseware_plus_general: ANSWER_SOURCE.COURSEWARE_GENERAL,
  'courseware+general': ANSWER_SOURCE.COURSEWARE_GENERAL,
  mixed: ANSWER_SOURCE.COURSEWARE_GENERAL,
  general_knowledge: ANSWER_SOURCE.GENERAL,
  general: ANSWER_SOURCE.GENERAL,
  none: ANSWER_SOURCE.NONE,
  unknown: ANSWER_SOURCE.UNKNOWN,
}

const SOURCE_META = {
  [ANSWER_SOURCE.COURSEWARE]: {
    label: '基于课件原文',
    tone: 'trusted',
    icon: 'CircleCheckFilled',
  },
  [ANSWER_SOURCE.COURSEWARE_GENERAL]: {
    label: '课件+通用知识',
    tone: 'mixed',
    icon: 'InfoFilled',
  },
  [ANSWER_SOURCE.GENERAL]: {
    label: '通用知识补充',
    tone: 'general',
    icon: 'InfoFilled',
  },
  [ANSWER_SOURCE.NONE]: {
    label: '课件未覆盖',
    tone: 'caution',
    icon: 'InfoFilled',
  },
}

export function normalizeAnswerSource(value) {
  const key = String(value ?? '').trim().toLowerCase()
  return SOURCE_ALIASES[key] || ''
}

export function traceAnswerSource(trace) {
  if (!Array.isArray(trace)) return ''
  for (let index = trace.length - 1; index >= 0; index -= 1) {
    const step = trace[index]
    const code = normalizeAnswerSource(step?.sourceType ?? step?.source_type)
    if (code && code !== ANSWER_SOURCE.UNKNOWN) return code
  }
  return ''
}

// 旧版消息没有 sourceType：保持原来的判定方式，命中课件原文才显示可信徽章。
export function hasCoursewareHit(trace) {
  const steps = Array.isArray(trace) ? trace : []
  const search = steps.find((step) => step?.action === '课件检索')
  if (!search?.observation) return false
  const text = String(search.observation)
  return !text.includes('未在课件中找到') && !text.includes('未找到') && (text.match(/【\d+】/g) || []).length > 0
}

export function answerSourceMeta(value, trace = []) {
  let code = normalizeAnswerSource(value)
  if (!code || code === ANSWER_SOURCE.UNKNOWN) {
    code = traceAnswerSource(trace)
  }
  if (!code) {
    return hasCoursewareHit(trace)
      ? { code: ANSWER_SOURCE.COURSEWARE, ...SOURCE_META[ANSWER_SOURCE.COURSEWARE] }
      : { code: '', label: '未命中课件原文', tone: 'caution', icon: 'InfoFilled' }
  }
  const meta = SOURCE_META[code] || SOURCE_META[ANSWER_SOURCE.NONE]
  return { code, ...meta }
}
