<template>
  <div class="page chat-page">
    <header class="page-head chat-head">
      <div class="head-left">
        <h1 class="page-title">AI 对话</h1>
        <p class="page-subtitle">
          当前课件：<strong>{{ activeCoursewareName }}</strong>
          <span v-if="activeCoursewareChars" class="courseware-chars">· 已提取 {{ activeCoursewareChars }} 字</span>
        </p>
        <p v-if="activeLowText" class="coverage-hint">
          <el-icon><WarningFilled /></el-icon>
          该课件文字较少，仅能依据课件已有内容回答
        </p>
      </div>
      <div class="head-right">
        <span class="ready-pill">
          <el-icon><CircleCheckFilled /></el-icon>
          {{ decisionReadyText }}
        </span>
        <el-button :icon="Plus" @click="startNewConversation">新对话</el-button>
      </div>
    </header>

    <div class="chat-body">
      <section class="chat-main card" aria-label="对话消息">
        <div ref="scrollRef" class="message-scroll" aria-live="polite">
          <div v-if="messages.length === 0 && !loadingHistory" class="welcome">
            <span class="welcome-mark">AI</span>
            <h2>今天想复习哪一部分？</h2>
            <p>
              {{ activeCourseware
                ? '直接描述你的复习需求，我会先检索你上传的课件原文，再给出提纲、练习和计划。'
                : '你还没有指定课件，我会在你上传的全部课件中检索；也可以先到「课件管理」选择一份讲义。' }}
            </p>
            <div class="welcome-tips">
              <button
                v-for="tip in starterQuestions"
                :key="tip"
                type="button"
                class="starter-chip"
                @click="fillInput(tip)"
              >
                {{ tip }}
              </button>
            </div>
          </div>

          <div v-if="loadingHistory" class="history-loading">
            <el-icon class="spinning"><Loading /></el-icon>
            <span>正在加载历史对话…</span>
          </div>

          <template v-for="message in messages" :key="message.id">
            <article v-if="message.role === 'user'" class="msg-row user-row">
              <span class="avatar user-avatar">{{ userStore.initial }}</span>
              <div class="msg-main">
                <div class="msg-meta">
                  <strong>{{ userStore.displayName }}</strong>
                  <time>{{ formatShortTime(message.createdAt) }}</time>
                </div>
                <div class="bubble user-bubble">{{ message.content }}</div>
              </div>
            </article>

            <article v-else class="msg-row assistant-row">
              <span class="avatar ai-avatar">AI</span>
              <div class="msg-main">
                <div class="msg-meta">
                  <strong>CourseMate 助手</strong>
                  <span v-if="!message.pending" class="trust-badge" :class="sourceBadge(message).tone">
                    <el-icon><component :is="sourceBadge(message).icon" /></el-icon>
                    {{ sourceBadge(message).label }}
                  </span>
                  <time>{{ formatShortTime(message.createdAt) }}</time>
                </div>

                <div v-if="message.pending" class="bubble assistant-bubble thinking-bubble">
                  <span class="typing-dots" aria-hidden="true"><i /><i /><i /></span>
                  <span class="thinking-text">{{ thinkingText(message) }}</span>
                </div>

                <template v-else>
                  <TracePanel :trace="message.trace" />

                  <div v-if="message.finished === false" class="abort-banner" role="status">
                    <el-icon><WarningFilled /></el-icon>
                    <div>
                      <strong>本次回答未完成</strong>
                      <p>{{ abortReason(message) }}</p>
                    </div>
                  </div>

                  <div class="bubble assistant-bubble">
                    <MarkdownPanel :content="displayContent(message)" />
                  </div>

                  <div v-if="buildWrongCopyText(message)" class="answer-actions">
                    <button type="button" class="wrong-copy-btn" @click="copyWrongQuestion(message)">
                      <el-icon><CopyDocument /></el-icon>
                      复制题目+答案+解析
                    </button>
                  </div>

                  <button
                    v-if="archivedNoteId(message)"
                    type="button"
                    class="note-link"
                    @click="openArchiveNote(archivedNoteId(message))"
                  >
                    <el-icon><Notebook /></el-icon>
                    已归档为笔记 #{{ archivedNoteId(message) }} · 前往学习档案查看
                  </button>
                </template>
              </div>
            </article>
          </template>
        </div>

        <div v-if="requestError" class="request-error" role="alert">
          <el-icon><WarningFilled /></el-icon>
          <span>{{ requestError.message }}</span>
          <el-button text type="danger" size="small" @click="retryLastRequest">重试</el-button>
        </div>

        <div class="composer">
          <div class="answer-mode-bar" role="group" aria-label="回答模式">
            <span class="answer-mode-label">回答模式</span>
            <div class="answer-mode-options">
              <button
                v-for="option in answerModeOptions"
                :key="option.value"
                type="button"
                class="answer-mode-option"
                :class="{ active: answerMode === option.value }"
                :aria-pressed="answerMode === option.value"
                :disabled="sending"
                :title="option.hint"
                @click="setAnswerMode(option.value)"
              >
                {{ option.label }}
              </button>
            </div>
            <span class="answer-mode-hint">{{ answerModeHint }}</span>
          </div>
          <div v-if="messages.length > 0" class="prompt-suggestions" aria-label="推荐提问">
            <span class="prompt-suggestions-label">试试这样问</span>
            <button
              v-for="question in inputSuggestions"
              :key="question"
              type="button"
              class="prompt-chip"
              :disabled="sending"
              @click="fillInput(question)"
            >
              {{ question }}
            </button>
          </div>
          <el-input
            ref="inputRef"
            v-model="inputText"
            type="textarea"
            :rows="2"
            resize="none"
            maxlength="2000"
            :disabled="sending"
            placeholder="输入你的复习问题，Enter 发送，Shift+Enter 换行"
            aria-label="输入复习问题"
            @keydown="handleKeydown"
          />
          <div class="composer-foot">
            <div class="send-area">
              <span class="send-hint">Enter 发送 · Shift+Enter 换行</span>
              <el-button type="primary" :loading="sending" :disabled="!inputText.trim()" @click="sendMessage()">
                发送
              </el-button>
            </div>
          </div>
        </div>
      </section>

      <aside class="chat-side" aria-label="对话上下文">
        <div class="side-card">
          <h2 class="section-title">当前上下文</h2>
          <dl class="context-list">
            <div class="context-row">
              <dt><el-icon><Collection /></el-icon> 使用课件</dt>
              <dd>{{ activeCoursewareName }}</dd>
            </div>
            <div class="context-row">
              <dt><el-icon><Document /></el-icon> 检索命中</dt>
              <dd>{{ contextStats.hits === null ? '等待首次检索' : `${contextStats.hits} 个段落` }}</dd>
            </div>
            <div class="context-row">
              <dt><el-icon><MagicStick /></el-icon> 回答模式</dt>
              <dd>{{ activeAnswerModeLabel }}</dd>
            </div>
            <div class="context-row">
              <dt><el-icon><MagicStick /></el-icon> 决策方式</dt>
              <dd>{{ contextStats.decisionMode }}</dd>
            </div>
            <div class="context-row">
              <dt><el-icon><Aim /></el-icon> 安全阀</dt>
              <dd>{{ contextStats.safeValve }}</dd>
            </div>
            <div class="context-row">
              <dt><el-icon><CircleCheckFilled /></el-icon> 保存状态</dt>
              <dd>{{ saveStateText }}</dd>
            </div>
          </dl>
        </div>

        <div class="side-card">
          <h2 class="section-title">可用工具</h2>
          <ul class="tool-list">
            <li v-for="tool in tools" :key="tool.name">
              <span class="tool-icon"><el-icon><component :is="tool.icon" /></el-icon></span>
              <div>
                <strong>{{ tool.name }}</strong>
                <p>{{ tool.desc }}</p>
              </div>
            </li>
          </ul>
        </div>

        <div class="side-card">
          <h2 class="section-title">建议追问</h2>
          <div class="follow-list">
            <button
              v-for="item in followUps"
              :key="item"
              type="button"
              class="follow-chip"
              :disabled="sending"
              @click="fillInput(item)"
            >
              {{ item }}
            </button>
          </div>
        </div>
      </aside>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { CopyDocument, Plus } from '@element-plus/icons-vue'
