"""Gera apólices de seguro de carga FICTÍCIAS em PDF (e uma carta DDR), para testes e demonstração.

Seguradoras, transportadoras, CNPJs, números e valores são inventados.
Cada apólice escreve as mesmas ideias com palavras diferentes, de propósito, para
mostrar onde a busca por palavra-chave falha e a vetorial acerta (e vice-versa).

Uso: python scripts/gerar_apolices_ficticias.py
"""
from pathlib import Path

import pymupdf

SAIDA = Path(__file__).resolve().parent.parent / "dados" / "apolices"

CONDICOES_GERAIS = (
    "Estas condições gerais regem a relação entre a Seguradora e o Segurado e devem ser lidas "
    "em conjunto com as condições especiais e a especificação da apólice. Em caso de divergência, "
    "prevalecem as condições especiais. O Segurado obriga-se a comunicar à Seguradora qualquer "
    "alteração que possa agravar o risco coberto, sob pena de perda do direito à indenização. "
    "As comunicações devem ser feitas por escrito, no prazo estabelecido nesta apólice. "
    "A Seguradora poderá inspecionar os procedimentos de embarque a qualquer tempo, mediante aviso prévio."
)

APOLICES = {
    "apolice_horizonte": {
        "cabecalho": "SEGURADORA HORIZONTE S.A. | Apólice RCF-DC | Documento fictício para testes",
        "paginas": [
            ["ESPECIFICAÇÃO DA APÓLICE",
             "Seguradora: Seguradora Horizonte S.A.",
             "Segurado: Transportes Rota Sul Ltda.",
             "CNPJ do Segurado: 00.111.222/0001-00",
             "Número da Apólice: HZ-2026-000123",
             "Vigência: das 24h de 01/01/2026 às 24h de 01/01/2027.",
             "Ramo: Responsabilidade Civil Facultativa por Desaparecimento de Carga (RCF-DC)."],
            ["CLÁUSULA 3 - RISCOS COBERTOS",
             "3.1 Está coberto o roubo de carga ocorrido durante o transporte rodoviário, inclusive "
             "quando o veículo transportador estiver estacionado em local autorizado.",
             "3.2 Está coberto o furto qualificado da carga, desde que comprovado por boletim de ocorrência.",
             "CLÁUSULA 4 - LIMITES",
             "4.1 Limite Máximo de Garantia (LMG) por veículo: R$ 500.000,00 (quinhentos mil reais).",
             "4.2 Para cargas de eletrônicos, o LMG fica limitado a R$ 250.000,00 por veículo."],
            ["CLÁUSULA 5 - BENS NÃO COMPREENDIDOS NO SEGURO",
             "Não estão cobertos: dinheiro em espécie, joias, obras de arte, armas e munições, "
             "animais vivos e cargas de cigarros.",
             "CLÁUSULA 6 - GERENCIAMENTO DE RISCO",
             "6.1 Para embarques acima de R$ 150.000,00 é obrigatório rastreador com bloqueio remoto.",
             "6.2 Acima de R$ 350.000,00, além do rastreador, é obrigatória escolta armada.",
             "6.3 É proibida a circulação entre 22h00 e 05h00 em rodovias de pista simples."],
            ["CONDIÇÕES GERAIS", CONDICOES_GERAIS, CONDICOES_GERAIS],
        ],
    },
    "apolice_atlantica": {
        "cabecalho": "ATLÂNTICA SEGUROS S.A. | Seguro de Responsabilidade Civil | Documento fictício",
        "paginas": [
            ["QUADRO RESUMO",
             "Emitente: Atlântica Seguros S.A.",
             "Tomador e Segurado: Logística Serra Azul Ltda.",
             "CNPJ: 00.333.444/0001-00",
             "Apólice nº AT-55-0099881",
             "Período de cobertura: 15/03/2026 a 15/03/2027."],
            ["CONDIÇÕES ESPECIAIS - COBERTURA",
             "Item 2. Garante-se a indenização pela subtração da mercadoria mediante grave ameaça "
             "ou violência à pessoa do motorista, durante o percurso.",
             "Item 3. Importância segurada máxima por embarque: R$ 800.000,00 (oitocentos mil reais), "
             "considerada a soma das notas fiscais transportadas no mesmo veículo."],
            ["CONDIÇÕES ESPECIAIS - EXCLUSÕES E OBRIGAÇÕES",
             "Item 7. Ficam excluídos da cobertura: medicamentos controlados, celulares e componentes "
             "eletrônicos, bebidas destiladas e combustíveis.",
             "Item 8. O Segurado deverá manter o veículo monitorado por sistema de rastreamento via "
             "satélite durante toda a viagem e utilizar isca eletrônica na carga em embarques "
             "superiores a R$ 400.000,00.",
             "Item 9. Fica vedado o trânsito no período noturno, das 23h às 06h, salvo em postos de "
             "parada cadastrados."],
            ["CONDIÇÕES GERAIS", CONDICOES_GERAIS, CONDICOES_GERAIS],
            ["CONDIÇÕES GERAIS (continuação)", CONDICOES_GERAIS],
        ],
    },
    "apolice_vale_verde": {
        "cabecalho": "SEGUROS VALE VERDE S.A. | RC Transporte de Cargas | Documento fictício",
        "paginas": [
            ["DADOS DO CONTRATO",
             "Companhia seguradora: Seguros Vale Verde S.A.",
             "Contratante: TransMinas Cargas Ltda., CNPJ 00.555.666/0001-00",
             "Contrato de seguro número VV/2026/4471",
             "Início de vigência em 01/07/2026 e término em 30/06/2027."],
            ["COBERTURAS CONTRATADAS",
             "a) Assalto à mão armada contra o veículo transportador, com perda total ou parcial da carga.",
             "b) Desaparecimento do veículo com a carga durante o trajeto.",
             "Teto de indenização por veículo: R$ 1.200.000,00 (um milhão e duzentos mil reais)."],
            ["CARGAS SEM COBERTURA",
             "Não serão indenizados sinistros envolvendo defensivos agrícolas, pneus, "
             "minério de alto valor, cosméticos e produtos farmacêuticos.",
             "PROCEDIMENTOS OBRIGATÓRIOS",
             "Todo embarque deve ter consulta de motorista aprovada, rastreamento ativo e "
             "comunicação de início de viagem à central de monitoramento. "
             "Valores acima de R$ 600.000,00 exigem duas tecnologias de rastreamento distintas e escolta.",
             "Não é permitido rodar entre 21h e 05h nos estados com índice crítico de ocorrências."],
            ["CONDIÇÕES GERAIS", CONDICOES_GERAIS],
        ],
    },
    "apolice_serra_alta": {
        # gerenciamento de risco em texto corrido, sem tabela, com "OU", regra de autônomo por sublimite
        # e um valor mal digitado de propósito ("1.000,000,00")
        "cabecalho": "SERRA ALTA SEGUROS S.A. | RCF-DC | Documento fictício",
        "paginas": [
            ["ESPECIFICAÇÃO",
             "Seguradora: Serra Alta Seguros S.A.",
             "Segurado: Expresso Campo Largo Ltda., CNPJ 00.777.888/0001-00",
             "Apólice nº SA-2026-7731",
             "Vigência: 01/09/2026 a 01/09/2027."],
            ["CLÁUSULA 7 - GERENCIAMENTO DE RISCO",
             "MERCADORIAS DO GRUPO A (ELETROELETRÔNICOS, MEDICAMENTOS E CIGARROS)\n"
             "- Permitido o uso de motoristas autônomos para embarques abaixo do sublimite.\n"
             "- Proibido o uso de motoristas autônomos para embarques com valor igual ou superior ao sublimite.\n"
             "Até R$ 80.000,00: cadastro e consulta do motorista.\n"
             "De R$ 80.000,01 até R$ 300.000,00: cadastro do motorista e rastreamento com bloqueio.\n"
             "De R$ 300.000,01 até R$ 1.000,000,00: cadastro, rastreamento e isca eletrônica OU escolta armada.\n"
             "Acima de R$ 1.000.000,00: cadastro, rastreamento, isca eletrônica e escolta armada.",
             "DEMAIS MERCADORIAS\n"
             "- Proibido motorista autônomo.\n"
             "Até R$ 200.000,00: cadastro do motorista e rastreamento.\n"
             "Acima de R$ 200.000,00: cadastro, rastreamento e escolta armada."],
            ["CONDIÇÕES GERAIS", CONDICOES_GERAIS],
        ],
    },
}


