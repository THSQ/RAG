# RAG — Chat interno da Xperiun

Chat baseado em RAG (Retrieval-Augmented Generation) sobre os documentos da empresa fictícia Xperiun, com uma interface em Streamlit que mostra cada etapa do pipeline.

| Etapa | O que faz | Tecnologia |
|---|---|---|
| Documentos | Lê os PDFs de `docs/` | LangChain `PyPDFLoader` |
| Chunks | Divide em trechos de 350 caracteres com overlap de 40 | `RecursiveCharacterTextSplitter` |
| Embeddings | Converte cada chunk em vetor | OpenAI `text-embedding-3-small` |
| Retrieval | Busca os K=3 chunks mais similares à pergunta | Chroma (em memória) |
| Generation | Responde com base apenas nos chunks recuperados | Claude API (`claude-opus-5-5`) |

## Como rodar

Requer Python 3.11+ e [uv](https://docs.astral.sh/uv/).

```bash
uv venv .venv --python 3.13
uv pip install --python .venv -r requirements.txt
cp .env.example .env   # preencha OPENAI_API_KEY e ANTHROPIC_API_KEY
.venv/Scripts/streamlit run app.py   # Linux/macOS: .venv/bin/streamlit run app.py
```

## Estrutura

```
app.py              # interface Streamlit (uma aba por etapa)
rag/config.py       # leitura do .env
rag/ingest.py       # carregamento dos PDFs e chunking
rag/vectorstore.py  # embeddings + Chroma + busca semântica
rag/generation.py   # system prompt e chamada à Claude API
docs/               # documentos usados no RAG (fonte da verdade)
contexto/           # contexto institucional da Xperiun
PRD.md / SPEC.md    # requisitos do projeto
```
