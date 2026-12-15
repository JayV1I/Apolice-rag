"""Carta DDR (condições particulares do embarcador) lida por regra, sem LLM.

A DDR é um documento à parte da apólice: seguradora e embarcador combinam regras de gerenciamento de risco
próprias para as cargas daquele embarcador. Elas valem por cima das regras da apólice e costumam vir em tabela:

    Regra              | Até R$ 100.000,00 | De R$ 100.000,01 até R$ 500.000,00 | Acima de R$ 500.000,00
    Rastreamento       | OPCIONAL          | OBRIGATÓRIO                        | OBRIGATÓRIO
    Isca eletrônica    | N/A               | OBRIGATÓRIO¹                       | OBRIGATÓRIO (2 iscas)
    Motorista autônomo | PERMITIDO         | PROIBIDO                           | PROIBIDO

Cada tabela sai como está na carta, com as linhas que a carta escreveu. Encaixar numa lista fixa de medidas
perde informação: "Pesquisa cadastral de motorista, ajudante e veículo" não é só "perfil do motorista", e
"Monitoramento + trava eletrônica do baú" não é só "rastreamento". O que muda é o vocabulário das células:

- OBRIGATÓRIO / OBRIGATÓRIA -> Mandatório; OPCIONAL -> Opcional; PERMITIDO -> Permitido; PROIBIDO -> Proibido;
  N/A, NÃO SE APLICA, "-" -> Dispensado. O que vem depois da palavra ("(2 iscas)", "ou 2º rastreador") fica;
- marca de nota grudada no fim ("OBRIGATÓRIO*", "OBRIGATÓRIO¹") ou no começo ("*Opcional") vira "(*)" / "(1)";
- cabeçalho de faixa que a célula mesclada partiu em várias linhas é juntado de novo; quando a mesclagem deixa
  colunas vazias, as colunas com dado são casadas, na ordem, com as colunas com faixa;
- notas logo embaixo da tabela ("(1) ...", "* ...", "Obs.: ...") ficam com a tabela;
- tabela de valores que não é de regra (vigilância do armazém: "1 vigilante", "CFTV: Sim") fica de fora.

Do cabeçalho da carta saem seguradora, número, embarcador e o fim da vigência: DDR vencida não vale.
"""
from __future__ import annotations

import re
from datetime import date

import pymupdf

# célula que fala de faixa de valor: "Até R$ 100.000,00", "De US$ 520 mil", "Acima de R$ 1 milhão"
FAIXA = re.compile(r"(?i)(?:R\$|US\$|U\$|USD)\s*\d|\bat[ée]\b.*\d|acima de|superior a")
# palavras de regra, contadas no texto original da célula
TERMO_REGRA = re.compile(r"(?i)obrigat|mandat|opcional|dispensad|proibid|permitid")
VOCABULARIO = [
    (r"(?i)^obrigat[óo]ri[oa]s?\b", "Mandatório"),
    (r"(?i)^mandat[óo]ri[oa]s?\b", "Mandatório"),
    (r"(?i)^opcional\b", "Opcional"),
    (r"(?i)^dispensad[oa]s?\b", "Dispensado"),
    (r"(?i)^proibid[oa]s?\b", "Proibido"),
    (r"(?i)^permitid[oa]s?\b", "Permitido"),
    (r"(?i)^(?:n[ãa]o se aplica|n/?a|-|—)$", "Dispensado"),
]
SOBRESCRITO = dict(zip("¹²³⁴⁵⁶⁷⁸⁹", "123456789"))
INICIO_NOTA = re.compile(r"(?i)^(\*{1,5}|\(\d\)|[¹²³⁴⁵⁶⁷⁸⁹]|\d\s*[-–)]|obs)")
MARCADOR = re.compile(r"^[●•➤▪*¹²³⁴⁵⁶⁷⁸⁹]|^\(\d\)")


def _limpa(texto: str | None) -> str:
    return re.sub(r"\s+", " ", (texto or "").replace(" ", " ")).strip()


def _marca(texto: str) -> str:
    """'Mandatório*' -> 'Mandatório (*)'; 'Mandatório¹' -> 'Mandatório (1)'."""
    m = re.fullmatch(r"(.*?[^\s*])\s*(\*{1,5}|[¹²³⁴⁵⁶⁷⁸⁹])", texto)
    if not m:
        return texto
    return f"{m.group(1)} ({SOBRESCRITO.get(m.group(2), m.group(2))})"


