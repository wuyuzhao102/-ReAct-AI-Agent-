import http from './http'

export function listNotes(params = {}) {
  return http.get('/api/archive/notes', { params })
}

export function getNote(id) {
  return http.get(`/api/archive/notes/${id}`)
}

export function deleteNote(id) {
  return http.delete(`/api/archive/notes/${id}`)
}

export function listSessions(params = {}) {
  return http.get('/api/archive/sessions', { params })
}

export function getSession(id) {
  return http.get(`/api/archive/sessions/${id}`)
}

export function listWrongQuestions(params = {}) {
  return http.get('/api/archive/wrong-questions', { params })
}

export function createWrongQuestion(data) {
  return http.post('/api/archive/wrong-questions', data)
}
