<template>
  <div class="page">
    <header class="page-head">
      <div>
        <h1 class="page-title">学习档案</h1>
        <p class="page-subtitle">历史对话、AI 笔记与错题，按时间沉淀，考前统一回看</p>
      </div>
      <div class="archive-filters">
        <el-input
          v-model.trim="filters.keyword"
          placeholder="搜索档案内容"
          clearable
          :prefix-icon="Search"
          class="search-input"
          aria-label="搜索档案内容"
        />
        <el-select v-model="filters.coursewareId" placeholder="全部课件" clearable class="course-select" aria-label="按课件筛选">
          <el-option label="全部课件" value="" />
          <el-option v-for="cw in coursewareOptions" :key="cw.id" :label="cw.fileName" :value="cw.id" />
        </el-select>
        <el-date-picker
          v-model="filters.dateRange"
          type="daterange"
          value-format="YYYY-MM-DD"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          class="date-picker"
          aria-label="按时间范围筛选"
        />
      </div>
    </header>

    <div class="archive-body">
      <div class="tab-row" role="tablist" aria-label="档案分类">
        <button
          v-for="tab in tabs"
          :key="tab.key"
          class="tab-btn"
          :class="{ active: activeTab === tab.key }"
          type="button"
          role="tab"
          :aria-selected="activeTab === tab.key"
          @click="switchTab(tab.key)"
        >
          <el-icon><component :is="tab.icon" /></el-icon>
          <span>{{ tab.label }}</span>
          <span class="tab-badge">{{ counts[tab.key] ?? '—' }}</span>
        </button>
        <span class="tab-spacer" />
        <el-button
          v-if="activeTab === 'wrong'"
          type="primary"
          size="small"
          :icon="Plus"
          @click="openWrongDialog"
        >
          录入错题
        </el-button>
        <span v-if="filtersActive" class="filter-note">
          已应用筛选
          <button type="button" class="clear-filter" @click="clearFilters">清除</button>
        </span>
      </div>

      <div class="master-detail">
        <section class="list-pane card" aria-label="条目列表">
          <div class="list-head">
            <strong>{{ currentTab.label }}</strong>
            <span class="text-muted">{{ total }} 条</span>
          </div>

          <div v-if="listLoading && !items.length" class="list-skeleton" aria-hidden="true">
            <div v-for="n in 5" :key="n" class="skeleton-item">
              <span class="skeleton-line w70" />
              <span class="skeleton-line w45" />
            </div>
          </div>

          <div v-else-if="listError" class="empty-block small">
            <el-icon><WarningFilled /></el-icon>
            <span class="empty-title">列表加载失败</span>
            <span class="empty-desc">{{ listError }}</span>
            <el-button size="small" type="primary" plain @click="loadList">重新加载</el-button>
          </div>

          <div v-else-if="!items.length" class="empty-block small">
            <el-icon><FolderOpened /></el-icon>
            <span class="empty-title">{{ filtersActive ? '没有符合条件的条目' : emptyCopy.title }}</span>
            <span class="empty-desc">{{ filtersActive ? '调整筛选条件后再试试。' : emptyCopy.desc }}</span>
            <el-button
              v-if="activeTab === 'wrong' && !filtersActive"
              type="primary"
              plain
              size="small"
              @click="openWrongDialog"
            >
              录入第一道错题
            </el-button>
          </div>

          <div v-else class="list-scroll">
            <button
              v-for="item in items"
              :key="item.id"
              type="button"
              class="list-item"
              :class="{ selected: String(selectedId) === String(item.id) }"
              @click="selectItem(item)"
            >
              <div class="item-top">
                <span class="item-tag">{{ itemTag(item) }}</span>
                <strong class="item-title">{{ itemTitle(item) }}</strong>
              </div>
              <p class="item-sub">{{ itemSub(item) }}</p>
              <div class="item-foot">
                <span>{{ formatRelativeDay(item.createdAt) }}</span>
                <span v-if="tabBadgeText(item)" class="item-extra">{{ tabBadgeText(item) }}</span>
              </div>
            </button>
          </div>

          <div v-if="total > pageSize" class="pagination-wrap">
            <el-pagination
              small
              layout="prev, pager, next"
              :total="total"
              :page-size="pageSize"
              :current-page="page"
              @current-change="handlePageChange"
            />
          </div>
        </section>

        <section class="detail-pane card" aria-label="条目详情">
          <div v-if="detailLoading" class="detail-loading">
            <el-icon class="spinning"><Loading /></el-icon>
            <span>正在加载详情…</span>
          </div>

          <div v-else-if="detailError" class="empty-block">
            <el-icon><WarningFilled /></el-icon>
            <span class="empty-title">详情加载失败</span>
            <span class="empty-desc">{{ detailError }}</span>
            <el-button type="primary" plain size="small" @click="retryDetail">重试</el-button>
          </div>

          <div v-else-if="!selectedItem" class="empty-block">
            <el-icon><Reading /></el-icon>
            <span class="empty-title">从左侧选择一条{{ currentTab.label }}</span>
            <span class="empty-desc">{{ currentTab.detailHint }}</span>
          </div>

          <template v-else>
            <div class="detail-head">
              <div class="detail-title-row">
                <h2>{{ detailTitle }}</h2>
                <StatusTag
                  v-if="activeTab === 'notes'"
                  :text="`笔记 #${selectedItem.id}`"
                  tone="neutral"
                  icon="Notebook"
                />
              </div>
              <div class="provenance">
                <span v-if="activeTab === 'notes' && detailItem?.createdAt">
                  <el-icon><Clock /></el-icon>{{ formatDateTime(detailItem.createdAt) }}
                </span>
                <span v-if="activeTab === 'notes'">
                  <el-icon><Collection /></el-icon>来源：{{ detailItem?.coursewareName || '未关联课件' }}
                </span>
                <span v-if="activeTab === 'notes'">
                  <el-icon><ChatDotRound /></el-icon>来自对话 #{{ detailItem?.conversationId ?? '—' }}
                </span>
                <span v-if="activeTab === 'sessions'">
                  <el-icon><Clock /></el-icon>{{ formatDateTime(selectedItem.createdAt) }}
                </span>
                <span v-if="activeTab === 'sessions'">
                  <el-icon><Collection /></el-icon>{{ detailItem?.coursewareName || '全部课件' }}
                </span>
                <span v-if="activeTab === 'wrong'">
                  <el-icon><Clock /></el-icon>{{ formatDateTime(selectedItem.createdAt) }}
                </span>
                <span v-if="activeTab === 'wrong'">
                  <el-icon><Collection /></el-icon>{{ detailItem?.coursewareName || '未关联课件' }}
                </span>
              </div>
            </div>

            <div class="detail-scroll">
              <template v-if="activeTab === 'notes'">
                <div v-if="noteSources.length" class="source-block">
                  <span class="source-label">课件依据</span>
                  <span v-for="(source, index) in noteSources" :key="index" class="source-chip">
                    {{ typeof source === 'string' ? source : source.title || source.section || source.name || '课件段落' }}
                  </span>
                </div>

                <div v-if="noteKeywords.length" class="keyword-block">
                  <span class="source-label">相关知识点</span>
                  <button
                    v-for="keyword in noteKeywords"
                    :key="keyword"
                    type="button"
                    class="keyword-chip"
                    @click="jumpToGraph(keyword)"
                  >
                    {{ keyword }}
                  </button>
                </div>

                <MarkdownPanel :content="detailItem?.content || ''" />

                <div class="detail-actions">
                  <el-button
                    type="primary"
                    :disabled="!detailItem?.conversationId"
                    @click="openOriginalConversation(detailItem?.conversationId)"
                  >
                    查看原始对话
                  </el-button>
                  <el-button @click="exportCurrentMarkdown">导出 Markdown</el-button>
                  <el-button type="danger" plain @click="removeCurrentNote">删除笔记</el-button>
                </div>
              </template>

              <template v-else-if="activeTab === 'sessions'">
                <div v-if="sessionMessages.length" class="session-messages">
                  <div v-for="(msg, index) in sessionMessages" :key="msg.id ?? index" class="session-msg">
                    <div class="session-msg-head">
                      <span class="role-tag" :class="msg.role">{{ msg.role === 'user' ? '学生' : 'AI 助手' }}</span>
                      <span class="text-muted">{{ formatDateTime(msg.createdAt) }}</span>
                    </div>
                    <div v-if="msg.role === 'user'" class="question-box">{{ msg.content }}</div>
                    <template v-else>
                      <TracePanel :trace="msg.trace" />
                      <div v-if="msg.finished === false" class="unfinished-note">
                        <el-icon><WarningFilled /></el-icon>本轮回答未完成
                      </div>
                      <MarkdownPanel :content="msg.content" />
                    </template>
                  </div>
                </div>
                <div v-else-if="detailItem?.messages?.length === 0" class="empty-inline">这段对话没有可回看的内容。</div>
                <div v-else-if="!detailItem?.messages" class="empty-inline">对话详情暂未返回消息列表。</div>

                <div class="detail-actions">
                  <el-button type="primary" @click="continueConversation">继续这段对话</el-button>
                  <el-button @click="exportConversationMarkdown">导出 Markdown</el-button>
                </div>
              </template>

              <template v-else>
                <div class="wrong-block">
                  <span class="source-label">题目</span>
                  <MarkdownPanel :content="detailItem?.question || '（无题目内容）'" />
                </div>
                <div class="wrong-block answer">
                  <span class="source-label">参考答案</span>
                  <MarkdownPanel :content="detailItem?.answer || '（暂无参考答案）'" />
                </div>
                <div class="wrong-block analysis">
                  <span class="source-label">解析</span>
                  <MarkdownPanel :content="detailItem?.analysis || '（暂无解析）'" />
                </div>

                <div class="detail-actions">
                  <el-button :icon="CopyDocument" @click="copyWrongQuestionText(detailItem)">复制题目+答案+解析</el-button>
                  <el-button type="primary" :disabled="!detailItem?.conversationId" @click="openOriginalConversation(detailItem?.conversationId)">
                    查看原对话
                  </el-button>
                  <el-button @click="askAboutWrongQuestion">针对错题提问</el-button>
                </div>
              </template>
            </div>
          </template>
        </section>
      </div>
    </div>

    <el-dialog
      v-model="wrongDialogVisible"
      width="min(880px, 94vw)"
      :close-on-click-modal="false"
      class="wrong-dialog"
    >
      <template #header>
        <div class="wrong-dialog-head">
          <div>
            <span class="wrong-dialog-kicker">错题本 · 快速录入</span>
            <h3>录入错题：粘贴 → 核对 → 保存</h3>
          </div>
          <span class="wrong-dialog-shortcut"><kbd>Ctrl</kbd> + <kbd>Enter</kbd> 保存</span>
        </div>
      </template>

      <div class="wrong-dialog-body">
        <section class="wrong-quick-paste" aria-label="快捷粘贴识别">
          <div class="quick-paste-head">
            <div>
              <strong><span class="step-badge">1</span>整段粘贴，自动拆成三栏</strong>
              <p>把题目、答案和解析一起粘贴到下面，自动识别「题目 / 答案 / 解析」等标签与加粗 Markdown，并规范换行、公式和选项格式。</p>
            </div>
            <el-button
              size="small"
              type="primary"
              plain
              :icon="MagicStick"
              :disabled="!wrongPasteText.trim()"
              @click="parseWrongPaste()"
            >
              识别并填入
            </el-button>
          </div>
          <el-input
            v-model="wrongPasteText"
            type="textarea"
            :rows="3"
            resize="none"
            class="quick-paste-input"
            aria-label="粘贴题目、答案与解析"
            :placeholder="WRONG_PASTE_PLACEHOLDER"
            @paste="handleWrongPaste"
          />
          <div class="quick-paste-foot">
            <span>粘贴后自动识别并填入下方，无需再点按钮</span>
            <span v-if="wrongParseNotice" class="paste-status">{{ wrongParseNotice }}</span>
          </div>
        </section>

        <div class="wrong-form-head">
          <div>
            <strong><span class="step-badge">2</span>核对三栏，格式自动规范</strong>
            <p>结果可直接修改；离开输入框和保存时会自动统一换行、公式分隔符与选项写法。需要存成文本时，点右侧「复制三栏」。</p>
          </div>
          <el-button
            size="small"
            plain
            :icon="CopyDocument"
            :disabled="!wrongFormHasContent"
            @click="copyWrongForm"
          >
            复制三栏
          </el-button>
        </div>

        <el-form label-position="top" class="wrong-form" @keydown="handleWrongFormKeydown">
          <el-form-item label="题目" required>
            <el-input
              ref="wrongQuestionInput"
              v-model="wrongForm.question"
              type="textarea"
              :rows="3"
              resize="none"
              :maxlength="WRONG_QUESTION_LIMITS.question"
              show-word-limit
              placeholder="题目内容，支持 Markdown 与 LaTeX 公式"
              @blur="normalizeWrongField('question')"
            />
          </el-form-item>

          <div class="wrong-form-grid">
            <el-form-item label="参考答案">
              <el-input
                v-model="wrongForm.answer"
                type="textarea"
                :rows="3"
                resize="none"
                :maxlength="WRONG_QUESTION_LIMITS.answer"
                show-word-limit
                placeholder="正确答案（选填）"
                @blur="normalizeWrongField('answer')"
              />
            </el-form-item>
            <el-form-item label="解析">
              <el-input
                v-model="wrongForm.analysis"
                type="textarea"
                :rows="3"
                resize="none"
                :maxlength="WRONG_QUESTION_LIMITS.analysis"
                show-word-limit
                placeholder="解题思路与易错点（选填）"
                @blur="normalizeWrongField('analysis')"
              />
            </el-form-item>
          </div>

          <div class="wrong-meta-grid">
            <el-form-item label="关联课件（选填）">
              <el-select
                v-model="wrongForm.coursewareId"
                clearable
                placeholder="选择课件后可按知识点归类"
                class="wrong-course-select"
                @change="handleWrongCoursewareChange"
              >
                <el-option
                  v-for="cw in coursewareOptions"
                  :key="cw.id"
                  :label="cw.fileName"
                  :value="cw.id"
                />
              </el-select>
            </el-form-item>
            <el-form-item label="关联知识点（选填）">
              <el-select
                v-model="wrongForm.knowledgeNodeId"
                clearable
                :loading="wrongNodesLoading"
                :disabled="!wrongForm.coursewareId"
                :placeholder="wrongForm.coursewareId ? '不选择将按题目自动匹配' : '请先选择关联课件'"
                class="wrong-course-select"
              >
                <el-option
                  v-for="node in wrongNodeOptions"
                  :key="node.id"
                  :label="node.name"
                  :value="node.id"
                />
              </el-select>
            </el-form-item>
          </div>
        </el-form>
      </div>

      <template #footer>
        <div class="wrong-dialog-footer">
          <span class="wrong-footer-hint">保存前会自动规范格式，并记住上次选择的课件</span>
          <div class="wrong-footer-actions">
            <el-button @click="wrongDialogVisible = false">取消</el-button>
            <el-button type="primary" plain :loading="wrongSaving" @click="saveWrongQuestionAndContinue">
              保存并继续
            </el-button>
            <el-button type="primary" :loading="wrongSaving" @click="submitWrongQuestion">保存错题</el-button>
          </div>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { CopyDocument, MagicStick, Plus, Search } from '@element-plus/icons-vue'
