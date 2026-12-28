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
    expect(store.sessionSaved).toBe(false)
    const second = store.newSession()
    expect(second).not.toBe(first)
    expect(store.sessionId).toBe(second)
    expect(localStorage.getItem('coursemate_chat_session_saved')).toBe('0')
  })

  it('加载后端会话后标记已保存，开启新会话后重置标记', () => {
    const store = useChatStore()
    store.useSession('saved-session')
    expect(store.sessionSaved).toBe(true)
    expect(localStorage.getItem('coursemate_chat_session_saved')).toBe('1')
    store.newSession()
    expect(store.sessionSaved).toBe(false)
  })

  it('旧版本已有会话编号时默认尝试恢复', () => {
    localStorage.setItem('coursemate_chat_session', 'legacy-session')
    setActivePinia(createPinia())
    const store = useChatStore()
    expect(store.sessionSaved).toBe(true)
  })

  it('退出登录时清空当前课件并开启未保存的新会话', () => {
    const store = useChatStore()
    store.setActiveCourseware({ id: 3, fileName: '高数.pdf' })
    store.useSession('old-session')
    store.reset()
    expect(store.activeCourseware).toBeNull()
    expect(store.sessionId).not.toBe('old-session')
    expect(store.sessionSaved).toBe(false)
  })

  it('预填问题读取后清空', () => {
    const store = useChatStore()
    store.setPrefillQuestion('讲解洛必达法则')
    expect(store.consumePrefillQuestion()).toBe('讲解洛必达法则')
    expect(store.consumePrefillQuestion()).toBe('')
  })
})
