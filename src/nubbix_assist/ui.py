"""EXTRA CREDIT: interfaz Streamlit con citas navegables; reutiliza el RAG existente."""

import json
from pathlib import Path
import sys

# EXTRA CREDIT: permite ejecutar este archivo con `python -m streamlit run`.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st
from openai import APIError

from src.nubbix_assist.service import answer_question


def ask(question, strategy):
    """Consulta el índice existente; no ingesta ni modifica las métricas publicadas."""
    return answer_question(question, strategy).response


def render_response(response):
    """Muestra el JSON ya obtenido y convierte sus citas en enlaces internos."""
    # EXTRA CREDIT: las citas de la respuesta llevan al chunk mostrado debajo.
    answer = response["system_answer"]
    for chunk in response["chunks_related"]:
        chunk_id = chunk["chunk_id"]
        answer = answer.replace(f"[{chunk_id}]", f"[{chunk_id}](#chunk-{chunk_id})")
    st.markdown(answer)
    for chunk in response["chunks_related"]:
        st.subheader(Path(chunk["source"]).name, anchor=f"chunk-{chunk['chunk_id']}")
        st.caption(f"Chunk: {chunk['chunk_id']} · Score RRF: {chunk['score']:.5f}")
        st.text(chunk["content"])
        # EXTRA CREDIT: solo permite abrir documentos dentro del corpus local.
        source = (PROJECT_ROOT / chunk["source"]).resolve()
        corpus = (PROJECT_ROOT / "data/corpus").resolve()
        if source.is_relative_to(corpus) and source.is_file():
            with st.expander(f"Ver documento completo: {source.name}"):
                st.text(source.read_text(encoding="utf-8-sig"))
    with st.expander("Ver respuesta JSON"):
        st.json(response)
    st.download_button("Descargar respuesta JSON", json.dumps(response, ensure_ascii=False, indent=2),
                       file_name="nubbix_response.json", mime="application/json")


def main():
    """Controla formulario y estado de sesión; solo Consultar ejecuta el servicio."""
    st.set_page_config(page_title="Nubbix Assist", page_icon="📚")
    st.title("Nubbix Assist")
    st.caption("Consultá la documentación de HR, IT y Finance y navegá las fuentes citadas.")
    # EXTRA CREDIT: el formulario evita llamadas API al cambiar opciones o abrir fuentes.
    with st.form("question_form"):
        question = st.text_input("Tu pregunta", placeholder="¿Cuántos días tengo por matrimonio?")
        strategy = st.selectbox("Estrategia de chunking", ["sections", "fixed_tokens"])
        submitted = st.form_submit_button("Consultar")
    if submitted:
        st.session_state.pop("response", None)
        if not question.strip():
            st.warning("Escribí una pregunta para consultar.")
        else:
            try:
                with st.spinner("Buscando documentación…"):
                    st.session_state.response = ask(question.strip(), strategy)
            except APIError as error:
                st.error(f"No se pudo consultar OpenAI (estado {getattr(error, 'status_code', None)}). Revisá conexión, clave y saldo.")
            except (ValueError, OSError, KeyError):
                st.error("No se pudo completar la consulta. Revisá la configuración y creá los índices con los comandos del README.")
    if "response" in st.session_state:
        render_response(st.session_state.response)


if __name__ == "__main__":
    main()
