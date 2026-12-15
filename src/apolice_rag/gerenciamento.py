"""Regras de gerenciamento de risco escritas em texto corrido, lidas por regra (sem LLM).

Muitas apólices não trazem tabela de gerenciamento de risco: cada faixa de valor é uma frase.

    MERCADORIAS DO GRUPO A
    - Proibido o uso de autônomos para embarques com valor igual ou superior ao sublimite.
    Até R$ 80.000,00: cadastro e consulta do motorista.
    De R$ 80.000,01 até R$ 300.000,00: cadastro e rastreamento.
    Acima de R$ 300.000,00: cadastro, rastreamento e isca eletrônica OU escolta armada.

Este módulo transforma isso numa matriz faixa x medida ("Mandatório" / "Dispensado"):

- **Faixas:** cada linha que começa com "Até R$", "De R$ ... até R$" ou "Acima de R$" abre uma faixa.
  Um título em maiúsculas ("MERCADORIAS DO GRUPO A", "DEMAIS MERCADORIAS") ou um teto que não cresce abre
  outro grupo.
- **"X OU Y":** Y é alternativa a X e não é exigida. O mesmo vale para "em substituição", "dispensado" e
  "opcional".
- **Escada:** a medida é exigida a partir da primeira faixa que pede por ela. A faixa de cima nunca exige
  menos que a de baixo, mesmo que o texto repita só o que mudou.
- **Autônomo:** o texto entre o título do grupo e a 1ª faixa vale para o grupo todo. "Proibido autônomo"
  proíbe em todas as faixas. "Proibido acima do sublimite" proíbe a partir da 1ª faixa que já exige
  alguma proteção física (rastreamento, isca, escolta ou bloqueador), já que a faixa só com cadastro é a
  de baixo do sublimite.
- **Valor mal digitado:** "R$ 1.000,000,00" (vírgula no lugar do ponto do milhar) é lido como
  R$ 1.000.000,00, com aviso. Sem a correção seria R$ 1 mil, e a faixa cairia num grupo novo.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .pdf_texto import normalizar

MEDIDAS = {
    "cadastro": r"cadastro|consulta|perfil",
    "rastreamento": r"rastreamento|rastreador|monitoramento",
    "isca": r"\biscas?\b|localizador",
    "escolta": r"escolta",
    "bloqueador": r"bloqueador|imobilizador|bloqueio",
}
FISICAS = ("rastreamento", "isca", "escolta", "bloqueador")
ALTERNATIVA = re.compile(r"\bou\b|substitu|dispens|opcional|isent")

DINHEIRO = r"(\d{1,3}(?:\.\d{3})*,\d{2})"
# "15.000,000,00": a vírgula no lugar do ponto do milhar
MILHAR_ERRADO = re.compile(r"(\d{1,3}(?:\.\d{3})*),(\d{3}),(\d{2})(?!\d)")
INICIO_FAIXA = re.compile(
    r"^\s*[-•]?\s*(?:de\s+r\$\s*[\d.,]+\s+)?(?P<tipo>at[eé]|acima\s+de|superior(?:es)?\s+a)\s+r\$\s*" + DINHEIRO,
    re.I | re.M,
)
TITULO_GRUPO = re.compile(r"^(?:MERCADORIAS?\b|GRUPO\s+[A-Z]\b|DEMAIS\s+MERCADORIAS\b|EXCLUSIVAMENTE\b)")


@dataclass
class Faixa:
    ate: float | None  # None = última faixa, sem teto ("acima de")
    texto: str
    medidas: dict[str, bool]
    alternativas: list[str]
    proibido_autonomo: bool
    pagina: int


@dataclass
class Grupo:
    titulo: str
    pagina: int
    regras_gerais: list[str] = field(default_factory=list)
    faixas: list[Faixa] = field(default_factory=list)
    fim: int = field(default=0, repr=False)  # onde a última faixa termina no texto

    def matriz(self) -> dict[str, list[str]]:
        """Medida -> ["Dispensado" | "Mandatório"] por faixa, na regra da escada.
        A linha "autonomo" diz "Permitido" ou "Proibido", também em escada."""
        linhas = {}
        for chave in [*MEDIDAS, "autonomo"]:
            exige = [f.proibido_autonomo if chave == "autonomo" else f.medidas[chave] for f in self.faixas]
            primeira = next((n for n, e in enumerate(exige) if e), None)
            sim, nao = ("Proibido", "Permitido") if chave == "autonomo" else ("Mandatório", "Dispensado")
            linhas[chave] = [sim if primeira is not None and n >= primeira else nao for n in range(len(exige))]
        return linhas


def valor(texto: str) -> float:
    return float(texto.replace(".", "").replace(",", "."))


def corrigir_milhar(texto: str) -> tuple[str, list[str]]:
    """'1.000,000,00' -> '1.000.000,00' (mesmo tamanho, as posições no texto não mudam). Devolve o texto e os avisos."""
    avisos = []

    def troca(m: re.Match) -> str:
        certo = f"{m.group(1)}.{m.group(2)},{m.group(3)}"
        avisos.append(f"valor mal digitado na apólice: '{m.group(0)}' lido como R$ {certo}")
        return certo

    return MILHAR_ERRADO.sub(troca, texto), avisos


def medidas_no_texto(corpo: str) -> tuple[dict[str, bool], list[str]]:
    """Quais medidas a frase exige e quais aparecem só como alternativa ('X OU Y')."""
    b = normalizar(corpo).replace("e/ou", "e")
    todas = "|".join(MEDIDAS.values())
    exige, alternativas = {}, []
    for chave, rx in MEDIDAS.items():
        exige[chave] = False
        achou = False
        for m in re.finditer(rx, b):
            achou = True
            antes = b[: m.start()]
            anteriores = list(re.finditer(todas, antes))
            # o que está entre a medida anterior e esta, dentro da mesma frase
            trecho = antes[anteriores[-1].end():] if anteriores else antes[-80:]
            trecho = re.split(r"[;:]|\.\s", trecho)[-1]
            if not ALTERNATIVA.search(trecho):
                exige[chave] = True
                break
        if achou and not exige[chave]:
            alternativas.append(chave)
    return exige, alternativas


def proibe_autonomo(texto: str) -> bool:
    b = normalizar(texto)
    if re.search(r"(?:proibid\w*|nao\s+(?:sera\s+)?permitid\w*)\s+(?:o\s+uso\s+de\s+)?(?:motoristas?\s+)?autonomos?", b):
        return True
    # exigir frota ou agregado é o mesmo que proibir autônomo
    return bool(re.search(r"(?:somente|apenas|obrigat\w*)\s+motoristas?\s+(?:da\s+)?(?:frota|funcionarios?)", b))


def _depende_do_sublimite(regra: str) -> bool:
    b = normalizar(regra)
    return bool(re.search(r"(?:superior|acima|maior)[^.]{0,40}sublimite", b))


def ler_grupos(paginas: list[str]) -> tuple[list[Grupo], list[str]]:
    """Grupos de faixas escritos em texto corrido, mais os avisos de leitura."""
    texto, inicio, avisos = "", [], []
    for p in paginas:
        corrigido, av = corrigir_milhar(p)
        avisos += [f"p. {len(inicio) + 1}: {a}" for a in av]
        inicio.append(len(texto))
        texto += corrigido + "\n"

    def pagina(pos: int) -> int:
        return max(n for n, ini in enumerate(inicio) if ini <= pos) + 1

    titulos = [(m.start(), m.end(), m.group(0).strip()) for m in re.finditer(r"(?m)^.+$", texto)
               if TITULO_GRUPO.match(m.group(0).strip()) and m.group(0).strip() == m.group(0).strip().upper()]
    faixas = list(INICIO_FAIXA.finditer(texto))
    grupos: list[Grupo] = []
    for n, m in enumerate(faixas):
        fim = faixas[n + 1].start() if n + 1 < len(faixas) else len(texto)
        titulo_meio = next((t for t in titulos if m.end() <= t[0] < fim), None)
        if titulo_meio:
            fim = titulo_meio[0]
        corpo = texto[m.end(): fim]
        corpo = re.split(r"(?m)^\s*$|^[A-ZÁÉÍÓÚÇÃÕ ]{12,}$", corpo)[0]  # para no parágrafo ou na cláusula seguinte
        exige, alternativas = medidas_no_texto(corpo)
        if not any(exige.values()) and not alternativas:
            continue  # faixa de LMG, franquia etc., não de gerenciamento de risco
        ate = None if not m.group("tipo").lower().startswith("at") else valor(m.group(2))
        faixa = Faixa(ate, re.sub(r"\s+", " ", m.group(0) + corpo).strip(" -•"), exige, alternativas,
                      proibe_autonomo(corpo), pagina(m.start()))

        titulo_antes = [t for t in titulos if t[1] <= m.start()]
        ultimo = grupos[-1] if grupos else None
        novo_titulo = titulo_antes and (ultimo is None or titulo_antes[-1][0] >= ultimo.fim)
        teto_nao_cresce = ultimo and ultimo.faixas and (
            ultimo.faixas[-1].ate is None or (ate is not None and ate <= ultimo.faixas[-1].ate))
        if ultimo is None or novo_titulo or teto_nao_cresce:
            if novo_titulo:
                t_ini, t_fim, t_txt = titulo_antes[-1]
                preambulo = texto[t_fim: m.start()]
            else:
                t_ini, t_txt, preambulo = m.start(), "Gerenciamento de risco", ""
            regras = [re.sub(r"\s+", " ", r).strip(" .-•") + "."
                      for r in re.split(r"(?m)^\s*[-•]\s+", preambulo) if r.strip(" .-•\n")]
            ultimo = Grupo(t_txt, pagina(t_ini), regras)
            grupos.append(ultimo)
        ultimo.faixas.append(faixa)
        ultimo.fim = fim

    for g in grupos:
        _aplicar_regras_gerais(g)
    return grupos, avisos


def _aplicar_regras_gerais(grupo: Grupo) -> None:
    """Regras do preâmbulo do grupo sobre autônomo."""
    regras = [r for r in grupo.regras_gerais if "autonomo" in normalizar(r)]
    if any(proibe_autonomo(r) and not _depende_do_sublimite(r) for r in regras):
        desde = 0
    elif any(proibe_autonomo(r) and _depende_do_sublimite(r) for r in regras):
        desde = next((n for n, f in enumerate(grupo.faixas) if any(f.medidas[k] for k in FISICAS)), None)
    else:
        return
    if desde is None:
        return
    for f in grupo.faixas[desde:]:
        f.proibido_autonomo = True


def resumo(paginas: list[str]) -> dict:
    """Saída em JSON para a linha de comando."""
    grupos, avisos = ler_grupos(paginas)
    return {
        "grupos": [
            {
                "titulo": g.titulo,
                "pagina": g.pagina,
                "regras_gerais": g.regras_gerais,
                "faixas": [{"ate": f.ate, "pagina": f.pagina, "texto": f.texto, "alternativas": f.alternativas}
                           for f in g.faixas],
                "matriz": g.matriz(),
            }
            for g in grupos
        ],
        "avisos": avisos,
    }
