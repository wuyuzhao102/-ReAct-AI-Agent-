"""运行期配置：全部来自环境变量 / .env 文件。

约定见 docs/03-开发环境与接口约定.md：
密钥类配置一律不写进代码，也不提交仓库。
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """服务配置。字段名会自动匹配同名大写环境变量（llm_api_key ← LLM_API_KEY）。"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # ---------- 服务 ----------
    app_name: str = "课程学习助手 · 智能体服务"
    app_version: str = "0.1.0"
    app_env: str = "dev"
    log_level: str = "INFO"

    # ---------- 大模型 ----------
    llm_api_key: str = ""
    llm_base_url: str = "https://api.deepseek.com/v1"
    llm_model: str = "deepseek-chat"
    # 单次调用大模型的超时（秒）；超过即降级到规则引擎
    llm_timeout_seconds: float = 30.0
    llm_temperature: float = 0.2
    llm_max_tokens: int = 2048

    # ---------- 业务层只读索引 ----------
    # Java 业务层地址；首次对话时从 /api/internal/agent/courseware-index 拉取已解析段落
    backend_base_url: str = "http://localhost:8080"
    # 非本机部署时与 Java 端一起配置 INTERNAL_API_TOKEN
    internal_api_token: str = ""
    backend_sync_timeout_seconds: float = 3.0

    # ---------- ReAct 循环 ----------
    max_react_steps: int = 8
    # 单次对话的总超时（秒），到点带着已有轨迹中止。
    # 实测（DeepSeek，5 次）平均约 5.2s、最大约 7.4s，默认取 30s 留出波动余量
    agent_timeout_seconds: int = 30

    # ---------- 课件检索 ----------
    # 课件文本不超过该字数时，检索工具直接返回全文，避免小课件只靠少量关键词命中
    small_courseware_max_chars: int = 8000
    # 检索结果放进上下文的总字数上限（含多个相关段落 / 全文）
    search_max_context_chars: int = 12000

    # ---------- 课件文件 ----------
    # 课件原文件存放根目录；与 Java 服务的 app.upload.root 指向同一目录
    upload_root: str = "uploads"

    @property
    def llm_configured(self) -> bool:
        """是否已配置真实可用的 API Key（用于健康检查，不暴露密钥本身）。"""
        key = self.llm_api_key.strip()
        return bool(key) and not key.startswith("sk-your-key")


@lru_cache
def get_settings() -> Settings:
    """单例配置；测试里可用 get_settings.cache_clear() 重置。"""
    return Settings()
