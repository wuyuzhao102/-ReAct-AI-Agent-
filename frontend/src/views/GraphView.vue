<template>
  <div class="page graph-page">
    <header class="page-head">
      <div>
        <h1 class="page-title">知识图谱</h1>
        <p class="page-subtitle">按课件小节生成层级结构，用颜色区分薄弱知识点与尚未涉及的内容</p>
      </div>
      <div class="graph-toolbar">
        <el-select
          v-model="selectedCoursewareId"
          placeholder="选择课件"
          class="course-select"
          :loading="coursewareLoading"
          aria-label="选择课件"
          @change="handleCoursewareChange"
        >
          <el-option
            v-for="cw in coursewareOptions"
            :key="cw.id"
            :label="cw.fileName"
            :value="cw.id"
          />
        </el-select>
        <span class="node-chip">
          <el-icon><Share /></el-icon>
          {{ nodes.length }} 个知识点
        </span>
      </div>
    </header>

    <div class="graph-guide card" role="note">
      <el-icon><InfoFilled /></el-icon>
      <div class="graph-guide-body">
        <strong>怎么用（3 步）</strong>
        <ol class="guide-steps">
          <li><b>选课件</b>：在右上角选择已解析完成的课件，图谱会自动按小节生成；显示没有节点时，回到课件管理重新上传并等待解析完成。</li>
          <li><b>点节点</b>：点击图上任意节点，右侧会显示所属路径和关联错题。橙色表示该节点或其子节点有错题，灰色表示暂无错题记录。</li>
          <li><b>更新状态</b>：复习完成后点右侧“标记已掌握”，节点会变绿；之后若新增该知识点的错题，会自动变回橙色。</li>
        </ol>
        <p class="guide-note">
          连线只表示“上一级包含下一级”，不是因果或推导关系；想让知识点变橙，到“学习档案 → 错题本 → 录入错题”并关联知识点。
        </p>
        <div class="guide-actions">
          <el-button size="small" @click="$router.push({ name: 'courseware' })">去课件管理</el-button>
          <el-button size="small" @click="goToWrongBook">去录入错题</el-button>
        </div>
      </div>
    </div>

    <div v-if="!coursewareLoading && !coursewareOptions.length" class="empty-page card">
      <div class="empty-block">
        <el-icon><Collection /></el-icon>
        <span class="empty-title">还没有可用于生成图谱的课件</span>
        <span class="empty-desc">先上传一份课件并等待解析完成，系统会提取小节标题作为图谱节点，再结合错题记录标注薄弱点。</span>
        <el-button type="primary" @click="$router.push({ name: 'courseware' })">去上传课件</el-button>
      </div>
    </div>

    <div v-else class="graph-body">
      <section class="canvas-card card" aria-label="知识图谱画布">
        <div ref="viewportRef" class="canvas-viewport">
          <div v-if="loading" class="canvas-state">
            <el-icon class="spinning"><Loading /></el-icon>
            <span>正在加载知识点…</span>
          </div>

          <div v-else-if="loadError" class="empty-block">
            <el-icon><WarningFilled /></el-icon>
            <span class="empty-title">知识图谱加载失败</span>
            <span class="empty-desc">{{ loadError }}</span>
            <el-button type="primary" plain @click="loadNodes">重新加载</el-button>
          </div>

          <div v-else-if="!nodes.length" class="empty-block">
            <el-icon><Share /></el-icon>
            <span class="empty-title">这份课件还没有生成知识点</span>
            <span class="empty-desc">图谱只根据解析出的课件小节标题生成。请确认课件状态为“解析完成”，或回到课件管理重新解析。</span>
          </div>

          <template v-else>
            <div class="zoom-controls" aria-label="画布缩放控制">
              <button type="button" class="zoom-btn" title="放大" aria-label="放大" @click="zoomBy(0.12)">
                <el-icon><Plus /></el-icon>
              </button>
              <button type="button" class="zoom-btn" title="缩小" aria-label="缩小" @click="zoomBy(-0.12)">
                <el-icon><Minus /></el-icon>
              </button>
              <button type="button" class="zoom-btn" title="适应画布" aria-label="适应画布" @click="fitToView">
                <el-icon><FullScreen /></el-icon>
              </button>
            </div>

            <div
              class="graph-stage"
              :style="stageStyle"
              @wheel.prevent="handleWheel"
            >
              <svg class="edge-layer" :width="layout.width" :height="layout.height" aria-hidden="true">
                <path
                  v-for="edge in layout.edges"
                  :key="`${edge.from}-${edge.to}`"
                  :d="edge.path"
                  class="edge-path"
                  :class="{ highlighted: isEdgeHighlighted(edge) }"
                />
              </svg>

              <button
                v-for="node in positionedNodes"
                :key="node.id"
                type="button"
                class="graph-node"
                :class="[
                  `mastery-${normalizeMastery(node.masteryLevel)}`,
                  { selected: String(selectedNodeId) === String(node.id), matched: isKeywordMatch(node) },
                ]"
                :style="{ left: `${node.x}px`, top: `${node.y}px` }"
                :aria-pressed="String(selectedNodeId) === String(node.id)"
                @click="selectNode(node)"
              >
                <span class="node-dot" aria-hidden="true" />
                <span class="node-name">{{ node.name }}</span>
              </button>
            </div>

            <div class="legend" aria-label="掌握度图例">
              <span title="手动标记为已掌握"><i class="dot mastered" />已掌握</span>
              <span title="该节点或其子节点存在关联错题"><i class="dot weak" />薄弱（有错题）</span>
              <span title="该节点及其子节点暂无关联错题"><i class="dot untouched" />未涉及</span>
            </div>
          </template>
        </div>
      </section>

      <aside class="graph-side" aria-label="知识点详情">
        <section v-if="selectedNode" class="side-card card">
          <div class="side-title-row">
            <h2 class="section-title">{{ selectedNode.name }}</h2>
            <StatusTag
              :text="masteryMeta(selectedNode).label"
              :tone="masteryMeta(selectedNode).tone"
              :icon="masteryMeta(selectedNode).icon"
            />
          </div>

          <div class="detail-section">
            <span class="detail-label">所属课件</span>
            <p class="detail-value">
              {{ selectedNode.coursewareName || activeCourseware?.fileName || '未关联课件' }}
              <template v-if="selectedNode.section"> · {{ selectedNode.section }}</template>
            </p>
          </div>

          <div class="detail-section">
            <span class="detail-label">掌握情况</span>
            <p class="detail-value">{{ masterySentence(selectedNode) }}</p>
          </div>

          <div class="detail-section">
            <span class="detail-label">所属路径（课件层级，从上级到当前知识点）</span>
            <div class="path-chain">
              <template v-for="(item, index) in ancestorPath" :key="item.id">
                <span class="path-chip" :class="{ current: String(item.id) === String(selectedNode.id) }">
                  {{ item.name }}
                </span>
                <el-icon v-if="index < ancestorPath.length - 1" class="path-arrow"><Right /></el-icon>
              </template>
            </div>
          </div>

          <div class="detail-section">
            <span class="detail-label">关联错题</span>
            <ul v-if="selectedWrongList.length" class="wrong-list">
              <li v-for="(item, index) in selectedWrongList" :key="item.id ?? index">
                {{ item.question || item.title || item }}
              </li>
            </ul>
            <p v-else class="detail-value muted">暂无关联错题</p>
          </div>

          <div class="side-actions">
            <el-button type="primary" @click="askAboutNode(selectedNode)">针对此点提问</el-button>
            <el-button
              v-if="normalizeMastery(selectedNode.masteryLevel) === 2"
              :loading="masterySaving"
              @click="toggleMastery(selectedNode)"
            >
              取消已掌握
            </el-button>
            <el-button
              v-else
              type="success"
              plain
              :loading="masterySaving"
              @click="toggleMastery(selectedNode)"
            >
              标记已掌握
            </el-button>
            <el-button v-if="relatedConversationId" @click="viewRelatedConversation">查看相关对话</el-button>
          </div>
        </section>

        <section v-else class="side-card card">
          <div class="empty-block small">
            <el-icon><Aim /></el-icon>
            <span class="empty-title">点击任意节点查看详情</span>
            <span class="empty-desc">这里会展示所属课件、掌握情况、所属路径与关联错题。</span>
          </div>
        </section>

        <section class="side-card card mastery-card">
          <div class="side-title-row">
            <h2 class="section-title">本课件掌握度</h2>
            <span class="mastery-total">{{ nodes.length }} 个知识点</span>
          </div>
          <div class="mastery-row">
            <div class="mastery-row-head">
              <span>已掌握 {{ masteryStats.mastered }} 个</span>
              <strong class="success-text">{{ masteryStats.masteredPercent }}%</strong>
            </div>
            <el-progress
              :percentage="masteryStats.masteredPercent"
              :stroke-width="7"
              :show-text="false"
              color="#16a34a"
            />
          </div>
          <div class="mastery-row">
            <div class="mastery-row-head">
              <span>薄弱 {{ masteryStats.weak }} 个</span>
              <strong class="warning-text">{{ masteryStats.weakPercent }}%</strong>
            </div>
            <el-progress
              :percentage="masteryStats.weakPercent"
              :stroke-width="7"
              :show-text="false"
              color="#d97706"
            />
          </div>
          <p class="mastery-foot">
            未涉及 {{ masteryStats.untouched }} 个 · 绿色为手动标记的“已掌握”，新增关联错题后会重新记为薄弱
          </p>
        </section>
      </aside>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import StatusTag from '../components/StatusTag.vue'