import MarkdownPanel from '../components/MarkdownPanel.vue'
import TracePanel from '../components/TracePanel.vue'
import StatusTag from '../components/StatusTag.vue'
import {
  createWrongQuestion,
  deleteNote,
  getNote,
  getSession,
  listNotes,
  listSessions,
  listWrongQuestions,
} from '../api/archive'
import { listCourseware } from '../api/courseware'
import { listKnowledgeNodes } from '../api/graph'
import {
  buildWrongQuestionPayload,
  formatWrongQuestionText,
  normalizeWrongQuestionText,
  parseWrongQuestionText,
  WRONG_QUESTION_LIMITS,
} from '../utils/wrong-question'
import { copyText } from '../utils/clipboard'
import { showError } from '../api/http'
import { useChatStore } from '../stores/chat'
import { MAX_PAGE_SIZE, PAGE_SIZE } from '../utils/constants'
import { formatDateTime, formatRelativeDay, truncate } from '../utils/format'
import {
  normalizeCourseware,
  normalizeKnowledgeNode,
  normalizeMessage,
  normalizeNote,
  normalizeSession,
  normalizeWrongQuestion,
  pickList,
  pickTotal,
} from '../utils/normalize'

const route = useRoute()
const router = useRouter()
const chatStore = useChatStore()

