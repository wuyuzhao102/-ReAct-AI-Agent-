import http from './http'

// 知识图谱节点由课件小节生成，接口约定：GET /api/graph/nodes?coursewareId=
export function listKnowledgeNodes(coursewareId) {
  return http.get('/api/graph/nodes', { params: { coursewareId } })
}