import MarkdownPanel from '../components/MarkdownPanel.vue'
import TracePanel from '../components/TracePanel.vue'
import { sendChat } from '../api/chat'
import { getCourseware } from '../api/courseware'
import { getSession, listNotes } from '../api/archive'
import { useUserStore } from '../stores/user'
import { useChatStore } from '../stores/chat'
import { formatShortTime } from '../utils/format'
import { normalizeCourseware, normalizeMessage, pickList } from '../utils/normalize'
import { buildChatRequest, resolveArchiveNote, resolveChatSession } from '../utils/chat'
import { answerSourceMeta, normalizeAnswerSource, traceAnswerSource } from '../utils/answerSource'
import { isLowTextCourseware } from '../utils/constants'
import { formatWrongQuestionText, normalizeWrongQuestionText, parseWrongQuestionText } from '../utils/wrong-question'
import { copyText } from '../utils/clipboard'

const MAX_REACT_STEPS = 8
const THINKING_HINT_DELAY_MS = 8000

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const chatStore = useChatStore()

const answerModeOptions = [
  {
    value: 'courseware',
    label: '仅课件回答',
    hint: '只依据上传的课件原文作答，课件未覆盖时直接说明，不补充通用知识',
  },
  {
    value: 'hybrid',
    label: '课件+大模型知识',
    hint: '课件优先；课件未覆盖时补充大模型知识并标注来源（需要智能体已配置大模型，未配置时自动回退到课件回答）',
  },
]
const answerMode = ref('hybrid')
const activeAnswerMode = computed(
  () => answerModeOptions.find((option) => option.value === answerMode.value) || answerModeOptions[1],
)
const activeAnswerModeLabel = computed(() => activeAnswerMode.value.label)
const answerModeHint = computed(() => activeAnswerMode.value.hint)

