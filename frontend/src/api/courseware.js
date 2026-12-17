import http from './http'

export function listCourseware(params = {}) {
  return http.get('/api/courseware/list', { params })
}

export function getCourseware(id) {
  return http.get(`/api/courseware/${id}`)
}

export function uploadCourseware(file, courseName, onProgress) {
  const formData = new FormData()
  formData.append('file', file)
  if (courseName) {
    formData.append('courseName', courseName)
  }
  return http.post('/api/courseware/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: (event) => {
      if (!event.total || typeof onProgress !== 'function') return
      onProgress(Math.min(100, Math.round((event.loaded / event.total) * 100)))
    },
  })
}

export function deleteCourseware(id) {
  return http.delete(`/api/courseware/${id}`)
}

export function downloadCourseware(id) {
  return http.get(`/api/courseware/${id}/download`, { responseType: 'blob' })
}