import { listKnowledgeNodes, updateKnowledgeNodeMastery } from '../api/graph'
import { listCourseware } from '../api/courseware'
import { showError } from '../api/http'
import { useChatStore } from '../stores/chat'
import { MASTERY_META, MAX_PAGE_SIZE, normalizeMastery, normalizeParseStatus, PARSE_STATUS } from '../utils/constants'
import { normalizeCourseware, normalizeKnowledgeNode, pickList } from '../utils/normalize'
import { buildGraphLayout } from '../utils/graph-layout'

const MIN_SCALE = 0.55
const MAX_SCALE = 1.6

const route = useRoute()
const router = useRouter()
const chatStore = useChatStore()

const coursewareOptions = ref([])
const coursewareLoading = ref(true)
const selectedCoursewareId = ref(null)
const nodes = ref([])
const loading = ref(false)
const loadError = ref('')
const selectedNodeId = ref(null)
const masterySaving = ref(false)
const scale = ref(1)
const viewportRef = ref(null)

const activeCourseware = computed(() =>
  coursewareOptions.value.find((cw) => cw.id === selectedCoursewareId.value) || null,
)

const masteryMeta = (node) => {
  const level = normalizeMastery(node.masteryLevel)
  const meta = MASTERY_META[level] || MASTERY_META[0]
  return {
    ...meta,
    icon: level === 2 ? 'CircleCheckFilled' : level === 1 ? 'WarningFilled' : 'InfoFilled',
  }
}

