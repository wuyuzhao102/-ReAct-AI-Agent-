import http from './http'

export function login(data) {
  return http.post('/api/auth/login', data)
}

export function register(data) {
  return http.post('/api/auth/register', data)
}

export function changePassword(data) {
  return http.post('/api/auth/password', data)
}

export function getCurrentUser() {
  return http.get('/api/auth/me')
}

export function getHealth() {
  return http.get('/api/health')
}