const pageSize = PAGE_SIZE
const tabs = [
  { key: 'notes', label: '笔记', icon: 'Notebook', detailHint: '选择一条笔记，在这里阅读正文与溯源信息。' },
  { key: 'sessions', label: '历史对话', icon: 'ChatDotRound', detailHint: '选择一段历史对话，回看完整回答与思考轨迹。' },
  { key: 'wrong', label: '错题本', icon: 'Tickets', detailHint: '选择一道错题，查看参考答案与解析。' },
]

const activeTab = ref('notes')
const page = ref(1)
const items = ref([])
const total = ref(0)
const listLoading = ref(false)
const listError = ref('')
const selectedId = ref(null)
const detailItem = ref(null)
const detailLoading = ref(false)
const detailError = ref('')
const counts = reactive({ notes: null, sessions: null, wrong: null })
const coursewareOptions = ref([])

const filters = reactive({
  keyword: typeof route.query.keyword === 'string' ? route.query.keyword : '',
  coursewareId: '',
  dateRange: [],
})

let listRequestSeq = 0
let detailRequestSeq = 0
let filterTimer = null

const wrongDialogVisible = ref(false)
const wrongSaving = ref(false)
const wrongNodesLoading = ref(false)
const wrongNodeOptions = ref([])
const wrongQuestionInput = ref(null)
const wrongPasteText = ref('')
const wrongParseNotice = ref('')
let wrongNodesRequestSeq = 0
const wrongForm = reactive({
  question: '',
  answer: '',
  analysis: '',
  coursewareId: '',
  knowledgeNodeId: '',
})
const wrongFormHasContent = computed(() =>
  Boolean(wrongForm.question.trim() || wrongForm.answer.trim() || wrongForm.analysis.trim()),
)
const LAST_WRONG_COURSEWARE_KEY = 'coursemate:last-wrong-courseware-id'
const WRONG_PASTE_PLACEHOLDER = [
  '例：',
  '题目：求极限 lim(x→0) sin3x / x',
  '答案：3',
  '解析：利用等价无穷小或重要极限……',
].join('\n')

