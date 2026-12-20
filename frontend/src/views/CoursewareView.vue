<template>
  <div class="page">
    <header class="page-head">
      <div>
        <h1 class="page-title">课件管理</h1>
        <p class="page-subtitle">上传课程讲义，系统自动解析文字并建立检索索引</p>
      </div>
      <div class="head-actions">
        <span class="count-chip">
          <el-icon><Collection /></el-icon>
          共 {{ total }} 份课件
        </span>
        <el-button :loading="loading" :icon="Refresh" @click="refreshAll">刷新状态</el-button>
      </div>
    </header>

    <div class="page-body">
      <section class="stats-grid" aria-label="课件统计">
        <article class="stat-card">
          <span class="stat-label">课件总数</span>
          <strong class="stat-value">{{ total }}</strong>
          <span class="stat-desc">覆盖 {{ courseOptions.length - 1 }} 门课程</span>
        </article>
        <article class="stat-card">
          <span class="stat-label">已解析完成</span>
          <strong class="stat-value tone-success">{{ stats.done }}</strong>
          <span class="stat-desc">可参与检索与提问</span>
        </article>
        <article class="stat-card">
          <span class="stat-label">解析中</span>
          <strong class="stat-value tone-warning">{{ stats.parsing }}</strong>
          <span class="stat-desc">{{ stats.parsing ? '收到新状态后自动刷新' : '全部处理完毕' }}</span>
        </article>
        <article class="stat-card">
          <span class="stat-label">累计提问</span>
          <strong class="stat-value">{{ stats.questions }}</strong>
          <span class="stat-desc">{{ stats.questions === '—' ? '由业务服务统计后展示' : '来自历史对话记录' }}</span>
        </article>
      </section>

      <section
        class="upload-zone"
        :class="{ dragging: isDragging, uploading: uploading }"
        role="button"
        tabindex="0"
        aria-label="上传课件：点击选择或拖拽文件到此处"
        @click="openFilePicker"
        @keydown.enter.prevent="openFilePicker"
        @keydown.space.prevent="openFilePicker"
        @dragover.prevent="isDragging = true"
        @dragleave.prevent="isDragging = false"
        @drop.prevent="handleDrop"
      >
        <input
          ref="fileInputRef"
          class="file-input"
          type="file"
          accept=".pdf,.doc,.docx"
          multiple
          @change="handleFileChange"
        />

        <div v-if="uploading" class="upload-progress">
          <el-icon class="upload-icon spinning"><Loading /></el-icon>
          <div class="upload-text">
            <strong>正在上传 {{ uploadingName }}</strong>
            <span>已完成 {{ uploadProgress }}%，请勿关闭页面</span>
          </div>
          <el-progress :percentage="uploadProgress" :stroke-width="6" :show-text="false" class="upload-bar" />
        </div>

        <template v-else>
          <span class="upload-icon-wrap">
            <el-icon><UploadFilled /></el-icon>
          </span>
          <strong class="upload-title">拖拽文件到此处，或点击选择</strong>
          <span class="upload-desc">支持 PDF / Word（.pdf .doc .docx），单文件不超过 10MB</span>
          <div class="upload-controls" @click.stop>
            <el-input
              v-model.trim="uploadCourseName"
              size="default"
              maxlength="64"
              clearable
              placeholder="所属课程（选填），例如：高等数学"
              class="course-input"
            />
            <el-button type="primary" @click="openFilePicker">选择文件</el-button>
          </div>
        </template>
      </section>

      <section class="card table-card">
        <div class="table-toolbar">
          <el-input
            v-model.trim="filters.keyword"
            placeholder="搜索课件名称"
            clearable
            :prefix-icon="Search"
            class="search-input"
            aria-label="搜索课件名称"
          />
          <el-select v-model="filters.course" placeholder="全部课程" class="filter-select" aria-label="按课程筛选">
            <el-option v-for="option in courseOptions" :key="option" :label="option" :value="option" />
          </el-select>
          <el-select v-model="filters.status" placeholder="全部状态" class="filter-select" aria-label="按解析状态筛选">
            <el-option label="全部状态" value="all" />
            <el-option label="已完成" value="done" />
            <el-option label="解析中" value="parsing" />
            <el-option label="解析失败" value="failed" />
          </el-select>
          <span class="toolbar-spacer" />
          <span class="toolbar-hint">按上传时间倒序</span>
        </div>

        <div v-if="loading && !rows.length" class="skeleton-list" aria-hidden="true">
          <div v-for="n in 4" :key="n" class="skeleton-row">
            <span class="skeleton-block wide" />
            <span class="skeleton-block" />
            <span class="skeleton-block short" />
            <span class="skeleton-block" />
          </div>
        </div>

        <div v-else-if="loadError" class="empty-block">
          <el-icon><WarningFilled /></el-icon>
          <span class="empty-title">课件列表加载失败</span>
          <span class="empty-desc">{{ loadError }}</span>
          <el-button type="primary" plain @click="fetchList">重新加载</el-button>
        </div>

        <div v-else-if="!rows.length" class="empty-block">
          <el-icon><FolderOpened /></el-icon>
          <span class="empty-title">{{ hasAnyCourseware ? '没有符合筛选条件的课件' : '还没有上传课件' }}</span>
          <span class="empty-desc">
            {{ hasAnyCourseware ? '调整搜索关键词或筛选项后再试试。' : '把课程讲义拖到上方虚线区域，解析完成后就可以基于原文提问。' }}
          </span>
        </div>

        <div v-else class="table-wrap">
          <table class="courseware-table">
            <thead>
              <tr>
                <th>课件名称</th>
                <th>所属课程</th>
                <th>大小</th>
                <th>解析状态</th>
                <th>上传时间</th>
                <th class="col-actions">操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in rows" :key="row.id">
                <td>
                  <div class="file-cell">
                    <span class="file-badge" :class="`tone-${fileBadge(row.fileName).tone}`">
                      {{ fileBadge(row.fileName).label }}
                    </span>
                    <div class="file-meta">
                      <strong class="file-name" :title="row.fileName">{{ row.fileName }}</strong>
                      <span v-if="row.parseStatus === PARSE_STATUS.DONE && row.charCount" class="file-sub">
                        {{ row.charCount.toLocaleString() }} 字 · 已建立索引
                      </span>
                      <span v-else-if="row.parseStatus === PARSE_STATUS.PARSING" class="file-sub">正在提取文本…</span>
                      <span v-else-if="row.parseStatus === PARSE_STATUS.FAILED" class="file-sub tone-danger-text">
                        {{ row.parseMessage || '未提取到文字（疑似扫描件）' }}
                      </span>
                      <span v-else class="file-sub">已上传，等待解析</span>
                      <span v-if="isLowText(row)" class="file-sub tone-warning-text">
                        文字较少，仅能依据已提取内容回答
                      </span>
                    </div>
                  </div>
                </td>
                <td>{{ row.courseName || '未分类' }}</td>
                <td class="mono">{{ formatFileSize(row.fileSize) }}</td>
                <td>
                  <div class="status-cell">
                    <StatusTag
                      :text="statusMeta(row).label"
                      :tone="statusMeta(row).tone"
                      :icon="statusMeta(row).icon"
                    />
                    <div v-if="row.parseStatus === PARSE_STATUS.PARSING" class="parse-progress">
                      <el-progress
                        :percentage="progressOf(row)"
                        :stroke-width="4"
                        :show-text="false"
                        :indeterminate="progressOf(row) >= 100"
                      />
                      <span v-if="progressOf(row) < 100" class="progress-text">{{ progressOf(row) }}%</span>
                    </div>
                  </div>
                </td>
                <td class="time-cell">{{ formatDateTime(row.createdAt) }}</td>
                <td>
                  <div class="row-actions">
                    <el-button
                      text
                      type="primary"
                      size="small"
                      :disabled="row.parseStatus !== PARSE_STATUS.DONE"
                      @click="openDetail(row)"
                    >
                      查看
                    </el-button>
                    <el-button
                      text
                      type="primary"
                      size="small"
                      :disabled="row.parseStatus !== PARSE_STATUS.DONE"
                      @click="askWithCourseware(row)"
                    >
                      提问
                    </el-button>
                    <el-button text type="danger" size="small" @click="removeRow(row)">删除</el-button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div v-if="pageTotal > pageSize" class="table-pagination">
          <el-pagination
            background
            layout="prev, pager, next, total"
            :total="pageTotal"
            :page-size="pageSize"
            :current-page="page"
            @current-change="handlePageChange"
          />
        </div>

        <div v-if="parseTimeout" class="poll-warning" role="status">
          <el-icon><WarningFilled /></el-icon>
          <span>部分课件解析时间较长，已停止自动刷新，请稍后点击「刷新状态」查看。</span>
        </div>
      </section>
    </div>

    <el-dialog v-model="detailVisible" title="课件详情" width="520px">
      <div v-if="detailItem" class="detail-list">
        <div class="detail-row">
          <span>课件名称</span>
          <strong>{{ detailItem.fileName }}</strong>
        </div>
        <div class="detail-row">
          <span>所属课程</span>
          <strong>{{ detailItem.courseName || '未分类' }}</strong>
        </div>
        <div class="detail-row">
          <span>文件大小</span>
          <strong>{{ formatFileSize(detailItem.fileSize) }}</strong>
        </div>
        <div class="detail-row">
          <span>上传时间</span>
          <strong>{{ formatDateTime(detailItem.createdAt) }}</strong>
        </div>
        <div class="detail-row">
          <span>解析状态</span>
          <StatusTag :text="statusMeta(detailItem).label" :tone="statusMeta(detailItem).tone" :icon="statusMeta(detailItem).icon" />
        </div>
        <div v-if="detailItem.parseStatus === PARSE_STATUS.FAILED" class="detail-reason">
          <strong>失败原因</strong>
          <p>{{ detailItem.parseMessage || '未提取到文字，可能是扫描版课件，当前版本仅支持文字型 PDF / Word。' }}</p>
        </div>
        <div v-if="detailItem.charCount" class="detail-row">
          <span>解析字数</span>
          <strong>{{ detailItem.charCount }} 字</strong>
        </div>
        <p v-if="isLowText(detailItem)" class="detail-coverage-warning">
          <el-icon><WarningFilled /></el-icon>
          该课件提取到的文字较少，系统只能依据课件已有内容回答，建议补充上传完整章节。
        </p>
      </div>
      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
        <el-button :loading="downloadingId === detailItem?.id" @click="downloadCurrent">下载原件</el-button>
        <el-button
          v-if="detailItem?.parseStatus === PARSE_STATUS.DONE"
          type="primary"
          @click="askWithCourseware(detailItem)"
        >
          以此课件提问
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh, Search } from '@element-plus/icons-vue'
import StatusTag from '../components/StatusTag.vue'
import { deleteCourseware, downloadCourseware, getCourseware, listCourseware, uploadCourseware } from '../api/courseware'
import { showError } from '../api/http'
import { listSessions } from '../api/archive'
import { useChatStore } from '../stores/chat'
import {
  ALLOWED_EXTENSIONS,
  MAX_FILE_SIZE_BYTES,
  MAX_FILE_SIZE_MB,
  MAX_PAGE_SIZE,
  MAX_POLL_TIMES,
  PAGE_SIZE,
  PARSE_STATUS,
  PARSE_STATUS_META,
  POLL_INTERVAL_MS,
  isLowTextCourseware,
  normalizeParseStatus,
} from '../utils/constants'
import { fileBadge, formatDateTime, formatFileSize, extensionOf } from '../utils/format'
import { normalizeCourseware, pickList, pickTotal } from '../utils/normalize'

