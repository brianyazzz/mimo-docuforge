"""Xiaomi MiMo API client with token tracking."""
from __future__ import annotations
import time
import json
import logging
from typing import Any, Optional
from dataclasses import dataclass

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

from .config import MiMoConfig

logger = logging.getLogger(__name__)


@dataclass
class TokenTracker:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    requests: int = 0

    def add(self, prompt: int, completion: int):
        self.prompt_tokens += prompt
        self.completion_tokens += completion
        self.total_tokens += prompt + completion
        self.requests += 1

    def summary(self) -> dict:
        return {"prompt": self.prompt_tokens, "completion": self.completion_tokens,
                "total": self.total_tokens, "requests": self.requests}


class MiMoClient:
    def __init__(self, config: MiMoConfig):
        self.config = config
        self.usage = TokenTracker()
        self._last_req = 0.0
        self._interval = 60.0 / max(config.requests_per_minute, 1)
        if OpenAI is None:
            raise ImportError("openai package required")
        self._client = OpenAI(api_key=config.api_key, base_url=config.base_url)

    def _throttle(self):
        elapsed = time.time() - self._last_req
        if elapsed < self._interval:
            time.sleep(self._interval - elapsed)
        self._last_req = time.time()

    def generate(self, system: str, user: str, max_tokens: Optional[int] = None,
                 temperature: Optional[float] = None, json_mode: bool = False) -> str:
        self._throttle()
        kwargs: dict[str, Any] = {
            "model": self.config.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": temperature or self.config.temperature,
            "max_tokens": max_tokens or self.config.max_tokens,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        for attempt in range(3):
            try:
                resp = self._client.chat.completions.create(**kwargs)
                content = resp.choices[0].message.content or ""
                if resp.usage:
                    self.usage.add(resp.usage.prompt_tokens, resp.usage.completion_tokens)
                return content
            except Exception as e:
                logger.warning(f"API attempt {attempt+1} failed: {e}")
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
        return ""

    def generate_json(self, system: str, user: str) -> dict:
        raw = self.generate(system, user, json_mode=True)
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            start, end = raw.find("{"), raw.rfind("}") + 1
            if start >= 0 and end > start:
                return json.loads(raw[start:end])
            return {"error": "invalid_json", "raw": raw[:500]}
