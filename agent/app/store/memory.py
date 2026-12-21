"""内存版数据层。

⚠️ 定位：这是**开发期的临时实现**，让 Agent 在没有 MySQL / 文件服务时也能跑通。
   接入 Spring Boot + MySQL 之后，这四个能力会改为：
   · 课件文本 → 由 Java 侧写入数据库，Python 只读检索（或独立向量库）
   · 笔记归档 → 通过 HTTP 回写 Java 业务层
   届时只需替换本文件的实现，工具层不用改。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.parsers.sections import TextParagraph

_CJK_RUN = re.compile(r"[\u4e00-\u9fff]{2,}")
_ASCII_WORD = re.compile(r"[A-Za-z][A-Za-z0-9_\-]{1,}")

# 学生提问里的“请求措辞”不承载知识点（如“帮我梳理这份课件的重点”）。
# 若不先剔除，它们产生的二元词会把检索带偏甚至让整句完全匹配不到课件。
_QUERY_NOISE_WORDS = (
    "请帮我", "帮我", "请你", "麻烦", "给我", "能否",
    "一下", "这份", "这个", "这门", "这些", "那些", "本次", "这次", "当前", "上面", "以上",
    "课件", "讲义", "资料", "内容", "重点", "要点", "知识点", "核心",
    "梳理", "总结", "概括", "归纳", "提炼", "整理", "大纲", "提纲", "框架", "脉络",
    "章节", "小节", "结构", "概览", "摘要", "速记", "思维导图",
    "讲了什么", "讲了哪些", "讲什么", "讲讲", "讲解", "解释", "介绍",
    "有哪些", "哪些", "哪个", "什么", "是什么", "什么是", "为什么", "怎么", "怎么样", "如何", "是否",
    "练习题", "习题", "练习", "出题", "题目", "道题", "生成", "几道",
    "复习计划", "备考计划", "学习计划", "计划", "安排", "复习", "备考", "预习",
    "考前", "考试", "根据", "基于", "结合", "按照", "关于", "有关",
    "的", "了", "吗", "呢", "啊", "吧",
)
_QUERY_NOISE_RE = re.compile(
    "|".join(
        re.escape(word)
        for word in sorted(_QUERY_NOISE_WORDS, key=len, reverse=True)
    )
)


@dataclass
class CoursewareDoc:
    id: int
    title: str
    text: str
    # 课件归属用户；检索时按此隔离，只让本人查到自己上传的课件
    user_id: int | None = None
    # 解析时切好的段落（带小节），检索优先用它；为空则退回按空行切分 text
    paragraphs: list[TextParagraph] = field(default_factory=list)


@dataclass
class SearchHit:
    courseware_id: int
    courseware_title: str
    paragraph: str
    score: int
    section: str | None = None
    # 段落序号，用于检索时带出同一课件中的前后相邻段落
    seq: int = 0


def query_terms(query: str) -> set[str]:
    """把查询串切成检索词。

    先剔除“帮我/梳理/这份课件/重点”这类请求措辞，再把剩余中文按
    「连续汉字段的 2-gram」切分；这样问句里夹带的口语不会稀释命中。
    接向量库后由 embedding 负责语义匹配。
    """
    cleaned = _QUERY_NOISE_RE.sub(" ", query or "")
    terms: set[str] = set()
    for word in _ASCII_WORD.findall(cleaned):
        terms.add(word.lower())
    for run in _CJK_RUN.findall(cleaned):
        for i in range(len(run) - 1):
            terms.add(run[i : i + 2])
    return terms


@dataclass
class InMemoryStore:
    _docs: dict[int, CoursewareDoc] = field(default_factory=dict)

    # ---------------- 课件 ----------------
    def add_courseware(
        self,
        doc_id: int,
        title: str,
        text: str,
        user_id: int | None = None,
        paragraphs: list[TextParagraph] | None = None,
    ) -> None:
        self._docs[doc_id] = CoursewareDoc(
            id=doc_id,
            title=title,
            text=text,
            user_id=user_id,
            paragraphs=list(paragraphs) if paragraphs else [],
        )

    def remove_courseware(self, doc_id: int, user_id: int | None = None) -> bool:
        doc = self._docs.get(doc_id)
        if doc is None:
            return False
        if user_id is not None and doc.user_id != user_id:
            return False
        self._docs.pop(doc_id, None)
        return True

    def list_courseware(self, user_id: int | None = None) -> list[CoursewareDoc]:
        docs = list(self._docs.values())
        if user_id is None:
            return docs
        return [doc for doc in docs if doc.user_id == user_id]

    def replace_user_courseware(self, user_id: int, docs: list[CoursewareDoc]) -> None:
        """用业务层索引快照替换该用户的内存课件，避免残留旧解析或演示数据。"""
        self._docs = {
            doc_id: doc for doc_id, doc in self._docs.items() if doc.user_id != user_id
        }
        for doc in docs:
            doc.user_id = user_id
            self._docs[doc.id] = doc

    def get_documents(
        self,
        courseware_id: int | None = None,
        user_id: int | None = None,
    ) -> list[CoursewareDoc]:
        """按用户与课件编号取出可检索的课件，供检索工具判断全文/小节策略。"""
        if courseware_id is not None:
            doc = self._docs.get(courseware_id)
            docs = [doc] if doc else []
        else:
            docs = list(self._docs.values())
        if user_id is not None:
            docs = [doc for doc in docs if doc.user_id == user_id]
        return docs

    def search(
        self,
        query: str,
        courseware_id: int | None = None,
        top_k: int = 5,
        user_id: int | None = None,
    ) -> list[SearchHit]:
        terms = query_terms(query)
        if not terms:
            return []

        docs = self.get_documents(courseware_id=courseware_id, user_id=user_id)

        hits: list[SearchHit] = []
        for doc in docs:
            for block in self.paragraphs_of(doc):
                para = block.content.strip()
                if not para:
                    continue
                score = sum(para.count(t) for t in terms)
                if block.section:
                    # 问题常直接问小节主题；小节标题命中时同样给段落加权
                    score += 2 * sum(block.section.count(t) for t in terms)
                if score > 0:
                    hits.append(
                        SearchHit(
                            courseware_id=doc.id,
                            courseware_title=doc.title,
                            paragraph=para,
                            score=score,
                            section=block.section,
                            seq=block.seq,
                        )
                    )

        hits.sort(key=lambda h: (-h.score, h.courseware_id, h.seq))
        return hits[: max(1, top_k)]

    @staticmethod
    def paragraphs_of(doc: CoursewareDoc) -> list[TextParagraph]:
        if doc.paragraphs:
            return doc.paragraphs
        # 兼容早期直接写 text 的调用方（测试 / 演示数据）
        return [
            TextParagraph(seq=index, section=None, content=para.strip())
            for index, para in enumerate(doc.text.split("\n\n"), start=1)
            if para.strip()
        ]

    # ---------------- 测试用 ----------------
    def clear(self) -> None:
        self._docs.clear()


# 进程内单例（开发期够用；多 worker 部署时需替换为真实存储）
store = InMemoryStore()


DEMO_COURSEWARE = """第一章 极限