const router = useRouter()
const chatStore = useChatStore()

const loading = ref(false)
const loadError = ref('')
const allRows = ref([])
const total = ref(0)
const questionCount = ref(null)

const filters = reactive({
  keyword: '',
  course: '全部课程',
  status: 'all',
})

const fileInputRef = ref(null)
const isDragging = ref(false)
const uploading = ref(false)
const uploadProgress = ref(0)
const uploadingName = ref('')
const uploadCourseName = ref('')

let pollTimer = null
let pollCount = 0
let filterTimer = null
const parseTimeout = ref(false)
const page = ref(1)
const pageSize = PAGE_SIZE
const pageTotal = ref(0)
const doneCount = ref(0)
const parsingCount = ref(0)
const courseOptions = ref(['全部课程'])

const hasAnyCourseware = computed(() => total.value > 0)
const rows = computed(() => allRows.value)

const stats = computed(() => ({
  done: doneCount.value,
  parsing: parsingCount.value,
  questions: questionCount.value === null ? '—' : questionCount.value,
}))

const STATUS_QUERY = {
  done: PARSE_STATUS.DONE,
  parsing: PARSE_STATUS.PARSING,
  failed: PARSE_STATUS.FAILED,
}

function statusMeta(row) {
  const status = normalizeParseStatus(row.parseStatus)
  return PARSE_STATUS_META[status] || PARSE_STATUS_META[PARSE_STATUS.PARSING]
}

