/**
 * 整理对话请求：userId 由 JWT 上下文在后端解析，不从前端传入。
 */
export function buildChatRequest({ sessionId, question, coursewareId }) {
  const payload = {
    sessionId: String(sessionId ?? '').trim(),
    question: String(question ?? '').trim(),
  }
  if (coursewareId !== null && coursewareId !== undefined && coursewareId !== '') {
    const numeric = Number(coursewareId)
    if (Number.isFinite(numeric)) payload.coursewareId = numeric
  }
  return payload
}

/**
 * 后端可能在首轮对话后把客户端临时编号替换为持久化 sessionId，优先使用返回值。
 */
export function resolveChatSession(data, fallbackSessionId) {
  const raw = data && typeof data === 'object'
    ? data.sessionId || data.session_id || ''
    : ''
  const candidate = String(raw || '').trim()
  return candidate || String(fallbackSessionId || '').trim()
}
