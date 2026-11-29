
import os
from functools import lru_cache

from nemoguardrails import LLMRails, RailsConfig
from nemoguardrails.rails.llm.options import RailStatus

from app.config import Config


# Path to local NeMo Guardrails configuration
GUARDRAILS_CONFIG_PATH = os.getenv(
    "NEMO_GUARDRAILS_CONFIG",
    "config/guardrails"
)


@lru_cache(maxsize=1)
def _load_guardrails() -> LLMRails:
    """Load and cache NeMo Guardrails configuration."""

    rails_config = RailsConfig.from_path(
        GUARDRAILS_CONFIG_PATH
    )

    return LLMRails(rails_config)


async def validate_input(
    config: Config,
    text: str
) -> tuple[bool, str]:
    """Validate user input using NeMo input rails."""

    rails = _load_guardrails()

    result = await rails.check_async([
        {
            "role": "user",
            "content": text
        }
    ])

    if result.status == RailStatus.BLOCKED:
        return False, "Input blocked by safety guardrail."

    return True, ""


async def validate_output(
    config: Config,
    text: str
) -> tuple[bool, str]:
    """Validate agent output using NeMo output rails."""

    rails = _load_guardrails()

    result = await rails.check_async([
        {
            "role": "assistant",
            "content": text
        }
    ])

    if result.status == RailStatus.BLOCKED:
        return False, "Output blocked by safety guardrail."

    return True, ""