function setAnswerMode(mode) {
  if (sending.value) return
  if (answerModeOptions.some((option) => option.value === mode)) {
    answerMode.value = mode
  }
}

const messages = ref([])
const inputText = ref('')
const sending = ref(false)
const loadingHistory = ref(false)
const requestError = ref(null)
const scrollRef = ref(null)
const inputRef = ref(null)

let messageSeq = 0
let thinkingTimer = null
let activeRequestId = 0
let loadedSessionId = ''

function nextId() {
  messageSeq += 1
  return `m-${Date.now()}-${messageSeq}`
}

const activeCourseware = computed(() => chatStore.activeCourseware)

const activeCoursewareName = computed(() => {
  const course = activeCourseware.value
  if (!course) return '全部课件'
  return course.fileName || course.courseName || '已选课件'
})

const activeCoursewareChars = computed(() => {
  const numeric = Number(activeCourseware.value?.charCount)
  return Number.isFinite(numeric) && numeric > 0 ? numeric.toLocaleString() : ''
})

const activeLowText = computed(() => isLowTextCourseware(activeCourseware.value?.charCount))

// 这些问题都能由规则引擎直接兜底回答：整份重点/章节梳理、基于课件出题、
// 考前速记提纲。避免推荐“重新生成/调整难度”这类依赖上一轮上下文、容易落空的说法。
const recommendedQuestions = [
  '帮我梳理这份课件的重点',
  '这份课件讲了哪些章节和知识点？',
  '根据课件内容出 3 道练习题',
  '帮我整理一份考前速记提纲',
]

const starterQuestions = computed(() => recommendedQuestions)

const inputSuggestions = computed(() => recommendedQuestions.slice(0, 3))

const followUps = computed(() => [
  '再出 3 道同类练习题巩固一下',
  '帮我整理一份考前速记提纲',
  '这份课件哪些小节是重点？',
])

const tools = [
  { name: '课件检索', desc: '在课件原文中查找知识点', icon: 'Search' },
  { name: '习题生成', desc: '基于课件原文出题', icon: 'EditPen' },
  { name: '备考计划', desc: '按考试日期倒排复习安排', icon: 'Calendar' },
  { name: '笔记归档', desc: '存入个人学习档案', icon: 'Notebook' },
]

const latestAssistant = computed(() => {
  return [...messages.value].reverse().find((m) => m.role === 'assistant' && !m.pending && !m.isError)
})

const decisionReadyText = computed(() => {
  if (latestAssistant.value) return `${contextStats.decisionMode} · 已就绪`
  return '智能体 · 已就绪'
})

const saveStateText = computed(() => {
  if (sending.value) return '回答完成后自动保存'
  if (messages.value.length === 0) return '发送后自动保存'
  return '已自动保存'
})

const contextStats = reactive({
  hits: null,
  decisionMode: '规则引擎',
  safeValve: '0/8 轮已用 · 正常',
})

