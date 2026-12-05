"""Proveedor Google Gemini usando el SDK google-genai en modo streaming."""

import os
from collections.abc import Iterator

from google import genai
from google.genai import types


class GeminiProvider:
    """Genera respuestas con la API de Google Gemini (streaming)."""

    name = "Google Gemini"

    def __init__(self, model: str | None = None) -> None:
        self.model = model or os.getenv("GEMINI_MODEL", "gemini-flash-latest")
        self._client: genai.Client | None = None

    @property
    def client(self) -> genai.Client:
        # Cliente perezoso: lee GOOGLE_API_KEY (o GEMINI_API_KEY) del entorno
        # en el primer uso, de modo que una clave ausente activa el fallback
        # en vez de romper el arranque de la aplicacion.
        if self._client is None:
            self._client = genai.Client(http_options=types.HttpOptions(timeout=30000))
        return self._client

    def stream_chat(self, messages: list[dict]) -> Iterator[str]:
        """Envia el historial y devuelve la respuesta en trozos.

        Gemini usa roles user y model (assistant se traduce a model) y el
        mensaje de sistema va como system_instruction en GenerateContentConfig.
        Se hace yield de chunk.text para cada chunk con texto.
        """
        system = "\n".join(m["content"] for m in messages if m["role"] in ("developer", "system"))
        contents = [
            types.Content(
                role="model" if m["role"] == "assistant" else "user",
                parts=[types.Part.from_text(text=m["content"])],
            )
            for m in messages
            if m["role"] in ("user", "assistant")
        ]
        config = types.GenerateContentConfig(system_instruction=system) if system else None

        for chunk in self.client.models.generate_content_stream(
            model=self.model,
            contents=contents,
            config=config,
        ):
            if chunk.text:
                yield chunk.text