function isLowText(row) {
  return row?.parseStatus === PARSE_STATUS.DONE && isLowTextCourseware(row.charCount)
}

function progressOf(row) {
  const progress = row.parseProgress ?? row.progress ?? row.percentage
  const numeric = Number(progress)
  if (Number.isFinite(numeric) && numeric >= 0) return Math.min(100, Math.round(numeric))
  return 100
}

async function fetchList({ silent = false } = {}) {
  if (!silent) {
    loading.value = true
    loadError.value = ''
  }
  try {
    const params = { page: page.value, size: pageSize }
    if (filters.keyword) params.keyword = filters.keyword
    if (filters.course && filters.course !== '全部课程') params.courseName = filters.course
    if (filters.status !== 'all') params.parseStatus = STATUS_QUERY[filters.status]

    const [pagePayload, allPayload, donePayload, parsingPayload] = await Promise.all([
      listCourseware(params),
      listCourseware({ page: 1, size: 1 }),
      listCourseware({ page: 1, size: 1, parseStatus: PARSE_STATUS.DONE }),
      listCourseware({ page: 1, size: 1, parseStatus: PARSE_STATUS.PARSING }),
    ])

    allRows.value = pickList(pagePayload)
      .map(normalizeCourseware)
      .map((item) => ({ ...item, parseStatus: normalizeParseStatus(item.parseStatus) }))
    pageTotal.value = pickTotal(pagePayload, allRows.value.length)
    total.value = pickTotal(allPayload, 0)
    doneCount.value = pickTotal(donePayload, 0)
    parsingCount.value = pickTotal(parsingPayload, 0)

    if (pagePayload && typeof pagePayload.questionCount === 'number') {
      questionCount.value = pagePayload.questionCount
    } else if (pagePayload && typeof pagePayload.totalQuestions === 'number') {
      questionCount.value = pagePayload.totalQuestions
    }
    schedulePolling()
  } catch (error) {
    if (!silent) {
      loadError.value = error?.message || '请检查网络或稍后重试。'
    }
  } finally {
    loading.value = false
  }
}

