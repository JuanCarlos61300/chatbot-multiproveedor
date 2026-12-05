"""Proveedor Anthropic (Claude) usando el SDK oficial en modo streaming."""

import os
from collections.abc import Iterator

from anthropic import Anthropic


class AnthropicProvider:
    """Genera respuestas con la API Messages de Anthropic (streaming)."""

    name = "Anthropic Claude"

    def __init__(self, model: str | None = None, max_tokens: int = 1024) -> None:
        self.model = model or os.getenv("ANTHROPIC_MODEL", "claude-haiku-5-5")
        self.max_tokens = max_tokens
        self._client: Anthropic | None = None

    @property
    def client(self) -> Anthropic:
        # Cliente perezoso: lee ANTHROPIC_API_KEY del entorno en el primer uso,
        # de modo que una clave ausente activa el fallback en vez de romper
        # el arranque de la aplicacion.
        if self._client is None:
            self._client = Anthropic(timeout=30.0, max_retries=1)
        return self._client

    def stream_chat(self, messages: list[dict]) -> Iterator[str]:
        """Envia el historial y devuelve la respuesta en trozos.

        Anthropic separa el mensaje de sistema (parametro system) de los
        mensajes de conversacion (solo roles user y assistant) y exige
        max_tokens. Se hace yield de cada texto de stream.text_stream.
        """
        system = "\n".join(m["content"] for m in messages if m["role"] in ("developer", "system"))
        conversation = [
            {"role": m["role"], "content": m["content"]}
            for m in messages
            if m["role"] in ("user", "assistant")
        ]

        params = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "messages": conversation,
        }
        if system:
            params["system"] = system

        with self.client.messages.stream(**params) as stream:
            for text in stream.text_stream:
                yield text
