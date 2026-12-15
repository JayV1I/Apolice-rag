"""Regras de gerenciamento de risco em texto corrido (sem banco e sem Ollama)."""
from pathlib import Path

from apolice_rag.gerenciamento import corrigir_milhar, ler_grupos, medidas_no_texto, proibe_autonomo
from apolice_rag.pdf_texto import ler_paginas, remover_repetidos

PDF = Path(__file__).resolve().parent.parent / "dados" / "apolices" / "apolice_serra_alta.pdf"


def _grupos():
    return ler_grupos(remover_repetidos(ler_paginas(str(PDF))))


def test_ou_marca_alternativa():
    exige, alternativas = medidas_no_texto("cadastro, rastreamento e isca eletrônica OU escolta armada.")
    assert exige["isca"] and exige["rastreamento"] and not exige["escolta"]
    assert alternativas == ["escolta"]


def test_e_ou_conta_como_exigencia():
    exige, _ = medidas_no_texto("rastreamento e/ou escolta armada")
    assert exige["escolta"]


def test_proibe_autonomo():
    assert proibe_autonomo("Proibido o uso de motoristas autônomos.")
    assert proibe_autonomo("Somente motoristas da frota.")
    assert not proibe_autonomo("Permitido o uso de motoristas autônomos.")


def test_milhar_mal_digitado():
    texto, avisos = corrigir_milhar("Até R$ 15.000,000,00: escolta")
    assert "R$ 15.000.000,00" in texto and len(texto) == len("Até R$ 15.000,000,00: escolta")
    assert avisos


def test_dois_grupos_pelos_titulos():
    grupos, avisos = _grupos()
    assert [g.titulo.split(" (")[0] for g in grupos] == ["MERCADORIAS DO GRUPO A", "DEMAIS MERCADORIAS"]
    assert [f.ate for f in grupos[0].faixas] == [80_000, 300_000, 1_000_000, None]
    assert any("1.000,000,00" in a for a in avisos)  # sem a correção a 3ª faixa viraria outro grupo


def test_escada_e_alternativa():
    m = _grupos()[0][0].matriz()
    assert m["rastreamento"] == ["Dispensado", "Mandatório", "Mandatório", "Mandatório"]
    assert m["isca"] == ["Dispensado", "Dispensado", "Mandatório", "Mandatório"]
    assert m["escolta"] == ["Dispensado", "Dispensado", "Dispensado", "Mandatório"]  # "OU escolta" não exige


def test_autonomo_acima_do_sublimite():
    # a 1ª faixa só pede cadastro (abaixo do sublimite); da 2ª em diante é proibido
    assert _grupos()[0][0].matriz()["autonomo"] == ["Permitido", "Proibido", "Proibido", "Proibido"]


def test_autonomo_proibido_no_grupo_todo():
    assert _grupos()[0][1].matriz()["autonomo"] == ["Proibido", "Proibido"]
