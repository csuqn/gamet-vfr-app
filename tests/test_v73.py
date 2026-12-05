"""
7.3 — alcance da zona em tabela (pedido do Duarte a 30-nov-2026: "Continuo a
não gostar como a informação aparece … é melhor uma tabela com as horas …
algo claro, sem confusão").

Em vez de uma linha "Alcance: X: apenas HH–HHZ — …" por fenómeno, o painel da
zona (e o PDF) mostram uma tabela com uma linha por janela horária — horas, o
que está previsto (com os valores), "já passou" / "agora" — e o "onde" numa
linha por superfície, com os fenómenos juntos. Só apresentação: regiões,
decisões, motivos e notas das regiões iguais.
"""
import conftest
import re
import shutil
import subprocess
from datetime import datetime, timezone

import pytest

from conftest import build_gamet

INI = datetime(2026, 11, 29, 21, tzinfo=timezone.utc)
AGORA = datetime(2026, 11, 30, 1, 20, tzinfo=timezone.utc)
# O caso da captura do Duarte (30-nov, 01:25): base e visibilidade só em terra,
# 21–24Z e 00–03Z
G = build_gamet("SECN I SFC VIS:21/24 LAN 3000M BR 00/03 LAN 3000M BR "
                "SIG CLD:21/24 LAN BKN 002/010HFT AGL 00/03 LAN BKN 002/010HFT AGL",
                validity="292100/300300")


def _texto(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h)).strip()


def _zona(eng, g=G, agora=AGORA, ini=INI, dec="NO-GO"):
    r = eng.analisar_gamet(g, "manual", agora=agora)
    reg = next(x for x in r["regioes"] if x["decision"] == dec)
    return r, reg, eng.annotate_window_notes(reg.get("notas"), ini, agora)


def test_caso_da_captura(eng):
    r, reg, notas = _zona(eng)
    linhas, onde, pior = eng.tabela_alcance(reg, notas, r["blocos"])
    assert linhas == [("21–24Z", "Base 200 ft · Visibilidade 3000 m", "já passou"),
                      ("00–03Z", "Base 200 ft · Visibilidade 3000 m", "agora")]
    assert onde == ["Base e visibilidade: só sobre terra (não sobre o mar)"]
    assert "pior caso de todo o período" in pior


def test_painel(eng):
    # Desde a 7.4 (pedido do Duarte a 3-dez-2026) o painel já não desenha a
    # tabela de horas: os motivos vão agrupados pelas janelas (test_v74.py).
    # A tabela continua no PDF (tabela_alcance, testes acima).
    r, reg, notas = _zona(eng)
    tempo = {"tro": None, "agora": AGORA, "fim": r["fim"], "activo": True}
    h = eng.html_zona(1, reg, 50, r["regioes"], notas=notas, blocos=r["blocos"], tempo=tempo)
    t = _texto(h)
    assert "Horas O que está previsto" not in t
    assert "O QUE CONTA AGORA Base das nuvens · 21–24Z e 00–03Z 200 ft AGL" in t
    assert "Base e visibilidade: só sobre terra (não sobre o mar)" in t
    assert "Alcance:" not in t


def test_antes_de_comecar_e_sem_hora(eng):
    _, reg, _ = _zona(eng)
    cedo = eng.annotate_window_notes(reg["notas"], INI, datetime(2026, 11, 29, 20, tzinfo=timezone.utc))
    linhas, _, pior = eng.tabela_alcance(reg, cedo)
    assert [e for _, _, e in linhas] == ["ainda não começou", "ainda não começou"]
    assert pior == ""
    # sem início da validade: sem estado
    linhas, _, _ = eng.tabela_alcance(reg, reg["notas"])
    assert [e for _, _, e in linhas] == ["", ""]


def test_sem_blocos_so_o_nome(eng):
    _, reg, notas = _zona(eng)
    linhas, _, _ = eng.tabela_alcance(reg, notas, None)
    assert linhas[0][1] == "Base · Visibilidade"


def test_local_e_parte_da_zona(eng):
    from shapely.geometry import box
    reg = {"polygon": box(-9, 38, -7, 40), "decision": "MARGINAL", "reasons": []}
    b = eng.MetBlock("VIS", box(-10, 37, -6, 41), 1200, "LCA", window="09–12Z")
    notas = ["VIS: apenas 09–12Z", "parte da zona: BASE: apenas 09–12Z",
             "parte da zona: VIS: apenas sobre o mar (área já recortada)"]
    linhas, onde, _ = eng.tabela_alcance(reg, notas, [b])
    assert linhas == [("09–12Z", "Visibilidade 1200 m (local) · Base (parte da zona)", "")]
    assert onde == ["Visibilidade: só sobre o mar (não em terra) (parte da zona)"]


def test_base_amsl_e_outros(eng):
    from shapely.geometry import box
    reg = {"polygon": box(-9, 38, -7, 40), "decision": "NO-GO", "reasons": []}
    bl = [eng.MetBlock("BASE_AMSL", box(-10, 37, -6, 41), 5000, "", window="12–15Z"),
          eng.MetBlock("TS", box(-10, 37, -6, 41), "OCNL", "", window="12–15Z")]
    linhas, _, _ = eng.tabela_alcance(reg, ["BASE: apenas 12–15Z", "TS: apenas 12–15Z"], bl)
    assert linhas == [("12–15Z", "Base 5000 ft AMSL · Trovoada OCNL", "")]


