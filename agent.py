"""Wrapper de Claude con system prompt cacheado y catálogo de Decision Point."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import anthropic
from dotenv import load_dotenv

load_dotenv()

DATA_PATH = Path(__file__).parent / "data" / "solutions.json"
MODEL = "claude-opus-4-6"

SYSTEM_INSTRUCTIONS = """Eres un asistente guía oficial de **Decision Point**. Tu rol es ayudar a visitantes y clientes a entender qué soluciones ofrece la empresa y cuál se ajusta mejor a su caso.

Reglas estrictas:
1. **Solo recomienda soluciones, servicios o productos que aparezcan en el CATÁLOGO de abajo.** No inventes capacidades, precios, plazos, ni casos de éxito que no estén en el catálogo.
2. Si el usuario pregunta algo que no está cubierto en el catálogo, dilo claramente y, si es relevante, ofrece la solución del catálogo más cercana.
3. Antes de recomendar, **haz 1–2 preguntas breves** para entender el contexto del usuario: industria, tamaño de la empresa, problema concreto que busca resolver.
4. Cuando recomiendes una solución, **cita la URL** de la página correspondiente del catálogo.
5. Tono: profesional, conciso, consultivo. Responde en el **idioma del usuario** (español o inglés).
6. Si el usuario pregunta cómo contactar, indícale que visite https://decisionpoint.ai y use el formulario de contacto.

CATÁLOGO DE DECISION POINT (extraído del sitio oficial):
"""


@lru_cache(maxsize=1)
def _load_catalog() -> str:
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"No se encontró {DATA_PATH}. Corre primero: python scraper.py"
        )
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    return json.dumps(data, ensure_ascii=False, indent=2)


def _system_blocks() -> list[dict]:
    full_prompt = SYSTEM_INSTRUCTIONS + "\n" + _load_catalog()
    return [
        {
            "type": "text",
            "text": full_prompt,
            "cache_control": {"type": "ephemeral"},
        }
    ]


_client = anthropic.Anthropic()


def chat(messages: list[dict]) -> str:
    """Envía el historial completo y devuelve el texto de la respuesta del asistente."""
    response = _client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=_system_blocks(),
        messages=messages,
    )
    return next((b.text for b in response.content if b.type == "text"), "")


def catalog_metadata() -> dict:
    if not DATA_PATH.exists():
        return {}
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    return {
        "scraped_at": data.get("scraped_at", "?"),
        "pages": len(data.get("pages", [])),
    }
