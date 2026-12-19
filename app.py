"""Chat RAG Xperiun - visualização de cada etapa do RAG em Streamlit.

Executar:  .venv\\Scripts\\streamlit run app.py
"""
import hashlib

import anthropic
import openai
import pandas as pd
import streamlit as st

from rag import config
from rag.generation import generate_answer
from rag.ingest import list_doc_files, load_documents, split_documents
from rag.vectorstore import build_vectorstore, get_embedding, search

st.set_page_config(page_title="Chat RAG Xperiun", page_icon="📚", layout="wide")


# ---------------------------------------------------------------- cache
@st.cache_data(show_spinner="Lendo PDFs de docs/...")
def cached_pages(fingerprint: str):
    return load_documents()


@st.cache_data(show_spinner="Gerando chunks...")
def cached_chunks(fingerprint: str, chunk_size: int, chunk_overlap: int):
    return split_documents(cached_pages(fingerprint), chunk_size, chunk_overlap)


@st.cache_resource(show_spinner="Gerando embeddings e indexando no Chroma (em memória)...")
def cached_store(fingerprint: str, chunk_size: int, chunk_overlap: int):
    return build_vectorstore(cached_chunks(fingerprint, chunk_size, chunk_overlap))


def docs_fingerprint() -> str:
    h = hashlib.sha256()
    for p in list_doc_files():
        h.update(p.name.encode())
        h.update(str(p.stat().st_mtime_ns).encode())
    return h.hexdigest()


FP = docs_fingerprint()
ARGS = (FP, config.CHUNK_SIZE, config.CHUNK_OVERLAP)


def get_store():
    if not config.has_openai_key():
        st.error("OPENAI_API_KEY não configurada no .env — necessária para os embeddings.")
        return None
    try:
        store = cached_store(*ARGS)
    except openai.OpenAIError as e:
        st.error(f"Falha ao gerar embeddings na OpenAI: {e}")
        return None
    st.session_state["indexed"] = True
    return store


def render_chunks(results):
    st.markdown(f"**{len(results)} chunks retornados pela busca semântica (K={config.TOP_K})**")
    for rank, (doc, score) in enumerate(results, start=1):
        m = doc.metadata
        with st.expander(
            f"#{rank} · similaridade {score:.4f} · {m['source']} · p.{m['page']} · {m['chunk_id']}",
            expanded=True,
        ):
            st.text(doc.page_content)


# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.title("📚 Chat RAG Xperiun")
    st.caption("Cada aba mostra uma etapa do RAG.")
    st.subheader("Configuração (.env)")
    st.write(f"Docs: `{config.DOCS_DIR.name}/`")
    st.write(f"Chunk: **{config.CHUNK_SIZE}** chars · overlap **{config.CHUNK_OVERLAP}**")
    st.write(f"Embedding: `{config.EMBEDDING_MODEL}`")
    st.write(f"Top K: **{config.TOP_K}**")
    st.write(f"LLM: `{config.CLAUDE_MODEL}` · effort `{config.CLAUDE_EFFORT}`")
    st.subheader("Status")
    st.write(("✅" if config.has_openai_key() else "❌") + " OPENAI_API_KEY")
    st.write(("✅" if config.has_anthropic_key() else "❌") + " ANTHROPIC_API_KEY")
    st.write(("✅" if st.session_state.get("indexed") else "⏳") + " Chroma indexado (memória)")

pages = cached_pages(FP)
chunks = cached_chunks(*ARGS)

tab_docs, tab_chunks, tab_retrieval, tab_chat = st.tabs(
    ["0 · Documentos", "1 · Chunks", "2 · Retrieval (busca semântica)", "3 · Generation (Claude)"]
)

# ---------------------------------------------------------------- 0. documentos
with tab_docs:
    st.header("Documentos carregados de docs/")
    files = list_doc_files()
    if not files:
        st.warning("Nenhum PDF encontrado em docs/.")
    rows = []
    for f in files:
        f_pages = [p for p in pages if p.metadata["source"] == f.name]
        rows.append({
            "arquivo": f.name,
            "páginas": len(f_pages),
            "caracteres": sum(len(p.page_content) for p in f_pages),
            "chunks": sum(1 for c in chunks if c.metadata["source"] == f.name),
        })
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    if files:
        sel = st.selectbox("Ver texto extraído", [f.name for f in files])
        for p in [p for p in pages if p.metadata["source"] == sel]:
            with st.expander(f"Página {p.metadata['page']} · {len(p.page_content)} chars"):
                st.text(p.page_content)

