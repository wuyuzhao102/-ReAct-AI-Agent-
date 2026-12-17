import http from './http'

// 前端只调用 Java 业务层，由业务层转发到 Python 智能体。
export function sendChat(data) {
  return http.post('/api/chat/send', data)
}
