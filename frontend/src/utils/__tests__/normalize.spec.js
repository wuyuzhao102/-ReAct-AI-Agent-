import { describe, expect, it } from 'vitest'
import {
  normalizeCourseware,
  normalizeKnowledgeNode,
  normalizeMessage,
  normalizeNote,
  normalizeSession,
  normalizeWrongQuestion,
  pickList,
  pickTotal,
} from '../normalize'
import { extensionOf, formatFileSize } from '../format'
import { normalizeParseStatus, PARSE_STATUS } from '../constants'

describe('normalize 列表与实体', () => {
  it('兼容 list 数组与裸数组', () => {
    expect(pickList({ list: [{ id: 1 }], total: 3 })).toHaveLength(1)
    expect(pickTotal({ list: [{ id: 1 }], total: 3 })).toBe(3)
    expect(pickList([{ id: 2 }])).toHaveLength(1)
    expect(pickList(null)).toEqual([])
  })

  it('课件字段兼容驼峰与下划线', () => {
    const cw = normalizeCourseware({
      id: 7,
      file_name: '高数.pdf',
      course_name: '高等数学',
      file_size: 1048576,
      parse_status: 1,
      parse_message: '',
      char_count: 4218,
      created_at: '2026-11-28T14:20:00+08:00',
    })
    expect(cw.fileName).toBe('高数.pdf')
    expect(cw.courseName).toBe('高等数学')
    expect(cw.parseStatus).toBe(1)
    expect(cw.charCount).toBe(4218)
    expect(cw.fileSize).toBe(1048576)
  })

  it('解析状态兼容数字与字符串枚举', () => {
    expect(normalizeParseStatus(0)).toBe(PARSE_STATUS.PARSING)
    expect(normalizeParseStatus('DONE')).toBe(PARSE_STATUS.DONE)
    expect(normalizeParseStatus('failed')).toBe(PARSE_STATUS.FAILED)
    expect(normalizeParseStatus(null)).toBe(PARSE_STATUS.PARSING)
  })

  it('笔记与错题补齐默认值并保留溯源字段', () => {
    const note = normalizeNote({ id: 47, title: '高数笔记', courseware_name: '高数.pdf', conversation_id: 128 })
    expect(note.coursewareName).toBe('高数.pdf')
    expect(note.conversationId).toBe(128)
    expect(note.content).toBe('')
    const wrong = normalizeWrongQuestion({ id: 3, question: '求极限', answer: '1', analysis: '等价无穷小' })
    expect(wrong.question).toBe('求极限')
    expect(wrong.answer).toBe('1')
  })

  it('历史对话消息解析 trace JSON 字符串', () => {
    const msg = normalizeMessage({
      id: 1,
      role: 'assistant',
      content: '回答',
      trace_json: JSON.stringify([{ step: 1, thought: '先检索', action: '课件检索' }]),
      finished: false,
    })
    expect(msg.trace).toHaveLength(1)
    expect(msg.trace[0].action).toBe('课件检索')
    expect(msg.finished).toBe(false)
  })

  it('知识图谱节点兼容层级和掌握度字段', () => {
    const node = normalizeKnowledgeNode({ id: 2, name: '洛必达法则', parent_id: 1, mastery_level: 1, accuracy: 60 })
    expect(node.parentId).toBe(1)
    expect(node.masteryLevel).toBe(1)
    expect(node.accuracy).toBe(60)
  })

  it('会话与文件名工具函数', () => {
    const session = normalizeSession({ id: 9, title: '极限复习', courseware_name: '高数.pdf' })
    expect(session.coursewareName).toBe('高数.pdf')
    expect(extensionOf('A.PDF')).toBe('pdf')
    expect(formatFileSize(1048576)).toBe('1.0 MB')
    expect(formatFileSize(2048)).toBe('2.0 KB')
  })
})
