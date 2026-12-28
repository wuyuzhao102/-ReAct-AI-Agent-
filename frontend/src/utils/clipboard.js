/**
 * 复制文本到剪贴板。
 * 优先用 Clipboard API；非 HTTPS 或浏览器拒绝时退回带临时 textarea 的 execCommand。
 * 返回是否复制成功，由调用方决定成功/失败提示。
 */
export async function copyText(input = '') {
  const text = String(input ?? '')
  if (!text) return false

  if (typeof navigator !== 'undefined' && navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
    try {
      await navigator.clipboard.writeText(text)
      return true
    } catch {
      // 权限被拒或页面不在安全上下文，继续尝试下面的兜底方案
    }
  }

  if (typeof document === 'undefined' || typeof document.execCommand !== 'function') return false
  const textarea = document.createElement('textarea')
  textarea.value = text
  textarea.setAttribute('readonly', '')
  textarea.style.position = 'fixed'
  textarea.style.top = '-9999px'
  textarea.style.opacity = '0'
  document.body.appendChild(textarea)
  textarea.select()
  let copied = false
  try {
    copied = document.execCommand('copy')
  } catch {
    copied = false
  }
  textarea.remove()
  return copied
}
