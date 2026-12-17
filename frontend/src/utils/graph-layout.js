export const NODE_WIDTH = 142
export const NODE_HEIGHT = 40
const H_GAP = 16
const V_GAP = 86
const PADDING_X = 40
const PADDING_Y = 40
const MIN_CANVAS_WIDTH = 900
const MIN_CANVAS_HEIGHT = 520

/**
 * 将扁平的 parentId 节点列表排布为树形坐标。
 * 采用「后序遍历定叶子、父节点取子节点中点」的简化 Reingold-Tilford 布局；
 * 含环或孤儿父级时回退为根节点，保证永不递归死循环。
 */
export function buildGraphLayout(rawNodes) {
  const nodes = Array.isArray(rawNodes) ? rawNodes : []
  if (!nodes.length) {
    return { width: MIN_CANVAS_WIDTH, height: MIN_CANVAS_HEIGHT, edges: [], positions: new Map() }
  }

  const ids = new Set(nodes.map((node) => String(node.id)))
  const childrenByParent = new Map()
  const roots = []

  nodes.forEach((node) => {
    const parentKey = node.parentId === null || node.parentId === undefined ? null : String(node.parentId)
    if (parentKey && ids.has(parentKey) && parentKey !== String(node.id)) {
      if (!childrenByParent.has(parentKey)) childrenByParent.set(parentKey, [])
      childrenByParent.get(parentKey).push(node)
    } else {
      roots.push(node)
    }
  })

  const positions = new Map()
  const visited = new Set()
  const placedChildren = new Map()
  let leafCursor = 0
  let maxDepth = 0

  const place = (node, depth) => {
    const key = String(node.id)
    if (visited.has(key)) {
      // 环引用：退化成独立叶子，避免重复计算坐标。
      const x = PADDING_X + leafCursor * (NODE_WIDTH + H_GAP)
      leafCursor += 1
      return x + NODE_WIDTH / 2
    }
    visited.add(key)
    maxDepth = Math.max(maxDepth, depth)
    const children = (childrenByParent.get(key) || []).filter((child) => !visited.has(String(child.id)))
    let centerX
    if (!children.length) {
      centerX = PADDING_X + leafCursor * (NODE_WIDTH + H_GAP) + NODE_WIDTH / 2
      leafCursor += 1
    } else {
      const centers = children.map((child) => place(child, depth + 1))
      centerX = (centers[0] + centers[centers.length - 1]) / 2
      placedChildren.set(key, children.map((child) => String(child.id)))
    }
    positions.set(key, { x: Math.round(centerX - NODE_WIDTH / 2), y: PADDING_Y + depth * V_GAP })
    return centerX
  }

  roots.forEach((root) => {
    place(root, 0)
    leafCursor += 0.35 // 根之间有间隔，避免不同子树粘连
  })

  // 环中的节点没有从根可达，补到末行展示，不能静默丢失。
  nodes.forEach((node) => {
    const key = String(node.id)
    if (positions.has(key)) return
    positions.set(key, {
      x: PADDING_X + leafCursor * (NODE_WIDTH + H_GAP),
      y: PADDING_Y + (maxDepth + 1) * V_GAP,
    })
    leafCursor += 1
  })

  const width = Math.max(MIN_CANVAS_WIDTH, PADDING_X * 2 + leafCursor * (NODE_WIDTH + H_GAP))
  const height = Math.max(MIN_CANVAS_HEIGHT, PADDING_Y * 2 + maxDepth * V_GAP + NODE_HEIGHT + 24)

  // 只为布局实际采用的父子边连线；环引用与孤儿父级不产生边。
  const edges = []
  placedChildren.forEach((childIds, parentKey) => {
    const from = positions.get(parentKey)
    childIds.forEach((childKey) => {
      const to = positions.get(childKey)
      if (!from || !to) return
      const x1 = from.x + NODE_WIDTH / 2
      const y1 = from.y + NODE_HEIGHT
      const x2 = to.x + NODE_WIDTH / 2
      const y2 = to.y
      const midY = y1 + (y2 - y1) / 2
      edges.push({
        from: parentKey,
        to: childKey,
        path: `M ${x1} ${y1} C ${x1} ${midY}, ${x2} ${midY}, ${x2} ${y2}`,
      })
    })
  })

  return { width, height, edges, positions }
}
