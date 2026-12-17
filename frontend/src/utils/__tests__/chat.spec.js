import { describe, expect, it } from 'vitest'
import { buildChatRequest, resolveChatSession } from '../chat'

describe('buildChatRequest', () => {
  it('只提交后端约定的字段，不携带 userId', () => {
    const payload = buildChatRequest({
      sessionId: '  abc-123  ',
      question: '  帮我复习极限  ',
      coursewareId: '12',
    })
    expect(payload).toEqual({
      sessionId: 'abc-123',
      question: '帮我复习极限',
      coursewareId: 12,
    })
    expect(payload).not.toHaveProperty('userId')
  })

  it('未选课件时不提交 coursewareId', () => {
    expect(buildChatRequest({ sessionId: 's-1', question: '问题' })).toEqual({
      sessionId: 's-1',
      question: '问题',
    })
    expect(buildChatRequest({ sessionId: 's-1', question: '问题', coursewareId: '' })).not.toHaveProperty('coursewareId')
  })

  it('非法课件编号不会变成 NaN 传给后端', () => {
    expect(buildChatRequest({ sessionId: 's-1', question: '问题', coursewareId: 'abc' })).not.toHaveProperty('coursewareId')
  })
})

describe('resolveChatSession', () => {
  it('优先采用后端返回的 sessionId', () => {
    expect(resolveChatSession({ sessionId: 'server-1' }, 'client-1')).toBe('server-1')
    expect(resolveChatSession({ sessionId: '  ' }, 'client-1')).toBe('client-1')
    expect(resolveChatSession(null, 'client-1')).toBe('client-1')
    expect(resolveChatSession({ session_id: 'snake-1' }, 'client-1')).toBe('snake-1')
  })
})
