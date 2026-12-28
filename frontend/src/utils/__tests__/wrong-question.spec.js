import { describe, expect, it } from 'vitest'
import {
  buildWrongQuestionPayload,
  formatWrongQuestionText,
  normalizeWrongQuestionText,
  parseWrongQuestionText,
  WRONG_QUESTION_LIMITS,
} from '../wrong-question'

describe('buildWrongQuestionPayload', () => {
  it('去除首尾空白并保留题目、答案、解析', () => {
    const payload = buildWrongQuestionPayload({
      question: '  求极限  ',
      answer: ' 1 ',
      analysis: ' 等价无穷小 ',
      coursewareId: 1,
    })
    expect(payload).toEqual({
      question: '求极限',
      answer: '1',
      analysis: '等价无穷小',
      coursewareId: 1,
    })
  })

  it('题目为空时给出明确中文提示', () => {
    expect(() => buildWrongQuestionPayload({ question: '   ' })).toThrow('请填写题目内容')
  })

  it('题目超长时拒绝提交', () => {
    const longText = '题'.repeat(WRONG_QUESTION_LIMITS.question + 1)
    expect(() => buildWrongQuestionPayload({ question: longText })).toThrow('题目内容请控制在')
  })

  it('答案与解析超长时拒绝提交', () => {
    expect(() =>
      buildWrongQuestionPayload({ question: '题', answer: '答'.repeat(WRONG_QUESTION_LIMITS.answer + 1) }),
    ).toThrow('参考答案请控制在')
    expect(() =>
      buildWrongQuestionPayload({ question: '题', analysis: '析'.repeat(WRONG_QUESTION_LIMITS.analysis + 1) }),
    ).toThrow('解析请控制在')
  })

  it('未选择课件时 coursewareId 为 null，非法值回退为 null', () => {
    expect(buildWrongQuestionPayload({ question: '题' }).coursewareId).toBeNull()
    expect(buildWrongQuestionPayload({ question: '题', coursewareId: '' }).coursewareId).toBeNull()
    expect(buildWrongQuestionPayload({ question: '题', coursewareId: 'abc' }).coursewareId).toBeNull()
  })

  it('选择了知识点时提交 knowledgeNodeId，未选择时不附加该字段', () => {
    const payload = buildWrongQuestionPayload({
      question: '题',
      coursewareId: 1,
      knowledgeNodeId: '5',
    })
    expect(payload.knowledgeNodeId).toBe(5)
    expect(buildWrongQuestionPayload({ question: '题' })).not.toHaveProperty('knowledgeNodeId')
    expect(buildWrongQuestionPayload({ question: '题', knowledgeNodeId: 'abc' })).not.toHaveProperty('knowledgeNodeId')
  })
})

