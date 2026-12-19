# Revisão de vulnerabilidades — 19/12/2026

Branch: `security/vulnerability-review`

## 1. Dependências (pip-audit 2.10.1)

| Pacote | Versão | CVE | Resumo | Correção | Afeta este projeto? |
|---|---|---|---|---|---|
| chromadb | 1.5.9 | CVE-2026-45829 | Execução remota de código sem autenticação via endpoint HTTP `/api/v2/.../collections` com `trust_remote_code` | Nenhuma publicada | **Não**: usamos `EphemeralClient` (in-process), sem servidor HTTP do Chroma |
| chromadb | 1.5.9 | CVE-2026-45833 | Execução de código por usuário autenticado com `UPDATE_COLLECTION` (servidor HTTP) | Nenhuma | **Não**: mesmo motivo |
| chromadb | 1.5.9 | CVE-2026-45831 | `SimpleRBACAuthorizationProvider` não isola tenants | Nenhuma | **Não**: não usamos servidor nem RBAC |
| chromadb | 1.5.9 | CVE-2026-45830 | Falta de autorização entre tenants (servidor) | Nenhuma | **Não**: mesmo motivo |
| orjson | 3.13.0 | CVE-2026-111186, CVE-2026-120506 | Heap overflow em `orjson.dumps()` com listas controladas pelo atacante | Nenhuma | Baixo: só usado internamente pelo chromadb |
| orjson | 3.13.0 | CVE-2026-111189 | Uso após liberação em `orjson.loads()` com `memoryview` liberada | Nenhuma | Baixo: idem |
| orjson | 3.13.0 | CVE-2026-111182 | Colisão de hash de chaves em `orjson.loads()` | Nenhuma | Baixo: idem |

As versões instaladas já são as mais recentes no PyPI. **Ação:** reexecutar `pip-audit` periodicamente e
atualizar quando houver correção. **Nunca** rodar `chroma run` / servidor HTTP do Chroma com estas versões.

## 2. Código e configuração

| # | Achado | Risco | Status |
|---|---|---|---|
| 1 | Streamlit escuta em todas as interfaces por padrão: qualquer pessoa na mesma rede acessa o app (sem login) e gasta os créditos das APIs | Médio | **Corrigido**: `.streamlit/config.toml` com `address = "localhost"` |
| 2 | Telemetria anônima do Chroma ligada por padrão (envia eventos de uso para fora) | Baixo | **Corrigido**: `anonymized_telemetry=False` |
| 3 | Estatísticas de uso do Streamlit ligadas por padrão | Baixo | **Corrigido**: `gatherUsageStats = false` |
| 4 | Pergunta sem limite de tamanho (custo de tokens sem teto) | Baixo | **Corrigido**: `MAX_QUESTION_CHARS` (padrão 1000) |
| 5 | `.gitignore` cobria só `.env` | Baixo | **Corrigido**: também `.env.*` e `.streamlit/secrets.toml` |
| 6 | Chaves de API expostas no chat público de uma reunião gravada | Alto | **Pendente (fora do código)**: revogar as chaves ao final do curso |
| 7 | PDFs marcados "Interno / Confidencial" publicados em repositório público | Info | Material fictício de curso; manter consciente |
| 8 | Prompt injection via conteúdo dos documentos | Baixo | Mitigado: trechos delimitados em `<documentos>` e regra 6 do system prompt; os documentos são internos e controlados |
| 9 | XSS pela resposta do modelo | Baixo | Mitigado: `st.markdown` sem `unsafe_allow_html`; chunks exibidos com `st.text` |

## 3. Verificações sem achados

- Histórico do Git: nenhuma chave (`sk-proj-`, `sk-ant-`) em nenhum commit.
- `.env` não versionado.
- Nenhuma chave hardcoded no código; credenciais lidas apenas do ambiente.