async function loadCourseOptions() {
  try {
    const payload = await listCourseware({ page: 1, size: MAX_PAGE_SIZE })
    const names = new Set()
    pickList(payload).forEach((item) => {
      const name = normalizeCourseware(item).courseName
      if (name) names.add(name)
    })
    courseOptions.value = ['全部课程', ...names]
  } catch {
    // 课程下拉只是辅助筛选，失败时保留上一份选项。
  }
}

async function loadQuestionCount() {
  try {
    let pageNo = 1
    let fetched = 0
    let totalSessions = 0
    let totalMessages = 0
    do {
      const payload = await listSessions({ page: pageNo, size: MAX_PAGE_SIZE })
      const list = pickList(payload)
      totalSessions = pickTotal(payload, list.length)
      fetched += list.length
      totalMessages += list.reduce((sum, item) => sum + Number(item.messageCount ?? item.message_count ?? 0), 0)
      pageNo += 1
      if (!list.length) break
    } while (fetched < totalSessions && pageNo <= 20)
    questionCount.value = Math.floor(totalMessages / 2)
  } catch {
    questionCount.value = null
  }
}

function handlePageChange(nextPage) {
  page.value = nextPage
  fetchList()
}

function refreshAll() {
  parseTimeout.value = false
  pollCount = 0
  fetchList()
}

