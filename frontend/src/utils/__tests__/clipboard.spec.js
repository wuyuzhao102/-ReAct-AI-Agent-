import { afterEach, describe, expect, it, vi } from 'vitest'
import { copyText } from '../clipboard'

describe('copyText', () => {
  const clipboardDescriptor = Object.getOwnPropertyDescriptor(navigator, 'clipboard')
  const originalExecCommand = document.execCommand

  afterEach(() => {
    if (clipboardDescriptor) Object.defineProperty(navigator, 'clipboard', clipboardDescriptor)
    else delete navigator.clipboard
    document.execCommand = originalExecCommand
    document.body.innerHTML = ''
    vi.restoreAllMocks()
  })

  it('空文本不复制并返回 false', async () => {
    await expect(copyText('')).resolves.toBe(false)
    await expect(copyText(null)).resolves.toBe(false)
  })

  it('优先使用 navigator.clipboard.writeText', async () => {
    const writeText = vi.fn().mockResolvedValue(undefined)
    Object.defineProperty(navigator, 'clipboard', { value: { writeText }, configurable: true })

    await expect(copyText('题目：1+1=?')).resolves.toBe(true)
    expect(writeText).toHaveBeenCalledWith('题目：1+1=?')
  })

  it('Clipboard API 被拒绝时回退到 execCommand，并清理临时 textarea', async () => {
    const writeText = vi.fn().mockRejectedValue(new Error('denied'))
    Object.defineProperty(navigator, 'clipboard', { value: { writeText }, configurable: true })
    document.execCommand = vi.fn().mockReturnValue(true)

    await expect(copyText('题目：1+1=?')).resolves.toBe(true)
    expect(document.execCommand).toHaveBeenCalledWith('copy')
    expect(document.querySelectorAll('textarea')).toHaveLength(0)
  })

  it('Clipboard API 和 execCommand 都不可用时返回 false', async () => {
    const writeText = vi.fn().mockRejectedValue(new Error('denied'))
    Object.defineProperty(navigator, 'clipboard', { value: { writeText }, configurable: true })
    document.execCommand = vi.fn().mockReturnValue(false)

    await expect(copyText('题目：1+1=?')).resolves.toBe(false)
    expect(document.querySelectorAll('textarea')).toHaveLength(0)
  })
})
