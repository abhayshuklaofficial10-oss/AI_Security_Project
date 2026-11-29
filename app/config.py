import os
import socket
from dotenv import load_dotenv

load_dotenv()


def _get_str(key: str, default: str = "") -> str:
    val = os.getenv(key)
    return val if val is not None and val.strip() != "" else default


def _get_int(key: str, default: int) -> int:
    val = os.getenv(key)
    if val is None or val.strip() == "":
        return default
    try:
        return int(val.strip())
    except ValueError:
        return default


def _get_float(key: str, default: float) -> float:
    val = os.getenv(key)
    if val is None or val.strip() == "":
        return default
    try:
        return float(val.strip())
    except ValueError:
        return default


class Config:
    def __init__(self):
        # Local configuration
        self.environment: str = _get_str("ENVIRONMENT", "development")

        # Storage
        self.redis_url: str = _get_str("REDIS_URL", "redis://localhost:6379/0")
        self.database_url: str = _get_str(
            "DATABASE_URL",
            "postgresql://postgres:password@localhost:5432/research_agent",
        )
        self.tensorzero_url: str = _get_str("TENSORZERO_URL", "http://localhost:3000")

        # Auth & Provider Keys
        self.api_key: str = _get_str("API_KEY", "")
        self.groq_api_key: str = _get_str("GROQ_API_KEY", "")

        # LangSmith tracing (Optional)
        self.langsmith_api_key: str = _get_str("LANGSMITH_API_KEY", "")
        self.langchain_project: str = _get_str("LANGCHAIN_PROJECT", "research-agent")
        self.langsmith_dataset: str = _get_str("LANGSMITH_DATASET", "research-agent-reports")

        # Semantic cache
        self.cache_ttl: int = _get_int("CACHE_TTL", 3600)
        self.cache_similarity_threshold: float = _get_float("CACHE_SIMILARITY_THRESHOLD", 0.85)

        # Session memory
        self.session_ttl: int = _get_int("SESSION_TTL", 1800)
        self.session_max_messages: int = _get_int("SESSION_MAX_MESSAGES", 5)
        self.session_content_truncate: int = _get_int("SESSION_CONTENT_TRUNCATE", 500)

        # Long-term memory
        self.ltm_days: int = _get_int("LTM_DAYS", 7)
        self.ltm_threshold: float = _get_float("LTM_THRESHOLD", 0.88)
        self.ltm_diff_threshold: float = _get_float("LTM_DIFF_THRESHOLD", 0.7)
        self.ltm_diff_limit: int = _get_int("LTM_DIFF_LIMIT", 5)
        self.ivfflat_lists: int = _get_int("IVFFLAT_LISTS", 100)

        # Job queue
        self.stream_key: str = _get_str("STREAM_KEY", "research:jobs")
        self.consumer_group: str = _get_str("CONSUMER_GROUP", "workers")
        self.consumer_name: str = _get_str("CONSUMER_NAME", socket.gethostname())
        self.result_ttl: int = _get_int("RESULT_TTL", 3600)

        # Agent tuning
        self.agent_report_truncate: int = _get_int("AGENT_REPORT_TRUNCATE", 3000)
        self.agent_max_iterations: int = _get_int("AGENT_MAX_ITERATIONS", 2)

        # Eval tuning
        self.eval_report_truncate: int = _get_int("EVAL_REPORT_TRUNCATE", 1500)
        self.eval_comment_truncate: int = _get_int("EVAL_COMMENT_TRUNCATE", 300)

        # LLM retry
        self.llm_max_retries: int = _get_int("LLM_MAX_RETRIES", 3)
        self.llm_retry_delay: float = _get_float("LLM_RETRY_DELAY", 1.0)

        # Rate limiting
        self.rate_limit_requests: int = _get_int("RATE_LIMIT_REQUESTS", 10)
        self.rate_limit_window: int = _get_int("RATE_LIMIT_WINDOW", 60)

        # DB connection pool
        self.db_pool_min: int = _get_int("DB_POOL_MIN", 2)
        self.db_pool_max: int = _get_int("DB_POOL_MAX", 10)

        # Configure LangSmith environment if key is present
        self._setup_tracing()

    def _setup_tracing(self) -> None:
        if self.langsmith_api_key:
            os.environ["LANGCHAIN_TRACING_V2"] = "true"
            os.environ["LANGCHAIN_API_KEY"] = self.langsmith_api_key
            os.environ["LANGCHAIN_PROJECT"] = self.langchain_project
            os.environ["LANGCHAIN_ENDPOINT"] = "https://api.smith.langchain.com"


config = Config()