function stopPolling() {
  if (pollTimer) {
    clearTimeout(pollTimer)
    pollTimer = null
  }
}

function schedulePolling() {
  stopPolling()
  if (!parsingCount.value) {
    pollCount = 0
    parseTimeout.value = false
    return
  }
  if (pollCount >= MAX_POLL_TIMES) {
    parseTimeout.value = true
    return
  }
  pollTimer = setTimeout(async () => {
    pollCount += 1
    await fetchList({ silent: true })
  }, POLL_INTERVAL_MS)
}

function openFilePicker() {
  if (uploading.value) return
  fileInputRef.value?.click()
}

function handleFileChange(event) {
  const files = Array.from(event.target.files || [])
  event.target.value = ''
  if (files.length) uploadFiles(files)
}

function handleDrop(event) {
  isDragging.value = false
  if (uploading.value) return
  const files = Array.from(event.dataTransfer?.files || [])
  if (files.length) uploadFiles(files)
}

function validateFile(file) {
  const ext = extensionOf(file.name)
  if (!ALLOWED_EXTENSIONS.includes(ext)) {
    return `「${file.name}」格式不支持，请选择 PDF / Word（.pdf .doc .docx）文件。`
  }
  if (file.size === 0) {
    return `「${file.name}」是空文件，请重新选择。`
  }
  if (file.size > MAX_FILE_SIZE_BYTES) {
    return `「${file.name}」超过 ${MAX_FILE_SIZE_MB}MB，请压缩或拆分后再上传。`
  }
  return ''
}

async function uploadFiles(files) {
  const accepted = []
  for (const file of files) {
    const reason = validateFile(file)
    if (reason) {
      ElMessage.warning({ message: reason, grouping: true })
    } else {
      accepted.push(file)
    }
  }
  if (!accepted.length) return
  if (accepted.some((file) => file.size > MAX_FILE_SIZE_BYTES)) return

  for (const file of accepted) {
    uploading.value = true
    uploadProgress.value = 0
    uploadingName.value = file.name
    try {
      await uploadCourseware(file, uploadCourseName.value, (percent) => {
        uploadProgress.value = percent
      })
      ElMessage.success(`「${file.name}」上传成功，正在解析`)
      uploadCourseName.value = ''
      parseTimeout.value = false
      pollCount = 0
      await Promise.all([fetchList({ silent: true }), loadCourseOptions()])
    } catch (error) {
      showError(error, '上传失败，请检查文件后重试')
    } finally {
      uploading.value = false
      uploadProgress.value = 0
    }
  }
}