def valor_padrao(celula: str | None) -> str:
    """Célula da carta no vocabulário padrão (ver o docstring do módulo)."""
    texto = _limpa(celula)
    if not texto:
        return ""
    antes = ""
    m = re.match(r"^(\*{1,5})\s*(.+)$", texto)
    if m:
        antes, texto = m.group(1), m.group(2)
    # a marca sai antes da troca: "¹" conta como letra para o \b, e "OBRIGATÓRIO¹" não casaria com a palavra
    texto = _marca(texto)
    for padrao, novo in VOCABULARIO:
        if re.match(padrao, texto):
            texto = re.sub(padrao, novo, texto, count=1)
            break
    return f"{texto} ({antes})" if antes else texto


def nota_padrao(linha: str) -> str:
    """'¹ A isca pode ...' -> '(1) A isca pode ...'; '* Escolta ...' -> '(*) Escolta ...'."""
    texto = _limpa(linha)
    m = re.match(r"^(\*{1,5}|[¹²³⁴⁵⁶⁷⁸⁹])\s*(.+)$", texto)
    if m:
        return f"({SOBRESCRITO.get(m.group(1), m.group(1))}) {m.group(2)}"
    return texto


def _paragrafos(pagina: pymupdf.Page) -> list[tuple[float, float, str]]:
    """Linhas da página juntadas em parágrafos: (topo, base, texto).

    Parágrafo novo quando muda o tamanho da letra, quando a distância para a linha de cima passa de 12 pt ou
    quando a linha abre com marcador ("•", "*", "(1)").
    """
    linhas = []
    for bloco in pagina.get_text("dict").get("blocks") or []:
        if bloco.get("type") != 0:
            continue
        for ln in bloco.get("lines") or []:
            spans = [s for s in ln.get("spans") or [] if (s.get("text") or "").strip()]
            if spans:
                texto = _limpa("".join(s["text"] for s in ln["spans"]))
                linhas.append((ln["bbox"][1], ln["bbox"][3], texto, max(s["size"] for s in spans)))
    saida: list[list] = []
    anterior = None
    for topo, base, texto, tamanho in sorted(linhas):
        novo = (anterior is None or abs(tamanho - anterior[3]) > 0.5 or topo - anterior[1] > 12
                or MARCADOR.match(texto))
        if novo:
            saida.append([topo, base, texto])
        else:
            saida[-1][1], saida[-1][2] = base, saida[-1][2] + " " + texto
        anterior = (topo, base, texto, tamanho)
    return [(a, b, _limpa(c)) for a, b, c in saida]


def _titulo(texto: str) -> str:
    """'b) Tabela 2: Importação' -> 'Importação'."""
    texto = re.sub(r"^(?:[a-z]\)|\d+(?:\.\d+)*\.?)\s*", "", _limpa(texto))
    return re.sub(r"(?i)^tabela\s*\d+\s*:?\s*", "", texto).strip(" :-")


def _tabela_de_regra(linhas: list[list[str]]) -> bool:
    """Pelo menos 2/3 das linhas têm palavra de regra (Obrigatório, Opcional, Proibido...)."""
    com_termo = sum(1 for ln in linhas if any(TERMO_REGRA.search(c) for c in ln[1:]))
    return com_termo * 3 >= len(linhas) * 2


