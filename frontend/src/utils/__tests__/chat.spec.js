import { describe, expect, it } from 'vitest'
import { buildChatRequest, normalizeAnswerMode, resolveArchiveNote, resolveChatSession } from '../chat'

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
      answerMode: 'hybrid',
    })
    expect(payload).not.toHaveProperty('userId')
  })

  it('未选课件时不提交 coursewareId', () => {
    expect(buildChatRequest({ sessionId: 's-1', question: '问题' })).toEqual({
      sessionId: 's-1',
      question: '问题',
      answerMode: 'hybrid',
    })
    expect(buildChatRequest({ sessionId: 's-1', question: '问题', coursewareId: '' })).not.toHaveProperty('coursewareId')
  })

  it('非法课件编号不会变成 NaN 传给后端', () => {
    expect(buildChatRequest({ sessionId: 's-1', question: '问题', coursewareId: 'abc' })).not.toHaveProperty('coursewareId')
  })

  it('提交选择回答模式，非法值回退到 hybrid', () => {
    expect(buildChatRequest({ sessionId: 's-1', question: '问题', answerMode: 'courseware' }).answerMode)
      .toBe('courseware')
    expect(buildChatRequest({ sessionId: 's-1', question: '问题', answerMode: 'unknown' }).answerMode)
      .toBe('hybrid')
    expect(normalizeAnswerMode(undefined)).toBe('hybrid')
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

describe('resolveArchiveNote', () => {
  it('直接使用后端返回的真实归档编号', () => {
    expect(resolveArchiveNote({ archiveNoteId: 47 })).toEqual({ present: true, id: 47 })
    expect(resolveArchiveNote({ archive_note_id: 48 })).toEqual({ present: true, id: 48 })
  })

  it('字段存在但为 null 表示归档失败，不能触发回查', () => {
    expect(resolveArchiveNote({ archiveNoteId: null })).toEqual({ present: true, id: null })
  })

  it('旧版后端没有该字段时标记为不存在', () => {
    expect(resolveArchiveNote({ answer: '旧响应' })).toEqual({ present: false, id: null })
    expect(resolveArchiveNote(null)).toEqual({ present: false, id: null })
  })
})
