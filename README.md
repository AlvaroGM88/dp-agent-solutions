# DP Agent Solutions — Asistente guía de Decision Point

Agente conversacional que conoce el catálogo de soluciones de [decisionpoint.ai](https://decisionpoint.ai) y guía a usuarios sobre cuál les conviene. Construido con Python + Anthropic SDK (Claude Opus 4.6) + Streamlit.

## Arquitectura

```
decisionpoint.ai ──► scraper.py ──► data/solutions.json ──► app.py (Streamlit + Claude)
```

- **`scraper.py`**: scrapea el sitio una vez (sitemaps `page-sitemap.xml` y `ot_portfolio-sitemap.xml`) y guarda el catálogo en `data/solutions.json`.
- **`agent.py`**: wrapper de Claude con system prompt cacheado (carga el catálogo en cada llamada usando prompt caching).
- **`app.py`**: chat web con Streamlit.

## Setup local

```bash
# 1. Crear entorno virtual
python3 -m venv .venv
source .venv/bin/activate

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Configurar API key
cp .env.example .env
# Edita .env y pega tu ANTHROPIC_API_KEY

# 4. Scrapear el sitio (una sola vez)
python scraper.py

# 5. Levantar el chat
streamlit run app.py
```

Abre http://localhost:8501.

## Cómo testear

Pruebas manuales sugeridas en el chat:

- **Saludo**: `Hola` → debe presentarse como agente de Decision Point.
- **Catálogo**: `¿Qué soluciones ofrecen?` → lista solo lo que está en el catálogo.
- **Caso de uso**: `Trabajo en retail, ¿qué me sirve?` → debe hacer preguntas o recomendar con URL.
- **Off-topic**: `¿Cómo está el clima?` → debe rechazar amablemente.
- **Fuera de catálogo**: `¿Tienen un CRM?` → debe admitir si no aparece, no inventar.

Si alguna respuesta inventa información, ajusta `SYSTEM_INSTRUCTIONS` en `agent.py` para reforzar el grounding.

## Re-scrapear

Cuando el sitio cambie, vuelve a correr:

```bash
python scraper.py
```

Esto sobrescribe `data/solutions.json`.

## Deploy

El proyecto está listo para deploy en plataformas que soporten Streamlit:

- **Streamlit Community Cloud** (gratis): conecta el repo, agrega `ANTHROPIC_API_KEY` en Secrets, deploy en minutos.
- **HF Spaces (Streamlit SDK)**: equivalente, también gratis.
- **Railway / Render**: contenedor Docker (requiere `Dockerfile` adicional).

Asegúrate de commitear `data/solutions.json` para que el agente arranque sin necesidad de re-scrapear en producción.

## Estructura

```
DP_Agent_Solutions/
├── .env.example
├── .gitignore
├── README.md
├── requirements.txt
├── scraper.py            # scrape one-shot
├── agent.py              # wrapper Claude + prompt caching
├── app.py                # Streamlit chat UI
└── data/
    └── solutions.json    # generado por scraper.py
```
