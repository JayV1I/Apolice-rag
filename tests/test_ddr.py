"""Carta DDR lida por regra (sem banco e sem Ollama)."""
from datetime import date
from pathlib import Path

from apolice_rag.ddr import ler_cabecalho, ler_carta, nota_padrao, valor_padrao, vigente

PDF = Path(__file__).resolve().parent.parent / "dados" / "ddr" / "carta_ddr_aurora.pdf"


def test_vocabulario_padrao():
    assert valor_padrao("OBRIGATÓRIO") == "Mandatório"
    assert valor_padrao("OBRIGATÓRIA") == "Mandatório"
    assert valor_padrao("OPCIONAL") == "Opcional"
    assert valor_padrao("PROIBIDO") == "Proibido"
    assert valor_padrao("PERMITIDO") == "Permitido"
    assert valor_padrao("N/A") == "Dispensado"
    assert valor_padrao("Não se aplica") == "Dispensado"


def test_marca_grudada_vira_parenteses():
    # o "¹" conta como letra para o \b do regex: a marca tem de sair antes da troca da palavra
    assert valor_padrao("OBRIGATÓRIO¹") == "Mandatório (1)"
    assert valor_padrao("OBRIGATÓRIO*") == "Mandatório (*)"
    assert valor_padrao("*Opcional") == "Opcional (*)"


def test_complemento_da_celula_fica():
    assert valor_padrao("OBRIGATÓRIO (2 iscas)") == "Mandatório (2 iscas)"
    assert valor_padrao("Obrigatório ou 2º rastreador*") == "Mandatório ou 2º rastreador (*)"


def test_nota_com_marca():
    assert nota_padrao("¹ A isca pode ser substituída.") == "(1) A isca pode ser substituída."
    assert nota_padrao("* Escolta desde a origem.") == "(*) Escolta desde a origem."


def test_cabecalho_da_carta():
    cab = ler_cabecalho("CARTA DDR Nº 0042/2026\nSeguradora: Seguradora Horizonte S.A.\n"
                        "Embarcador: Eletrônicos Aurora Ltda.\nVigência: de 01/01/2026 a 31/12/2026.")
    assert cab == {"seguradora": "Seguradora Horizonte S.A.", "numero": "0042/2026",
                   "embarcador": "Eletrônicos Aurora Ltda.", "vigencia_fim": "31/12/2026"}


def test_vigencia():
    assert vigente({"vigencia_fim": "31/12/2026"}, hoje=date(2026, 12, 31))
    assert not vigente({"vigencia_fim": "31/12/2026"}, hoje=date(2027, 1, 1))
    assert vigente({"vigencia_fim": ""}, hoje=date(2030, 1, 1))  # sem data: quem confere decide


def test_carta_ficticia_tabela_limpa():
    carta = ler_carta(str(PDF))
    assert carta["numero"] == "0042/2026" and carta["embarcador"] == "Eletrônicos Aurora Ltda."
    t = carta["tabelas"][0]
    assert t["titulo"] == "Produtos acabados com origem nos centros de distribuição do embarcador"
    assert t["faixas"] == ["Até R$ 100.000,00", "De R$ 100.000,01 até R$ 500.000,00", "Acima de R$ 500.000,00"]
    linhas = {ln["regra"]: ln["valores"] for ln in t["linhas"]}
    assert linhas["Isca eletrônica"] == ["Dispensado", "Mandatório (1)", "Mandatório (2 iscas)"]
    assert linhas["Motorista autônomo"] == ["Permitido", "Proibido", "Proibido"]
    assert t["notas"] == ["(1) A isca pode ser substituída por escolta armada em todo o trajeto.",
                          "(*) Escolta desde a saída da origem até a entrega."]


def test_carta_ficticia_cabecalho_partido_pela_mesclagem():
    t = ler_carta(str(PDF))["tabelas"][1]
    assert t["faixas"] == ["De R$ 0,01 até R$ 300.000,00", "De R$ 300.000,01 até R$ 1.000.000,00",
                           "De R$ 1.000.000,01 até R$ 2.000.000,00"]
    # a linha da carta fica como está, sem encaixar numa lista fixa de medidas
    assert t["linhas"][0] == {"regra": "Pesquisa cadastral de motorista, ajudante e veículo",
                              "valores": ["Mandatório", "Mandatório", "Mandatório"]}
    assert t["notas"] == ["Obs.: nas operações de devolução valem as mesmas regras da operação de ida."]


def test_tabela_que_nao_e_de_regra_fica_de_fora():
    titulos = [t["titulo"] for t in ler_carta(str(PDF))["tabelas"]]
    assert len(titulos) == 2 and not any("Armazenagem" in t for t in titulos)
