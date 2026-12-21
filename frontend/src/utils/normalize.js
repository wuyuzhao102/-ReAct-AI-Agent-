import { normalizeAnswerSource, traceAnswerSource } from './answerSource'

export function pickList(payload) {
  if (Array.isArray(payload)) return payload
  if (payload && Array.isArray(payload.list)) return payload.list
  if (payload && Array.isArray(payload.records)) return payload.records
  if (payload && Array.isArray(payload.items)) return payload.items
  return []
}

export function pickTotal(payload, fallback = 0) {
  if (payload && typeof payload.total === 'number') return payload.total
  return Array.isArray(payload) ? payload.length : fallback
}

export function normalizeCourseware(raw = {}) {
  const parseStatus = raw.parseStatus ?? raw.parse_status
  return {
    ...raw,
    id: raw.id,
    fileName: raw.fileName || raw.file_name || raw.name || '未命名课件',
    courseName: raw.courseName || raw.course_name || '',
    fileSize: raw.fileSize ?? raw.file_size ?? null,
    parseStatus: parseStatus ?? 0,
    parseMessage: raw.parseMessage || raw.parse_message || '',
    charCount: raw.charCount ?? raw.char_count ?? null,
    createdAt: raw.createdAt || raw.created_at || raw.uploadTime || raw.upload_time || null,
  }
}

export function normalizeNote(raw = {}) {
  return {
    ...raw,
    id: raw.id,
    title: raw.title || '未命名笔记',
    content: raw.content || '',
    createdAt: raw.createdAt || raw.created_at || null,
    coursewareId: raw.coursewareId ?? raw.courseware_id ?? null,
    coursewareName: raw.coursewareName || raw.courseware_name || '',
    conversationId: raw.conversationId ?? raw.conversation_id ?? raw.sessionId ?? raw.session_id ?? null,
    sources: raw.sources || raw.references || [],
  }
}

export function normalizeSession(raw = {}) {
  return {
    ...raw,
    id: raw.id,
    sessionId: raw.sessionId || raw.session_id || (raw.id !== null && raw.id !== undefined ? String(raw.id) : null),
    title: raw.title || raw.summary || '未命名对话',
    createdAt: raw.createdAt || raw.created_at || null,
    coursewareId: raw.coursewareId ?? raw.courseware_id ?? null,
    coursewareName: raw.coursewareName || raw.courseware_name || '',
    messageCount: raw.messageCount ?? raw.message_count ?? null,
  }
}

export function normalizeMessage(raw = {}) {
  let trace = raw.trace ?? raw.traceJson ?? raw.trace_json ?? []
  if (typeof trace === 'string') {
    try {
      trace = JSON.parse(trace)
    } catch {
      trace = []
    }
  }
  const normalizedTrace = Array.isArray(trace) ? trace : []
  const answerSource = normalizeAnswerSource(raw.answerSource ?? raw.answer_source ?? raw.sourceType)
    || traceAnswerSource(normalizedTrace)
  return {
    ...raw,
    id: raw.id,
    role: raw.role === 'assistant' ? 'assistant' : 'user',
    content: raw.content || raw.answer || '',
    trace: normalizedTrace,
    finished: raw.finished !== false,
    createdAt: raw.createdAt || raw.created_at || null,
    answerSource,
  }
}

export function normalizeWrongQuestion(raw = {}) {
  return {
    ...raw,
    id: raw.id,
    question: raw.question || raw.title || '',
    answer: raw.answer || '',
    analysis: raw.analysis || '',
    createdAt: raw.createdAt || raw.created_at || null,
    coursewareId: raw.coursewareId ?? raw.courseware_id ?? null,
    coursewareName: raw.coursewareName || raw.courseware_name || '',
    conversationId: raw.conversationId ?? raw.conversation_id ?? null,
  }
}

export function normalizeKnowledgeNode(raw = {}) {
  return {
    ...raw,
    id: raw.id,
    name: raw.name || raw.title || '未命名知识点',
    parentId: raw.parentId ?? raw.parent_id ?? null,
    masteryLevel: raw.masteryLevel ?? raw.mastery_level ?? 0,
    accuracy: raw.accuracy ?? null,
    coursewareId: raw.coursewareId ?? raw.courseware_id ?? null,
    coursewareName: raw.coursewareName || raw.courseware_name || '',
    section: raw.section || '',
    questionCount: raw.questionCount ?? raw.question_count ?? null,
    wrongCount: raw.wrongCount ?? raw.wrong_count ?? null,
    wrongQuestions: raw.wrongQuestions || raw.wrong_questions || [],
    relatedConversationId: raw.relatedConversationId ?? raw.related_conversation_id ?? null,
  }
}