async function removeRow(row) {
  try {
    await ElMessageBox.confirm(
      `删除后「${row.fileName}」将不再参与检索，确定删除吗？`,
      '删除课件',
      { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning' },
    )
  } catch {
    return
  }
  try {
    await deleteCourseware(row.id)
    if (allRows.value.length === 1 && page.value > 1) {
      page.value -= 1
    }
    ElMessage.success('课件已删除')
    await Promise.all([fetchList({ silent: true }), loadCourseOptions(), loadQuestionCount()])
  } catch (error) {
    showError(error, '删除失败，请稍后重试')
  }
}

const detailVisible = ref(false)
const detailItem = ref(null)
const downloadingId = ref(null)

async function openDetail(row) {
  detailItem.value = row
  detailVisible.value = true
  try {
    const data = await getCourseware(row.id)
    if (data) {
      detailItem.value = { ...row, ...normalizeCourseware(data), parseStatus: normalizeParseStatus(data.parseStatus ?? data.parse_status ?? row.parseStatus) }
    }
  } catch {
    // 详情接口不可用时展示列表已有元数据，不阻断查看。
  }
}

async function downloadCurrent() {
  if (!detailItem.value) return
  downloadingId.value = detailItem.value.id
  try {
    const response = await downloadCourseware(detailItem.value.id)
    const blob = response.data instanceof Blob ? response.data : new Blob([response.data])
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = detailItem.value.fileName || 'courseware'
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
  } catch (error) {
    showError(error, '下载失败，请稍后重试')
  } finally {
    downloadingId.value = null
  }
}

function askWithCourseware(row) {
  chatStore.setActiveCourseware(row)
  detailVisible.value = false
  router.push({ name: 'chat', query: { coursewareId: row.id } })
}

watch(
  () => [filters.keyword, filters.course, filters.status],
  () => {
    if (filterTimer) clearTimeout(filterTimer)
    filterTimer = setTimeout(() => {
      page.value = 1
      fetchList()
    }, 300)
  },
)

onMounted(() => {
  fetchList()
  loadCourseOptions()
  loadQuestionCount()
})

onBeforeUnmount(() => {
  stopPolling()
  if (filterTimer) clearTimeout(filterTimer)
})
</script>

<style scoped>
.page-body {
  padding: 0 28px 28px;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.head-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.count-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border-radius: 999px;
  background: var(--primary-light);
  color: var(--primary);
  font-size: 12.5px;
  font-weight: 600;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
}

.stat-card {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 18px 20px;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-card);
}

.stat-label {
  font-size: 12.5px;
  color: var(--text-sub);
}

.stat-value {
  font-size: 26px;
  font-weight: 700;
  line-height: 1.2;
  color: var(--text-main);
}

.stat-value.tone-success {
  color: var(--success);
}

.stat-value.tone-warning {
  color: var(--warning);
}

.stat-desc {
  font-size: 11.5px;
  color: var(--text-muted);
}

.upload-zone {
  position: relative;
  min-height: 168px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 22px;
  border: 1.5px dashed #c9d6ea;
  border-radius: var(--radius-lg);
  background: #fbfdff;
  cursor: pointer;
  transition: border-color var(--transition), background-color var(--transition);
}

.upload-zone:hover,
.upload-zone:focus-visible,
.upload-zone.dragging {
  border-color: var(--primary);
  background: #f4f9ff;
}

.upload-zone.uploading {
  cursor: default;
}

.file-input {
  display: none;
}

.upload-icon-wrap {
  width: 42px;
  height: 42px;
  display: grid;
  place-items: center;
  border-radius: 12px;
  background: var(--primary-light);
  color: var(--primary);
  font-size: 22px;
}

.upload-title {
  font-size: 14.5px;
  color: var(--text-main);
}

.upload-desc {
  font-size: 12.5px;
  color: var(--text-sub);
}

.upload-controls {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 8px;
  cursor: default;
}

.course-input {
  width: 240px;
}

.upload-progress {
  width: min(520px, 100%);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  text-align: center;
}

.upload-icon.spinning {
  font-size: 26px;
  color: var(--primary);
  animation: spin 1.1s linear infinite;
}

.upload-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.upload-text strong {
  font-size: 14px;
}

.upload-text span {
  font-size: 12.5px;
  color: var(--text-sub);
}

.upload-bar {
  width: 100%;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.table-card {
  overflow: hidden;
}

.table-toolbar {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  padding: 16px 20px;
  border-bottom: 1px solid var(--border-soft);
}

.search-input {
  width: 240px;
}

.filter-select {
  width: 150px;
}

.toolbar-spacer {
  flex: 1;
}

.toolbar-hint {
  font-size: 12px;
  color: var(--text-muted);
}

.table-wrap {
  overflow-x: auto;
}

.courseware-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}