const nodeMap = computed(() => {
  const map = new Map()
  nodes.value.forEach((node) => map.set(String(node.id), node))
  return map
})

const layout = computed(() => buildGraphLayout(nodes.value))

const positionedNodes = computed(() =>
  nodes.value
    .map((node) => {
      const pos = layout.value.positions.get(String(node.id))
      if (!pos) return null
      return { ...node, x: pos.x, y: pos.y }
    })
    .filter(Boolean),
)

const offset = ref({ x: 0, y: 0 })

const stageStyle = computed(() => ({
  width: `${layout.value.width}px`,
  height: `${layout.value.height}px`,
  transform: `translate(${offset.value.x}px, ${offset.value.y}px) scale(${scale.value})`,
}))

const selectedNode = computed(() => {
  if (!selectedNodeId.value) return null
  return nodeMap.value.get(String(selectedNodeId.value)) || null
})

const ancestorPath = computed(() => {
  const result = []
  let current = selectedNode.value
  const seen = new Set()
  while (current && !seen.has(String(current.id))) {
    seen.add(String(current.id))
    result.unshift(current)
    const parentKey = current.parentId === null || current.parentId === undefined ? null : String(current.parentId)
    current = parentKey ? nodeMap.value.get(parentKey) : null
  }
  return result
})