1.1 极限的定义
设函数 f(x) 在点 x0 的某个去心邻域内有定义，如果当 x 无限趋近于 x0 时，函数值 f(x) 无限趋近于一个确定的常数 A，则称 A 为函数 f(x) 当 x→x0 时的极限。

1.2 两个重要极限
第一个重要极限：lim(x→0) sin x / x = 1。
第二个重要极限：lim(x→∞) (1 + 1/x)^x = e。

1.3 洛必达法则
对于 0/0 型或 ∞/∞ 型未定式，若分子分母在去心邻域内可导且分母导数不为零，则 lim f(x)/g(x) = lim f'(x)/g'(x)。

1.4 等价无穷小替换
当 x→0 时：sin x ~ x，tan x ~ x，1 - cos x ~ x²/2，ln(1+x) ~ x，e^x - 1 ~ x。

课堂例题
例 1 求 lim(x→0) (sin 3x)/x。解：由等价无穷小 sin 3x ~ 3x，原式 = 3。"""


def boot_demo_data() -> None:
    """开发期灌入一份样例课件，方便前后端联调；接入真实上传后删掉此函数。"""
    if store.list_courseware():
        return
    store.add_courseware(
        1, "高等数学（上）· 第一章 极限", DEMO_COURSEWARE, user_id=1
    )
