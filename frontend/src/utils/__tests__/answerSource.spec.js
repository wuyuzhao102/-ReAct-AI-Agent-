import { describe, expect, it } from 'vitest'
import {
  ANSWER_SOURCE,
  answerSourceMeta,
  normalizeAnswerSource,
  traceAnswerSource,
} from '../answerSource'
import { normalizeMessage } from '../normalize'

describe('回答来源工具', () => {
  it('兼容后端枚举、别名与空值', () => {
    expect(normalizeAnswerSource('courseware_plus_general')).toBe(ANSWER_SOURCE.COURSEWARE_GENERAL)
    expect(normalizeAnswerSource('mixed')).toBe(ANSWER_SOURCE.COURSEWARE_GENERAL)
    expect(normalizeAnswerSource('general')).toBe(ANSWER_SOURCE.GENERAL)
    expect(normalizeAnswerSource('unknown')).toBe(ANSWER_SOURCE.UNKNOWN)
    expect(normalizeAnswerSource('')).toBe('')
    expect(normalizeAnswerSource(null)).toBe('')
  })

  it('从思维轨迹最后一步取出 sourceType', () => {
    const trace = [
      { step: 1, action: '课件检索', observation: '命中' },
      { step: 2, sourceType: 'general_knowledge' },
      { step: 3, sourceType: 'unknown' },
    ]
    expect(traceAnswerSource(trace)).toBe(ANSWER_SOURCE.GENERAL)
  })

  it('四类来源有各自的徽章文案和样式', () => {
    expect(answerSourceMeta('courseware').label).toBe('基于课件原文')
    expect(answerSourceMeta('courseware').tone).toBe('trusted')
    expect(answerSourceMeta('courseware_plus_general').label).toBe('课件+通用知识')
    expect(answerSourceMeta('courseware_plus_general').tone).toBe('mixed')
    expect(answerSourceMeta('general_knowledge').label).toBe('通用知识补充')
    expect(answerSourceMeta('general_knowledge').tone).toBe('general')
    expect(answerSourceMeta('none').label).toBe('课件未覆盖')
    expect(answerSourceMeta('none').tone).toBe('caution')
  })

  it('旧消息缺少来源字段时回退到课件命中判断', () => {
    const hitTrace = [{ step: 1, action: '课件检索', observation: '找到【1】极限' }]
    const missTrace = [{ step: 1, action: '课件检索', observation: '未在课件中找到' }]
    expect(answerSourceMeta('', hitTrace).label).toBe('基于课件原文')
    expect(answerSourceMeta('', missTrace).label).toBe('未命中课件原文')
  })

  it('历史消息归一化保留来源字段并可从轨迹恢复', () => {
    const explicit = normalizeMessage({ role: 'assistant', content: '回答', answerSource: 'none' })
    expect(explicit.answerSource).toBe('none')
    const fromTrace = normalizeMessage({
      role: 'assistant',
      content: '回答',
      trace: [{ step: 1, sourceType: 'courseware_plus_general' }],
    })
    expect(fromTrace.answerSource).toBe('courseware_plus_general')
  })
})