def ler_tabelas(caminho_pdf: str) -> list[dict]:
    """Tabelas de regra por faixa de valor da carta: título, faixas, linhas (regra + valores), notas e página."""
    saida = []
    with pymupdf.open(caminho_pdf) as doc:
        for numero, pagina in enumerate(doc, start=1):
            tabelas = pagina.find_tables().tables
            if not tabelas:
                continue
            paragrafos = _paragrafos(pagina)
            for tabela in tabelas:
                linhas = [[_limpa(c) for c in ln] for ln in tabela.extract()]
                # 1ª linha com pelo menos duas faixas de valor é o cabeçalho
                i_cab = next((i for i, ln in enumerate(linhas)
                              if sum(bool(FAIXA.search(c)) for c in ln[1:]) >= 2), None)
                if i_cab is None:
                    continue
                cabecalho, i = list(linhas[i_cab]), i_cab + 1
                # faixa partida em várias linhas pela mesclagem; linha com palavra de regra é dado, não cabeçalho
                while i < len(linhas) and not linhas[i][0] and not any(TERMO_REGRA.search(c) for c in linhas[i]):
                    resto = linhas[i] + [""] * (len(cabecalho) - len(linhas[i]))
                    cabecalho = [(a + " " + b).strip() for a, b in zip(cabecalho, resto)]
                    i += 1
                dados = [ln for ln in linhas[i:] if ln and ln[0]]
                if len(dados) < 2 or not _tabela_de_regra(dados):
                    continue
                col_faixa = [j for j in range(1, len(cabecalho)) if cabecalho[j]]
                col_dado = [j for j in range(1, len(cabecalho)) if any(j < len(ln) and ln[j] for ln in dados)]
                if len(col_faixa) != len(col_dado):
                    continue  # mesclagem que não dá para casar: melhor não ler do que ler trocado
                topo, base = tabela.bbox[1], tabela.bbox[3]
                if i_cab > 0 and sum(bool(c) for c in linhas[0]) == 1:
                    titulo = linhas[0][0] or next(c for c in linhas[0] if c)  # título mesclado na própria grade
                else:
                    acima = [p for p in paragrafos if p[1] <= topo + 1 and len(p[2]) < 220]
                    titulo = acima[-1][2] if acima else ""
                notas = []
                for p_topo, _, texto in paragrafos:
                    if p_topo < base - 1:
                        continue
                    if INICIO_NOTA.match(texto):
                        notas.append(nota_padrao(texto))
                    else:
                        break  # a 1ª linha que não é nota encerra as notas da tabela
                saida.append({
                    "titulo": _titulo(titulo),
                    "faixas": [cabecalho[j] for j in col_faixa],
                    "linhas": [{"regra": ln[0], "valores": [valor_padrao(ln[j] if j < len(ln) else "")
                                                            for j in col_dado]} for ln in dados],
                    "notas": notas,
                    "pagina": numero,
                })
    return saida


def ler_cabecalho(texto: str) -> dict:
    """Seguradora, número da carta, embarcador e fim da vigência, pelos rótulos do começo da carta."""
    inicio = texto[:6000].replace(" ", " ")

    def rotulo(*padroes: str) -> str:
        for padrao in padroes:
            m = re.search(padrao, inicio)
            if m:
                return _limpa(m.group(1)).rstrip(";,")  # o ponto fica: "S.A.", "Ltda."
        return ""

    vigencia = re.search(r"(?i)vig[êe]ncia[^\n]{0,60}?(?:a|at[ée])\s+(\d{2}/\d{2}/\d{4})", inicio)
    return {
        "seguradora": rotulo(r"(?i)seguradora\s*:\s*([^\n]{3,80})"),
        "numero": rotulo(r"(?i)carta\s*(?:DDR|-?transporte)\s*n[º°o]\.?\s*([\w./-]+)", r"(?i)\bDDR\s*n[º°o]\.?\s*([\w./-]+)"),
        "embarcador": rotulo(r"(?i)embarcador\s*:\s*([^\n]{3,80})", r"(?i)segurado\s*:\s*([^\n]{3,80})"),
        "vigencia_fim": vigencia.group(1) if vigencia else "",
    }


def vigente(carta: dict, hoje: date | None = None) -> bool:
    """Sem data de fim conta como vigente; data inválida também (quem confere a carta corrige)."""
    m = re.fullmatch(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*", carta.get("vigencia_fim") or "")
    if not m:
        return True
    try:
        fim = date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    except ValueError:
        return True
    return fim >= (hoje or date.today())


def ler_carta(caminho_pdf: str) -> dict:
    """Cabeçalho + tabelas de regra da carta DDR."""
    with pymupdf.open(caminho_pdf) as doc:
        texto = "\n".join(pagina.get_text() for pagina in doc)
    carta = ler_cabecalho(texto)
    carta["tabelas"] = ler_tabelas(caminho_pdf)
    carta["vigente"] = vigente(carta)
    return carta