def test_airmet_e_relevo(eng):
    from shapely.geometry import box
    reg = {"polygon": box(-9, 38, -7, 40), "decision": "MARGINAL", "reasons": []}
    notas = ["AIRMET 2 VIS: apenas sobre terra (área já recortada)",
             "VIS: apenas junto ao relevo com MEF ≥ 3500 ft (MT ABV no GAMET; junto às serras, "
             "não necessariamente na pista)",
             "AIRMET 1: BASE 200 (informativo, não altera a decisão)"]
    linhas, onde, _ = eng.tabela_alcance(reg, notas)
    assert linhas == []
    assert onde == ["AIRMET 2 Visibilidade: só sobre terra (não sobre o mar)",
                    "Visibilidade: só junto ao relevo com MEF ≥ 3500 ft (MT ABV no GAMET; junto "
                    "às serras, não necessariamente na pista)",
                    "AIRMET 1: BASE 200 (informativo, não altera a decisão)"]


def test_ordem_cronologica(eng):
    from shapely.geometry import box
    reg = {"polygon": box(-9, 38, -7, 40), "decision": "MARGINAL", "reasons": []}
    notas = ["VIS: apenas 03–06Z", "VIS: apenas 21–24Z", "BASE: apenas 00–03Z"]
    assert [j for j, _, _ in eng.tabela_alcance(reg, notas)[0]] == ["21–24Z", "00–03Z", "03–06Z"]
    notas = ["VIS: apenas 13–15Z", "VIS: apenas 09–11Z"]
    assert [j for j, _, _ in eng.tabela_alcance(reg, notas)[0]] == ["09–11Z", "13–15Z"]


def test_sem_notas(eng):
    from shapely.geometry import box
    reg = {"polygon": box(-9, 38, -7, 40), "decision": "GO", "reasons": []}
    assert eng.tabela_alcance(reg, []) == ([], [], "")
    assert eng.html_alcance(reg, []) == ""


def test_html_escapado(eng):
    from shapely.geometry import box
    reg = {"polygon": box(-9, 38, -7, 40), "decision": "GO", "reasons": []}
    h = eng.html_alcance(reg, ["<script>: apenas sobre terra"])
    assert "<script>" not in h and "&lt;script&gt;" in h


def test_decisoes_iguais(eng):
    """Só apresentação: as notas e as decisões das regiões são as de antes."""
    r = eng.analisar_gamet(G, "manual", agora=AGORA)
    assert sorted(x["decision"] for x in r["regioes"]) == ["GO", "NO-GO"]
    reg = next(x for x in r["regioes"] if x["decision"] == "NO-GO")
    assert sorted(reg["notas"]) == ["BASE: apenas 00–03Z", "BASE: apenas 21–24Z",
                                    "BASE: apenas sobre terra (área já recortada)",
                                    "VIS: apenas 00–03Z", "VIS: apenas 21–24Z",
                                    "VIS: apenas sobre terra (área já recortada)"]


@pytest.mark.skipif(not shutil.which("pdftotext"), reason="sem pdftotext")
def test_pdf(eng, tmp_path):
    r = eng.analisar_gamet(G, "manual", agora=AGORA)
    pdf = eng.generate_pdf(r["regioes"], G, r["fz"], r["qnh"], r["validity_label"],
                           r["wind"], r["blocos"])
    f = tmp_path / "b.pdf"
    f.write_bytes(pdf)
    txt = " ".join(subprocess.run(["pdftotext", "-layout", str(f), "-"], capture_output=True,
                                  text=True).stdout.split())
    assert "21–24Z Base 200 ft · Visibilidade 3000 m" in txt
    assert "Base e visibilidade: só sobre terra (não sobre o mar)" in txt
    assert "Alcance:" not in txt


@pytest.mark.skipif(not (conftest.DADOS_TESTES / "gamets").exists(), reason="sem dados/")
def test_arquivo_nada_se_perde(eng):
    """Em todo o arquivo: cada nota da região aparece na tabela (a janela) ou
    no "onde" (o resto) — nenhuma desaparece."""
    from pathlib import Path
    for p in sorted((conftest.DADOS_TESTES / "gamets").rglob("*.txt")):
        r = eng.analisar_gamet(p.read_text(encoding="utf-8"), "manual")
        for reg in r["regioes"]:
            notas = reg.get("notas") or []
            linhas, onde, _ = eng.tabela_alcance(reg, notas, r["blocos"])
            janelas = {j for j, _, _ in linhas}
            texto_onde = " ".join(onde)
            for n in notas:
                m = re.search(r"apenas (\d{2}–\d{2}Z)", n)
                if m:
                    assert m.group(1) in janelas, (p.name, n)
                else:
                    resto = eng._alcance_legivel(n).split("apenas ", 1)[-1]
                    assert resto in texto_onde, (p.name, n, onde)