.courseware-table th {
  padding: 11px 16px;
  background: #f7f9fd;
  border-bottom: 1px solid var(--border-soft);
  color: var(--text-sub);
  font-weight: 600;
  font-size: 12.5px;
  text-align: left;
  white-space: nowrap;
}

.courseware-table td {
  padding: 14px 16px;
  border-bottom: 1px solid var(--border-soft);
  vertical-align: middle;
}

.courseware-table tbody tr:last-child td {
  border-bottom: none;
}

.courseware-table tbody tr:hover {
  background: #fbfcff;
}

.col-actions {
  text-align: right !important;
  padding-right: 20px !important;
}

.file-cell {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  min-width: 240px;
}

.file-badge {
  flex: 0 0 34px;
  width: 34px;
  height: 38px;
  display: grid;
  place-items: center;
  border-radius: 7px;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.2px;
}

.file-badge.tone-pdf {
  background: #fdecec;
  color: #c53030;
}

.file-badge.tone-doc {
  background: #e8efff;
  color: #2456c4;
}

.file-badge.tone-other {
  background: #eef2f7;
  color: var(--text-sub);
}

.file-meta {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.file-name {
  font-size: 13.5px;
  font-weight: 600;
  color: var(--text-main);
  max-width: 320px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.file-sub {
  font-size: 12px;
  color: var(--text-muted);
}

.tone-danger-text {
  color: var(--danger);
}

.tone-warning-text {
  color: var(--warning);
}

.status-cell {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6px;
  min-width: 120px;
}

.parse-progress {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 130px;
}

.parse-progress :deep(.el-progress) {
  flex: 1;
}

.progress-text {
  font-size: 11px;
  color: var(--warning);
  font-family: var(--font-mono);
}

.time-cell {
  color: var(--text-sub);
  font-size: 12.5px;
  white-space: nowrap;
}

.row-actions {
  display: flex;
  justify-content: flex-end;
  gap: 2px;
  white-space: nowrap;
}

.skeleton-list {
  padding: 8px 20px;
}

.skeleton-row {
  display: grid;
  grid-template-columns: 2.4fr 1fr 0.7fr 1fr;
  gap: 24px;
  padding: 18px 0;
  border-bottom: 1px solid var(--border-soft);
}

.skeleton-block {
  height: 12px;
  border-radius: 6px;
  background: linear-gradient(90deg, #eef2f8 25%, #f7f9fd 50%, #eef2f8 75%);
  background-size: 200% 100%;
  animation: shimmer 1.4s infinite;
}

.skeleton-block.wide {
  height: 16px;
}

.skeleton-block.short {
  width: 60%;
}

@keyframes shimmer {
  from {
    background-position: 200% 0;
  }
  to {
    background-position: -200% 0;
  }
}

.table-pagination {
  display: flex;
  justify-content: flex-end;
  padding: 14px 20px;
  border-top: 1px solid var(--border-soft);
}

.poll-warning {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 20px;
  background: var(--warning-light);
  color: #b45309;
  font-size: 12.5px;
  border-top: 1px solid #f6e3c6;
}

.detail-list {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.detail-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border-soft);
}

.detail-row > span:first-child {
  color: var(--text-sub);
  font-size: 13px;
  flex: 0 0 auto;
}

.detail-row strong {
  font-weight: 600;
  text-align: right;
  word-break: break-all;
}

.detail-reason {
  padding: 12px 14px;
  border-radius: 8px;
  background: var(--danger-light);
  color: #b91c1c;
}

.detail-reason strong {
  font-size: 12.5px;
}

.detail-reason p {
  margin: 4px 0 0;
  font-size: 13px;
  line-height: 1.7;
}

.detail-coverage-warning {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  margin: 12px 0 0;
  padding: 10px 12px;
  border-radius: 8px;
  background: var(--warning-light);
  color: var(--warning);
  font-size: 12.5px;
  line-height: 1.6;
}

@media (max-width: 1280px) {
  .stats-grid {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }

  .stat-value {
    font-size: 22px;
  }
}
</style>