const selectedWrongList = computed(() => {
  const node = selectedNode.value
  if (!node) return []
  const raw = node.wrongQuestions ?? node.wrong_questions ?? []
  if (Array.isArray(raw)) return raw.filter(Boolean)
  if (typeof raw === 'string' && raw.trim()) return [raw.trim()]
  return []
})

const relatedConversationId = computed(() => {
  const node = selectedNode.value
  return node?.relatedConversationId ?? node?.conversationId ?? null
})

const masteryStats = computed(() => {
  const total = nodes.value.length || 0
  const mastered = nodes.value.filter((node) => normalizeMastery(node.masteryLevel) === 2).length
  const weak = nodes.value.filter((node) => normalizeMastery(node.masteryLevel) === 1).length
  const untouched = total - mastered - weak
  const percent = (value) => (total ? Math.round((value / total) * 100) : 0)
  return {
    mastered,
    weak,
    untouched,
    masteredPercent: percent(mastered),
    weakPercent: percent(weak),
  }
})

function masterySentence(node) {
  const total = Number(node.questionCount)
  const wrong = Number(node.wrongCount)
  const accuracy = Number(node.accuracy)
  const level = normalizeMastery(node.masteryLevel)
  if (level === 2) {
    const wrongCount = Number.isFinite(wrong) ? wrong : 0
    return wrongCount > 0
      ? `已手动标记为掌握（仍保留 ${wrongCount} 道历史错题记录）`
      : '已手动标记为掌握'
  }
  if (Number.isFinite(total) && total > 0 && level === 1) {
    const wrongText = Number.isFinite(wrong) ? wrong : total
    return `关联错题 ${wrongText} 题（含子知识点汇总），已标记为薄弱`
  }
  if (Number.isFinite(total) && total > 0) {
    const wrongText = Number.isFinite(wrong) ? ` · 错 ${wrong} 题` : ''
    const accuracyText = Number.isFinite(accuracy) ? `（正确率 ${Math.round(accuracy)}%）` : ''
    return `关联练习 ${total} 题${wrongText}${accuracyText}`
  }
  if (Number.isFinite(accuracy)) {
    return `正确率 ${Math.round(accuracy)}%`
  }
  if (level === 1) return '薄弱（该知识点或其子知识点存在关联错题）'
  return '尚未涉及（该知识点及其子知识点暂无关联错题或答题记录）'
}

function isEdgeHighlighted(edge) {
  if (!selectedNode.value) return false
  const selectedKey = String(selectedNode.value.id)
  return edge.to === selectedKey || edge.from === selectedKey
}

function isKeywordMatch(node) {
  const keyword = typeof route.query.keyword === 'string' ? route.query.keyword.trim() : ''
  if (!keyword) return false
  return node.name.includes(keyword) || (node.section || '').includes(keyword)
}

function selectNode(node) {
  selectedNodeId.value = node.id
}

function clampScale(value) {
  return Math.min(MAX_SCALE, Math.max(MIN_SCALE, Number(value.toFixed(2))))
}

function zoomBy(delta) {
  scale.value = clampScale(scale.value + delta)
}

function handleWheel(event) {
  const delta = event.deltaY > 0 ? -0.08 : 0.08
  scale.value = clampScale(scale.value + delta)
}

