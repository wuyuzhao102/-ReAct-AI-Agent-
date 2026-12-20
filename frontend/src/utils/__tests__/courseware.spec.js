import { describe, expect, it } from 'vitest'
import { LOW_TEXT_CHAR_THRESHOLD, isLowTextCourseware } from '../constants'

describe('课件文字量提示', () => {
  it('少于阈值时提示文字较少', () => {
    expect(isLowTextCourseware(0)).toBe(true)
    expect(isLowTextCourseware(LOW_TEXT_CHAR_THRESHOLD - 1)).toBe(true)
    expect(isLowTextCourseware(String(LOW_TEXT_CHAR_THRESHOLD - 1))).toBe(true)
  })

  it('达到阈值或缺失字数时不提示', () => {
    expect(isLowTextCourseware(LOW_TEXT_CHAR_THRESHOLD)).toBe(false)
    expect(isLowTextCourseware(LOW_TEXT_CHAR_THRESHOLD + 1)).toBe(false)
    expect(isLowTextCourseware(null)).toBe(false)
    expect(isLowTextCourseware(undefined)).toBe(false)
    expect(isLowTextCourseware('')).toBe(false)
    expect(isLowTextCourseware('abc')).toBe(false)
  })
})
