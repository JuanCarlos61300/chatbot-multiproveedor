"""Proveedor OpenAI usando la API Responses en modo streaming."""

import os
from collections.abc import Iterator

from openai import OpenAI


class OpenAIProvider:
    """Genera respuestas con la API Responses de OpenAI (streaming)."""

    name = "OpenAI"

    def __init__(self, model: str | None = None) -> None:
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-5.4-mini")
        self._client: OpenAI | None = None

    @property
    def client(self) -> OpenAI:
        # Cliente perezoso: lee OPENAI_API_KEY del entorno en el primer uso.
        # Si la clave falta, la excepcion salta al pedir la respuesta y la
        # captura la logica de fallback (en lugar de romper el arranque).
        if self._client is None:
            self._client = OpenAI(timeout=30.0, max_retries=1)
        return self._client

    def stream_chat(self, messages: list[dict]) -> Iterator[str]:
        """Envia el historial completo y va devolviendo la respuesta en trozos.

        Usa client.responses.create con stream=True y el historial en `input`
        (roles developer, user y assistant), y hace yield del texto de cada
        evento response.output_text.delta.
        """
        stream = self.client.responses.create(
            model=self.model,
            input=messages,
            stream=True,
            store=False,
        )
        for event in stream:
            if event.type == "response.output_text.delta":
                yield event.delta
            elif event.type == "response.failed":
                error = getattr(event.response, "error", None)
                raise RuntimeError(getattr(error, "message", None) or "la respuesta fallo")
            elif event.type == "error":
                raise RuntimeError(getattr(event, "message", None) or "error en el streaming")