function fitToView() {
  const viewport = viewportRef.value
  if (!viewport) {
    scale.value = 1
    offset.value = { x: 0, y: 0 }
    return
  }
  const availableWidth = viewport.clientWidth - 48
  const availableHeight = viewport.clientHeight - 72
  if (availableWidth <= 0 || availableHeight <= 0) {
    scale.value = 1
    return
  }
  const nextScale = clampScale(
    Math.min(1, availableWidth / layout.value.width, availableHeight / layout.value.height),
  )
  scale.value = nextScale
  // 树比画布窄时居中放置，避免固定在左上角显得拥挤。
  offset.value = {
    x: Math.max(0, (availableWidth - layout.value.width * nextScale) / 2),
    y: 0,
  }
}

async function loadCourseware() {
  coursewareLoading.value = true
  try {
    const payload = await listCourseware({ page: 1, size: MAX_PAGE_SIZE })
    const all = pickList(payload).map((item) => {
      const normalized = normalizeCourseware(item)
      return { ...normalized, parseStatus: normalizeParseStatus(normalized.parseStatus) }
    })
    const completed = all.filter((cw) => cw.parseStatus === PARSE_STATUS.DONE)
    // 只有解析完成的课件才会生成知识点；若全部未完成，仍展示列表以让用户知道需要等待。
    coursewareOptions.value = completed.length ? completed : all
    if (!selectedCoursewareId.value && coursewareOptions.value.length) {
      selectedCoursewareId.value = coursewareOptions.value[0].id
    }
  } catch (error) {
    coursewareOptions.value = []
    loadError.value = error?.message || '课件列表加载失败。'
  } finally {
    coursewareLoading.value = false
  }
}

async function loadNodes() {
  if (!selectedCoursewareId.value) {
    nodes.value = []
    return
  }
  loading.value = true
  loadError.value = ''
  try {
    const payload = await listKnowledgeNodes(selectedCoursewareId.value)
    const raw = Array.isArray(payload)
      ? payload
      : Array.isArray(payload?.nodes)
        ? payload.nodes
        : Array.isArray(payload?.list)
          ? payload.list
          : []
    const currentCourseware = activeCourseware.value
    nodes.value = raw.map((item) => {
      const normalized = normalizeKnowledgeNode(item)
      return {
        ...normalized,
        coursewareName: normalized.coursewareName || currentCourseware?.fileName || '',
      }
    })
    selectedNodeId.value = null

    const keyword = typeof route.query.keyword === 'string' ? route.query.keyword.trim() : ''
    if (keyword) {
      const matched = nodes.value.find((node) => node.name.includes(keyword))
      if (matched) selectedNodeId.value = matched.id
    }
    if (!selectedNodeId.value && nodes.value.length) {
      // 默认选中薄弱节点（若有），让页面一打开就能看到最值得复习的薄弱点。
      const weak = nodes.value.find((node) => normalizeMastery(node.masteryLevel) === 1)
      const root = nodes.value.find((node) => node.parentId === null || node.parentId === undefined)
      selectedNodeId.value = (weak || root || nodes.value[0]).id
    }
  } catch (error) {
    nodes.value = []
    loadError.value = error?.message || '请稍后重试。'
  } finally {
    loading.value = false
  }
}

async function handleCoursewareChange() {
  await loadNodes()
  await nextTick()
  fitToView()
}

function askAboutNode(node) {
  if (!node) return
  chatStore.setActiveCourseware({
    id: selectedCoursewareId.value,
    fileName: activeCourseware.value?.fileName || '',
  })
  const question = `请结合我的课件，讲解「${node.name}」这个知识点，并给我出 3 道配套练习题。`
  chatStore.setPrefillQuestion(question)
  router.push({ name: 'chat', query: { coursewareId: selectedCoursewareId.value, prefill: question } })
}

async function toggleMastery(node) {
  if (!node || masterySaving.value) return
  const nextMastered = normalizeMastery(node.masteryLevel) !== 2
  masterySaving.value = true
  try {
    await updateKnowledgeNodeMastery(node.id, nextMastered)
    await loadNodes()
    selectedNodeId.value = node.id
    ElMessage.success(nextMastered ? '已标记为已掌握' : '已取消已掌握')
  } catch (error) {
    showError(error, '更新掌握状态失败，请稍后重试')
  } finally {
    masterySaving.value = false
  }
}