const currentTab = computed(() => tabs.find((tab) => tab.key === activeTab.value) || tabs[0])

const filtersActive = computed(
  () => Boolean(filters.keyword || filters.coursewareId || (filters.dateRange && filters.dateRange.length === 2)),
)

const emptyCopy = computed(() => {
  if (activeTab.value === 'notes') {
    return { title: '还没有学习笔记', desc: '在对话中让智能体整理并归档资料，笔记会自动出现在这里。' }
  }
  if (activeTab.value === 'sessions') {
    return { title: '还没有历史对话', desc: '在「AI 对话」里提问后，完整会话记录会沉淀在这里。' }
  }
  return { title: '错题本还是空的', desc: '练习中的错题可录入这里，按课件和时间回看。' }
})

const selectedItem = computed(() => items.value.find((item) => String(item.id) === String(selectedId.value)) || null)

const detailTitle = computed(() => {
  if (!detailItem.value) return ''
  if (activeTab.value === 'sessions') return detailItem.value.title || selectedItem.value?.title || '历史对话'
  if (activeTab.value === 'wrong') return `错题 #${detailItem.value.id}`
  return detailItem.value.title || '未命名笔记'
})

const noteSources = computed(() => {
  const raw = detailItem.value?.sources ?? detailItem.value?.references
  if (Array.isArray(raw)) return raw.filter(Boolean)
  if (typeof raw === 'string' && raw.trim()) return [raw.trim()]
  return []
})

const noteKeywords = computed(() => {
  const raw = detailItem.value?.keywords ?? detailItem.value?.tags ?? detailItem.value?.knowledgePoints
  if (Array.isArray(raw)) return raw.map((item) => (typeof item === 'string' ? item : item?.name)).filter(Boolean)
  if (typeof raw === 'string' && raw.trim()) {
    return raw.split(/[,，、]/).map((item) => item.trim()).filter(Boolean)
  }
  return []
})

const sessionMessages = computed(() => {
  const raw = detailItem.value?.messages
  if (!Array.isArray(raw)) return []
  return raw.map((msg, index) => {
    const normalized = normalizeMessage(msg)
    return { ...normalized, id: normalized.id ?? `msg-${index}` }
  })
})

function apiParams() {
  const params = {
    page: page.value,
    size: pageSize,
  }
  if (filters.keyword) params.keyword = filters.keyword
  if (filters.coursewareId !== '' && filters.coursewareId !== null) params.coursewareId = filters.coursewareId
  if (filters.dateRange && filters.dateRange.length === 2) {
    params.startDate = filters.dateRange[0]
    params.endDate = filters.dateRange[1]
  }
  return params
}

function normalizeListItem(raw, tab = activeTab.value) {
  if (tab === 'notes') return normalizeNote(raw)
  if (tab === 'sessions') return normalizeSession(raw)
  return normalizeWrongQuestion(raw)
}

async function loadList({ keepSelection = false } = {}) {
  const seq = ++listRequestSeq
  listLoading.value = true
  listError.value = ''
  const tabAtRequest = activeTab.value
  try {
    const params = apiParams()
    let payload
    if (tabAtRequest === 'notes') payload = await listNotes(params)
    else if (tabAtRequest === 'sessions') payload = await listSessions(params)
    else payload = await listWrongQuestions(params)
    if (seq !== listRequestSeq) return

    items.value = pickList(payload).map((raw) => normalizeListItem(raw, tabAtRequest))
    total.value = pickTotal(payload, items.value.length)
    counts[tabAtRequest] = total.value

    if (keepSelection && selectedId.value && items.value.some((i) => String(i.id) === String(selectedId.value))) {
      await loadDetail(selectedId.value)
    } else if (items.value.length) {
      await selectItem(items.value[0])
    } else {
      selectedId.value = null
      detailItem.value = null
      detailError.value = ''
    }
  } catch (error) {
    if (seq !== listRequestSeq) return
    items.value = []
    total.value = 0
    selectedId.value = null
    detailItem.value = null
    listError.value = error?.message || '请稍后重试。'
    if (error?.code === 1006) {
      ElMessage.warning(error.message)
    }
  } finally {
    if (seq === listRequestSeq) listLoading.value = false
  }
}

async function loadCounts() {
  const params = { page: 1, size: 1 }
  const tasks = [
    ['notes', () => listNotes(params)],
    ['sessions', () => listSessions(params)],
    ['wrong', () => listWrongQuestions(params)],
  ]
  await Promise.allSettled(
    tasks.map(async ([key, loader]) => {
      try {
        const payload = await loader()
        counts[key] = pickTotal(payload, pickList(payload).length)
      } catch {
        // 单个分类计数失败不阻断当前列表；保持占位符。
      }
    }),
  )
}

async function loadDetail(id) {
  const seq = ++detailRequestSeq
  detailLoading.value = true
  detailError.value = ''
  const tabAtRequest = activeTab.value
  try {
    let data
    if (tabAtRequest === 'notes') data = await getNote(id)
    else if (tabAtRequest === 'sessions') data = await getSession(id)
    else {
      // 错题列表项本身已包含题目、答案与解析，选择时直接使用列表数据。
      await new Promise((resolve) => setTimeout(resolve, 0))
      data = items.value.find((item) => String(item.id) === String(id)) || {}
    }
    if (seq !== detailRequestSeq) return

    if (tabAtRequest === 'notes') {
      detailItem.value = normalizeNote({ ...(selectedItem.value || {}), ...(data || {}) })
    } else if (tabAtRequest === 'sessions') {
      const merged = { ...(selectedItem.value || {}), ...(data || {}) }
      detailItem.value = {
        ...normalizeSession(merged),
        messages: Array.isArray(data?.messages) ? data.messages : merged.messages,
      }
    } else {
      detailItem.value = normalizeWrongQuestion({ ...(selectedItem.value || {}), ...(data || {}) })
    }
  } catch (error) {
    if (seq !== detailRequestSeq) return
    detailItem.value = null
    detailError.value = error?.message || '请稍后重试。'
    if (error?.code === 1006) {
      ElMessage.warning(error.message)
    }
  } finally {
    if (seq === detailRequestSeq) detailLoading.value = false
  }
}

