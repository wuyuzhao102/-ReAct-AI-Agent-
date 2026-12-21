import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { ElIcon } from 'element-plus'
import TracePanel from '../TracePanel.vue'

const global = {
  components: { ElIcon },
  stubs: { ElIcon: true },
}

describe('TracePanel', () => {
  const trace = [
    { step: 1, thought: '先检索课件', action: '课件检索', observation: '找到 3 个段落' },
    { step: 2, thought: '整理最终答案', action: null, observation: null },
  ]

  it('默认折叠并显示轮次', () => {
    const wrapper = mount(TracePanel, { props: { trace }, global })
    expect(wrapper.text()).toContain('思考轨迹')
    expect(wrapper.text()).toContain('共 2 轮')
    expect(wrapper.text()).not.toContain('先检索课件')
  })

  it('点击后展开三步内容', async () => {
    const wrapper = mount(TracePanel, { props: { trace }, global })
    await wrapper.find('.trace-head').trigger('click')
    expect(wrapper.text()).toContain('思考')
    expect(wrapper.text()).toContain('行动')
    expect(wrapper.text()).toContain('课件检索')
    expect(wrapper.text()).toContain('找到 3 个段落')
    expect(wrapper.find('.trace-head').attributes('aria-expanded')).toBe('true')
  })

  it('再次点击可以折叠', async () => {
    const wrapper = mount(TracePanel, { props: { trace }, global })
    await wrapper.find('.trace-head').trigger('click')
    await wrapper.find('.trace-head').trigger('click')
    expect(wrapper.text()).not.toContain('先检索课件')
  })

  it('展开后显示最终步骤的回答来源', async () => {
    const sourced = [
      ...trace,
      { step: 3, thought: '补充通用知识', sourceType: 'general_knowledge' },
    ]
    const wrapper = mount(TracePanel, { props: { trace: sourced }, global })
    await wrapper.find('.trace-head').trigger('click')
    expect(wrapper.text()).toContain('回答来源')
    expect(wrapper.text()).toContain('通用知识补充')
  })

  it('空轨迹提示无步骤', async () => {
    const wrapper = mount(TracePanel, { props: { trace: [] }, global })
    await wrapper.find('.trace-head').trigger('click')
    expect(wrapper.text()).toContain('本轮没有返回可展示的思考步骤')
  })
})
