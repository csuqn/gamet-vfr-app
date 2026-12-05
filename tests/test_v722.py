"""
7.2.2 — notas de alcance mais claras (pedido do Duarte a 29-nov-2026, captura
de "Alcance: BASE: apenas 09–12Z — já terminou" / "apenas sobre a costa e
terra": "isso quer dizer exactamente o quê?").

Só texto: "já terminou às 12Z" e, até passar a margem do resto do período
(1 h), "o «Resto do período» só a deixa de contar a partir das 13Z"; uma frase
uma vez por zona a dizer que a cor é o pior caso do período; a superfície por
extenso ("(não sobre o mar)"). Nunca diz que uma janela já não conta: um
bloco de janela ambígua conta sempre no resto do período.
"""
import re
import shutil
import subprocess
from datetime import datetime, timezone

import pytest

from conftest import build_gamet

INI = datetime(2026, 11, 29, 9, tzinfo=timezone.utc)


def _t(h, m=0):
    return datetime(2026, 11, 29, h, m, tzinfo=timezone.utc)


@pytest.mark.parametrize("agora,esperado", [
    (_t(10), "BASE: apenas 09–12Z — activo agora"),
    (_t(8), "BASE: apenas 09–12Z — ainda não começou"),
    (_t(12, 11), "BASE: apenas 09–12Z — já terminou às 12Z; o «Resto do período» só a "
                 "deixa de contar a partir das 13Z"),
    (_t(12, 59), "BASE: apenas 09–12Z — já terminou às 12Z; o «Resto do período» só a "
                 "deixa de contar a partir das 13Z"),
    (_t(13), "BASE: apenas 09–12Z — já terminou às 12Z"),
    (_t(14, 30), "BASE: apenas 09–12Z — já terminou às 12Z"),
])
def test_nota_da_janela(eng, agora, esperado):
    assert eng.annotate_window_notes(["BASE: apenas 09–12Z"], INI, agora) == [esperado]


def test_janela_que_acaba_as_24(eng):
    ini = datetime(2026, 11, 29, 21, tzinfo=timezone.utc)
    (n,) = eng.annotate_window_notes(["VIS: apenas 21–24Z"], ini,
                                     datetime(2026, 11, 30, 0, 30, tzinfo=timezone.utc))
    assert n == ("VIS: apenas 21–24Z — já terminou às 00Z; o «Resto do período» só a "
                 "deixa de contar a partir das 01Z")


def test_a_margem_e_a_do_resto_do_periodo(eng):
    """A hora dita na nota é a mesma a partir da qual resto_do_periodo deixa
    de contar o bloco (não ambíguo)."""
    g = build_gamet("SECN I SIG CLD: 09/12 BKN 002/010HFT AGL",
                    validity="290900/291500")
    for agora, conta in ((_t(12, 59), True), (_t(13, 1), False)):
        r = eng.analisar_gamet(g, "manual", agora=agora)
        resto = r["resto"]
        ignorado = bool(resto and resto["ignorados"])
        assert ignorado is (not conta), agora
        notas = eng.annotate_window_notes(r["regioes"][0].get("notas"), INI, agora)
        assert any(("a partir das 13Z" in x) is conta for x in notas), notas


def test_sem_janela_nem_superficie_fica_igual(eng):
    assert eng.annotate_window_notes(["VIS: apenas sobre terra"], INI, _t(12)) == \
        ["VIS: apenas sobre terra"]
    assert eng.annotate_window_notes(None, INI, _t(12)) == []


def test_frase_do_pior_caso(eng):
    assert eng.nota_pior_caso(["BASE: apenas 09–12Z — já terminou às 12Z"])
    assert eng.nota_pior_caso(["BASE: apenas 09–12Z — activo agora"]) == ""
    assert eng.nota_pior_caso([]) == ""
    assert "pior caso de todo o período" in eng.nota_pior_caso(["x — já terminou às 12Z"])


@pytest.mark.parametrize("nota,esperado", [
    ("BASE: apenas sobre a costa e terra", "BASE: apenas sobre terra e a faixa costeira (não sobre o mar)"),
    ("VIS: apenas sobre a costa e terra (área já recortada)",
     "VIS: apenas sobre terra e a faixa costeira (não sobre o mar)"),
    ("BASE: apenas sobre a costa e o mar", "BASE: apenas sobre o mar e a faixa costeira (não no interior)"),
    ("ICE: apenas sobre terra", "ICE: apenas sobre terra (não sobre o mar)"),
    ("CB: apenas sobre o mar", "CB: apenas sobre o mar (não em terra)"),
    ("VIS: apenas sobre a faixa costeira",
     "VIS: apenas na faixa costeira (cerca de 10 km para cada lado da costa)"),
    ("VIS: apenas sobre terra e mar", "VIS: apenas sobre terra e mar"),
    ("parte da zona: VIS: apenas sobre a costa e terra — já terminou às 12Z",
     "parte da zona: VIS: apenas sobre terra e a faixa costeira (não sobre o mar) — já terminou às 12Z"),
])
def test_superficie_por_extenso(eng, nota, esperado):
    assert eng._alcance_legivel(nota) == esperado


def _texto(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)).strip()


def test_painel_da_zona(eng):
    g = build_gamet("SECN I SIG CLD: 09/12 LAN AND COT BKN 002/010HFT AGL",
                    validity="290900/291500")
    r = eng.analisar_gamet(g, "manual", agora=_t(12, 11))
    reg = next(x for x in r["regioes"] if x["decision"] == "NO-GO")
    notas = eng.annotate_window_notes(reg.get("notas"), INI, _t(12, 11))
    tempo = {"tro": None, "agora": _t(12, 11), "fim": r["fim"], "activo": True}
    t = _texto(eng.html_zona(1, reg, 50, r["regioes"], notas=notas, blocos=r["blocos"],
                             tempo=tempo))
    # Desde a 7.4 (pedido do Duarte a 3/5-dez-2026) o painel tem a decisão de
    # agora em destaque, a linha do tempo e "O que conta agora" / "Já passou"
    # (ver test_v74.py); às 12:11 a janela 09–12Z ainda conta (margem de 1 h).
    # A frase do pior caso saiu do painel (continua no PDF); as notas de
    # annotate_window_notes continuam iguais.
    assert "O QUE CONTA AGORA Base das nuvens · 09–12Z 200 ft AGL abaixo de 500 ft NO-GO" in t
    assert "JÁ PASSOU" not in t
    assert "(não sobre o mar)" in t
    assert "pior caso de todo o período" not in t


@pytest.mark.skipif(not shutil.which("pdftotext"), reason="sem pdftotext")
def test_pdf(eng, tmp_path):
    g = build_gamet("SECN I SIG CLD: 09/12 LAN AND COT BKN 002/010HFT AGL",
                    validity="290900/291500")
    r = eng.analisar_gamet(g, "manual", agora=_t(12, 11))
    pdf = eng.generate_pdf(r["regioes"], g, r["fz"], r["qnh"], r["validity_label"],
                           r["wind"], r["blocos"])
    f = tmp_path / "b.pdf"
    f.write_bytes(pdf)
    txt = " ".join(subprocess.run(["pdftotext", "-layout", str(f), "-"], capture_output=True,
                                  text=True).stdout.split())
    assert "(não sobre o mar)" in txt
