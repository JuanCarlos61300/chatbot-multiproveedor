"""Pruebas del fallback y del historial con proveedores simulados (sin claves ni red)."""

import contextlib
import io
import unittest

from core.chatbot import RESPUESTA_PRECONFIGURADA, Chatbot, describir_error
from core.conversation import Conversation


class Falso:
    def __init__(self, name, trozos=None, error=None):
        self.name = name
        self.trozos = trozos or []
        self.error = error
        self.recibido = None

    def stream_chat(self, messages):
        self.recibido = messages
        if self.error:
            raise self.error
        yield from self.trozos


class ErrorHTTP(Exception):
    def __init__(self, status_code):
        super().__init__("error simulado")
        self.status_code = status_code


def preguntar(bot, texto):
    with contextlib.redirect_stdout(io.StringIO()) as salida:
        respuesta = bot.ask(texto)
    return respuesta, salida.getvalue()


class PruebasChatbot(unittest.TestCase):
    def test_usa_el_primer_proveedor(self):
        a, b = Falso("A", ["Hola", " mundo"]), Falso("B", ["no"])
        bot = Chatbot([a, b], Conversation("sistema"))
        respuesta, _ = preguntar(bot, "hola")
        self.assertEqual(respuesta, "Hola mundo")
        self.assertIsNone(b.recibido)

    def test_fallback_en_cascada_y_aviso(self):
        a = Falso("A", error=ErrorHTTP(429))
        b = Falso("B", error=ConnectionError("sin red"))
        c = Falso("C", ["desde C"])
        bot = Chatbot([a, b, c])
        respuesta, salida = preguntar(bot, "hola")
        self.assertEqual(respuesta, "desde C")
        self.assertIn("A no ha podido responder", salida)
        self.assertIn("limite de uso", salida)
        self.assertIn("conectividad", salida)
        self.assertIn("Cambiando a C", salida)

    def test_respuesta_vacia_activa_el_fallback(self):
        bot = Chatbot([Falso("A", [""]), Falso("B", ["ok"])])
        respuesta, _ = preguntar(bot, "hola")
        self.assertEqual(respuesta, "ok")

    def test_si_fallan_todos_respuesta_preconfigurada(self):
        bot = Chatbot([Falso("A", error=ErrorHTTP(500)), Falso("B", error=ErrorHTTP(401))])
        respuesta, salida = preguntar(bot, "hola")
        self.assertEqual(respuesta, RESPUESTA_PRECONFIGURADA)
        self.assertIn("todos los proveedores", salida)

    def test_historial_se_mantiene_entre_proveedores(self):
        a = Falso("A", error=ErrorHTTP(503))
        b = Falso("B", ["uno"])
        bot = Chatbot([a, b], Conversation("sistema"))
        preguntar(bot, "primera")
        a.error = None
        a.trozos = ["dos"]
        preguntar(bot, "segunda")
        roles = [m["role"] for m in bot.conversation.messages]
        self.assertEqual(roles, ["developer", "user", "assistant", "user", "assistant"])
        self.assertEqual(len(a.recibido), 4)  # sistema + primera + uno + segunda

    def test_conversacion_devuelve_copia_y_rechaza_vacios(self):
        conv = Conversation("sistema")
        conv.add_user("hola")
        conv.messages.append({"role": "user", "content": "intruso"})
        self.assertEqual(len(conv), 2)
        with self.assertRaises(ValueError):
            conv.add_user("   ")

    def test_describir_error(self):
        self.assertIn("429", describir_error(ErrorHTTP(429)))
        self.assertIn("servidor", describir_error(ErrorHTTP(502)))


if __name__ == "__main__":
    unittest.main()