describe('parseWrongQuestionText', () => {
  it('按题目、答案、解析标签拆分整段文本并保留多行内容', () => {
    const parsed = parseWrongQuestionText(
      [
        '题目：求极限 lim(x→0) sin3x / x',
        '',
        '答案：3',
        '',
        '解析：',
        '利用重要极限 lim(x→0) sinx / x = 1。',
        '原式 = 3 · lim(x→0) sin3x / (3x) = 3。',
      ].join('\n'),
    )
    expect(parsed.question).toBe('求极限 lim(x→0) sin3x / x')
    expect(parsed.answer).toBe('3')
    expect(parsed.analysis).toContain('利用重要极限')
    expect(parsed.analysis).toContain('原式 = 3')
  })

  it('支持 Markdown 标题、加粗标签和【答案】格式', () => {
    const parsed = parseWrongQuestionText(
      [
        '### 原题',
        '下列函数在 x=0 处连续的是（ ）',
        'A. f(x)=1/x  B. f(x)=sinx/x',
        '**【答案】** B',
        '**解析**：补充定义后 sinx/x 在 x=0 处连续。',
      ].join('\n'),
    )
    expect(parsed.question).toContain('下列函数在 x=0 处连续的是')
    expect(parsed.answer).toBe('B')
    expect(parsed.analysis).toBe('补充定义后 sinx/x 在 x=0 处连续。')
  })

  it('没有题目标签时把首个标签前的文字作为题目', () => {
    const parsed = parseWrongQuestionText('求极限 lim x→0 (1-cosx)/x²\n答案：1/2\n解析：等价无穷小 1-cosx ~ x²/2')
    expect(parsed.question).toBe('求极限 lim x→0 (1-cosx)/x²')
    expect(parsed.answer).toBe('1/2')
    expect(parsed.analysis).toBe('等价无穷小 1-cosx ~ x²/2')
  })

  it('支持同一行内的题目、答案、解析标签', () => {
    const parsed = parseWrongQuestionText('题目：1+1=? 答案：2 解析：直接相加')
    expect(parsed.question).toBe('1+1=?')
    expect(parsed.answer).toBe('2')
    expect(parsed.analysis).toBe('直接相加')
  })

  it('无标签时整段作为题目，不误把解析几何拆成解析', () => {
    const parsed = parseWrongQuestionText('解析几何中，求过点 (0,0) 且斜率为 2 的直线方程。')
    expect(parsed.question).toBe('解析几何中，求过点 (0,0) 且斜率为 2 的直线方程。')
    expect(parsed.answer).toBe('')
    expect(parsed.analysis).toBe('')
  })

  it('识别“解：”和“易错点：”并去除多余首尾空白', () => {
    const parsed = parseWrongQuestionText('题目：积分 ∫x dx\r\n解： x²/2 + C\r\n易错点： 忘记常数 C')
    expect(parsed.question).toBe('积分 ∫x dx')
    expect(parsed.analysis).toContain('x²/2 + C')
    expect(parsed.analysis).toContain('忘记常数 C')
    // 同一栏的第二段保留标签，避免「易错点」的语义在合并后丢失
    expect(parsed.analysis).toBe('x²/2 + C\n\n易错点：忘记常数 C')
  })

  it('标签与冒号之间带括号备注（如「参考答案（课件…例 6）：」）也能识别', () => {
    const parsed = parseWrongQuestionText(
      [
        '题目：',
        '计算 lim x→0 ((1+x)^(1/n) − 1) / x（n 为正整数）。',
        '',
        '参考答案（课件「利用四则运算性质计算极限」例 6）：',
        '令 y=(1+x)^(1/n)，则 x=y^n−1，当 x→0 时 y→1：',
        '原式 = lim(y→1) (y−1)/(y^n−1) = 1/n。',
      ].join('\n'),
    )
    expect(parsed.question).toBe('计算 lim x→0 ((1+x)^(1/n) − 1) / x（n 为正整数）。')
    expect(parsed.answer).toContain('令 y=(1+x)^(1/n)')
    expect(parsed.answer).not.toContain('参考答案')
    expect(parsed.analysis).toBe('')
  })

  it('把网页/公式复制拆碎的换行行合并成完整句子，选项逐行对齐', () => {
    const pasted = [
      '设 f(x)= ',
      'x−1',
      'x−1',
      '\u200b',
      ' ，下列说法正确的是（　）',
      '',
      'A. f(1 ',
      '+',
      ')=lim ',
      'x→1 ',
      '+',
      '\u200b',
      ' f(x)=1',
      'B. f(1 ',
      '−',
      ')=lim ',
      'x→1 ',
      '−',
      '\u200b',
      ' f(x)=1',
      'C. lim ',
      'x→1',
      '\u200b',
      ' f(x)=1',
      'D. lim ',
      'x→1',
      '\u200b',
      ' f(x) 不存在',
      '',
      '参考答案（课件「二、函数极限的概念——ε-δ 定义」选择题）：',
      '',
      '当 x>1 时 f(x)=1，故 f(1 ',
      '+',
      ')=lim ',
      'x→1 ',
      '+',
      '\u200b',
      ' f(x)=1，A 正确；',
      '当 x<1 时 f(x)=1，故 f(1 ',
      '−',
      ')=lim ',
      'x→1 ',
      '−',
      '\u200b',
      ' f(x)=1，B 错误；',
      '左右极限相等且都为 1，故 lim ',
      'x→1',
      '\u200b',
      ' f(x)=1，C 正确、D 错误。',
      '',
      '答案：A、C。',
    ].join('\n')
    const parsed = parseWrongQuestionText(pasted)
    expect(parsed.question).toBe(
      '设 f(x)= x−1 x−1，下列说法正确的是（ ）\nA. f(1+)=lim x→1+ f(x)=1\nB. f(1−)=lim x→1− f(x)=1\nC. lim x→1 f(x)=1\nD. lim x→1 f(x) 不存在',
    )
    expect(parsed.answer).toBe(
      '当 x>1 时 f(x)=1，故 f(1+)=lim x→1+ f(x)=1，A 正确；\n当 x<1 时 f(x)=1，故 f(1−)=lim x→1− f(x)=1，B 错误；\n左右极限相等且都为 1，故 lim x→1 f(x)=1，C 正确、D 错误。\n\n答案：A、C。',
    )
    expect(parsed.analysis).toBe('')
  })

  it('合并公式碎片时保留句末/冒号断行与标签', () => {
    const parsed = parseWrongQuestionText(
      '求极限 lim \nx→0\n\u200b\n f(x)=1。\n\n答案：\n1\n\n解析：\n由题意直接可得。\n易错点：漏看条件',
    )
    expect(parsed.question).toBe('求极限 lim x→0 f(x)=1。')
    expect(parsed.answer).toBe('1')
    expect(parsed.analysis).toBe('由题意直接可得。\n\n易错点：漏看条件')
  })
})

