# apolice-rag

Extração de dados de apólices de seguro de carga em PDF com **RAG híbrido** (busca por palavra-chave + busca vetorial, fundidas com RRF), **LLM local** via Ollama e um **agente LangGraph** que se autocorrige quando a resposta não confere com o documento.

> Todas as apólices, seguradoras, transportadoras, CNPJs e valores deste repositório são **fictícios**, gerados por `scripts/gerar_apolices_ficticias.py`.

## O problema

Apólices de seguradoras diferentes dizem a mesma coisa com palavras diferentes. Uma escreve "roubo de carga", outra "subtração da mercadoria mediante grave ameaça", outra "assalto à mão armada". Uma busca só por palavra-chave perde as duas últimas. Uma busca só vetorial às vezes perde valores exatos, como "R$ 800.000,00" ou "das 23h às 06h". Este projeto usa as duas e junta os resultados.

## Arquitetura

```
PDF ──> leitura (pymupdf) ──> remove cabeçalho/rodapé repetido ──> chunks por parágrafo (800 chars, sobreposição 150)
                                                                        │
                                                    ┌───────────────────┴───────────────────┐
                                            embeddings (nomic-embed-text)          tsvector 'portuguese'
                                                    │                                       │
                                            pgvector (HNSW, cosseno)               índice GIN (full-text)
                                                    └───────────────┬───────────────────────┘
                                                                    │
pergunta ──> busca vetorial + busca lexical ──> RRF (k=60) ──> top-k trechos ──> LLM (qwen2.5:7b, saída estruturada)
                                                                                         │
                                                                    grounding: o trecho citado existe na página?
```

| Módulo | O que faz |
|---|---|
| `pdf_texto.py` | Lê o PDF por página, remove linhas repetidas em 60%+ das páginas (números de página viram molde), normaliza texto |
| `chunking.py` | Divide por parágrafo, respeitando tamanho máximo e sobreposição |
| `indice.py` | Schema no Postgres (pgvector + tsvector gerado), indexação idempotente por documento |
| `busca.py` | Busca lexical (`ts_rank_cd`), vetorial (`<=>`) e híbrida |
| `fusao.py` | Reciprocal Rank Fusion |
| `extrator.py` | LangChain + `ChatOllama.with_structured_output` (Pydantic) campo a campo |
| `agente.py` | Grafo LangGraph: quando o trecho não confere no PDF, reformula a busca e tenta de novo |
| `grounding.py` | Confere se o trecho citado pelo modelo está mesmo no PDF; corrige a página se o modelo errou |
| `avaliacao.py` | recall@k de cada modo de busca contra um gabarito |
| `mcp_server.py` | Expõe as ferramentas via MCP para qualquer cliente compatível |
| `gerenciamento.py` | Lê por regra (sem LLM) as faixas de gerenciamento de risco escritas em texto corrido e monta a matriz faixa x medida |
| `ddr.py` | Lê por regra (sem LLM) as tabelas de regra da carta DDR do embarcador, com o vocabulário padronizado |

### Por que o grounding

O modelo pode inventar um valor plausível. Cada campo extraído volta com `fonte.confere`: `true` só se o trecho literal (ou 80% das palavras relevantes) aparece na página. Campo sem fonte que confere não deve ser usado sem revisão humana.

### Agente com autocorreção (LangGraph)

`extrair --agente` roda cada campo por um grafo com loop:

```
buscar -> extrair -> verificar --(confere)--> fim
   ^                    |
   +--- reformular <----+  (trecho não confere ou campo vazio, até 3 tentativas)
```

Se o LLM citou um trecho que não existe no PDF, o agente pede uma nova consulta de busca com outros termos e tenta de novo. Cada campo volta com o histórico de tentativas (pergunta usada, valor, se conferiu), para auditoria. As funções de busca, extração e reformulação entram por parâmetro, então o fluxo do grafo é testado sem LLM e sem banco (`tests/test_agente.py`).

### Gerenciamento de risco em texto corrido

Nem toda apólice traz o gerenciamento de risco em tabela. Muitas escrevem uma frase por faixa de valor, e o LLM erra justamente aí: lê "isca OU escolta" como as duas exigidas, ou esquece que a faixa de cima herda o que a de baixo pede. Essa parte é lida por regra, em `gerenciamento.py`:

| Regra | Exemplo no texto | Resultado |
|---|---|---|
| Faixa | linha começando com "Até R$", "De R$ ... até R$" ou "Acima de R$" | uma coluna da matriz |
| Grupo | título em maiúsculas ("DEMAIS MERCADORIAS") ou teto que não cresce | outra matriz |
| Alternativa | "isca eletrônica OU escolta armada" | isca exigida, escolta não |
| Escada | rastreamento pedido a partir da 2ª faixa | Mandatório da 2ª faixa em diante |
| Autônomo no grupo todo | "- Proibido motorista autônomo." antes da 1ª faixa | Proibido em todas as faixas |
| Autônomo acima do sublimite | "Proibido autônomos ... igual ou superior ao sublimite" | Proibido a partir da 1ª faixa com proteção física (rastreamento, isca, escolta ou bloqueador) |
| Valor mal digitado | "R$ 1.000,000,00" | lido como R$ 1.000.000,00, com aviso |