function viewRelatedConversation() {
  if (!relatedConversationId.value) {
    ElMessage.info('这个知识点还没有关联的对话')
    return
  }
  router.push({ name: 'chat', query: { sessionId: String(relatedConversationId.value) } })
}

function goToWrongBook() {
  router.push({ name: 'archive', query: { tab: 'wrong' } })
}

let resizeTimer = null
function handleResize() {
  if (resizeTimer) clearTimeout(resizeTimer)
  resizeTimer = setTimeout(() => fitToView(), 160)
}

onMounted(async () => {
  await loadCourseware()
  const queryCoursewareId = Number(route.query.coursewareId)
  if (!Number.isNaN(queryCoursewareId) && coursewareOptions.value.some((cw) => cw.id === queryCoursewareId)) {
    selectedCoursewareId.value = queryCoursewareId
  }
  await loadNodes()
  await nextTick()
  fitToView()
  window.addEventListener('resize', handleResize)
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', handleResize)
  if (resizeTimer) clearTimeout(resizeTimer)
})
</script>

<style scoped>
.graph-page {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.graph-toolbar {
  display: flex;
  align-items: center;
  gap: 12px;
}

.course-select {
  width: 240px;
}

.node-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border-radius: 999px;
  background: var(--primary-light);
  color: var(--primary);
  font-size: 12.5px;
  font-weight: 600;
  white-space: nowrap;
}

.graph-guide {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  margin: 0 28px 16px;
  padding: 12px 16px;
  color: var(--text-sub);
  font-size: 12.5px;
  line-height: 1.7;
  background: #f5f9ff;
  border-color: #d9e6fb;
}

.graph-guide .el-icon {
  flex: 0 0 auto;
  margin-top: 3px;
  color: var(--primary);
}

.graph-guide-body {
  min-width: 0;
}

.graph-guide strong {
  color: var(--text-main);
}

.guide-steps {
  margin: 6px 0 4px;
  padding-left: 20px;
}

.guide-steps li + li {
  margin-top: 3px;
}

.guide-steps b {
  color: var(--text-main);
}

.guide-note {
  margin: 6px 0 0;
  color: var(--text-muted);
  font-size: 12px;
}

.guide-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 10px;
}

.empty-page {
  margin: 0 28px 28px;
  flex: 1;
}

.graph-body {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: minmax(0, 1fr) 310px;
  gap: 18px;
  padding: 0 28px 24px;
  height: calc(100vh - 110px);
}

.canvas-card {
  position: relative;
  min-height: 0;
  overflow: hidden;
}