watch(
  latestAssistant,
  (message) => {
    if (!message) {
      contextStats.hits = null
      contextStats.decisionMode = '规则引擎'
      contextStats.safeValve = '0/8 轮已用 · 正常'
      return
    }
    const trace = Array.isArray(message.trace) ? message.trace : []
    const search = trace.find((step) => step.action === '课件检索')
    if (search?.observation) {
      const hitCount = (search.observation.match(/【\d+】/g) || []).length
      contextStats.hits = hitCount
    } else {
      contextStats.hits = null
    }
    const content = String(message.content || '')
    const rawMode = String(message.decisionMode || '')
    if (rawMode.includes('规则')) {
      contextStats.decisionMode = '规则引擎（未接入大模型）'
    } else if (rawMode.includes('大模型') || rawMode.includes('LLM')) {
      contextStats.decisionMode = '大模型'
    } else if (content.includes('未接入大模型') || content.includes('规则引擎')) {
      contextStats.decisionMode = '规则引擎（未接入大模型）'
    } else {
      contextStats.decisionMode = '规则引擎（默认）'
    }
    const used = trace.length
    if (message.finished === false) {
      contextStats.safeValve = `已触发 · ${used}/${MAX_REACT_STEPS} 轮后中止`
    } else {
      contextStats.safeValve = `${used}/${MAX_REACT_STEPS} 轮已用 · 正常`
    }
  },
  { immediate: true },
)

function sourceBadge(message) {
  return answerSourceMeta(message.answerSource, message.trace)
}

function archivedNoteId(message) {
  // 只信任业务库回查到的笔记编号；智能体观察里的编号来自其内存存储，可能与业务库不一致。
  return message.archivedNoteId ?? null
}

async function resolveArchivedNoteId(conversationId) {
  if (conversationId === null || conversationId === undefined) return null
  try {
    const payload = await listNotes({ page: 1, size: 5 })
    const matched = pickList(payload).find(
      (note) => String(note.conversationId ?? note.conversation_id ?? '') === String(conversationId),
    )
    return matched?.id ?? null
  } catch {
    return null
  }
}

