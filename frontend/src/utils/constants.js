export const ALLOWED_EXTENSIONS = ['pdf', 'doc', 'docx']
export const MAX_FILE_SIZE_MB = 10
export const MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024
export const POLL_INTERVAL_MS = 2000
export const MAX_POLL_TIMES = 30
export const PAGE_SIZE = 10
export const MAX_PAGE_SIZE = 100
// 提取到的课件文字少于该值时，提示用户回答范围仅限课件已有内容
export const LOW_TEXT_CHAR_THRESHOLD = 1000

export function isLowTextCourseware(charCount) {
  if (charCount === null || charCount === undefined || charCount === '') return false
  const numeric = Number(charCount)
  if (!Number.isFinite(numeric) || numeric < 0) return false
  return numeric < LOW_TEXT_CHAR_THRESHOLD
}

export const PARSE_STATUS = {
  PARSING: 0,
  DONE: 1,
  FAILED: 2,
  DELETED: 3,
}

export const PARSE_STATUS_META = {
  [PARSE_STATUS.PARSING]: { label: '解析中', tone: 'warning', icon: 'Loading' },
  [PARSE_STATUS.DONE]: { label: '已完成', tone: 'success', icon: 'CircleCheckFilled' },
  [PARSE_STATUS.FAILED]: { label: '解析失败', tone: 'danger', icon: 'CircleCloseFilled' },
}

export function normalizeParseStatus(value) {
  if (typeof value === 'number') return value
  if (value === null || value === undefined || value === '') return PARSE_STATUS.PARSING
  const numeric = Number(value)
  if (!Number.isNaN(numeric)) return numeric
  const text = String(value).toUpperCase()
  if (['DONE', 'SUCCESS', 'COMPLETED', 'FINISHED'].includes(text)) return PARSE_STATUS.DONE
  if (['FAILED', 'FAIL', 'ERROR'].includes(text)) return PARSE_STATUS.FAILED
  return PARSE_STATUS.PARSING
}

export const MASTERY_META = {
  0: { label: '未涉及', tone: 'gray' },
  1: { label: '薄弱', tone: 'warning' },
  2: { label: '已掌握', tone: 'success' },
}

export function normalizeMastery(value) {
  if (value === null || value === undefined || value === '') return 0
  const numeric = Number(value)
  if (!Number.isNaN(numeric)) return numeric
  const text = String(value)
  if (text === '已掌握' || text === 'mastered') return 2
  if (text === '薄弱' || text === 'weak') return 1
  return 0
}
