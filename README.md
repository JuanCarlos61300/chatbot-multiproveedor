# Chatbot multiproveedor con fallback automático

Autor: JuanCarlos61300

Chatbot de terminal en Python con cascada de proveedores **OpenAI → Anthropic Claude → Google Gemini**. Mantiene el historial de la conversación en memoria, responde en streaming y, si un proveedor falla, pasa al siguiente avisando al usuario. Si fallan los tres, responde con un mensaje preconfigurado.

## Estructura
```
├── main.py                     # CLI interactiva (/salir para terminar)
├── providers/
│   ├── openai_provider.py      # API Responses de OpenAI (streaming)
│   ├── anthropic_provider.py   # API Messages de Anthropic (streaming)
│   └── gemini_provider.py      # google-genai (streaming)
├── core/
│   ├── chatbot.py              # Cascada de fallback y avisos
│   └── conversation.py         # Historial en memoria
├── tests/test_chatbot.py       # Pruebas con proveedores simulados
├── requirements.txt
└── .env.example
```

## Puesta en marcha (Python 3.10 o superior)
```bash
python -m venv .venv
source .venv/bin/activate   # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # y rellena tus claves (el .env no se sube a git)
python main.py
```

## Cómo funciona el fallback
1. La pregunta se añade al historial.
2. Se prueba cada proveedor en orden. Si uno lanza una excepción (clave ausente o inválida, límite de uso 429, error del servidor, fallo de conectividad o respuesta vacía), se muestra un aviso con el motivo y se pasa al siguiente.
3. El historial completo se reenvía al nuevo proveedor, así que la conversación continúa sin perder contexto. Una respuesta parcial de un proveedor que falla a mitad no se guarda.
4. Si fallan los tres, se muestra y se guarda `RESPUESTA_PRECONFIGURADA`.

Para ver el fallback en acción, deja vacía `OPENAI_API_KEY` en el `.env`: responderá Claude con un aviso.

## Modelos
Por defecto `gpt-5.4-mini`, `claude-haiku-5-5` y `gemini-flash-latest`. Se pueden cambiar sin tocar el código con `OPENAI_MODEL`, `ANTHROPIC_MODEL` y `GEMINI_MODEL` en el `.env`.

## Pruebas
```bash
python -m unittest discover -s tests -v
```
No necesitan claves ni red: usan proveedores simulados.