function abortReason(message) {
  if (message.abortReason) return message.abortReason
  const content = String(message.content || '')
  const matched = content.match(/本次回答未完成[\s\S]*?\n+\s*([^\n#]+)/)
  if (matched) return matched[1].replace(/^[-*>\s]+/, '').trim()
  const failedStep = [...(Array.isArray(message.trace) ? message.trace : [])]
    .reverse()
    .find((step) => step.thought)
  return failedStep?.thought || '智能体已提前结束本轮回答，请调整问题后重试。'
}

function displayContent(message) {
  if (message.finished === false) {
    let content = String(message.content || '').replace(/^###?\s*[^\n]*本次回答未完成[^\n]*\n+/, '')
    // 中止原因已在警示条展示，正文里去掉重复的一行，只保留已拿到的内容。
    const reason = abortReason(message)
    if (reason) {
      content = content.replace(reason, '').replace(/^\s*\n/, '')
    }
    return content.trim()
  }
  return message.content || ''
}

function previousUserContent(message) {
  const index = messages.value.indexOf(message)
  for (let cursor = index - 1; cursor >= 0; cursor -= 1) {
    const candidate = messages.value[cursor]
    if (candidate?.role === 'user' && candidate.content) return String(candidate.content).trim()
  }
  return ''
}

/**
 * 把一条助手回答整理成错题本可直接识别的「题目 / 答案 / 解析」文本。
 * 回答里带标签时按标签拆分；没有任何标签时，把本轮提问当题目、整段回答当解析。
 */
function buildWrongCopyText(message) {
  if (!message || message.role === 'user') return ''
  const content = normalizeWrongQuestionText(displayContent(message))
  if (!content) return ''

  const parsed = parseWrongQuestionText(content)
  const labeled = Boolean(parsed.answer || parsed.analysis || (parsed.question && parsed.question !== content))
  return formatWrongQuestionText({
    question: labeled && parsed.question ? parsed.question : previousUserContent(message),
    answer: parsed.answer,
    analysis: labeled ? parsed.analysis : content,
  })
}

async function copyWrongQuestion(message) {
  const text = buildWrongCopyText(message)
  if (!text) {
    ElMessage.warning('这条回答还没有可复制的内容')
    return
  }
  const copied = await copyText(text)
  if (copied) ElMessage.success('已复制题目+答案+解析，到「学习档案 → 错题本 → 添加错题」粘贴即可识别')
  else ElMessage.warning('复制失败，请手动选中文本复制')
}

function thinkingText(message) {
  return message.thinkingHint ? '正在检索课件，请稍候…' : '正在思考，马上为你整理复习资料…'
}

function fillInput(text) {
  inputText.value = text
  nextTick(() => inputRef.value?.focus?.())
}

function handleKeydown(event) {
  if (event.key !== 'Enter' || event.shiftKey || event.isComposing || event.keyCode === 229) return
  event.preventDefault()
  if (!sending.value && inputText.value.trim()) {
    sendMessage()
  }
}

function scrollToBottom() {
  nextTick(() => {
    if (scrollRef.value) {
      scrollRef.value.scrollTop = scrollRef.value.scrollHeight
    }
  })
}

function clearThinkingTimer() {
  if (thinkingTimer) {
    clearTimeout(thinkingTimer)
    thinkingTimer = null
  }
}

async function sendMessage(text) {
  const question = (text ?? inputText.value).trim()
  if (!question) {
    ElMessage.warning('先输入你想复习的问题')
    return
  }
  if (sending.value) return

  requestError.value = null
  if (!userStore.userId) {
    await userStore.fetchProfile()
  }

  const sessionId = chatStore.ensureSession()
  const now = new Date().toISOString()
  const userMessage = {
    id: nextId(),
    role: 'user',
    content: question,
    createdAt: now,
  }
  const assistantMessage = reactive({
    id: nextId(),
    role: 'assistant',
    content: '',
    trace: [],
    finished: true,
    pending: true,
    thinkingHint: false,
    createdAt: now,
  })
  messages.value.push(userMessage, assistantMessage)
  inputText.value = ''
  sending.value = true
  scrollToBottom()

  clearThinkingTimer()
  thinkingTimer = setTimeout(() => {
    assistantMessage.thinkingHint = true
  }, THINKING_HINT_DELAY_MS)

  const requestId = ++activeRequestId
  try {
    const payload = buildChatRequest({
      sessionId,
      question,
      coursewareId: chatStore.activeCourseware?.id,
      answerMode: answerMode.value,
    })

    const data = await sendChat(payload)
    if (requestId !== activeRequestId) return

    const resolvedSessionId = resolveChatSession(data, sessionId)
    if (resolvedSessionId) {
      const canonicalSessionId = String(resolvedSessionId)
      chatStore.useSession(canonicalSessionId)
      loadedSessionId = canonicalSessionId
      // 把真实会话编号写回地址栏，刷新或返回聊天页时可自动恢复。
      if (String(route.query.sessionId || '') !== canonicalSessionId) {
        router.replace({ name: 'chat', query: { ...route.query, sessionId: canonicalSessionId } })
      }
    }

    const answer = typeof data === 'string' ? data : data?.answer ?? data?.content ?? ''
    const trace = Array.isArray(data?.trace) ? data.trace : []
    const finished = data?.finished !== false
    assistantMessage.content = answer || (finished ? '（智能体返回了空回答，请重试或换一种问法。）' : '')
    assistantMessage.trace = trace
    assistantMessage.finished = finished
    assistantMessage.answerSource = normalizeAnswerSource(data?.answerSource ?? data?.answer_source)
      || traceAnswerSource(trace)
    assistantMessage.abortReason = data?.abortReason || data?.reason || data?.abort_reason || ''
    assistantMessage.decisionMode = data?.decisionMode || data?.decision_mode || ''
    assistantMessage.pending = false
    assistantMessage.createdAt = data?.createdAt || new Date().toISOString()

    const archiveNote = resolveArchiveNote(data)
    if (archiveNote.id != null) {
      assistantMessage.archivedNoteId = archiveNote.id
    } else if (!archiveNote.present && trace.some((step) => step.action === '笔记归档')
      && data?.conversationId != null) {
      // 兼容旧版后端：没有 archiveNoteId 字段时再回查笔记列表。
      const resolvedNoteId = await resolveArchivedNoteId(data.conversationId)
      if (resolvedNoteId != null) assistantMessage.archivedNoteId = resolvedNoteId
    }
  } catch (error) {
    if (requestId !== activeRequestId) return
    // 发送失败时连同本轮用户气泡一起撤下，输入框保留原文，避免重试时重复出现两条提问。
    messages.value = messages.value.filter((m) => m.id !== assistantMessage.id && m.id !== userMessage.id)
    requestError.value = {
      message: error?.message || '消息发送失败，请检查网络后重试。',
      question,
    }
    if (!inputText.value.trim()) {
      inputText.value = question
    }
  } finally {
    clearThinkingTimer()
    if (requestId === activeRequestId) {
      sending.value = false
      scrollToBottom()
    }
  }
}

function retryLastRequest() {
  if (!requestError.value || sending.value) return
  const question = requestError.value.question
  requestError.value = null
  inputText.value = question
  sendMessage(question)
}

function openArchiveNote(noteId) {
  router.push({ name: 'archive', query: { tab: 'notes', noteId } })
}

function startNewConversation() {
  if (sending.value) {
    ElMessage.warning('本轮回答还在生成中，请稍候')
    return
  }
  activeRequestId += 1
  clearThinkingTimer()
  messages.value = []
  requestError.value = null
  inputText.value = ''
  loadedSessionId = ''
  chatStore.newSession()
  if (route.query.sessionId) {
    router.replace({ name: 'chat' })
  }
  ElMessage.success('已开启新对话')
}

async function loadActiveCoursewareFromRoute() {
  const coursewareId = route.query.coursewareId
  if (!coursewareId) return
  const numericId = Number(coursewareId)
  if (Number.isNaN(numericId)) return
  if (chatStore.activeCourseware?.id === numericId) return
  chatStore.setActiveCourseware({ id: numericId, fileName: `课件 #${numericId}` })
  try {
    const data = await getCourseware(numericId)
    if (data) {
      const normalized = normalizeCourseware(data)
      chatStore.setActiveCourseware(normalized)
    }
  } catch {
    // 详情加载失败时保留占位名称，不阻断对话。
  }
}

function querySessionId() {
  const raw = route.query.sessionId
  if (Array.isArray(raw)) return raw[0] ? String(raw[0]).trim() : ''
  return typeof raw === 'string' ? raw.trim() : ''
}

function shouldStartFreshFromRoute() {
  if (querySessionId()) return false
  if (chatStore.prefillQuestion) return true
  return ['coursewareId', 'prefill', 'keyword'].some((key) => {
    const value = route.query[key]
    return value !== undefined && value !== null && String(value).trim() !== ''
  })
}

async function loadSession(sessionId, { silent = false } = {}) {
  const key = String(sessionId || '').trim()
  if (!key) return false
  loadingHistory.value = true
  try {
    const data = await getSession(key)
    const rawMessages = Array.isArray(data?.messages) ? data.messages : pickList(data)
    messages.value = rawMessages.map((item, index) => {
      const normalized = normalizeMessage(item)
      return {
        ...normalized,
        id: normalized.id ?? `history-${index}`,
        pending: false,
        thinkingHint: false,
      }
    })
    const canonicalSessionId = String(data?.sessionId || data?.session_id || key)
    chatStore.useSession(canonicalSessionId)
    loadedSessionId = canonicalSessionId
    if (querySessionId() !== canonicalSessionId) {
      router.replace({ name: 'chat', query: { ...route.query, sessionId: canonicalSessionId } })
    }
    if (!route.query.coursewareId) {
      chatStore.setActiveCourseware(
        data?.coursewareId
          ? {
              id: data.coursewareId,
              fileName: data.coursewareName || `课件 #${data.coursewareId}`,
              courseName: data.courseName || '',
            }
          : null,
      )
    }
    scrollToBottom()
    return true
  } catch (error) {
    messages.value = []
    loadedSessionId = ''
    if (error?.code === 1006 || error?.status === 404) {
      chatStore.newSession()
    }
    if (!silent) {
      ElMessage.warning(error?.message || '历史对话加载失败，可继续发起新的提问')
    }
    return false
  } finally {
    loadingHistory.value = false
  }
}

async function loadSessionFromRoute() {
  const sessionId = querySessionId()
  if (!sessionId) return false
  return loadSession(sessionId)
}

function applyPrefill() {
  const queryPrefill = typeof route.query.prefill === 'string' ? route.query.prefill : ''
  const storedPrefill = chatStore.consumePrefillQuestion()
  const keyword = typeof route.query.keyword === 'string' ? route.query.keyword : ''
  if (queryPrefill) {
    fillInput(queryPrefill)
  } else if (storedPrefill) {
    fillInput(storedPrefill)
  } else if (keyword) {
    fillInput(`请结合我的课件，讲解「${keyword}」这个知识点，并给我出 3 道配套练习题。`)
  }
}

watch(
  () => route.query.coursewareId,
  () => {
    loadActiveCoursewareFromRoute()
  },
)

watch(
  () => route.query.sessionId,
  () => {
    const nextSessionId = querySessionId()
    if (!nextSessionId || nextSessionId === loadedSessionId) return
    loadSession(nextSessionId)
  },
)

onMounted(async () => {
  const routeSessionId = querySessionId()
  if (routeSessionId) {
    await loadSession(routeSessionId)
  } else if (shouldStartFreshFromRoute()) {
    chatStore.newSession()
    messages.value = []
    loadedSessionId = ''
  } else if (chatStore.sessionSaved) {
    await loadSession(chatStore.sessionId, { silent: true })
  }
  await loadActiveCoursewareFromRoute()
  applyPrefill()
  scrollToBottom()
})

onBeforeUnmount(() => {
  clearThinkingTimer()
  activeRequestId += 1
})
</script>

<style scoped>
.chat-page {
  height: 100vh;
  min-height: 0;
  overflow: hidden;
}

.chat-head {
  flex: 0 0 auto;
}

.head-left {
  min-width: 0;
}

.page-subtitle strong {
  color: var(--text-main);
  font-weight: 600;
}

.courseware-chars {
  margin-left: 6px;
  color: var(--text-muted);
  font-size: 12.5px;
}

.coverage-hint {
  display: flex;
  align-items: center;
  gap: 5px;
  margin: 5px 0 0;
  color: var(--warning);
  font-size: 12.5px;
}

.head-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.ready-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border-radius: 999px;
  background: var(--success-light);
  color: #15803d;
  font-size: 12.5px;
  font-weight: 600;
  white-space: nowrap;
}

.chat-body {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: minmax(0, 1fr) 288px;
  gap: 18px;
  padding: 0 28px 24px;
}

.chat-main {
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
}

.message-scroll {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 22px 24px 8px;
  scroll-behavior: smooth;
}

.welcome {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 52px 20px 40px;
}

.welcome-mark {
  width: 46px;
  height: 46px;
  display: grid;
  place-items: center;
  border-radius: 14px;
  background: var(--primary-light);
  color: var(--primary);
  font-weight: 700;
  margin-bottom: 14px;
}

.welcome h2 {
  margin: 0;
  font-size: 18px;
}

.welcome p {
  max-width: 460px;
  margin: 8px 0 18px;
  color: var(--text-sub);
  font-size: 13px;
  line-height: 1.8;
}

.welcome-tips {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px;
}

.starter-chip {
  padding: 8px 14px;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: #fbfcff;
  color: var(--text-sub);
  font-size: 12.5px;
  cursor: pointer;
  transition: border-color var(--transition), color var(--transition), background-color var(--transition);
}

.starter-chip:hover {
  border-color: var(--primary);
  color: var(--primary);
  background: var(--primary-light);
}

.history-loading {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 4px;
  color: var(--text-sub);
  font-size: 12.5px;
}

.spinning {
  animation: spin 1.1s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.msg-row {
  display: flex;
  gap: 10px;
  margin-bottom: 22px;
}

.avatar {
  flex: 0 0 30px;
  width: 30px;
  height: 30px;
  display: grid;
  place-items: center;
  border-radius: 50%;
  font-size: 11.5px;
  font-weight: 700;
}

.user-avatar {
  background: #eef2f8;
  color: var(--text-sub);
}

.ai-avatar {
  background: linear-gradient(135deg, #2f6fed, #1f57c9);
  color: #fff;
}

.msg-main {
  flex: 1;
  min-width: 0;
}

.msg-meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  min-height: 30px;
  margin-bottom: 2px;
}

.msg-meta strong {
  font-size: 13px;
}

.msg-meta time {
  font-size: 11.5px;
  color: var(--text-muted);
}

.trust-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11.5px;
  font-weight: 600;
}

.trust-badge.trusted {
  background: var(--success-light);
  color: #15803d;
}

.trust-badge.caution {
  background: #f1f4f9;
  color: var(--text-sub);
}

.trust-badge.mixed {
  background: var(--primary-light);
  color: var(--primary);
}

.trust-badge.general {
  background: var(--warning-light);
  color: #92400e;
}

.bubble {
  border-radius: 10px;
  font-size: 13.5px;
  line-height: 1.8;
}

.user-bubble {
  display: inline-block;
  max-width: 78%;
  padding: 10px 14px;
  background: var(--primary-light);
  color: #1d2b4a;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.assistant-bubble {
  padding: 14px 16px;
  background: #fff;
  border: 1px solid var(--border-soft);
}

.thinking-bubble {
  display: flex;
  align-items: center;
  gap: 10px;
  color: var(--text-sub);
  min-height: 46px;
}

.typing-dots {
  display: inline-flex;
  gap: 4px;
}

.typing-dots i {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--primary);
  animation: bounce 1.2s infinite ease-in-out;
}

.typing-dots i:nth-child(2) {
  animation-delay: 0.15s;
}

.typing-dots i:nth-child(3) {
  animation-delay: 0.3s;
}

@keyframes bounce {
  0%,
  60%,
  100% {
    transform: translateY(0);
    opacity: 0.45;
  }
  30% {
    transform: translateY(-4px);
    opacity: 1;
  }
}

.thinking-text {
  font-size: 12.5px;
}

.abort-banner {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  margin: 10px 0;
  padding: 10px 12px;
  border: 1px solid #f5d9a8;
  border-radius: 8px;
  background: var(--warning-light);
  color: #92400e;
  font-size: 12.5px;
}

.abort-banner p {
  margin: 2px 0 0;
  line-height: 1.6;
}

.note-link {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-top: 8px;
  padding: 5px 10px;
  border: 1px solid #cfe0ff;
  border-radius: 8px;
  background: #f7faff;
  color: var(--primary);
  font-size: 12.5px;
  cursor: pointer;
}

.note-link:hover {
  background: var(--primary-light);
}

.answer-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 8px;
}

.wrong-copy-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 10px;
  border: 1px solid #cfe0ff;
  border-radius: 8px;
  background: #f7faff;
  color: var(--primary);
  font-size: 12.5px;
  cursor: pointer;
}

