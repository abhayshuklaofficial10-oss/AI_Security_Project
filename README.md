# AI Security Project

A backend and agent evaluation framework designed for AI security research, featuring robust connection pooling, fault-tolerant retry policies with exponential backoff and jitter, and configurable LLM pipeline settings.

---

## Identified Bugs, Vulnerabilities & Resolutions

The following security issues, concurrency bugs, and architectural flaws were audited and resolved across the project:

### 1. Critical Security Vulnerability: Exposed Secrets in `.env`
* **Issue**: Active plaintext API keys and database credentials (`GROQ_API_KEY`, `LANGSMITH_API_KEY`, and `DATABASE_URL` with raw passwords) were kept directly in `.env`.
* **Risk**: High risk of credential exposure and API quota abuse if committed or exposed in shared environments.
* **Resolution**:
  * Added `.env.example` containing sanitized placeholder values.
  * Updated `.gitignore` to strictly exclude `.env` and `.env.*` while allowing `.env.example`.

### 2. Concurrency Race Condition in `init_pool` (`app/pool.py`)
* **Issue**:
  ```python
  if _pool is not None:
      return
  _pool = await asyncpg.create_pool(...)
  ```
  In an async server, multiple concurrent tasks starting up simultaneously would all see `_pool is None` before the first pool finished creating. Multiple connection pools were created; the last one overwrote `_pool`, leaking earlier pools and abandoning open database connections.
* **Resolution**: Guarded pool creation with an `asyncio.Lock` to guarantee singleton instantiation.

### 3. Resource Leak on `close_pool` Failure (`app/pool.py`)
* **Issue**:
  ```python
  if _pool is not None:
      await _pool.close()
      _pool = None
  ```
  If `_pool.close()` raised any exception (e.g., timeout or network disconnect during termination), `_pool = None` was never reached, leaving the pool reference in an inconsistent state.
* **Resolution**: Wrapped the closing logic in a `try...finally` block ensuring `_pool = None` is always executed.

### 4. Runtime Crashes on Empty Environment Variables (`app/config.py`)
* **Issue**:
  ```python
  self.cache_ttl: int = int(os.getenv("CACHE_TTL", 3600))
  self.cache_similarity_threshold: float = float(os.getenv("CACHE_SIMILARITY_THRESHOLD", 0.85))
  ```
  If any numeric environment variable was left empty in `.env` (e.g. `CACHE_TTL=`), `os.getenv` returned `""` rather than the default. Calling `int("")` or `float("")` crashed with `ValueError: invalid literal for int() with base 10: ''`. Additionally, passing non-string defaults violated static typing stubs for `os.getenv`.
* **Resolution**: Implemented safe helper parsing functions (`_get_str`, `_get_int`, `_get_float`) that fall back to defaults if the variable is missing, empty, or unparseable.

### 5. Missing `GROQ_API_KEY` in Configuration (`app/config.py`)
* **Issue**: `.env` defined `GROQ_API_KEY`, but `Config` never declared or loaded it, causing Groq-based LLM components to fail to locate credentials.
* **Resolution**: Added `self.groq_api_key: str = _get_str("GROQ_API_KEY", "")` to `Config`.

### 6. Indiscriminate Exception Catching in Retry Loop (`app/retry.py`)
* **Issue**:
  ```python
  except Exception as exc:
  ```
  `with_retry` caught all `Exception` types indiscriminately, causing non-retryable programming bugs (such as `TypeError`, `ValueError`, `KeyError`) or permanent HTTP errors (`400 Bad Request`, `401 Unauthorized`) to retry repeatedly with backoff delays before failing.
* **Resolution**: Added a `retry_exceptions` parameter (defaulting to configurable exception tuples) so non-matching exceptions fail fast immediately.

### 7. Thundering Herd Problem (Missing Jitter in Backoff) (`app/retry.py`)
* **Issue**: Retries backed off deterministically (`wait *= backoff`), synchronizing retry attempts across multiple concurrent workers hitting an overloaded service.
* **Resolution**: Added randomized jitter (`jitter: bool = True`) to scatter retry intervals and prevent synchronized spikes.

### 8. Static Analysis Warning on `raise last_exc` (`app/retry.py`)
* **Issue**: `last_exc = None` was initialized before the loop, and static analyzers flagged `raise last_exc` because `last_exc` was typed as `Exception | None`.
* **Resolution**: Added explicit validation before raising to satisfy static type checkers.

### 9. Missing Dependencies in `pyproject.toml`
* **Issue**: `pyproject.toml` only declared `python-dotenv>=1.2.4`, omitting `fastapi`, `asyncpg`, `uvicorn`, `redis`, `pydantic`, etc., causing `pip install .` or `uv pip install -e .` installations to be broken.
* **Resolution**: Synchronized `pyproject.toml` with the full dependency specification from `requirements.txt`.

### 10. Empty Stubs and Placeholders (`main.py`, `README.md`)
* **Issue**: `main.py` was a boilerplate stub with no server implementation, and `README.md` was empty.
* **Resolution**: Implemented a complete FastAPI application with lifespan management (`init_pool` on startup, `close_pool` on shutdown), health endpoints, and documentation.

---

## Features

- **Centralized Configuration (`app.config`)**: Environment-driven settings with safe fallback defaults and type validation.
- **Async Database Connection Pool (`app.pool`)**: Concurrency-safe initialization using `asyncio.Lock` and guaranteed cleanup for `asyncpg`.
- **Resilient Execution (`app.retry`)**: Configurable exponential backoff with randomized jitter and targeted exception filtering.
- **REST API (`main.py`)**: FastAPI application with lifecycle management for database and caching resources.

---

## Quickstart

### 1. Install Dependencies

Using `uv` (recommended):
```bash
uv sync
```

Or using `pip`:
```bash
pip install -r requirements.txt
```

### 2. Configure Environment

Copy the example environment file and set your keys:
```bash
cp .env.example .env
```

### 3. Run the Application

```bash
uvicorn main:app --reload --port 8000
```