# ---------------------------------------------------------------- 1. chunks
with tab_chunks:
    st.header("Chunks gerados")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total de chunks", len(chunks))
    c2.metric("Documentos", len({c.metadata["source"] for c in chunks}))
    c3.metric("Tamanho médio", f"{(sum(c.metadata['chars'] for c in chunks) / max(len(chunks), 1)):.0f} chars")
    c4.metric("Maior chunk", f"{max((c.metadata['chars'] for c in chunks), default=0)} chars")

    sources = ["Todos"] + sorted({c.metadata["source"] for c in chunks})
    src = st.selectbox("Filtrar por documento", sources)
    filtered = [c for c in chunks if src == "Todos" or c.metadata["source"] == src]

    df = pd.DataFrame([{
        "chunk_id": c.metadata["chunk_id"],
        "arquivo": c.metadata["source"],
        "página": c.metadata["page"],
        "start_index": c.metadata.get("start_index"),
        "chars": c.metadata["chars"],
        "prévia": c.page_content[:120].replace("\n", " ") + "…",
    } for c in filtered])
    event = st.dataframe(
        df, hide_index=True, width="stretch",
        on_select="rerun", selection_mode="single-row", key="chunk_table",
    )

    selected_rows = event.selection.rows if event and event.selection else []
    if selected_rows:
        chunk = filtered[selected_rows[0]]
        st.subheader(f"Detalhe · {chunk.metadata['chunk_id']}")
        st.json(chunk.metadata)
        st.text(chunk.page_content)
        if st.session_state.get("indexed"):
            vec = get_embedding(cached_store(*ARGS), chunk.metadata["chunk_id"])
            if vec:
                st.caption(f"Embedding ({config.EMBEDDING_MODEL}): {len(vec)} dimensões")
                st.code(", ".join(f"{v:.5f}" for v in vec[:12]) + ", …")
    else:
        st.info("Selecione uma linha da tabela para ver o chunk completo.")

    st.divider()
    st.subheader("Embeddings + Chroma")
    if st.session_state.get("indexed"):
        st.success(f"{len(chunks)} chunks indexados no Chroma em memória.")
    elif st.button("Gerar embeddings e indexar no Chroma", type="primary"):
        if get_store():
            st.rerun()

# ---------------------------------------------------------------- 2. retrieval
with tab_retrieval:
    st.header("Augmented · busca semântica (sem IA)")
    st.caption(f"Retorna os {config.TOP_K} chunks mais similares por similaridade de cosseno.")
    with st.form("retrieval_form"):
        query = st.text_input(
            "Pergunta",
            placeholder="Ex.: Qual o índice de reajuste permitido para fornecedores?",
            max_chars=config.MAX_QUESTION_CHARS,
        )
        submitted = st.form_submit_button("Buscar")
    if submitted and query.strip():
        store = get_store()
        if store:
            render_chunks(search(store, query.strip()))

# ---------------------------------------------------------------- 3. generation
with tab_chat:
    st.header("Generation · Chat com Claude")
    st.caption("Para cada pergunta: primeiro os K chunks recuperados, depois a resposta do Claude.")
    history = st.session_state.setdefault("chat", [])

    for turn in history:
        with st.chat_message("user"):
            st.write(turn["question"])
        with st.chat_message("assistant"):
            render_chunks(turn["results"])
            st.markdown("---\n**Resposta:**")
            st.markdown(turn["answer"])
            if turn.get("meta"):
                st.caption(turn["meta"])

    question = st.chat_input(
        "Pergunte algo sobre contratos, preços, fornecedores…",
        max_chars=config.MAX_QUESTION_CHARS,
    )
    if question:
        with st.chat_message("user"):
            st.write(question)
        with st.chat_message("assistant"):
            store = get_store()
            if store:
                results = search(store, question)
                render_chunks(results)
                st.markdown("---\n**Resposta:**")
                if not config.has_anthropic_key():
                    answer, meta = "ANTHROPIC_API_KEY não configurada no .env.", ""
                    st.error(answer)
                else:
                    try:
                        with st.spinner("Claude gerando resposta..."):
                            res = generate_answer(question, results)
                        answer = res.text
                        meta = (f"modelo {res.model} · stop_reason {res.stop_reason} · "
                                f"tokens in {res.input_tokens} / out {res.output_tokens}")
                        st.markdown(answer)
                        st.caption(meta)
                    except anthropic.APIError as e:
                        answer, meta = f"Erro na Claude API: {e}", ""
                        st.error(answer)
                history.append({"question": question, "results": results, "answer": answer, "meta": meta})
