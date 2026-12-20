import http from './http'

// 知识图谱节点由课件小节生成，接口约定：GET /api/graph/nodes?coursewareId=
export function listKnowledgeNodes(coursewareId) {
  return http.get('/api/graph/nodes', { params: { coursewareId } })
}

// 手动标记/取消“已掌握”；新增关联错题后，后端会重新把节点记为薄弱。
export function updateKnowledgeNodeMastery(nodeId, mastered) {
  return http.put(`/api/graph/nodes/${nodeId}/mastery`, { mastered })
}