def gerar(nome: str, dados: dict) -> Path:
    doc = pymupdf.open()
    total = len(dados["paginas"])
    for numero, blocos in enumerate(dados["paginas"], start=1):
        pagina = doc.new_page(width=595, height=842)  # A4
        pagina.insert_text((50, 40), dados["cabecalho"], fontsize=8, fontname="helv")
        texto = "\n\n".join(blocos)
        pagina.insert_textbox(pymupdf.Rect(50, 70, 545, 790), texto, fontsize=10, fontname="helv")
        pagina.insert_text((50, 815), f"Página {numero} de {total} | Documento fictício, sem valor contratual",
                           fontsize=8, fontname="helv")
    SAIDA.mkdir(parents=True, exist_ok=True)
    caminho = SAIDA / f"{nome}.pdf"
    doc.save(caminho)
    doc.close()
    return caminho


SAIDA_DDR = Path(__file__).resolve().parent.parent / "dados" / "ddr"


def _grade(pagina: pymupdf.Page, y: float, larguras: list[float], linhas: list[list[str]], altura: float = 26) -> float:
    """Tabela com grade desenhada (é a grade que o find_tables do PyMuPDF reconhece). Devolve o y do fim."""
    for linha in linhas:
        x = 50
        for largura, texto in zip(larguras, linha):
            caixa = pymupdf.Rect(x, y, x + largura, y + altura)
            pagina.draw_rect(caixa, color=(0, 0, 0), width=0.6)
            pagina.insert_textbox(caixa + (3, 3, -3, -2), texto, fontsize=7.5, fontname="helv")
            x += largura
        y += altura
    return y