function selectItem(item) {
  selectedId.value = item.id
  loadDetail(item.id)
}

function retryDetail() {
  if (selectedId.value) loadDetail(selectedId.value)
}

function switchTab(tabKey) {
  if (activeTab.value === tabKey) return
  activeTab.value = tabKey
  page.value = 1
  selectedId.value = null
  detailItem.value = null
  detailError.value = ''
  detailRequestSeq += 1
  detailLoading.value = false
  items.value = []
  total.value = counts[tabKey] ?? 0
  loadList()
  router.replace({ name: 'archive', query: { tab: tabKey } })
}

function isEmptySelectValue(value) {
  return value === '' || value === null || value === undefined
}

function readLastWrongCoursewareId() {
  try {
    return window.localStorage.getItem(LAST_WRONG_COURSEWARE_KEY) || ''
  } catch {
    return ''
  }
}

function rememberWrongCoursewareId(coursewareId) {
  try {
    if (isEmptySelectValue(coursewareId)) window.localStorage.removeItem(LAST_WRONG_COURSEWARE_KEY)
    else window.localStorage.setItem(LAST_WRONG_COURSEWARE_KEY, String(coursewareId))
  } catch {
    // 浏览器禁用本地存储时只影响下次默认选择，不影响错题录入。
  }
}

function resolveWrongDefaultCourseware() {
  const candidates = []
  if (!isEmptySelectValue(filters.coursewareId)) candidates.push(filters.coursewareId)
  const lastId = readLastWrongCoursewareId()
  if (lastId) candidates.push(lastId)
  for (const id of candidates) {
    const matched = coursewareOptions.value.find((cw) => String(cw.id) === String(id))
    if (matched) return matched.id
  }
  return ''
}

function focusWrongQuestion() {
  nextTick(() => wrongQuestionInput.value?.focus?.())
}

function openWrongDialog() {
  wrongForm.question = ''
  wrongForm.answer = ''
  wrongForm.analysis = ''
  wrongForm.coursewareId = resolveWrongDefaultCourseware()
  wrongForm.knowledgeNodeId = ''
  wrongPasteText.value = ''
  wrongParseNotice.value = ''
  wrongNodeOptions.value = []
  wrongNodesRequestSeq += 1
  wrongNodesLoading.value = false
  wrongDialogVisible.value = true
  if (!isEmptySelectValue(wrongForm.coursewareId)) handleWrongCoursewareChange(wrongForm.coursewareId)
  focusWrongQuestion()
}

function parseWrongPaste({ silent = false } = {}) {
  const raw = wrongPasteText.value.trim()
  if (!raw) {
    if (!silent) ElMessage.warning('请先把题目内容粘贴到上方')
    return false
  }

  const parsed = parseWrongQuestionText(raw)
  if (parsed.question) wrongForm.question = parsed.question
  wrongForm.answer = parsed.answer
  wrongForm.analysis = parsed.analysis

  const filled = []
  if (parsed.question) filled.push('题目')
  if (parsed.answer) filled.push('参考答案')
  if (parsed.analysis) filled.push('解析')
  if (!filled.length) {
    wrongParseNotice.value = ''
    if (!silent) ElMessage.warning('没有识别到可填入的内容，请检查粘贴的文本')
    return false
  }

  wrongParseNotice.value = parsed.question
    ? `已填入：${filled.join('、')}，格式已规范`
    : `已填入：${filled.join('、')}；题目未识别，请手动补充`
  return true
}

function normalizeWrongField(field) {
  const value = wrongForm[field]
  if (!value) return
  const normalized = normalizeWrongQuestionText(value, { options: field === 'question' })
  if (normalized !== value) wrongForm[field] = normalized
}

async function copyWrongForm() {
  const text = formatWrongQuestionText(wrongForm)
  if (!text) {
    ElMessage.warning('还没有可复制的内容，请先填写题目、答案或解析')
    return
  }
  const copied = await copyText(text)
  if (copied) ElMessage.success('已复制题目+答案+解析，粘贴到任意位置再贴回来都能识别')
  else ElMessage.warning('复制失败，请手动选中文本复制')
}

async function copyWrongQuestionText(item) {
  const text = formatWrongQuestionText(item || {})
  if (!text) {
    ElMessage.warning('这道错题还没有可复制的内容')
    return
  }
  const copied = await copyText(text)
  if (copied) ElMessage.success('已复制题目+答案+解析，可在「添加错题」里直接粘贴识别')
  else ElMessage.warning('复制失败，请手动选中文本复制')
}

function handleWrongPaste() {
  // 等 v-model 接收剪切板内容后再解析，粘贴后无需再点一次按钮。
  setTimeout(() => {
    if (wrongPasteText.value.trim()) parseWrongPaste({ silent: true })
  }, 0)
}

function handleWrongFormKeydown(event) {
  if (event.isComposing) return
  if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
    event.preventDefault()
    submitWrongQuestion()
  }
}

async function handleWrongCoursewareChange(coursewareId) {
  const requestSeq = ++wrongNodesRequestSeq
  wrongForm.knowledgeNodeId = ''
  wrongNodeOptions.value = []
  rememberWrongCoursewareId(coursewareId)
  if (isEmptySelectValue(coursewareId)) {
    wrongNodesLoading.value = false
    return
  }
  wrongNodesLoading.value = true
  try {
    const payload = await listKnowledgeNodes(coursewareId)
    if (requestSeq !== wrongNodesRequestSeq) return
    wrongNodeOptions.value = pickList(payload)
      .map(normalizeKnowledgeNode)
      .filter((node) => node.id !== null && node.id !== undefined)
  } catch {
    if (requestSeq !== wrongNodesRequestSeq) return
    wrongNodeOptions.value = []
  } finally {
    if (requestSeq === wrongNodesRequestSeq) wrongNodesLoading.value = false
  }
}