.wrong-copy-btn:hover {
  background: var(--primary-light);
}

.request-error {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0 20px 8px;
  padding: 9px 12px;
  border-radius: 8px;
  background: var(--danger-light);
  color: #b91c1c;
  font-size: 12.5px;
}

.request-error .el-button {
  margin-left: auto;
}

.composer {
  flex: 0 0 auto;
  padding: 12px 20px 14px;
  border-top: 1px solid var(--border-soft);
  background: #fff;
}

.answer-mode-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
}

.answer-mode-label {
  color: var(--text-muted);
  font-size: 12px;
  white-space: nowrap;
}

.answer-mode-options {
  display: inline-flex;
  padding: 2px;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: var(--bg-soft, #f5f7fb);
}

.answer-mode-option {
  padding: 4px 12px;
  border: 0;
  border-radius: 999px;
  background: transparent;
  color: var(--text-sub);
  font-size: 12px;
  line-height: 1.5;
  cursor: pointer;
  transition: background var(--transition), color var(--transition);
}

.answer-mode-option:hover:not(:disabled):not(.active) {
  color: var(--primary);
}

.answer-mode-option.active {
  background: #fff;
  color: var(--primary);
  font-weight: 600;
  box-shadow: 0 1px 3px rgba(31, 45, 61, 0.12);
}

.answer-mode-option:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.answer-mode-hint {
  flex: 1 1 220px;
  min-width: 0;
  color: var(--text-muted);
  font-size: 11.5px;
  line-height: 1.5;
}

.composer :deep(.el-textarea__inner) {
  padding: 10px 12px;
  line-height: 1.7;
  font-size: 13.5px;
  border-radius: 10px;
  box-shadow: 0 0 0 1px var(--border) inset;
}

.composer-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-top: 10px;
  flex-wrap: wrap;
}

