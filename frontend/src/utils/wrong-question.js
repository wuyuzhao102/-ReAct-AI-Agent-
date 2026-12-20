// 与后端 WrongQuestionCreateRequest 的校验上限保持一致，避免前端先于服务端拒绝合法内容。
const QUESTION_MAX = 5000
const ANSWER_MAX = 10000
const ANALYSIS_MAX = 10000

/**
 * 整理错题录入表单为接口载荷，字段名与后端实体保持一致。
 * 题目是错题本的核心信息，空题目不应发出请求。
 */
export function buildWrongQuestionPayload(form = {}) {
  const question = String(form.question ?? '').trim()
  const answer = String(form.answer ?? '').trim()
  const analysis = String(form.analysis ?? '').trim()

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