function submitWrongQuestion() {
  return saveWrongQuestion(false)
}

function saveWrongQuestionAndContinue() {
  return saveWrongQuestion(true)
}

async function saveWrongQuestion(keepOpen) {
  if (wrongSaving.value) return

  let payload
  try {
    payload = buildWrongQuestionPayload(wrongForm)
  } catch (error) {
    ElMessage.warning(error.message)
    return
  }

  wrongSaving.value = true
  try {
    await createWrongQuestion(payload)
  } catch (error) {
    showError(error, '错题保存失败，请稍后重试')
    return
  } finally {
    wrongSaving.value = false
  }

  if (keepOpen) {
    ElMessage.success('已保存，继续录入下一道')
    wrongForm.question = ''
    wrongForm.answer = ''
    wrongForm.analysis = ''
    wrongForm.knowledgeNodeId = ''
    wrongPasteText.value = ''
    wrongParseNotice.value = ''
    focusWrongQuestion()
  } else {
    ElMessage.success('错题已录入')
    wrongDialogVisible.value = false
  }

  page.value = 1
  if (activeTab.value === 'wrong') {
    await loadList()
    counts.wrong = total.value
  } else {
    counts.wrong = (counts.wrong ?? 0) + 1
  }
}

function handlePageChange(nextPage) {
  page.value = nextPage
  loadList()
}

function clearFilters() {
  filters.keyword = ''
  filters.coursewareId = ''
  filters.dateRange = []
  page.value = 1
  loadList()
}

function itemTag(item) {
  if (activeTab.value === 'notes') return `笔记 #${item.id}`
  if (activeTab.value === 'sessions') return `对话 #${item.id}`
  return `错题 #${item.id}`
}

