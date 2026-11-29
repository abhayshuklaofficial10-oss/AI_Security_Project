
import os
import socket
from dotenv import load_dotenv

load_dotenv()

class Config:
    def __init__(self):

        # Local configuration
        self.environment: str = os.getenv("ENVIRONMENT", "development")

        # Storage
        self.redis_url: str = os.getenv(
            "REDIS_URL", "redis://localhost:6379/0"
        )
        self.database_url: str = os.getenv(
            "DATABASE_URL", "postgresql://postgres:password@localhost:5432/research_agent"
        )
        self.tensorzero_url: str = os.getenv(
            "TENSORZERO_URL", "http://localhost:3000"
        )

        # Auth
        self.api_key: str = os.getenv("API_KEY", "")

        # LangSmith tracing (Optional)
        self.langsmith_api_key: str = os.getenv("LANGSMITH_API_KEY", "")
        self.langchain_project: str = os.getenv(
            "LANGCHAIN_PROJECT", "research-agent"
        )
        self.langsmith_dataset: str = os.getenv(
            "LANGSMITH_DATASET", "research-agent-reports"
        )

        # Semantic cache
        self.cache_ttl: int = int(os.getenv("CACHE_TTL", 3600))
        self.cache_similarity_threshold: float = float(
            os.getenv("CACHE_SIMILARITY_THRESHOLD", 0.85)
        )

        # Session memory
        self.session_ttl: int = int(os.getenv("SESSION_TTL", 1800))
        self.session_max_messages: int = int(
            os.getenv("SESSION_MAX_MESSAGES", 5)
        )
        self.session_content_truncate: int = int(
            os.getenv("SESSION_CONTENT_TRUNCATE", 500)
        )

        # Long-term memory
        self.ltm_days: int = int(os.getenv("LTM_DAYS", 7))
        self.ltm_threshold: float = float(os.getenv("LTM_THRESHOLD", 0.88))
        self.ltm_diff_threshold: float = float(
            os.getenv("LTM_DIFF_THRESHOLD", 0.7)
        )
        self.ltm_diff_limit: int = int(os.getenv("LTM_DIFF_LIMIT", 5))
        self.ivfflat_lists: int = int(os.getenv("IVFFLAT_LISTS", 100))

        # Job queue
        self.stream_key: str = os.getenv("STREAM_KEY", "research:jobs")
        self.consumer_group: str = os.getenv("CONSUMER_GROUP", "workers")
        self.consumer_name: str = os.getenv(
            "CONSUMER_NAME", socket.gethostname()
        )
        self.result_ttl: int = int(os.getenv("RESULT_TTL", 3600))

        # Agent tuning
        self.agent_report_truncate: int = int(
            os.getenv("AGENT_REPORT_TRUNCATE", 3000)
        )
        self.agent_max_iterations: int = int(
            os.getenv("AGENT_MAX_ITERATIONS", 2)
        )

        # Eval tuning
        self.eval_report_truncate: int = int(
            os.getenv("EVAL_REPORT_TRUNCATE", 1500)
        )
        self.eval_comment_truncate: int = int(
            os.getenv("EVAL_COMMENT_TRUNCATE", 300)
        )

        # LLM retry
        self.llm_max_retries: int = int(os.getenv("LLM_MAX_RETRIES", 3))
        self.llm_retry_delay: float = float(
            os.getenv("LLM_RETRY_DELAY", 1.0)
        )

        # Rate limiting
        self.rate_limit_requests: int = int(
            os.getenv("RATE_LIMIT_REQUESTS", 10)
        )
        self.rate_limit_window: int = int(
            os.getenv("RATE_LIMIT_WINDOW", 60)
        )

        # DB connection pool
        self.db_pool_min: int = int(os.getenv("DB_POOL_MIN", 2))
        self.db_pool_max: int = int(os.getenv("DB_POOL_MAX", 10))

        # LangSmith environment configuration
        if self.langsmith_api_key:
            os.environ["LANGCHAIN_TRACING_V2"] = "true"
            os.environ["LANGCHAIN_API_KEY"] = self.langsmith_api_key
            os.environ["LANGCHAIN_PROJECT"] = self.langchain_project
            os.environ["LANGCHAIN_ENDPOINT"] = (
                "https://api.smith.langchain.com"
            )

config = Config()