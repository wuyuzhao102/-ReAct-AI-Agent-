import { defineStore } from 'pinia'

const ACTIVE_COURSE_KEY = 'coursemate_active_courseware'
const SESSION_KEY = 'coursemate_chat_session'
const SESSION_SAVED_KEY = 'coursemate_chat_session_saved'

export function createSessionId() {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID()
  }
  return `s-${Date.now()}-${Math.random().toString(16).slice(2)}`
}

function readActiveCourse() {
  try {
    const raw = localStorage.getItem(ACTIVE_COURSE_KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

function readSessionSaved() {
  if (!localStorage.getItem(SESSION_KEY)) return false
  // 兼容旧版本：没有该标记但已有会话编号时，仍尝试从后端恢复一次。
  return localStorage.getItem(SESSION_SAVED_KEY) !== '0'
}

export const useChatStore = defineStore('chat', {
  state: () => ({
    activeCourseware: readActiveCourse(),
    sessionId: localStorage.getItem(SESSION_KEY) || createSessionId(),
    sessionSaved: readSessionSaved(),
    prefillQuestion: '',
  }),
  actions: {
    setActiveCourseware(courseware) {
      if (!courseware) {
        this.activeCourseware = null
        localStorage.removeItem(ACTIVE_COURSE_KEY)
        return
      }
      const active = {
        id: courseware.id,
        fileName: courseware.fileName || courseware.file_name || courseware.title || '',
        courseName: courseware.courseName || courseware.course_name || '',
      }
      const charCount = courseware.charCount ?? courseware.char_count ?? null
      if (charCount !== null) active.charCount = charCount
      this.activeCourseware = active
      if (this.activeCourseware) {
        localStorage.setItem(ACTIVE_COURSE_KEY, JSON.stringify(this.activeCourseware))
      } else {
        localStorage.removeItem(ACTIVE_COURSE_KEY)
      }
    },
    ensureSession() {
      if (!this.sessionId) {
        this.sessionId = createSessionId()
      }
      localStorage.setItem(SESSION_KEY, this.sessionId)
      return this.sessionId
    },
    newSession() {
      this.sessionId = createSessionId()
      this.sessionSaved = false
      localStorage.setItem(SESSION_KEY, this.sessionId)
      localStorage.setItem(SESSION_SAVED_KEY, '0')
      return this.sessionId
    },
    useSession(sessionId) {
      if (!sessionId) return
      this.sessionId = String(sessionId)
      this.sessionSaved = true
      localStorage.setItem(SESSION_KEY, this.sessionId)
      localStorage.setItem(SESSION_SAVED_KEY, '1')
    },
    reset() {
      this.activeCourseware = null
      localStorage.removeItem(ACTIVE_COURSE_KEY)
      this.newSession()
    },
    setPrefillQuestion(question) {
      this.prefillQuestion = question || ''
    },
    consumePrefillQuestion() {
      const q = this.prefillQuestion
      this.prefillQuestion = ''
      return q
    },
  },
})