.canvas-viewport {
  position: relative;
  width: 100%;
  height: 100%;
  min-height: 540px;
  overflow: hidden;
  background:
    radial-gradient(circle at 50% 42%, #ffffff 0%, #f8faff 62%, #f2f6fd 100%);
}

.canvas-state {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  color: var(--text-sub);
  font-size: 13px;
}

.spinning {
  animation: spin 1.1s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.zoom-controls {
  position: absolute;
  top: 18px;
  right: 18px;
  z-index: 3;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.zoom-btn {
  width: 32px;
  height: 32px;
  display: grid;
  place-items: center;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: #fff;
  color: var(--text-sub);
  cursor: pointer;
  box-shadow: 0 2px 8px rgba(26, 31, 46, 0.06);
  transition: border-color var(--transition), color var(--transition);
}

.zoom-btn:hover {
  border-color: var(--primary);
  color: var(--primary);
}

.graph-stage {
  position: absolute;
  left: 0;
  top: 0;
  transform-origin: 0 0;
  transition: transform 0.18s ease;
}

.edge-layer {
  position: absolute;
  left: 0;
  top: 0;
  pointer-events: none;
}

.edge-path {
  fill: none;
  stroke: #c6d4ea;
  stroke-width: 1.5;
  transition: stroke var(--transition), stroke-width var(--transition);
}

.edge-path.highlighted {
  stroke: var(--primary);
  stroke-width: 2;
}

.graph-node {
  position: absolute;
  width: 142px;
  min-height: 40px;
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 7px 12px;
  border: 1.5px solid #d8e2f0;
  border-radius: 999px;
  background: #fff;
  color: var(--text-main);
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
  box-shadow: 0 4px 12px rgba(26, 31, 46, 0.05);
  transition: border-color var(--transition), box-shadow var(--transition), background-color var(--transition);
}

.graph-node:hover {
  border-color: var(--primary);
  box-shadow: 0 6px 18px rgba(47, 111, 237, 0.16);
}

.graph-node.selected {
  border-color: var(--primary);
  background: var(--primary);
  color: #fff;
  box-shadow: 0 8px 20px rgba(47, 111, 237, 0.3);
}

.graph-node.matched:not(.selected) {
  box-shadow: 0 0 0 3px rgba(47, 111, 237, 0.18);
}

.graph-node .node-dot {
  width: 7px;
  height: 7px;
  flex: 0 0 7px;
  border-radius: 50%;
  background: #b8c2d4;
}

.graph-node.mastery-2 .node-dot {
  background: var(--success);
}

.graph-node.mastery-1 .node-dot {
  background: var(--warning);
}

.graph-node.selected .node-dot {
  background: #fff;
}

.node-name {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.legend {
  position: absolute;
  left: 18px;
  bottom: 16px;
  z-index: 2;
  display: flex;
  flex-direction: column;
  gap: 5px;
  padding: 10px 12px;
  border: 1px solid var(--border);
  border-radius: 9px;
  background: rgba(255, 255, 255, 0.9);
  backdrop-filter: blur(6px);
  font-size: 11.5px;
  color: var(--text-sub);
}

.legend span {
  display: flex;
  align-items: center;
  gap: 6px;
}

.legend .dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.legend .dot.mastered {
  background: var(--success);
}

.legend .dot.weak {
  background: var(--warning);
}

.legend .dot.untouched {
  background: #b8c2d4;
}

.graph-side {
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-height: 0;
  overflow-y: auto;
}

.side-card {
  padding: 16px;
}

.side-title-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 4px;
}

.side-title-row .section-title {
  min-width: 0;
  overflow-wrap: anywhere;
}

.detail-section {
  margin-top: 14px;
}

.detail-label {
  display: block;
  margin-bottom: 4px;
  font-size: 12px;
  color: var(--text-muted);
}

.detail-value {
  margin: 0;
  font-size: 13px;
  font-weight: 600;
  line-height: 1.65;
  overflow-wrap: anywhere;
}

.detail-value.muted {
  color: var(--text-muted);
  font-weight: 400;
}

.path-chain {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
}

.path-chip {
  padding: 3px 8px;
  border-radius: 6px;
  background: #f2f5fa;
  color: var(--text-sub);
  font-size: 11.5px;
}

.path-chip.current {
  background: var(--primary-light);
  color: var(--primary);
  font-weight: 600;
}

.path-arrow {
  font-size: 11px;
  color: var(--text-muted);
}

.wrong-list {
  margin: 0;
  padding-left: 18px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 12.5px;
  color: var(--text-sub);
  line-height: 1.6;
}

.side-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 18px;
  padding-top: 14px;
  border-top: 1px solid var(--border-soft);
}

.mastery-card {
  flex: 0 0 auto;
}

.mastery-total {
  font-size: 11.5px;
  color: var(--text-muted);
}

.mastery-row {
  margin-top: 14px;
}

.mastery-row-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 6px;
  font-size: 12.5px;
  color: var(--text-sub);
}

.success-text {
  color: var(--success);
}

.warning-text {
  color: var(--warning);
}

.mastery-foot {
  margin: 14px 0 0;
  font-size: 11.5px;
  color: var(--text-muted);
  line-height: 1.6;
}

.empty-block.small {
  padding: 28px 10px;
  gap: 8px;
}
</style>
