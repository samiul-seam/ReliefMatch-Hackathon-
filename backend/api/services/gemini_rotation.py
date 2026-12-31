"""Bounded, process-local Gemini key rotation with transient-failure cooldowns."""

import logging
import threading
import time
from collections.abc import Callable, Mapping
from typing import TypeVar


T = TypeVar("T")
logger = logging.getLogger("reliefmatch.ai")
KEY_ENV_NAMES = tuple(f"AI_API_KEY_{index}" for index in range(1, 6))


class GeminiUnavailable(RuntimeError):
    """No configured Gemini key could complete the current request."""


def read_configured_keys(environ: Mapping[str, str]) -> tuple[str, ...]:
    """Return numbered rotation keys, or the legacy single key when none exist."""
    numbered = tuple(environ.get(name, "").strip() for name in KEY_ENV_NAMES if environ.get(name, "").strip())
    if numbered:
        return numbered if len(numbered) >= 2 else ()
    legacy = environ.get("GEMINI_API_KEY", "").strip()
    return (legacy,) if legacy else ()


def _status_code(error: Exception) -> int | None:
    for value in (
        getattr(error, "code", None),
        getattr(error, "status_code", None),
        getattr(getattr(error, "response", None), "status_code", None),
    ):
        try:
            if value is not None:
                return int(value)
        except (TypeError, ValueError):
            continue
    return None


def _is_retryable(error: Exception) -> bool:
    code = _status_code(error)
    return code in {408, 409, 425, 429, 500, 502, 503, 504} or isinstance(
        error, (TimeoutError, ConnectionError)
    )


def _is_key_rejected(error: Exception) -> bool:
    return _status_code(error) in {401, 403}


class GeminiKeyRotator:
    """Try each eligible key at most once per request and cool failed keys down."""

    def __init__(
        self,
        keys: tuple[str, ...] | list[str],
        *,
        max_attempts: int = 5,
        cooldown_seconds: float = 60,
        retry_base_seconds: float = 0.25,
        retry_max_seconds: float = 2,
        monotonic: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ):
        self._keys = tuple(key for key in keys if key)
        self._max_attempts = max(1, min(int(max_attempts), 5))
        self._cooldown_seconds = max(0.0, float(cooldown_seconds))
        self._retry_base_seconds = max(0.0, float(retry_base_seconds))
        self._retry_max_seconds = max(self._retry_base_seconds, float(retry_max_seconds))
        self._monotonic = monotonic
        self._sleep = sleep
        self._cooldown_until: dict[int, float] = {}
        self._next_index = 0
        self._lock = threading.Lock()

    def _take_key(self, attempted: set[int]) -> tuple[int, str] | None:
        now = self._monotonic()
        with self._lock:
            for offset in range(len(self._keys)):
                index = (self._next_index + offset) % len(self._keys)
                if index in attempted or self._cooldown_until.get(index, 0) > now:
                    continue
                self._next_index = (index + 1) % len(self._keys)
                return index, self._keys[index]
        return None

    @property
    def configured(self) -> bool:
        return bool(self._keys)

    def _cool(self, index: int) -> None:
        with self._lock:
            self._cooldown_until[index] = self._monotonic() + self._cooldown_seconds

    def run(self, operation: Callable[[str], T]) -> T:
        attempted: set[int] = set()
        failures: list[Exception] = []
        limit = min(self._max_attempts, len(self._keys))
        for attempt in range(limit):
            selected = self._take_key(attempted)
            if selected is None:
                break
            index, key = selected
            attempted.add(index)
            if attempt:
                delay = min(self._retry_base_seconds * (2 ** (attempt - 1)), self._retry_max_seconds)
                if delay:
                    self._sleep(delay)
            try:
                return operation(key)
            except Exception as error:
                failures.append(error)
                retryable = _is_retryable(error) or _is_key_rejected(error)
                logger.warning(
                    "Gemini key attempt failed key_slot=%s status=%s retryable=%s error_type=%s",
                    index + 1,
                    _status_code(error),
                    retryable,
                    type(error).__name__,
                )
                if not retryable:
                    raise
                self._cool(index)
        if not failures:
            logger.info("Gemini request skipped because all configured keys are cooling down")
        raise GeminiUnavailable("Gemini is temporarily unavailable; use local/manual search.") from (failures[-1] if failures else None)


_rotator_lock = threading.Lock()
_rotator_keys: tuple[str, ...] = ()
_rotator: GeminiKeyRotator | None = None


def _get_rotator() -> GeminiKeyRotator:
    """Keep cooldown state across calls while allowing Django settings overrides."""
    global _rotator, _rotator_keys
    from django.conf import settings

    keys = tuple(settings.AI_API_KEYS)
    with _rotator_lock:
        if _rotator is None or keys != _rotator_keys:
            _rotator_keys = keys
            _rotator = GeminiKeyRotator(
                keys,
                max_attempts=settings.AI_MAX_ATTEMPTS,
                cooldown_seconds=settings.AI_KEY_COOLDOWN_SECONDS,
                retry_base_seconds=settings.AI_RETRY_BASE_SECONDS,
                retry_max_seconds=settings.AI_RETRY_MAX_SECONDS,
            )
        return _rotator


def generate_content(*, model: str, contents: str, config=None):
    """Call Gemini through the configured key pool without exposing keys to callers."""
    rotator = _get_rotator()
    if not rotator.configured:
        raise GeminiUnavailable("No eligible Gemini API keys are configured.")
    from google import genai

    return rotator.run(
        lambda key: genai.Client(api_key=key).models.generate_content(
            model=model,
            contents=contents,
            config=config,
        )
    )
