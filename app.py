"""Chat Streamlit para el agente guía de Decision Point."""
from __future__ import annotations

from pathlib import Path

import streamlit as st

import agent

st.set_page_config(page_title="Asistente Decision Point", page_icon="💬")

st.title("Asistente Decision Point")
st.caption("Te guío sobre las soluciones de decisionpoint.ai")

DATA_PATH = Path(__file__).parent / "data" / "solutions.json"
if not DATA_PATH.exists():
    st.error(
        "No se encontró `data/solutions.json`.\n\n"
        "Corre primero en la terminal:\n\n```bash\npython scraper.py\n```"
    )
    st.stop()

with st.sidebar:
    st.header("Catálogo")
    meta = agent.catalog_metadata()
    st.write(f"**Páginas indexadas:** {meta.get('pages', '?')}")
    st.write(f"**Última actualización:** {meta.get('scraped_at', '?')[:10]}")
    if st.button("🔄 Reiniciar conversación"):
        st.session_state.messages = []
        st.rerun()

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if user_input := st.chat_input("Escribe tu pregunta…"):
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        with st.spinner("Pensando…"):
            try:
                reply = agent.chat(st.session_state.messages)
            except Exception as e:
                reply = f"⚠️ Error al consultar el modelo: {e}"
        st.markdown(reply)

    st.session_state.messages.append({"role": "assistant", "content": reply})
