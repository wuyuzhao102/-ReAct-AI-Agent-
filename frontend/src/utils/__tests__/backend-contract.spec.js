import { describe, expect, it } from 'vitest'
import { normalizeCourseware, normalizeKnowledgeNode, normalizeMessage, normalizeSession } from '../normalize'

describe('真实后端契约兼容', () => {
  it('课件响应字段原样转为前端模型', () => {
    const cw = normalizeCourseware({
      id: 12, fileName: '高数.pdf', courseName: '高等数学', fileSize: 1024,
      parseStatus: 1, parseMessage: null, charCount: 100, createdAt: '2026-12-17T10:00:00',
    })
    expect(cw.fileName).toBe('高数.pdf')
    expect(cw.courseName).toBe('高等数学')
    expect(cw.parseMessage).toBe('')
    expect(cw.createdAt).toBe('2026-12-17T10:00:00')
  })

  it('会话保留后端 sessionId 并在缺少时回退到 id', () => {
    const session = normalizeSession({ id: 7, sessionId: 'abc-123', title: '极限复习' })
    expect(session.sessionId).toBe('abc-123')
    expect(session.id).toBe(7)
  })

  it('消息保留 trace 结构字段', () => {
    const msg = normalizeMessage({
      id: 2, role: 'assistant', content: '回答',
      trace: [{ step: 1, thought: '先检索', action: '课件检索', observation: '找到 1 段' }],
      createdAt: '2026-12-17T10:00:00',
    })
    expect(msg.trace[0].step).toBe(1)
    expect(msg.role).toBe('assistant')
  })

  it('知识图谱节点使用后端可选字段', () => {
    const node = normalizeKnowledgeNode({
      id: 3, coursewareId: 1, coursewareName: '高数.pdf', name: '极限',
      parentId: null, masteryLevel: 1, accuracy: 60, section: '1.1',
      questionCount: 5, wrongCount: 2, wrongQuestions: ['#12 题'], relatedConversationId: 128,
    })
    expect(node.coursewareName).toBe('高数.pdf')
    expect(node.masteryLevel).toBe(1)
    expect(node.wrongQuestions).toEqual(['#12 题'])
    expect(node.relatedConversationId).toBe(128)
  })
})
