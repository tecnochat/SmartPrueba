"""AI provider registry and factory with lazy imports.

Provider-specific packages (anthropic, google-genai, etc.) are imported lazily
so the app can start even when some are not installed.
"""

from __future__ import annotations

from providers.base import BaseProvider

# Lazy-import helpers
_providers: dict[str, type[BaseProvider]] = {}


def _try_import(provider_id: str, module_path: str, class_name: str) -> None:
    """Import *class_name* from *module_path* and store it under *provider_id*."""
    try:
        import importlib

        mod = importlib.import_module(module_path)
        cls = getattr(mod, class_name)
        _providers[provider_id] = cls
    except (ImportError, AttributeError):
        pass  # provider not available


# Attempt to register each provider
_try_import("gemini", "providers.gemini", "GeminiProvider")
_try_import("openai", "providers.openai", "OpenAIProvider")
_try_import("claude", "providers.claude", "ClaudeProvider")
_try_import("deepseek", "providers.deepseek", "DeepSeekProvider")


SUPPORTED_PROVIDERS: frozenset[str] = frozenset(_providers.keys())


def get_provider(name: str, api_key: str) -> BaseProvider:
    """Factory: return a provider instance by name.

    Args:
        name: Provider identifier (gemini, openai, claude, deepseek).
        api_key: API key for the provider.

    Returns:
        An instance of the requested provider.

    Raises:
        ValueError: If the provider is unknown or its package is not installed.
    """
    provider_cls = _providers.get(name.lower())

    if provider_cls is None:
        available = ", ".join(sorted(_providers)) if _providers else "(none)"
        raise ValueError(
            f"Provider '{name}' is not available. "
            f"Installed providers: {available}. "
            f"Ensure the required package is installed."
        )

    return provider_cls(api_key=api_key)


__all__: list[str] = [
    "BaseProvider",
    "get_provider",
    "SUPPORTED_PROVIDERS",
]
