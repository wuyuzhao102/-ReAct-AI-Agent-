import { defineStore } from 'pinia'

const ACTIVE_COURSE_KEY = 'coursemate_active_courseware'
const SESSION_KEY = 'coursemate_chat_session'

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

export const useChatStore = defineStore('chat', {
  state: () => ({
    activeCourseware: readActiveCourse(),
    sessionId: localStorage.getItem(SESSION_KEY) || createSessionId(),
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
      localStorage.setItem(SESSION_KEY, this.sessionId)
      return this.sessionId
    },
    useSession(sessionId) {
      if (!sessionId) return
      this.sessionId = String(sessionId)
      localStorage.setItem(SESSION_KEY, this.sessionId)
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