```bash
python -m apolice_rag.cli gerenciamento dados/apolices/apolice_serra_alta.pdf
```

A `apolice_serra_alta.pdf` fictícia traz todos esses casos; `tests/test_gerenciamento.py` confere cada um.

## Como rodar

Pré-requisitos: Docker, Python 3.11+ e [Ollama](https://ollama.com) rodando na máquina.

```bash
ollama pull qwen2.5:7b
ollama pull nomic-embed-text
```

### Opção 1: tudo no Docker

```bash
docker compose up -d db
docker compose run --rm app init
docker compose run --rm app indexar "dados/apolices/*.pdf"
docker compose run --rm app buscar apolice_atlantica "a apólice cobre roubo de carga?" --modo hibrido
docker compose run --rm app extrair apolice_atlantica
docker compose run --rm app extrair apolice_atlantica --agente
docker compose run --rm app avaliar avaliacao/gabarito_busca.json
```

### Opção 2: Python local, banco no Docker

```bash
docker compose up -d db
python -m venv .venv && source .venv/bin/activate   # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
cd src
python -m apolice_rag.cli init
python -m apolice_rag.cli indexar "../dados/apolices/*.pdf"
python -m apolice_rag.cli extrair apolice_horizonte
```

### Carta DDR do embarcador

DDR é a Dispensa do Direito de Regresso: a seguradora do embarcador (o dono da carga) abre mão de cobrar da transportadora o que pagou num sinistro, desde que a transportadora cumpra as regras de gerenciamento de risco da carta. Essas regras valem para as cargas daquele embarcador, por cima das regras da apólice da transportadora, e quase sempre vêm em tabela por faixa de valor.

`ddr.py` lê essas tabelas sem LLM e devolve cada uma como está na carta, com as linhas que a carta escreveu. Encaixar numa lista fixa de medidas perde informação ("Pesquisa cadastral de motorista, ajudante e veículo" não é só "perfil do motorista"). O que muda é o vocabulário:

| Na carta | Resultado |
|---|---|
| OBRIGATÓRIO, OBRIGATÓRIA | Mandatório |
| OPCIONAL / PERMITIDO / PROIBIDO | Opcional / Permitido / Proibido |
| N/A, NÃO SE APLICA, "-" | Dispensado |
| OBRIGATÓRIO¹, OBRIGATÓRIO*, *Opcional | Mandatório (1), Mandatório (*), Opcional (*) |
| OBRIGATÓRIO (2 iscas) | Mandatório (2 iscas): o complemento fica |
| Faixa partida em duas linhas pela célula mesclada | juntada de novo |
| "(1) ...", "* ...", "Obs.: ..." logo abaixo da tabela | notas da tabela |
| Tabela de valores que não é de regra (vigilância do armazém) | fica de fora |

Do cabeçalho saem seguradora, número, embarcador e fim da vigência (carta vencida não vale).

```bash
python -m apolice_rag.cli ddr dados/ddr/carta_ddr_aurora.pdf
```

A `carta_ddr_aurora.pdf` fictícia traz esses casos; `tests/test_ddr.py` confere cada um.

Para regerar os PDFs fictícios: `python scripts/gerar_apolices_ficticias.py`.

### Testes

Os testes unitários não precisam de banco nem de Ollama:

```bash
pytest
```

### Servidor MCP

```json
{
  "mcpServers": {
    "apolice-rag": {
      "command": "python",
      "args": ["-m", "apolice_rag.mcp_server"],
      "cwd": "src"
    }
  }
}
```

Ferramentas: `listar_apolices`, `buscar_trechos`, `extrair_ficha`, `extrair_ficha_com_agente`.

## Comparando os modos de busca

`avaliar` mede, para cada pergunta do gabarito, se o trecho esperado aparece entre os k primeiros resultados, nos três modos. O gabarito foi montado para que cada apólice use vocabulário diferente para o mesmo conceito, então o modo lexical tende a errar os sinônimos e o vetorial tende a errar valores e horários exatos. O híbrido deve ficar igual ou acima dos dois.

Resultado com as 3 apólices fictícias, 15 perguntas, k=5 (`qwen2.5:7b` + `nomic-embed-text`):

| Modo | recall@5 |
|---|---|
| Palavra-chave (full-text) | 66,7% (10/15) |
| Vetorial (pgvector) | 86,7% (13/15) |
| **Híbrido (RRF)** | **93,3% (14/15)** |

A busca por palavra-chave perde os sinônimos ("subtração da mercadoria", "assalto à mão armada"); a vetorial perde valores e horários exatos. Juntas, cobrem o ponto fraco uma da outra.

## Próximos passos

- Reranker (cross-encoder) depois da fusão
- Avaliação da extração (não só da busca) contra uma ficha esperada por apólice
- API HTTP (FastAPI) para upload de PDF

## Licença

MIT
