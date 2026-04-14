# DP Agent Solutions

Agente conversacional que guía a usuarios sobre el catálogo de soluciones de [decisionpoint.ai](https://decisionpoint.ai). Stack: Python + Anthropic SDK (Claude Opus 4.6) + Streamlit.

## Estado actual

- ✅ Scraper, agente y UI implementados y **funcionando en local**.
- ✅ Catálogo scrapeado: 70 páginas en `data/solutions.json` (~150 KB).
- ✅ Probado manualmente con `streamlit run app.py` en http://localhost:8501.
- ⏳ **Pendiente: deploy.** Aún no decidido dónde — el usuario dijo "decidir después".

## Arquitectura

```
decisionpoint.ai ──► scraper.py ──► data/solutions.json ──► app.py (Streamlit)
                                                                   │
                                                              agent.py (Claude)
```

- [scraper.py](scraper.py) — one-shot. Lee `sitemap.xml`, parsea sub-sitemaps `page-sitemap.xml` y `ot_portfolio-sitemap.xml`, extrae título/meta/contenido limpio con BeautifulSoup, trunca a 3000 chars/página, descarta páginas <200 chars.
- [agent.py](agent.py) — wrapper de `anthropic.Anthropic`. System prompt fijo + JSON del catálogo cargado vía `lru_cache` y enviado en un único bloque `text` con `cache_control: ephemeral`. Modelo: `claude-opus-4-6`, `max_tokens=1024`. Función pública: `chat(messages: list[dict]) -> str`.
- [app.py](app.py) — Streamlit estándar: `st.session_state.messages`, loop `st.chat_input` → `agent.chat()` → `st.chat_message`. Sidebar muestra metadata del catálogo + botón reset.

## Decisiones de diseño (no revisitar sin razón)

- **Una sola empresa hardcodeada** (decisionpoint.ai). No es genérico configurable por URL.
- **Scrape one-shot, no en vivo, no RAG.** El sitio es chico (~150 KB de JSON); cabe entero en el system prompt y prompt caching lo hace barato. Agregar Chroma/embeddings sería over-engineering.
- **Sin tests automatizados** — testing es manual vía el chat. El usuario lo confirmó.
- **Sin streaming de respuestas** todavía — se puede agregar después si hace falta UX más fluida.
- **Sin auth, sin multi-usuario, sin persistencia de conversaciones.** Cada sesión Streamlit es efímera.

## Setup local

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# .env ya existe con ANTHROPIC_API_KEY (gitignored)
python scraper.py            # solo si data/solutions.json no existe o se quiere refrescar
streamlit run app.py
```

El venv ya está creado en `.venv/`. Para correr sin activar: `.venv/bin/streamlit run app.py`.

## Pendiente: Deploy

El usuario quiere desplegarlo. **No hay decisión sobre dónde todavía** — preguntar antes de empezar. Opciones discutidas en el plan original:

1. **Streamlit Community Cloud** (recomendado por simplicidad): gratis, conectar repo Git, agregar `ANTHROPIC_API_KEY` como secret. Deploy en ~5 min. Requiere subir el proyecto a GitHub primero.
2. **HuggingFace Spaces (Streamlit SDK)**: equivalente, también gratis.
3. **Railway / Render / Fly.io**: requiere `Dockerfile`. Más control, no tiene capa gratis permanente.

**Pasos genéricos para cualquier opción:**
- Asegurarse de que `data/solutions.json` esté commiteado (NO está en `.gitignore` — se commitea para que el deploy no necesite re-scrapear).
- Crear repo Git si no existe (actualmente no es repo: `git init` está pendiente).
- Configurar `ANTHROPIC_API_KEY` como secreto en la plataforma (NUNCA commitear `.env`).

**Antes de empezar el deploy, preguntarle al usuario:**
1. ¿Cuál de las 3 opciones prefieres?
2. ¿Ya tiene cuenta en GitHub? ¿Quiere repo público o privado?
3. ¿Necesita refrescar el catálogo antes de desplegar (re-correr `scraper.py`)?

## Mejoras candidatas (no hacer sin que el usuario las pida)

- Streaming de respuestas con `client.messages.stream()` + `st.write_stream()`.
- Botón "re-scrapear" en la sidebar que dispare `scraper.main()`.
- Eval script con preguntas-tipo (golden-set) para validar respuestas tras cambios al system prompt.
- Multilenguaje explícito en la sidebar (ahora detecta el idioma del usuario automáticamente).

## Notas operativas

- **Prompt caching**: el catálogo (~150 KB) va en `system` con `cache_control: ephemeral`. Verificar que funciona inspeccionando `response.usage.cache_read_input_tokens` — debe ser >0 a partir del segundo turno. TTL por defecto: 5 min.
- **Re-scrapear**: corre `python scraper.py`. Sobreescribe `data/solutions.json`. El `lru_cache` en `agent.py` significa que **hay que reiniciar Streamlit** después de re-scrapear para que el agente vea el catálogo actualizado.
- **Costos esperados**: con Opus 4.6, primer turno ~$0.20–0.30 (scrape inicial cacheado), turnos siguientes ~$0.02–0.05. Si crece mucho el uso, considerar bajar a `claude-sonnet-4-6` (5× más barato, sigue siendo competente para esta tarea).
