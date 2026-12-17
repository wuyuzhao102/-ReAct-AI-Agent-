import { describe, expect, it } from 'vitest'
import { buildGraphLayout, NODE_WIDTH } from '../graph-layout'

const sample = [
  { id: 1, name: '第一章 极限', parentId: null },
  { id: 2, name: '极限的定义', parentId: 1 },
  { id: 3, name: '两个重要极限', parentId: 1 },
  { id: 4, name: '洛必达法则', parentId: 1 },
  { id: 5, name: 'ε-δ 语言', parentId: 2 },
  { id: 6, name: '等价无穷小', parentId: 3 },
  { id: 7, name: '泰勒展开', parentId: 6 },
]

describe('buildGraphLayout', () => {
  it('根节点位于顶部且边数等于节点数减一', () => {
    const layout = buildGraphLayout(sample)
    expect(layout.positions.get('1').y).toBeLessThan(layout.positions.get('2').y)
    expect(layout.edges).toHaveLength(sample.length - 1)
  })

  it('父节点横坐标居中于子节点之间', () => {
    const layout = buildGraphLayout(sample)
    const root = layout.positions.get('1')
    const childCenters = [2, 3, 4].map(
      (id) => layout.positions.get(String(id)).x + NODE_WIDTH / 2,
    )
    const expected = (childCenters[0] + childCenters[2]) / 2 - NODE_WIDTH / 2
    expect(root.x).toBeCloseTo(expected, 0)
  })

  it('循环引用与孤儿父级不会导致无限递归，且节点不会丢失', () => {
    const data = [
      { id: 1, name: 'A', parentId: 2 },
      { id: 2, name: 'B', parentId: 1 },
      { id: 3, name: 'C', parentId: 999 },
    ]
    const layout = buildGraphLayout(data)
    expect(layout.positions.size).toBe(3)
    expect(layout.edges).toHaveLength(0)
  })

  it('空数据返回可渲染的默认画布', () => {
    const layout = buildGraphLayout([])
    expect(layout.width).toBeGreaterThanOrEqual(900)
    expect(layout.height).toBeGreaterThanOrEqual(520)
    expect(layout.edges).toEqual([])
  })
})
