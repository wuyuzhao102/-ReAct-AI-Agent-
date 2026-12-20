import { describe, expect, it } from 'vitest'
import { buildWrongQuestionPayload, WRONG_QUESTION_LIMITS } from '../wrong-question'

describe('buildWrongQuestionPayload', () => {
  it('去除首尾空白并保留题目、答案、解析', () => {
    const payload = buildWrongQuestionPayload({
      question: '  求极限  ',
      answer: ' 1 ',
      analysis: ' 等价无穷小 ',
      coursewareId: 1,
    })
    expect(payload).toEqual({
      question: '求极限',
      answer: '1',
      analysis: '等价无穷小',
      coursewareId: 1,
    })
  })

  it('题目为空时给出明确中文提示', () => {
    expect(() => buildWrongQuestionPayload({ question: '   ' })).toThrow('请填写题目内容')
  })

  it('题目超长时拒绝提交', () => {
    const longText = '题'.repeat(WRONG_QUESTION_LIMITS.question + 1)
    expect(() => buildWrongQuestionPayload({ question: longText })).toThrow('题目内容请控制在')
  })

  it('答案与解析超长时拒绝提交', () => {
    expect(() =>
      buildWrongQuestionPayload({ question: '题', answer: '答'.repeat(WRONG_QUESTION_LIMITS.answer + 1) }),
    ).toThrow('参考答案请控制在')
    expect(() =>
      buildWrongQuestionPayload({ question: '题', analysis: '析'.repeat(WRONG_QUESTION_LIMITS.analysis + 1) }),
    ).toThrow('解析请控制在')
  })

  it('未选择课件时 coursewareId 为 null，非法值回退为 null', () => {
    expect(buildWrongQuestionPayload({ question: '题' }).coursewareId).toBeNull()
    expect(buildWrongQuestionPayload({ question: '题', coursewareId: '' }).coursewareId).toBeNull()
    expect(buildWrongQuestionPayload({ question: '题', coursewareId: 'abc' }).coursewareId).toBeNull()
  })

  it('选择了知识点时提交 knowledgeNodeId，未选择时不附加该字段', () => {
    const payload = buildWrongQuestionPayload({
      question: '题',
      coursewareId: 1,
      knowledgeNodeId: '5',
    })
    expect(payload.knowledgeNodeId).toBe(5)
    expect(buildWrongQuestionPayload({ question: '题' })).not.toHaveProperty('knowledgeNodeId')
    expect(buildWrongQuestionPayload({ question: '题', knowledgeNodeId: 'abc' })).not.toHaveProperty('knowledgeNodeId')
  })
})