function plainTitle(text) {
  return String(text || '')
    .replace(/\$\$[\s\S]*?\$\$/g, ' [公式] ')
    .replace(/\$[^$]*\$/g, ' [公式] ')
    .replace(/[#>*`_]/g, '')
    .replace(/\s+/g, ' ')
    .trim()
}

function itemTitle(item) {
  if (activeTab.value === 'wrong') return truncate(plainTitle(item.question), 22) || '未命名错题'
  return item.title || (activeTab.value === 'notes' ? '未命名笔记' : '未命名对话')
}

function itemSub(item) {
  if (activeTab.value === 'notes') {
    const parts = [item.coursewareName || '未关联课件']
    return parts.join(' · ')
  }
  if (activeTab.value === 'sessions') {
    return item.coursewareName || '全部课件'
  }
  return item.coursewareName || '未关联课件'
}

function tabBadgeText(item) {
  if (activeTab.value === 'sessions' && item.messageCount) return `${item.messageCount} 条消息`
  return ''
}

function jumpToGraph(keyword) {
  const query = { keyword }
  if (detailItem.value?.coursewareId !== null && detailItem.value?.coursewareId !== undefined) {
    query.coursewareId = detailItem.value.coursewareId
  }
  router.push({ name: 'graph', query })
}

function openOriginalConversation(conversationId) {
  if (!conversationId) {
    ElMessage.info('这条记录没有关联的原始对话')
    return
  }
  router.push({ name: 'chat', query: { sessionId: String(conversationId) } })
}

// 历史会话携带后端生成的 sessionId 时优先用它，避免与数字主键混用导致续聊新建会话。
function continueConversation() {
  const target = detailItem.value?.sessionId || detailItem.value?.id || selectedId.value
  openOriginalConversation(target)
}

function askAboutWrongQuestion() {
  const question = detailItem.value?.question || ''
  chatStore.setPrefillQuestion(`请结合课件讲解这道错题：${truncate(question, 120)}`)
  router.push({ name: 'chat' })
}

function downloadText(filename, content) {
  const blob = new Blob([content], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

function safeFileName(name) {
  return String(name || '导出').replace(/[\\/:*?"<>|]/g, '_').slice(0, 80)
}

function exportCurrentMarkdown() {
  const note = detailItem.value
  if (!note) return
  const parts = [`# ${note.title || '学习笔记'}`, '']
  const meta = []
  if (note.coursewareName) meta.push(`来源课件：${note.coursewareName}`)
  if (note.conversationId) meta.push(`来源对话：#${note.conversationId}`)
  if (note.createdAt) meta.push(`创建时间：${formatDateTime(note.createdAt)}`)
  if (meta.length) parts.push(`> ${meta.join(' ｜ ')}`, '')
  parts.push(note.content || '')
  downloadText(`${safeFileName(note.title || '笔记')}.md`, parts.join('\n'))
  ElMessage.success('Markdown 已导出')
}

function exportConversationMarkdown() {
  const session = detailItem.value
  if (!session) return
  const lines = [`# ${session.title || '历史对话'}`, '']
  if (session.createdAt) lines.push(`> 时间：${formatDateTime(session.createdAt)}`, '')
  sessionMessages.value.forEach((msg) => {
    lines.push(`## ${msg.role === 'user' ? '学生' : 'AI 助手'}`, '')
    if (msg.trace?.length) {
      lines.push('### 思考轨迹', '')
      msg.trace.forEach((step, index) => {
        lines.push(`${step.step ?? index + 1}. 思考：${step.thought || '—'}`)
        if (step.action) lines.push(`   - 行动：${step.action}`)
        if (step.observation) lines.push(`   - 观察：${step.observation}`)
      })
      lines.push('')
    }
    lines.push(msg.content || '', '')
  })
  downloadText(`${safeFileName(session.title || '对话')}.md`, lines.join('\n'))
  ElMessage.success('Markdown 已导出')
}

async function removeCurrentNote() {
  const note = detailItem.value
  if (!note) return
  try {
    await ElMessageBox.confirm(`确定删除笔记「${note.title}」吗？删除后列表不再显示。`, '删除笔记', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning',
    })
  } catch {
    return
  }
  try {
    await deleteNote(note.id)
    ElMessage.success('笔记已删除')
    counts.notes = Math.max(0, (counts.notes ?? 1) - 1)
    await loadList()
  } catch (error) {
    showError(error, '删除失败，请稍后重试')
  }
}

async function loadCoursewareOptions() {
  try {
    const payload = await listCourseware({ page: 1, size: MAX_PAGE_SIZE })
    coursewareOptions.value = pickList(payload).map(normalizeCourseware)
  } catch {
    coursewareOptions.value = []
  }
}

watch(
  () => [filters.keyword, filters.coursewareId, filters.dateRange],
  () => {
    if (filterTimer) clearTimeout(filterTimer)
    filterTimer = setTimeout(() => {
      page.value = 1
      loadList()
    }, 300)
  },
  { deep: true },
)

onMounted(async () => {
  const queryTab = typeof route.query.tab === 'string' ? route.query.tab : ''
  if (tabs.some((tab) => tab.key === queryTab)) {
    activeTab.value = queryTab
  }
  await Promise.all([loadCoursewareOptions(), loadCounts()])
  await loadList()
  const queryNoteId = route.query.noteId
  if (queryNoteId && activeTab.value === 'notes') {
    const exists = items.value.find((item) => String(item.id) === String(queryNoteId))
    if (exists) {
      selectItem(exists)
    } else {
      // 从对话页跳转过来的笔记可能不在第一页：直接按 id 拉详情并插入列表，保证右侧能展示。
      selectedId.value = queryNoteId
      detailLoading.value = true
      detailError.value = ''
      try {
        const data = await getNote(queryNoteId)
        const note = normalizeNote(data)
        detailItem.value = note
        if (!items.value.some((item) => String(item.id) === String(note.id))) {
          items.value = [note, ...items.value]
          total.value += 1
        }
      } catch (error) {
        detailItem.value = null
        detailError.value = error?.message || '请稍后重试。'
        if (error?.code === 1006) ElMessage.warning(error.message)
      } finally {
        detailLoading.value = false
      }
    }
  }
})
</script>

<style scoped>
.archive-filters {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.search-input {
  width: 220px;
}

.course-select {
  width: 190px;
}

.date-picker {
  width: 250px;
}

.archive-body {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
  padding: 0 28px 24px;
}

.tab-row {
  display: flex;
  align-items: center;
  gap: 22px;
  margin-bottom: 14px;
}

.tab-btn {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 8px 14px;
  border: 1px solid transparent;
  border-radius: 9px;
  background: transparent;
  color: var(--text-sub);
  font-size: 13.5px;
  font-weight: 600;
  cursor: pointer;
  transition: background-color var(--transition), color var(--transition);
}

.tab-btn:hover {
  background: #eef3fc;
}

.tab-btn.active {
  background: #fff;
  color: var(--primary);
  border-color: var(--border);
  box-shadow: 0 2px 8px rgba(26, 31, 46, 0.04);
}

.tab-badge {
  display: inline-grid;
  place-items: center;
  min-width: 22px;
  height: 20px;
  padding: 0 6px;
  border-radius: 999px;
  background: #eef2f8;
  color: var(--text-sub);
  font-size: 11px;
  font-weight: 600;
}

.tab-btn.active .tab-badge {
  background: var(--primary-light);
  color: var(--primary);
}

.tab-spacer {
  flex: 1;
}

.filter-note {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--text-muted);
}

.clear-filter {
  border: none;
  background: transparent;
  color: var(--primary);
  font-size: 12px;
  cursor: pointer;
  padding: 0;
}

.master-detail {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: 320px minmax(0, 1fr);
  gap: 18px;
}

.list-pane {
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
}

.list-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 16px;
  border-bottom: 1px solid var(--border-soft);
  font-size: 13px;
}

.list-scroll {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 8px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.list-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
  width: 100%;
  padding: 11px 12px;
  border: 1px solid transparent;
  border-radius: 9px;
  background: transparent;
  text-align: left;
  cursor: pointer;
  transition: background-color var(--transition), border-color var(--transition);
}

.list-item:hover {
  background: #f7f9fe;
}

.list-item.selected {
  background: var(--primary-light);
  border-color: #cfe0ff;
}

.item-top {
  display: flex;
  align-items: center;
  gap: 7px;
  min-width: 0;
}

.item-tag {
  flex: 0 0 auto;
  padding: 1px 6px;
  border-radius: 4px;
  background: #eef2f8;
  color: var(--text-sub);
  font-size: 10.5px;
  font-weight: 600;
}

.list-item.selected .item-tag {
  background: #d6e5ff;
  color: var(--primary);
}

.item-title {
  font-size: 13px;
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.item-sub {
  margin: 0;
  font-size: 11.5px;
  color: var(--text-muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.item-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 11px;
  color: var(--text-muted);
}

.item-extra {
  color: var(--text-sub);
}

.pagination-wrap {
  padding: 10px;
  border-top: 1px solid var(--border-soft);
  display: flex;
  justify-content: center;
}

.list-skeleton {
  padding: 8px;
}

.skeleton-item {
  padding: 16px 12px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  border-bottom: 1px solid var(--border-soft);
}

.skeleton-line {
  height: 10px;
  border-radius: 5px;
  background: linear-gradient(90deg, #eef2f8 25%, #f7f9fd 50%, #eef2f8 75%);
  background-size: 200% 100%;
  animation: shimmer 1.4s infinite;
}

.skeleton-line.w70 {
  width: 70%;
}

.skeleton-line.w45 {
  width: 45%;
}

@keyframes shimmer {
  from {
    background-position: 200% 0;
  }
  to {
    background-position: -200% 0;
  }
}

.detail-pane {
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
  padding: 0;
}

.detail-loading,
.detail-pane > .empty-block {
  flex: 1;
}

.detail-loading {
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

.detail-head {
  padding: 20px 24px 14px;
  border-bottom: 1px solid var(--border-soft);
}

.detail-title-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}

.detail-title-row h2 {
  margin: 0;
  font-size: 20px;
  font-weight: 700;
}

.provenance {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px 18px;
  margin-top: 10px;
  font-size: 12px;
  color: var(--text-sub);
}

.provenance span {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

.detail-scroll {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 20px 24px 24px;
}

.source-block,
.keyword-block {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 16px;
}

.source-label {
  display: inline-flex;
  align-items: center;
  font-size: 12px;
  font-weight: 700;
  color: var(--text-sub);
  margin-bottom: 4px;
}

.source-chip {
  padding: 4px 10px;
  border-radius: 6px;
  background: #f2f6fd;
  color: #35507d;
  font-size: 12px;
}

.keyword-chip {
  padding: 4px 10px;
  border: 1px solid #cfe0ff;
  border-radius: 999px;
  background: #f7faff;
  color: var(--primary);
  font-size: 12px;
  cursor: pointer;
}

.keyword-chip:hover {
  background: var(--primary-light);
}

.detail-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 26px;
  padding-top: 16px;
  border-top: 1px solid var(--border-soft);
}

.session-messages {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.session-msg {
  padding-bottom: 18px;
  border-bottom: 1px solid var(--border-soft);
}

.session-msg:last-child {
  border-bottom: none;
}

.session-msg-head {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
  font-size: 12px;
}

.role-tag {
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11.5px;
  font-weight: 600;
}

.role-tag.user {
  background: #eef2f8;
  color: var(--text-sub);
}

.role-tag.assistant {
  background: var(--primary-light);
  color: var(--primary);
}

.question-box {
  padding: 10px 14px;
  border-radius: 9px;
  background: var(--primary-light);
  white-space: pre-wrap;
}

.unfinished-note {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 8px 0;
  padding: 8px 10px;
  border-radius: 8px;
  background: var(--warning-light);
  color: #b45309;
  font-size: 12.5px;
}

.empty-inline {
  padding: 24px 0;
  color: var(--text-muted);
  font-size: 13px;
}

.wrong-block {
  margin-bottom: 18px;
  padding: 14px 16px;
  border: 1px solid var(--border-soft);
  border-radius: 10px;
  background: #fbfcff;
}

.wrong-block.answer {
  background: #f6fbf8;
  border-color: #d9efe1;
}

.wrong-block.analysis {
  background: #fffbf3;
  border-color: #f6e3c6;
}

.empty-block.small {
  padding: 32px 16px;
  gap: 8px;
}

.wrong-course-select {
  width: 100%;
}

.wrong-dialog-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
}

.wrong-dialog-kicker {
  display: inline-block;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.08em;
  color: var(--primary);
}

.wrong-dialog-head h3 {
  margin: 4px 0 0;
  font-size: 20px;
  line-height: 1.3;
  color: var(--text-main);
}

.wrong-dialog-shortcut {
  flex: none;
  padding-top: 3px;
  font-size: 12px;
  color: var(--text-muted);
  white-space: nowrap;
}

kbd {
  display: inline-block;
  padding: 1px 6px;
  border: 1px solid #dbe2ee;
  border-bottom-width: 2px;
  border-radius: 5px;
  background: #fff;
  color: var(--text-sub);
  font: inherit;
  font-size: 11px;
  line-height: 1.5;
}

.wrong-dialog-body {
  max-height: min(70vh, 720px);
  overflow-y: auto;
  padding: 2px 4px 6px;
}

.wrong-quick-paste {
  margin-bottom: 18px;
  padding: 14px 16px 12px;
  border: 1px solid #d9e5f8;
  border-radius: 12px;
  background: linear-gradient(135deg, #f7faff 0%, #eef4ff 100%);
}

.quick-paste-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px;
  margin-bottom: 10px;
}

.quick-paste-head strong {
  display: block;
  font-size: 14px;
  color: var(--text-main);
}

.quick-paste-head p {
  margin: 3px 0 0;
  font-size: 12px;
  line-height: 1.55;
  color: var(--text-sub);
}

.quick-paste-input :deep(.el-textarea__inner) {
  min-height: 72px !important;
  padding: 10px 12px;
  border-color: #d6e2f6;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.86);
  box-shadow: none;
  font-size: 13px;
  line-height: 1.65;
}

.quick-paste-input :deep(.el-textarea__inner:focus) {
  border-color: var(--primary);
  background: #fff;
}

.quick-paste-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 4px 12px;
  margin-top: 7px;
  font-size: 11.5px;
  color: var(--text-muted);
}

.paste-status {
  color: #2b6cb0;
  font-weight: 600;
}

.wrong-form-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 14px;
  margin-bottom: 10px;
}

.wrong-form-head strong {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 14px;
  color: var(--text-main);
}

.wrong-form-head p {
  margin: 3px 0 0;
  font-size: 12px;
  line-height: 1.55;
  color: var(--text-sub);
}

.quick-paste-head strong {
  display: flex;
  align-items: center;
  gap: 6px;
}

.step-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  flex: none;
  border-radius: 50%;
  background: var(--primary);
  color: #fff;
  font-size: 11px;
  font-weight: 700;
  line-height: 1;
}

.wrong-form :deep(.el-form-item) {
  margin-bottom: 14px;
}

.wrong-form :deep(.el-form-item__label) {
  padding-bottom: 4px;
  color: var(--text-main);
  font-weight: 600;
}

.wrong-form :deep(.el-textarea__inner) {
  padding: 10px 12px;
  border-radius: 8px;
  font-size: 13px;
  line-height: 1.65;
}

.wrong-form-grid,
.wrong-meta-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 0 16px;
}

.wrong-dialog-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.wrong-footer-hint {
  font-size: 12px;
  color: var(--text-muted);
}

.wrong-footer-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-left: auto;
}

@media (max-width: 720px) {
  .wrong-form-grid,
  .wrong-meta-grid {
    grid-template-columns: 1fr;
  }

  .quick-paste-head,
  .wrong-form-head,
  .wrong-dialog-footer {
    flex-wrap: wrap;
  }

  .wrong-footer-actions {
    width: 100%;
    justify-content: flex-end;
  }

  .wrong-dialog-shortcut {
    display: none;
  }
}
</style>
