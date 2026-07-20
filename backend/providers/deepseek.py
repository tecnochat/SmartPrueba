"""DeepSeek AI provider (uses OpenAI-compatible API)."""

from __future__ import annotations

from providers.openai import OpenAIProvider

DEEPSEEK_BASE_URL: str = "https://api.deepseek.com"
DEEPSEEK_MODEL: str = "deepseek-chat"


class DeepSeekProvider(OpenAIProvider):
    """AI provider for DeepSeek models (OpenAI-compatible API)."""

    def __init__(self, api_key: str) -> None:
        super().__init__(api_key)
        from openai import OpenAI
        self._client = OpenAI(api_key=api_key, base_url=DEEPSEEK_BASE_URL, timeout=60.0)

    @property
    def name(self) -> str:
        return "deepseek"

    def generate_response(self, messages: list[dict], tools: list[dict] | None = None) -> str:
        try:
            kwargs = {"model": DEEPSEEK_MODEL, "messages": messages}
            if tools:
                kwargs["tools"] = tools
            response = self._client.chat.completions.create(**kwargs)
            choice = response.choices[0]
            message = choice.message
            if message.tool_calls:
                return message.model_dump_json()
            return message.content or ""
        except Exception as exc:
            raise RuntimeError(f"DeepSeek API call failed: {exc}") from exc