def gerar_carta_ddr() -> Path:
    """Carta DDR fictícia com os casos que o leitor de ddr.py trata: marca grudada na palavra ("OBRIGATÓRIO¹"),
    cabeçalho de faixa partido em duas linhas pela mesclagem, notas embaixo da tabela e uma tabela de valores
    que não é de regra (vigilância do armazém), que deve ficar de fora."""
    doc = pymupdf.open()
    cab = "SEGURADORA HORIZONTE S.A. | Condições Particulares | Documento fictício"

    pagina = doc.new_page(width=595, height=842)
    pagina.insert_text((50, 40), cab, fontsize=8, fontname="helv")
    pagina.insert_textbox(pymupdf.Rect(50, 70, 545, 200),
                          "CONDIÇÕES PARTICULARES - CARTA DDR Nº 0042/2026\n\n"
                          "Seguradora: Seguradora Horizonte S.A.\n"
                          "Segurado: Transportes Rota Sul Ltda.\n"
                          "Embarcador: Eletrônicos Aurora Ltda.\n"
                          "Vigência: de 01/01/2026 a 31/12/2026.", fontsize=10, fontname="helv")
    pagina.insert_text((50, 222), "1. Tabela 1: Produtos acabados com origem nos centros de distribuição do embarcador",
                       fontsize=10, fontname="helv")
    y = _grade(pagina, 232, [150, 105, 135, 105], [
        ["Regra", "Até R$ 100.000,00", "De R$ 100.000,01 até R$ 500.000,00", "Acima de R$ 500.000,00"],
        ["Análise de perfil do motorista", "OBRIGATÓRIO", "OBRIGATÓRIO", "OBRIGATÓRIO"],
        ["Rastreamento", "OPCIONAL", "OBRIGATÓRIO", "OBRIGATÓRIO"],
        ["Isca eletrônica", "N/A", "OBRIGATÓRIO¹", "OBRIGATÓRIO (2 iscas)"],
        ["Escolta armada", "N/A", "OPCIONAL", "OBRIGATÓRIO*"],
        ["Motorista autônomo", "PERMITIDO", "PROIBIDO", "PROIBIDO"],
    ])
    pagina.insert_text((50, y + 16), "¹ A isca pode ser substituída por escolta armada em todo o trajeto.",
                       fontsize=8, fontname="helv")
    pagina.insert_text((50, y + 32), "* Escolta desde a saída da origem até a entrega.", fontsize=8, fontname="helv")
    pagina.insert_text((50, y + 64), "As regras desta carta prevalecem sobre as da apólice para as cargas do embarcador.",
                       fontsize=10, fontname="helv")
    pagina.insert_text((50, 815), "Página 1 de 2 | Documento fictício, sem valor contratual", fontsize=8, fontname="helv")

    pagina = doc.new_page(width=595, height=842)
    pagina.insert_text((50, 40), cab, fontsize=8, fontname="helv")
    pagina.insert_text((50, 80), "2. Tabela 2: Importação, com origem em portos e aeroportos", fontsize=10, fontname="helv")
    y = _grade(pagina, 90, [160, 105, 105, 125], [
        ["Itens obrigatórios", "De R$ 0,01", "De R$ 300.000,01", "De R$ 1.000.000,01"],
        ["", "até R$ 300.000,00", "até R$ 1.000.000,00", "até R$ 2.000.000,00"],
        ["Pesquisa cadastral de motorista, ajudante e veículo", "Obrigatório", "Obrigatório", "Obrigatório"],
        ["Monitoramento com trava eletrônica do baú", "Opcional", "Obrigatório", "Obrigatório"],
        ["Segundo rastreador (redundância)", "Opcional", "Opcional", "Obrigatório ou escolta armada"],
    ], altura=32)
    pagina.insert_text((50, y + 16), "Obs.: nas operações de devolução valem as mesmas regras da operação de ida.",
                       fontsize=8, fontname="helv")
    pagina.insert_text((50, y + 60), "3. Armazenagem nos depósitos do segurado", fontsize=10, fontname="helv")
    _grade(pagina, y + 70, [180, 120, 120], [
        ["Item", "Até R$ 200.000,00", "Acima de R$ 200.000,00"],
        ["Vigilante 24 horas", "1 vigilante", "2 vigilantes"],
        ["CFTV", "Sim", "Sim"],
    ])
    pagina.insert_text((50, 815), "Página 2 de 2 | Documento fictício, sem valor contratual", fontsize=8, fontname="helv")

    SAIDA_DDR.mkdir(parents=True, exist_ok=True)
    caminho = SAIDA_DDR / "carta_ddr_aurora.pdf"
    doc.save(caminho)
    doc.close()
    return caminho


if __name__ == "__main__":
    for nome, dados in APOLICES.items():
        print("gerado:", gerar(nome, dados))
    print("gerado:", gerar_carta_ddr())
