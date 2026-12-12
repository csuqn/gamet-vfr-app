"""
7.4.2 — GAMET que ainda não entrou em vigor (pedido do Duarte a 12-dez-2026).

Às 08:52 a página do IPMA já tem o GAMET das 09–15Z (o IPMA emite cada GAMET
cerca de 1 h antes do início — AIP GEN 3.5) e a app avisava "FORA DO PERÍODO
DE VALIDADE". Até 2 h antes do início passa a mostrar uma nota informativa
("Ainda não está em vigor — entra às 0900Z"); mais cedo, ou depois de expirar,
o aviso fica como estava. Só texto: decisões iguais.
"""
from datetime import datetime, timedelta, timezone

import pytest

from conftest import build_gamet

G = build_gamet("SECN I SIG CLD:N OF N4000 LCA BKN 003-006/010HFT AGL",
                validity="120900/121500")
INI = datetime(2026, 12, 12, 9, tzinfo=timezone.utc)


def _r(eng, agora):
    return eng.analisar_gamet(G, "manual", agora=agora)


def test_captura_0852(eng):
    r = _r(eng, datetime(2026, 12, 12, 8, 52, tzinfo=timezone.utc))
    assert r["faixa_exp"] == "ENTRA ÀS 09Z"
    textos = [m for _, m in r["avisos"]]
    assert not any("FORA DO PERÍODO" in m for m in textos)
    nota = [(t, m) for t, m in r["avisos"] if "Ainda não está em vigor" in m]
    assert len(nota) == 1
    tipo, md = nota[0]
    assert tipo == "info"
    assert "entra às 0900Z" in md and "daqui a 8 min" in md
    assert "até lá vale o GAMET anterior" in md
    assert eng.aviso_visivel(tipo, md) and eng.etiqueta_aviso(tipo, md) == "informativo"
    assert eng.titulo_aviso(md) == "Ainda não está em vigor"


@pytest.mark.parametrize("antes,falta", [
    (timedelta(seconds=30), "1 min"),
    (timedelta(minutes=59, seconds=30), "1h00m"),
    (timedelta(hours=2), "2h00m"),
])
def test_dentro_das_2h(eng, antes, falta):
    r = _r(eng, INI - antes)
    assert r["faixa_exp"] == "ENTRA ÀS 09Z"
    md = next(m for _, m in r["avisos"] if "Ainda não está em vigor" in m)
    assert f"daqui a {falta}" in md


@pytest.mark.parametrize("agora,exp", [
    (INI - timedelta(hours=2, minutes=1), "AINDA NÃO"),     # demasiado cedo
    (INI + timedelta(hours=6, minutes=1), "EXPIRADO"),      # já acabou
    (INI + timedelta(hours=7), "EXPIRADO"),
])
def test_fora_da_janela_continua_o_aviso(eng, agora, exp):
    r = _r(eng, agora)
    assert r["faixa_exp"] == exp
    assert any(t == "aviso" and "FORA DO PERÍODO" in m for t, m in r["avisos"])
    assert not any("Ainda não está em vigor" in m for _, m in r["avisos"])


def test_em_vigor_sem_nota(eng):
    r = _r(eng, INI + timedelta(minutes=1))
    assert r["activo"]
    assert not any("Ainda não está em vigor" in m or "FORA DO PERÍODO" in m
                   for _, m in r["avisos"])


def test_decisoes_iguais(eng):
    antes = _r(eng, INI - timedelta(minutes=8))
    depois = _r(eng, INI + timedelta(minutes=8))
    assert [(g["decision"], g["reasons"]) for g in antes["regioes"]] == \
           [(g["decision"], g["reasons"]) for g in depois["regioes"]]
    assert not antes["activo"]          # o painel mostra o pior do período


def test_redaccao_para_comparar_com_motores_anteriores(eng):
    import conftest
    r = _r(eng, datetime(2026, 12, 12, 8, 52, tzinfo=timezone.utc))
    antigo = conftest.avisos_redaccao_742(r["avisos"])
    assert ("aviso", "⏱️ Válido: 12/0900Z – 12/1500Z — ⚠️ **FORA DO PERÍODO DE VALIDADE**: "
                     "os dados podem estar desactualizados.") in antigo
    assert not any("Ainda não está em vigor" in m for _, m in antigo)


def test_faixa(eng):
    r = _r(eng, datetime(2026, 12, 12, 8, 52, tzinfo=timezone.utc))
    h = eng.html_faixa(r["faixa_val"], r["faixa_exp"], "NIL", "GO")
    assert ">ENTRA EM VIGOR<" in h and ">ÀS 09Z<" in h and ">EXPIRA<" not in h
    r2 = _r(eng, INI + timedelta(hours=1))
    h2 = eng.html_faixa(r2["faixa_val"], r2["faixa_exp"], "NIL", "GO")
    assert ">EXPIRA<" in h2 and ">5h00m<" in h2