describe('normalizeWrongQuestionText', () => {
  it('把 \\(…\\) 与 \\[…\\] 统一成 $…$ 与 $$…$$，并保留公式里的换行标记', () => {
    expect(normalizeWrongQuestionText('求解 \\(x^2-1=0\\) 的根')).toBe('求解 $x^2-1=0$ 的根')
    expect(normalizeWrongQuestionText('\\[\n\\int_0^1 x dx\n\\]')).toBe('$$\\int_0^1 x dx$$')
    expect(normalizeWrongQuestionText('a \\\\[4pt] b')).toBe('a \\\\[4pt] b')
  })

  it('压缩多余空行和行尾空白，并去掉加粗标签残留的星号', () => {
    const parsed = parseWrongQuestionText('  **题目：求极限  \r\n\r\n\r\n**答案：3**  ')
    expect(parsed.question).toBe('求极限')
    expect(parsed.answer).toBe('3')
  })

  it('逐行选项统一写成「A. 」并拆开挤在同一行的选项', () => {
    const parsed = parseWrongQuestionText(
      '下列函数为奇函数的是（ ）\nA、sinx\nB、cosx\nC、x^2\nD、|x|',
    )
    expect(parsed.question).toBe('下列函数为奇函数的是（ ）\nA. sinx\nB. cosx\nC. x^2\nD. |x|')

    const inline = parseWrongQuestionText('下列为偶函数的是（ ） A. sinx B. cosx C. x^3 D. e^x')
    expect(inline.question).toBe('下列为偶函数的是（ ）\nA. sinx\nB. cosx\nC. x^3\nD. e^x')
  })

  it('题干里的「A、B 两点…」不会被当成选项改写', () => {
    expect(normalizeWrongQuestionText('A、B 两点间的距离为 |AB|', { options: true })).toBe(
      'A、B 两点间的距离为 |AB|',
    )
  })

  it('答案和解析不套用选项规则', () => {
    const parsed = parseWrongQuestionText('题目：1+1=?\n答案：2\n解析：A、B 都成立')
    expect(parsed.analysis).toBe('A、B 都成立')
  })

  it('碎片行合并为首尾相接的公式：括号与运算符两侧不加空格', () => {
    expect(normalizeWrongQuestionText('lim \nx→1 \n+\n f(x)\n= \n1')).toBe('lim x→1+ f(x)= 1')
  })
})

describe('formatWrongQuestionText', () => {
  it('输出能被 parseWrongQuestionText 原样识别的标准三栏文本', () => {
    const text = formatWrongQuestionText({
      question: '求极限 \\[\\lim_{x \\to 0}\\frac{\\sin 3x}{x}\\]',
      answer: '3',
      analysis: '原式 \\(=3\\lim_{x\\to 0}\\frac{\\sin 3x}{3x}=3\\)',
    })
    expect(text.startsWith('题目：\n')).toBe(true)
    expect(text).toContain('\n\n答案：\n3')
    expect(text).toContain('\n\n解析：\n')

    const parsed = parseWrongQuestionText(text)
    expect(parsed.question).toContain('$$\\lim_{x \\to 0}\\frac{\\sin 3x}{x}$$')
    expect(parsed.answer).toBe('3')
    expect(parsed.analysis).toBe('原式 $=3\\lim_{x\\to 0}\\frac{\\sin 3x}{3x}=3$')
  })

  it('缺字段时跳过对应标签', () => {
    expect(formatWrongQuestionText({ question: '1+1=?' })).toBe('题目：\n1+1=?')
    expect(formatWrongQuestionText({})).toBe('')
  })

  it('复制出去的文本再贴回来，题目、答案、解析保持不变', () => {
    const record = {
      question: '下列为偶函数的是（ ）\nA. sinx\nB. cosx\nC. x^3\nD. e^x',
      answer: 'B',
      analysis: 'cos(-x)=cos x，\\(\\cos x\\) 是偶函数。',
    }
    const parsed = parseWrongQuestionText(formatWrongQuestionText(record))
    expect(parsed.question).toBe(record.question)
    expect(parsed.answer).toBe(record.answer)
    expect(parsed.analysis).toBe('cos(-x)=cos x，$\\cos x$ 是偶函数。')
  })
})

describe('buildWrongQuestionPayload 自动规范格式', () => {
  it('保存前统一公式分隔符、空行与首尾空白', () => {
    const payload = buildWrongQuestionPayload({
      question: '  \\(x+1\\) 等于多少？  ',
      answer: ' 2 ',
      analysis: '先算括号。\n\n\n\n再相加。  ',
    })
    expect(payload.question).toBe('$x+1$ 等于多少？')
    expect(payload.answer).toBe('2')
    expect(payload.analysis).toBe('先算括号。\n\n再相加。')
  })
})
