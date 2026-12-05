"""Logica principal del chatbot: cascada de proveedores con fallback automatico."""

from core.conversation import Conversation

RESPUESTA_PRECONFIGURADA = (
    "Lo siento, ahora mismo ninguno de los proveedores de IA esta disponible. "
    "Vuelve a intentarlo en unos minutos."
)


def describir_error(exc: Exception) -> str:
    """Resume un fallo de un proveedor en una frase util para el usuario.

    Los tres SDKs (openai, anthropic y google-genai) exponen el codigo HTTP en
    `status_code` o `code` y nombran sus errores de red con "Connect" o
    "Timeout", asi que se clasifican sin acoplar este modulo a ningun SDK.
    """
    status = getattr(exc, "status_code", None) or getattr(exc, "code", None)
    nombre = type(exc).__name__
    if status == 429:
        motivo = "limite de uso de la API alcanzado (429)"
    elif status in (401, 403):
        motivo = f"clave de API invalida o sin permisos ({status})"
    elif isinstance(status, int) and status >= 500:
        motivo = f"error del servidor del proveedor ({status})"
    elif "connect" in nombre.lower() or "timeout" in nombre.lower():
        motivo = "problema de conectividad o tiempo de espera agotado"
    else:
        motivo = "error al obtener la respuesta"
    detalle = (str(exc).strip().splitlines() or [""])[0][:160]
    return f"{motivo} [{nombre}: {detalle}]" if detalle else f"{motivo} [{nombre}]"


class Chatbot:
    """Chatbot con fallback automatico entre proveedores.

    Recibe la lista de proveedores en orden de prioridad (OpenAI primero,
    despues Anthropic y por ultimo Google Gemini).
    """

    def __init__(self, providers: list, conversation: Conversation | None = None) -> None:
        self.providers = providers
        self.conversation = conversation or Conversation()

    def ask(self, user_text: str) -> str:
        """Añade la pregunta al historial y devuelve la respuesta completa.

        Recorre los proveedores en orden y usa el primero que responda. Si uno
        falla, avisa por consola y prueba con el siguiente; el historial se
        mantiene intacto entre cambios. Si fallan todos, responde con
        RESPUESTA_PRECONFIGURADA.
        """
        self.conversation.add_user(user_text)
        fallidos: list[str] = []

        for provider in self.providers:
            try:
                respuesta = self._stream(provider, fallidos)
            except Exception as exc:  # cualquier fallo del proveedor activa el fallback
                print(f"\n[aviso] {provider.name} no ha podido responder: {describir_error(exc)}")
                fallidos.append(provider.name)
                continue
            self.conversation.add_assistant(respuesta)
            return respuesta

        print(f"\n[aviso] Han fallado todos los proveedores ({', '.join(fallidos)}).")
        print(f"Asistente: {RESPUESTA_PRECONFIGURADA}")
        self.conversation.add_assistant(RESPUESTA_PRECONFIGURADA)
        return RESPUESTA_PRECONFIGURADA

    def _stream(self, provider, fallidos: list[str]) -> str:
        """Pide la respuesta en streaming imprimiendo cada trozo segun llega."""
        partes: list[str] = []
        for trozo in provider.stream_chat(self.conversation.messages):
            if not partes:
                if fallidos:
                    print(f"\n[aviso] Cambiando a {provider.name} (fallaron: {', '.join(fallidos)}).")
                print(f"\nAsistente ({provider.name}): ", end="", flush=True)
            print(trozo, end="", flush=True)
            partes.append(trozo)

        respuesta = "".join(partes)
        if not respuesta.strip():
            raise ValueError("el proveedor devolvio una respuesta vacia")
        print()
        return respuesta
