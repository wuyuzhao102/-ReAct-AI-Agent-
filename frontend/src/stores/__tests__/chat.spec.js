import { beforeEach, describe, expect, it } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { useChatStore } from '../chat'

describe('useChatStore', () => {
  beforeEach(() => {
    localStorage.clear()
    setActivePinia(createPinia())
  })

  it('记录选中课件并持久化', () => {
    const store = useChatStore()
    store.setActiveCourseware({ id: 3, fileName: '高数.pdf' })
    expect(store.activeCourseware).toEqual({ id: 3, fileName: '高数.pdf', courseName: '' })
    expect(JSON.parse(localStorage.getItem('coursemate_active_courseware')).id).toBe(3)
  })

  it('保证会话编号存在并可开启新会话', () => {
    const store = useChatStore()
    const first = store.ensureSession()
    expect(first).toBeTruthy()
    const second = store.newSession()
    expect(second).not.toBe(first)
    expect(store.sessionId).toBe(second)
  })

  it('预填问题读取后清空', () => {
    const store = useChatStore()
    store.setPrefillQuestion('讲解洛必达法则')
    expect(store.consumePrefillQuestion()).toBe('讲解洛必达法则')
    expect(store.consumePrefillQuestion()).toBe('')
  })
})