.prompt-suggestions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin-bottom: 8px;
}

.prompt-suggestions-label {
  color: var(--text-muted);
  font-size: 12px;
  white-space: nowrap;
}

.prompt-chip {
  padding: 4px 10px;
  border: 1px solid var(--border);
  border-radius: 999px;
  background: #f9fbff;
  color: var(--text-sub);
  font-size: 12px;
  cursor: pointer;
  transition: border-color var(--transition), color var(--transition);
}

.prompt-chip:hover:not(:disabled) {
  border-color: var(--primary);
  color: var(--primary);
}

.prompt-chip:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.send-area {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-left: auto;
}

.send-hint {
  font-size: 11.5px;
  color: var(--text-muted);
  white-space: nowrap;
}

.chat-side {
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-height: 0;
  overflow-y: auto;
  padding-right: 2px;
}

.side-card {
  padding: 16px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-card);
}

.context-list {
  margin: 12px 0 0;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.context-row dt {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--text-muted);
}

.context-row dd {
  margin: 3px 0 0;
  font-size: 13px;
  font-weight: 600;
  color: var(--text-main);
  overflow-wrap: anywhere;
}

.tool-list {
  list-style: none;
  margin: 12px 0 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.tool-list li {
  display: flex;
  gap: 10px;
  align-items: flex-start;
}

.tool-icon {
  flex: 0 0 28px;
  width: 28px;
  height: 28px;
  display: grid;
  place-items: center;
  border-radius: 8px;
  background: var(--primary-light);
  color: var(--primary);
}

.tool-list strong {
  font-size: 12.5px;
}

.tool-list p {
  margin: 1px 0 0;
  font-size: 11.5px;
  color: var(--text-muted);
  line-height: 1.55;
}

.follow-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 12px;
}

.follow-chip {
  padding: 8px 10px;
  border: 1px solid var(--border-soft);
  border-radius: 8px;
  background: #f8faff;
  color: var(--text-sub);
  font-size: 12.5px;
  text-align: left;
  cursor: pointer;
  transition: border-color var(--transition), color var(--transition);
}

.follow-chip:hover:not(:disabled) {
  border-color: var(--primary);
  color: var(--primary);
}

.follow-chip:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}
</style>
