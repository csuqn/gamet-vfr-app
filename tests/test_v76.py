"""
7.6 — "MT ABV nnnHFT AMSL" logo a seguir à área, na SFC VIS e no SIG CLD
(opção A do Duarte, 21-dez-2026; mudança de leitura, limiares iguais).

GAMETs reais de 19/20-dez-2026: "SFC VIS:… 09/12 N OF N3900 MT ABV 050HFT AMSL
LCA 0400-1000M SN/FG", "SIG CLD:… N OF N3900 MT ABV 050HFT AMSL LCA BKN
002-008/010HFT AGL". Até à 7.5.1 os valores valiam em toda a área (com aviso) e
no SIG CLD o nível do "MT ABV" era ainda lido como base (5000 ft AMSL → "BASE
0ft" junto ao relevo). Agora a linha conta só na área ∩ superfície ∩ quadrículas
inteiras de `_TERRAIN_MAX_FT` com MEF ≥ limiar, sem folga.

Mais permissivo do que a 7.5.1, de propósito:
  · fora do relevo, porque a linha lá deixa de contar;
  · no relevo, só por o nível do "MT ABV" deixar de ser uma base (uma linha com
    "BKN 006/010HFT AGL" dá MARGINAL, a 7.5.1 dava NO-GO pela "BASE 0ft").
Tudo o resto é exactamente a 7.5.1 (`tests/referencia/app_7_5_1.py`, cópia fixa
do app.py do main a8471a4; não editar). Outras sementes:
GAMET_SEMENTE=n GAMET_CASOS=400.
"""
import json
import os
import random
import re
import sys
import types
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from shapely.geometry import Point, box
from shapely.ops import unary_union

import conftest
from conftest import build_gamet

REF = Path(__file__).resolve().parent / "referencia" / "app_7_5_1.py"
DADOS = conftest.DADOS_TESTES
GRAV = {"GO": 0, "GO COND.": 1, "MARGINAL": 2, "NO-GO": 3}
GRELHA = [(36.95 + 0.3 * i, -9.85 + 0.3 * j) for i in range(18) for j in range(12)]
TITULO = "Valor só junto ao relevo"
RELEVO_5000 = {"LPBG", "LPBR", "LPCH", "LPMI", "LPSE", "LPVR", "LP53", "LP55", "LP66"}

G190900 = (
    'LPPC GAMET VALID 190900/191500 LPPT- LPPC LISBOA FIR/MAINLAND AREA BLW FL150 SECN '
    'I SFC WIND:09/12 N OF N4000 MAR 290/32KT 12/15 N OF N3900 MAR 300/35KT SFC VIS:LCA '
    '2000-5000M RA/BR N OF N3900 MT ABV 050HFT AMSL 0400-1000M SN SIGWX:N OF N4130 '
    'ISOL/EMBD TS SIG CLD:N OF N3900 ISOL/EMBD TCU/CB 020-030/XXXHFT AGL ICE:N OF N3900 '
    'LCA MOD ABV FL080 TURB:N OF N3800 LCA MOD/SEV SFC/FL100 SIGMET APPLICABLE: AT TIME '
    'OF ISSUE NIL SECN II PSYS:12 N3630 W01200 - N3930 W00600 COLD FRONT MOV SE NC 12 '
    'N5000 W00720 L 968HPA MOV ESE NC CLD:SCT/BKN SC/CU 012-030/050HFT AGL SCT/BKN '
    'AC/AS 060-090/110-140HFT AMSL WIND/T: BRAGANCA PORTO VISEU N4145 W00645 N4115 '
    'W00840 N4045 W00750 1000FT AGL 270/032KT PS04 280/031KT PS10 270/031KT PS06 2000FT '
    'AGL 270/039KT PS01 280/037KT PS07 270/039KT PS04 5000FT AGL 270/055KT MS04 '
    '280/046KT PS00 270/048KT MS02 FL100 270/057KT MS08 270/051KT MS09 270/056KT MS07 '
    'FL150 260/065KT MS19 260/062KT MS20 270/071KT MS16 FZLVL: 5500FT AMSL 5200FT AMSL '
    '5500FT AMSL LISBOA EVORA FARO N3845 W00908 N3830 W00752 N3700 W00800 1000FT AGL '
    '290/025KT PS13 270/032KT PS12 270/027KT PS15 2000FT AGL 290/032KT PS10 280/043KT '
    'PS10 280/030KT PS12 5000FT AGL 280/038KT PS04 260/042KT PS06 280/028KT PS07 FL100 '
    '280/057KT PS00 280/054KT PS00 280/044KT PS02 FL150 290/072KT MS09 280/068KT MS07 '
    '280/059KT MS07 FZLVL: 9800FT AMSL 10300FT AMSL 11300FT AMSL MNM QNH:1000HPA=')

G191500 = (
    'LPPC GAMET VALID 191500/192100 LPPT- LPPC LISBOA FIR/MAINLAND AREA BLW FL150 SECN '
    'I SFC WIND:N OF N3900 MAR LCA 300/32KT SFC VIS:N OF N3830 LCA 4000M RA/BR N OF '
    'N3900 MT ABV 050HFT AMSL 0400-1000M SN SIGWX:N OF N4000 ISOL/EMBD TS SIG CLD:N OF '
    'N3900 ISOL/EMBD TCU/CB 020-030/XXXHFT AGL N OF N4000 AND E OF W00830 LCA BKN '
    '004-008/010HFT AGL ICE:N OF N3800 LCA MOD ABV FL050 TURB:LCA MOD/SEV SFC/FL050 '
    'SIGMET APPLICABLE:U02 SECN II PSYS:18 N5100 W00400 L 974HPA MOV ESE NC CLD:N OF '
    'N3800 SCT/BKN SC/CU 012-035/040HFT AGL N OF N3800 FEW/SCT SC/CU 012-035/040HFT AGL '
    'SCT/BKN AC/AS 060-090/100-130HFT AMSL WIND/T: BRAGANCA PORTO VISEU N4145 W00645 '
    'N4115 W00840 N4045 W00750 1000FT AGL 270/032KT PS02 300/031KT PS09 290/025KT PS04 '
    '2000FT AGL 280/039KT PS01 300/036KT PS07 290/035KT PS02 5000FT AGL 290/049KT MS05 '
    '300/042KT MS00 300/045KT MS04 FL100 290/050KT MS08 300/041KT MS09 300/047KT MS09 '
    'FL150 300/048KT MS19 300/042KT MS20 300/047KT MS18 FZLVL: 5000FT AMSL 5200FT AMSL '
    '4800FT AMSL LISBOA EVORA FARO N3845 W00908 N3830 W00752 N3700 W00800 1000FT AGL '
    '310/029KT PS10 300/027KT PS08 300/028KT PS12 2000FT AGL 310/037KT PS07 300/035KT '
    'PS06 300/035KT PS10 5000FT AGL 310/043KT PS01 300/044KT PS00 290/040KT PS05 FL100 '
    '300/047KT MS09 290/053KT MS08 280/061KT PS01 FL150 300/062KT MS18 280/063KT MS16 '
    '280/078KT MS10 FZLVL: 5500FT AMSL 6100FT AMSL 8500FT AMSL MNM QNH:1002HPA=')

G192100 = (
    'LPPC GAMET VALID 192100/200300 LPPT- LPPC LISBOA FIR/MAINLAND AREA BLW FL150 SECN '
    'I SFC WIND:N OF N3900 MAR LCA 310/32KT SFC VIS:N OF N3830 LCA 4000M RA/BR N OF '
    'N3900 MT ABV 050HFT AMSL 0400-1000M SN/FG SIGWX:21/24 N OF N4000 ISOL/EMBD TS SIG '
    'CLD:N OF N3800 ISOL/EMBD TCU/CB 020-030/XXXHFT AGL N OF N3900 AND E OF W00820 LCA '
    'BKN 002-008/010HFT AGL TURB:LCA MOD/SEV SFC/FL050 SIGMET APPLICABLE:AT TIME OF '
    'ISSUE NIL SECN II PSYS:00 N5000 W00030 L 979HPA MOV E WKN CLD:N OF N3800 SCT/BKN '
    'SC/CU 012-035/040HFT AGL N OF N3800 FEW/SCT SC/CU 012-035/040HFT AGL SCT/BKN AC/AS '
    '060-090/100-130HFT AMSL WIND/T: BRAGANCA PORTO VISEU N4145 W00645 N4115 W00840 '
    'N4045 W00750 1000FT AGL 280/041KT PS03 320/034KT PS10 290/026KT PS05 2000FT AGL '
    '290/050KT PS02 320/040KT PS07 310/038KT PS03 5000FT AGL 310/060KT MS03 330/042KT '
    'MS00 310/047KT MS02 FL100 310/056KT MS06 310/039KT MS09 310/043KT MS07 FL150 '
    '310/049KT MS18 300/037KT MS19 300/038KT MS16 FZLVL: 6200FT AMSL 5200FT AMSL 5100FT '
    'AMSL LISBOA EVORA FARO N3845 W00908 N3830 W00752 N3700 W00800 1000FT AGL 320/032KT '
    'PS10 300/031KT PS08 310/026KT PS10 2000FT AGL 320/040KT PS08 310/040KT PS06 '
    '310/035KT PS08 5000FT AGL 320/043KT PS02 310/043KT PS01 310/041KT PS03 FL100 '
    '320/043KT MS08 310/043KT MS07 310/042KT MS07 FL150 320/048KT MS18 320/039KT MS17 '
    '310/078KT MS13 FZLVL: 6000FT AMSL 6100FT AMSL 6600FT AMSL MNM QNH:1001HPA=')

G200300 = (
    'LPPC GAMET VALID 200300/200900 LPPT- LPPC LISBOA FIR/MAINLAND AREA BLW FL150 SECN '
    'I SFC WIND:N OF N3700 MAR AND COT LCA 320/32KT SFC VIS:N OF N3800 LCA 3000-5000M '
    'RA/BR N OF N3900 MT ABV 045HFT AMSL LCA 0300-1000M SN/FG SIGWX:03/08 N OF N3800 '
    'ISOL/EMBD TS SIG CLD:N OF N3715 ISOL/EMBD TCU/CB 020-035/XXXHFT AGL N OF N3900 MT '
    'ABV 045HFT AMSL LCA BKN 001-008/010HFT AGL TURB:LCA MOD/SEV SFC/XXX SIGMET '
    'APPLICABLE: AT TIME OF ISSUE NIL SECN II PSYS:06 N5030 E00010 L 983HPA STNR WKN '
    'CLD:N OF N3800 SCT/BKN SC/CU 012-040/050-060HFT AGL S OF N3800 FEW/SCT SC/CU '
    '015-040/050-060HFT AGL FEW/SCT AC/AS 060-090/100-130HFT AMSL WIND/T: BRAGANCA '
    'PORTO VISEU N4145 W00645 N4115 W00840 N4045 W00750 1000FT AGL 310/050KT PS04 '
    '340/030KT PS09 320/033KT PS04 2000FT AGL 320/063KT PS03 340/039KT PS07 330/044KT '
    'PS03 5000FT AGL 330/053KT MS01 330/042KT PS00 320/047KT MS02 FL100 330/045KT MS05 '
    '330/036KT MS10 330/040KT MS07 FL150 340/035KT MS17 340/068KT MS16 340/041KT MS17 '
    'FZLVL: 7400FT AMSL 5200FT AMSL 5500FT AMSL LISBOA EVORA FARO N3845 W00908 N3830 '
    'W00752 N3700 W00800 1000FT AGL 330/035KT PS11 320/029KT PS07 320/024KT PS11 2000FT '
    'AGL 330/043KT PS08 330/038KT PS05 330/033KT PS09 5000FT AGL 320/044KT PS01 '
    '330/048KT MS00 330/043KT PS02 FL100 330/051KT MS07 320/048KT MS08 320/047KT MS06 '
    'FL150 340/077KT MS11 330/082KT MS14 330/080KT MS11 FZLVL: 6100FT AMSL 5600FT AMSL '
    '6000FT AMSL MNM QNH:1010HPA=')

G200900 = (
    'LPPC GAMET VALID 200900/201500 LPPT- LPPC LISBOA FIR/MAINLAND AREA BLW FL150 SECN '
    'I SFC VIS:09/12 N OF N4000 LCA 5000M RA 09/12 N OF N3900 MT ABV 050HFT AMSL LCA '
    '0400-1000M SN/FG SIG CLD:09/12 N OF N3800 ISOL TCU 020-040/XXXHFT AGL N OF N3900 '
    'MT ABV 050HFT AMSL LCA BKN 002-008/010HFT AGL ICE:12/15 N OF N3700 LCA MOD '
    'FL050/090 TURB:09/11 LCA MOD/SEV SFC/XXX 11/15 N OF N3830 LCA MOD SFC/FL090 SIGMET '
    'APPLICABLE: AT TIME OF ISSUE NIL SECN II PSYS:12 N5015 E00117 L 989HPA MOV SE WKN '
    'CLD:SCT/BKN SC/CU 012-035/040-050HFT AGL FEW/SCT AC/AS 060-090/100-130HFT AMSL '
    'WIND/T: BRAGANCA PORTO VISEU N4145 W00645 N4115 W00840 N4045 W00750 1000FT AGL '
    '310/033KT PS04 340/024KT PS10 320/023KT PS06 2000FT AGL 320/048KT PS02 340/028KT '
    'PS07 320/025KT PS03 5000FT AGL 320/044KT MS02 330/034KT PS00 320/039KT MS02 FL100 '
    '340/044KT MS04 340/045KT MS04 340/045KT MS03 FL150 340/058KT MS11 340/064KT MS10 '
    '340/061KT MS11 FZLVL: 6200FT AMSL 5200FT AMSL 5100FT AMSL LISBOA EVORA FARO N3845 '
    'W00908 N3830 W00752 N3700 W00800 1000FT AGL 340/026KT PS11 320/023KT PS09 '
    '320/019KT PS12 2000FT AGL 340/029KT PS08 320/025KT PS06 320/020KT PS09 5000FT AGL '
    '340/030KT PS01 330/033KT MS01 330/024KT PS01 FL100 340/047KT MS01 350/047KT MS02 '
    '350/049KT MS01 FL150 340/060KT MS08 340/065KT MS11 340/062KT MS09 FZLVL: 6700FT '
    'AMSL 5200FT AMSL 9100FT AMSL MNM QNH:1011HPA=')

# (texto, limiar, valores lidos no relevo: fenómeno, valor, LCA, janela)
REAIS = {
    "190900": (G190900, 5000, [("VIS", 400, "", "")]),
    "191500": (G191500, 5000, [("VIS", 400, "", "")]),
    "192100": (G192100, 5000, [("VIS", 400, "", "")]),
    "200300": (G200300, 4500, [("BASE_AGL", 100, "LCA", ""), ("VIS", 300, "LCA", "")]),
    "200900": (G200900, 5000, [("BASE_AGL", 200, "LCA", ""), ("VIS", 400, "LCA", "09–12Z")]),
}


@pytest.fixture(scope="module")
def eng751():
    mod = types.ModuleType("motor_7_5_1")
    mod.__dict__["__file__"] = str(REF)
    exec(compile(conftest._extract_engine_ref(REF.read_text(encoding="utf-8")), str(REF), "exec"),
         mod.__dict__)
    return mod


def _g(corpo):
    return build_gamet("SECN I " + corpo, validity="200900/201500")


def _t(h, m=0):
    return datetime(2026, 12, 20, h, m, tzinfo=timezone.utc)


def _icao(nome):
    return nome.split("(")[-1].rstrip(")")


def _pts(eng, grelha=True):
    pts = [(_icao(k), p) for k, p in eng.AERODROMES.items()]
    if grelha:
        pts += [(f"g{la:.2f},{lo:.2f}", (la, lo)) for la, lo in GRELHA
                if eng.FIR_POLYGON.contains(Point(lo, la))]
    return pts


def _dec(eng, r, pts):
    """({ponto: decisão}, {ponto: decisão do resto do período})."""
    p = {k: (eng.find_region_for_point(r["regioes"], *q) or {}).get("decision") for k, q in pts}
    x = {k: (eng.resto_par(r, ponto=q) or (None, p[k]))[1] for k, q in pts}
    return p, x


def _montanha(eng, limiar):
    """União das quadrículas com MEF ≥ limiar (calculada aqui, à parte)."""
    return unary_union([box(lo, la, lo + 1.0, la + 0.5)
                        for (la, lo), v in eng._TERRAIN_MAX_FT.items() if v >= limiar])


def _assin(blocos):
    return sorted((b.phenomenon, str(b.value), b.qualifier, b.layer, b.surface, b.window,
                   b.janela_ambigua, b.cb_solto, b.base_max, b.precip, b.relevo, b.parte,
                   round(b.polygon.area, 7), tuple(round(x, 6) for x in b.polygon.bounds))
                  for b in blocos)


def _identico(eng, eng751, t, nome="", **kw):
    """A análise completa é exactamente a da 7.5.1."""
    rn = eng.analisar_gamet(t, kw.pop("fonte", "manual"), **kw)
    ro = eng751.analisar_gamet(t, "arquivo_hist" if "indice" in kw else "manual", **kw)
    assert _assin(rn["blocos"]) == _assin(ro["blocos"]), nome or t
    assert _assin(rn["blocos_nao_lidos"]) == _assin(ro["blocos_nao_lidos"]), nome or t
    # (7.6.1) a frase do aviso "MT ABV não interpretado" mudou: só texto
    assert conftest.avisos_redaccao_761(rn["avisos"]) == ro["avisos"], nome or t
    assert [(g["decision"], g["reasons"], g["notas"], round(g["polygon"].area, 7))
            for g in rn["regioes"]] == \
        [(g["decision"], g["reasons"], g["notas"], round(g["polygon"].area, 7))
         for g in ro["regioes"]], nome or t
    assert _dec(eng, rn, _pts(eng, False)) == _dec(eng751, ro, _pts(eng, False)), nome or t
    return rn


def _mt(blocos):
    return [b for b in blocos if b.relevo]


def test_referencia_e_a_7_5_1(eng, eng751):
    assert eng751.APP_VERSION == "7.5.1"
    assert tuple(int(x) for x in eng.APP_VERSION.split(".")) >= (7, 6)


# ------------------------------------------------------------- GAMETs reais

@pytest.mark.parametrize("nome", sorted(REAIS))
def test_gamets_reais_blocos(eng, eng751, nome):
    t, limiar, valores = REAIS[nome]
    bn, bo = eng.parse_gamet(t)[0], eng751.parse_gamet(t)[0]
    esperada = (eng.FIR_POLYGON.intersection(box(-30, 39, 10, 60))
                .intersection(_montanha(eng, limiar)))
    mt = _mt(bn)
    assert sorted((b.phenomenon, b.value, b.qualifier, b.window) for b in mt) == valores
    for b in mt:
        assert b.relevo == limiar and not b.janela_ambigua
        assert b.polygon.symmetric_difference(esperada).area < 1e-6
    # O nível do MT ABV não é base; os blocos das outras linhas são os da 7.5.1
    assert not any(b.phenomenon == "BASE_AMSL" for b in bn)
    assert _assin(b for b in bn if not b.relevo) == \
        _assin(b for b in bo if "MT ABV" not in b.parte)


@pytest.mark.parametrize("nome", sorted(REAIS))
def test_gamets_reais_decisao_principal_igual(eng, eng751, nome):
    t = REAIS[nome][0]
    pts = _pts(eng, False)
    pn = _dec(eng, eng.analisar_gamet(t, "manual", agora=_t(9, 30)), pts)[0]
    po = _dec(eng751, eng751.analisar_gamet(t, "manual", agora=_t(9, 30)), pts)[0]
    assert pn == po
    assert sum(v == "NO-GO" for v in pn.values()) == (47 if nome == "190900" else 52)


@pytest.mark.parametrize("hora", [(12, 30), (13, 30), (14, 59)])
def test_200900_resto_do_periodo(eng, hora):
    """A TURB SEV das 09/11 deixa de contar às 12Z; a VIS 09/12 às 13Z; a base
    de 200 ft (sem janela) conta até ao fim, só no relevo ≥ 5000 ft."""
    r = eng.analisar_gamet(G200900, "manual", agora=_t(*hora))
    p, x = _dec(eng, r, _pts(eng, False))
    assert set(p.values()) == {"NO-GO"}
    assert {k for k, v in x.items() if v == "NO-GO"} == RELEVO_5000
    assert {k for k, v in x.items() if v == "GO"} == set(x) - RELEVO_5000


def test_200900_resto_na_7_5_1(eng751):
    """O que muda: a 7.5.1 dava NO-GO em 32 pontos."""
    r = eng751.analisar_gamet(G200900, "manual", agora=_t(13, 30))
    x = _dec(eng751, r, _pts(eng751, False))[1]
    assert sum(v == "NO-GO" for v in x.values()) == 32


@pytest.mark.parametrize("nome", sorted(REAIS))
def test_gamets_reais_aviso_sempre_aberto(eng, nome):
    t, limiar, valores = REAIS[nome]
    r = eng.analisar_gamet(t, "manual", agora=_t(9, 30))
    av = [(tp, md) for tp, md in r["avisos"] if TITULO in md]
    assert len(av) == len(valores)
    cobertos = {k for k, (la, lo) in _pts(eng, False)
                if la > 39 and eng._terrain_elevation_ft(lo, la) >= limiar}
    for tp, md in av:
        assert tp == "aviso" and eng.titulo_aviso(md) == TITULO
        assert eng.etiqueta_aviso(tp, md) == "conta para a decisão"
        assert eng.aviso_visivel(tp, md)
        assert f"≥ **{limiar} ft**" in md and "não necessariamente na pista" in md
        assert "sem o LCA" not in md            # o LCA da linha conta
        assert "SFC VIS: SFC VIS" not in md
        cod = re.search(r"aeródromos abrangidos: ([A-Z0-9, ]+)\.", md).group(1).split(", ")
        assert set(cod) == cobertos
    assert not any("MT ABV não interpretado" in md or "Área não reconhecida" in md
                   or "Campo não interpretado" in md for _tp, md in r["avisos"])


def test_nota_de_alcance_da_base_e_motivo(eng):
    r = eng.analisar_gamet(G200900, "manual", agora=_t(13, 30))
    pts = dict(_pts(eng, False))
    reg = eng.find_region_for_point(r["regioes"], *pts["LPBG"])
    assert any(n.endswith("BASE: apenas junto ao relevo com MEF ≥ 5000 ft (MT ABV no GAMET; "
                          "junto às serras, não necessariamente na pista)") for n in reg["notas"])
    assert any("BASE 200ft < 500ft" in m for m in reg["reasons"])
    assert not any("BASE 0ft" in m for g in r["regioes"] for m in g["reasons"])
    fora = eng.find_region_for_point(r["regioes"], *pts["LPPT"])
    assert not any("relevo" in n for n in fora["notas"])


def test_mef_4900_fica_fora_de_050hft(eng):
    """Sem folga: a quadrícula de Viseu (MEF 4900) não conta para 050HFT."""
    t = _g("SIG CLD:N OF N3900 MT ABV 050HFT AMSL BKN 002/010HFT AGL")
    assert eng._terrain_elevation_ft(-7.889, 40.7256) == 4900
    p = _dec(eng, eng.analisar_gamet(t, "manual", agora=_t(10)), _pts(eng, False))[0]
    assert p["LPVZ"] == "GO" and p["LPSE"] == "NO-GO"
    assert {k for k, v in p.items() if v == "NO-GO"} == RELEVO_5000
    p = _dec(eng, eng.analisar_gamet(t.replace("050HFT", "049HFT"), "manual", agora=_t(10)),
             _pts(eng, False))[0]
    assert p["LPVZ"] == "NO-GO"


def test_analisar_py(eng):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
    import analisar
    for nome, (t, *_r) in REAIS.items():
        assert analisar.analisar(eng, t)["alertas"] == [], nome
    al = analisar.analisar(eng, _g("SIG CLD:N OF N3900 MT ABV 050HFT AMSL OBSC"))["alertas"]
    assert any(a.startswith("MT ABV não interpretado (campo SIG CLD") for a in al)
    assert analisar.palavras_desconhecidas("ICE:LCA MOD FL050/090") == []
    assert analisar.palavras_desconhecidas("ICE:LCA MOD FL050/09X") == ["FL050/09X"]


def test_app_streamlit_mostra_o_aviso_aberto(app_path):
    testing = pytest.importorskip("streamlit.testing.v1")
    import streamlit
    streamlit.cache_data.clear()
    at = testing.AppTest.from_file(str(app_path), default_timeout=180)
    at.session_state["gamet_loaded"] = "outro texto"
    at.session_state["_active_gamet_text"] = G200900
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    avisos = [w.value for w in at.warning if TITULO in w.value]
    assert len(avisos) == 2 and all("LPBG" in a for a in avisos)
    assert not any(TITULO in e.label for e in at.expander)      # não está fechado


# ------------------------------------------------------------ formas que mudam

# (corpo, limiar, área escrita: (S, N, W, E), superfície, [(valor, LCA, janela)])
LIDAS = [
    ("SFC VIS:N OF N3900 MT ABV 045HFT AMSL 0800M FG", 4500, (39, 60, -30, 10), "",
     [(800, "", "")]),
    ("SFC VIS:LAN MT ABV 035HFT AMSL 0200-5000M SN", 3500, None, "LAN", [(200, "", "")]),
    ("SFC VIS:09/12 LAN AND COT MT ABV 3500FT AMSL LCA 2000M BR", 3500, None, "COT/LAN",
     [(2000, "LCA", "09–12Z")]),
    ("SFC VIS:LCA 5000M RA 12/15 N OF N4000 AND E OF W00800 LAN MT ABV 050HFT AMSL 1,5KM SN",
     5000, (40, 60, -8, 10), "LAN", [(1500, "", "12–15Z")]),
    ("SFC VIS:BTN N3900 - N4100 MT ABV 045HFT AMSL 1200M BR 0400M FG", 4500, (39, 41, -30, 10),
     "", [(1200, "", ""), (400, "", "")]),
    ("SIG CLD:N OF N3900 MT ABV 050HFT AMSL LCA BKN 006-008/010HFT AGL", 5000,
     (39, 60, -30, 10), "", [(600, "LCA", "")]),
    ("SIG CLD:09/12 N OF N3900 LAN MT ABV 045HFT AMSL BKN 002/010HFT, OVC 012/XXXHFT AGL", 4500,
     (39, 60, -30, 10), "LAN", [(200, "", "09–12Z"), (1200, "", "09–12Z")]),
    ("SIG CLD:COT MT ABV 035HFT AMSL SCT/BKN 004HFT AGL LCA", 3500, None, "COT",
     [(400, "LCA", "")]),
    ("SIG CLD:LAN MT ABV 035HFT AMSL FEW 003/010HFT AGL OVC 008/020HFT AGL", 3500, None, "LAN",
     [(300, "", ""), (800, "", "")]),
    ("SIG CLD:LAN MT ABV 035HFT AMSL BKN001-BKN003/008HFT AGL", 3500, None, "LAN",
     [(100, "", "")]),
]


@pytest.mark.parametrize("corpo,limiar,cx,sup,valores", LIDAS)
def test_formas_lidas(eng, corpo, limiar, cx, sup, valores):
    t = _g(corpo)
    mt = _mt(eng.parse_gamet(t)[0])
    assert sorted((b.value, b.qualifier, b.window) for b in mt) == sorted(valores)
    area = eng.FIR_POLYGON.intersection(_montanha(eng, limiar))
    if cx:
        area = area.intersection(box(cx[2], cx[0], cx[3], cx[1]))
    if sup:
        area = area.intersection(eng.surface_polygon(sup))
    for b in mt:
        assert b.relevo == limiar and b.surface == sup and not b.janela_ambigua
        assert b.polygon.symmetric_difference(area).area < 1e-6
    assert [x[0] for x in eng.leituras_relevo(t)] == ["ok"]
    assert not any(b.phenomenon == "BASE_AMSL" for b in eng.parse_gamet(t)[0])


def test_d_of_line(eng):
    t = _g("SFC VIS:N OF LINE N3800 W01000 - N4000 W00630 MT ABV 045HFT AMSL 0400M SN")
    mt = _mt(eng.parse_gamet(t)[0])
    area = eng.extract_polygon("N OF LINE N3800 W01000 - N4000 W00630")
    assert mt[0].polygon.symmetric_difference(
        area.intersection(_montanha(eng, 4500))).area < 1e-6


# ------------------------------------------------- na dúvida, como na 7.5.1

_V, _C = "0400-1000M SN/FG", "BKN 002-008/010HFT AGL"
DUVIDA = [f"SFC VIS:{a} {_V}" for a in (
    "MT ABV 050HFT AMSL",                                   # sem área
    "09/12 MT ABV 050HFT AMSL", "LCA MT ABV 050HFT AMSL",
    "N OF N3900 LCA MT ABV 050HFT AMSL",                    # LCA antes do MT ABV
    "LAN LCA MT ABV 035HFT AMSL",
    "N OF N3900 MT ABV XXXHFT AMSL", "N OF N3900 MT ABV 50HFT AMSL",
    "N OF N3900 MT ABV 050HFT", "N OF N3900 MT ABV 050HFT AGL",
    "N OF N3900 MT ABV 050HTF AMSL", "N OF N3900 MT BLW 050HFT AMSL MT ABV",
    "N OF N3900 MT ABV 080HFT AMSL",                        # nenhuma quadrícula
    "S OF N3800 MT ABV 050HFT AMSL",                        # sem relevo na área
    "N OF N4000 MAR AND W OF W01000 MT ABV 050HFT AMSL",
    # (minutos ≥ 60, "S OF N3690 MT ABV …": desde a 7.6.1 toda a FIR — test_v761.py)
    "N OF N4200 MT ABV 050HFT AMSL",                        # fora da FIR
    "N OF N4000 AND S OF N3900 MT ABV 045HFT AMSL",         # sem área comum
    "NE OF N3900 MT ABV 050HFT AMSL", "N OF N39 MT ABV 050HFT AMSL",
    "N OF N390000 E OF W00800 MT ABV 050HFT AMSL",
    "ENTIRE FIR MT ABV 050HFT AMSL", "N PART MT ABV 050HFT AMSL",
    "ENTIRE FIR EXC N OF N3900 MT ABV 050HFT AMSL",
    "WI 60NM OF N4100 W00700 MT ABV 050HFT AMSL",
    "S BTN N3900 - N4000 MT ABV 045HFT AMSL",               # cardinal solto
    "BTN N4000 AND N4000 MT ABV 045HFT AMSL",
    "N OF N3900 09/12 MT ABV 050HFT AMSL",                  # janela depois da área
    "09/12 12/15 N OF N3900 MT ABV 050HFT AMSL",
    "25/27 N OF N3900 MT ABV 050HFT AMSL",
    "LCA 5000M RA 11/15 MAR AND COT MT ABV 035HFT AMSL",    # a meio da linha
    "LCA 5000M RA 11/15 MAR N OF N3900 MT ABV 050HFT AMSL",  # "11/15 MAR" cedido
    "LAN N OF N3900 MT ABV 050HFT AMSL",                    # área em duas linhas
    "LCA 5000M RA\nLAN MT ABV 035HFT AMSL",                 # sem área própria
    "N OF N3900 MT ABV 050HFT AMSL MT ABV 060HFT AMSL",
)] + [f"SFC VIS:N OF N3900 MT ABV 050HFT AMSL {d}" for d in (
    "", "SN", "OBSC", "IN CLD", f"{_V} OBSC", f"MAR {_V}", f"12/15 {_V}", f"{_V} 12/15 0800M FG",
    f"{_V} WI 30NM OF N4000 W00800", f"{_V} BKN 002HFT AGL", f"{_V} ISOL TS", "0050-1000M SN",
    "0050M SN 0400M FG", "BLW 0100M SN", f"{_V} XYZ", f"AND E OF W00800 {_V}",
    f"{_V} MT ABV 060HFT AMSL 0200M FG",
)] + [f"SIG CLD:{a} {_C}" for a in (
    "MT ABV 050HFT AMSL", "N OF N3900 LCA MT ABV 050HFT AMSL", "N OF N3900 MT ABV XXXHFT AMSL",
    "N OF N3900 MT ABV 050HFT", "S OF N3800 MT ABV 050HFT AMSL", "NE OF N3900 MT ABV 050HFT AMSL",
    "N OF N39000 MT ABV 050HFT AMSL", "N OF N3900 BKN 012HFT AGL MT ABV 050HFT AMSL",
    "LAN BKN 010/030HFT AGL MT ABV 035HFT AMSL", "N OF N3900 ISOL TCU/CB MT ABV 050HFT AMSL",
)] + [f"SIG CLD:N OF N3900 MT ABV 050HFT AMSL {d}" for d in (
    "", "OBSC", "IN CLD", "ISOL TCU/CB 020/XXXHFT AGL", f"{_C} ISOL TCU/CB 020-030/XXXHFT AGL",
    f"{_C} TCU", f"TCU/CB {_C}", f"{_C} OBSC", f"{_C} IN CLD", "BKN 060/080HFT AMSL",
    f"{_C} BKN 060/080HFT AMSL", f"{_C} OVC 008/01XHFT AGL", f"{_C} BKN", "002-008/010HFT AGL",
    "SCT 002-008/010HFT AGL", "FEW 002/010HFT AGL", "BKN ST 002/010HFT AGL",
    "BKN 002/010HTX AGL", f"{_C} 020HFT AGL", f"{_C} 09/12", f"{_C} MAR", f"MAR {_C}",
    f"12/15 {_C}", f"{_C} NW OF W00800", f"{_C} MT ABV 060HFT AMSL BKN 001HFT AGL",
)]


@pytest.mark.parametrize("corpo", DUVIDA)
def test_na_duvida_exactamente_a_7_5_1(eng, eng751, corpo):
    t = _g(corpo)
    for agora in (_t(10), _t(13, 30)):
        r = _identico(eng, eng751, t, agora=agora)
    assert not any(TITULO in md for _tp, md in r["avisos"])
    assert not any(x[0] == "ok" for x in eng.leituras_relevo(t))
    # Nunca em silêncio: um aviso do MT ABV (o da 7.5.1)
    assert any("o `MT ABV` não foi lido" in md or "MT ABV não interpretado" in md
               for _tp, md in r["avisos"]), r["avisos"]


@pytest.mark.parametrize("corpo", [
    # A 7.1 já lia estas (algo que não é área antes do "MT ABV"): iguais à 7.5.1
    f"SFC VIS:N OF N39000 MT ABV 050HFT AMSL {_V}", f"SFC VIS:N OF N3900 OBSC MT ABV 050HFT AMSL {_V}",
    f"SFC VIS:N OF N3900 LCA 5000M RA MT ABV 050HFT AMSL {_V}",
])
def test_forma_da_7_1_igual_a_7_5_1(eng, eng751, corpo):
    for agora in (_t(10), _t(13, 30)):
        r = _identico(eng, eng751, _g(corpo), agora=agora)
    av = [(tp, md) for tp, md in r["avisos"] if TITULO in md]
    assert len(av) == 1 and not eng.aviso_visivel(*av[0])


OUTROS = [
    "ICE:N OF N3900 MT ABV 050HFT AMSL SEV ABV FL050",
    "TURB:N OF N3900 MT ABV 050HFT AMSL SEV SFC/FL080",
    "SFC WSPD:N OF N3900 MT ABV 050HFT AMSL 35KT", "SFC WIND:LAN MT ABV 035HFT AMSL 250/35KT",
    "MTW:N OF N3900 MT ABV 050HFT AMSL SEV FL080", "SIGWX:N OF N3900 MT ABV 050HFT AMSL OCNL TS",
    "MT OBSC:N OF N3900 MT ABV 050HFT AMSL", "MT OBSC:MT ABV 035HFT AMSL",
    "VA:N OF N3900 MT ABV 050HFT AMSL",
]


@pytest.mark.parametrize("corpo", OUTROS)
def test_outros_campos_iguais(eng, eng751, corpo):
    _identico(eng, eng751, _g(corpo), agora=_t(10))


def test_seccao_ii_e_airmet_iguais(eng, eng751):
    t = _g("SFC VIS:LAN 6000M BR").replace(
        " SECN II ", " SECN II CLD:N OF N3900 MT ABV 050HFT AMSL BKN ST 002HFT AGL N OF N4000 "
                     "MT ABV 050HFT AMSL BKN 002/010HFT AGL ")
    assert eng.nuvens_baixas_secn2(t) == eng751.nuvens_baixas_secn2(t)
    assert eng.nuvens_baixas_secn2(t)[1]
    for fen in ("SFC VIS N OF N3900 MT ABV 050HFT AMSL 0400M SN OBS",
                "SFC VIS LAN MT ABV 050HFT AMSL 0400M SN OBS N OF N3900",
                "BKN CLD N OF N3900 MT ABV 050HFT AMSL BKN 002/010HFT AGL OBS"):
        a = (f"LPPC AIRMET 5 VALID 201000/201400 LPPT- LPPC LISBOA FIR/MAINLAND AREA {fen} "
             "STNR NC")
        rn, ro = eng.ler_airmet(a, _t(11)), eng751.ler_airmet(a, _t(11))
        assert _assin(rn["blocos"]) == _assin(ro["blocos"])
        assert (rn["lido"], rn["descr"]) == (ro["lido"], ro["descr"])


# ----------------------------------------------- garantias e outras linhas

def _nao_mt_iguais(eng, eng751, t):
    """Os blocos das outras linhas são exactamente os da 7.5.1."""
    bn, bo = eng.parse_gamet(t)[0], eng751.parse_gamet(t)[0]
    ok = [x[2] for x in eng.leituras_relevo(t) if x[0] == "ok"]
    assert ok, t
    assert _assin(b for b in bn if not b.relevo) == \
        _assin(b for b in bo if b.parte not in ok), t
    return bn


@pytest.mark.parametrize("corpo", [
    # Garantias (a outra linha é lida de forma diferente da 4.2 / 4.7.5)
    "SIG CLD:09/11 N OF N4000 BKN 002/006HFT AGL 11/15 MAR BKN 004HFT AGL "
    "N OF N3900 MT ABV 050HFT AMSL BKN 001/010HFT AGL",
    "SIG CLD:N OF N3900 MT ABV 050HFT AMSL BKN 001/010HFT AGL "
    "S OF N3900 LCA BKN 002/012HFT AGL MAR AND COT ISOL/EMBD TCU/CB 020HFT AGL",
    "SFC VIS:09/11 0800M FG 13/15 2000M BR N OF N3900 MT ABV 050HFT AMSL 0400M SN",
    # Garantia com fenómeno partido (EMBD da linha inteira) e outra "LINE"
    "SIG CLD:N OF N3900 MT ABV 050HFT AMSL BKN 001/010HFT AGL S OF N3900 ISOL TCU/CB 020HFT AGL "
    "13/15 EMBD TCU/CB 020HFT AGL",
    "SFC VIS:S OF LINE N3800 W01000 - N4000 W00630 1200M BR "
    "N OF N3900 MT ABV 050HFT AMSL 0400M SN",
    # Coordenada com algarismos a mais noutra linha (7.5.1)
    "SIG CLD:S OF N33900 BKN 002/010HFT AGL N OF N3900 MT ABV 050HFT AMSL BKN 001/010HFT AGL",
])
def test_garantias_nao_anulam_nem_perdem(eng, eng751, corpo):
    bn = _nao_mt_iguais(eng, eng751, _g(corpo))
    for b in _mt(bn):
        assert b.polygon.within(_montanha(eng, 5000).buffer(1e-9))


def test_cb_colado_continua_em_toda_a_fir(eng, eng751):
    # Depois da linha do MT ABV, na mesma subentrada (linha de continuação)
    t = _g("SIG CLD:N OF N3900 MT ABV 050HFT AMSL LCA BKN 002-008/010HFT AGL\n"
           "ISOL TCU/CB 020-030/XXXHFT AGL")
    cb = [b for b in _nao_mt_iguais(eng, eng751, t) if b.cb_solto]
    assert sorted(b.phenomenon for b in cb) == ["BASE_AGL", "CB"]
    for b in cb:
        assert b.polygon.equals(eng.FIR_POLYGON) and b.janela_ambigua and not b.relevo
    # Antes, noutra subentrada (GAMETs reais) e colado a outra nuvem
    t = _g("SIG CLD:N OF N4000 BKN 004HFT AGL ISOL TCU/CB 020HFT AGL "
           "N OF N3900 MT ABV 050HFT AMSL BKN 002/010HFT AGL")
    assert any(b.phenomenon == "CB" and b.cb_solto for b in _nao_mt_iguais(eng, eng751, t))
    # Na mesma linha: a linha fica como na 7.5.1 (DUVIDA), com o CB em toda a FIR
    t = _g("SIG CLD:N OF N3900 MT ABV 050HFT AMSL BKN 002/010HFT AGL ISOL TCU/CB 020HFT AGL")
    assert any(b.phenomenon == "CB" and b.cb_solto for b in eng.parse_gamet(t)[0])


def test_continuacao_fica_com_a_area_da_subentrada(eng, eng751):
    norte = eng.FIR_POLYGON.intersection(box(-30, 39, 10, 60))
    for corpo, fen, v in (
            ("SFC VIS:09/12 N OF N3900 MT ABV 050HFT AMSL LCA 0400M SN\n0800M FG", "VIS", 800),
            ("SIG CLD:09/12 N OF N3900 MT ABV 050HFT AMSL LCA BKN 002HFT AGL\nOVC 004HFT AGL",
             "BASE_AGL", 400)):
        bn = _nao_mt_iguais(eng, eng751, _g(corpo))
        b, = [b for b in bn if not b.relevo]
        assert (b.phenomenon, b.value, b.qualifier, b.window) == (fen, v, "", "09–12Z")
        assert b.polygon.symmetric_difference(norte).area < 1e-6


def test_texto_nao_lido_7_5(eng, eng751):
    """Na área de um texto não lido, um valor de janela terminada no relevo
    continua a contar no resto do período (recortado ao relevo)."""
    t = _g("SFC VIS:09/11 N OF N3900 MT ABV 050HFT AMSL 0400M SN N OF N4100 04X0M FG")
    r = eng.analisar_gamet(t, "manual", agora=_t(13, 30))
    assert any("Campo não interpretado" in md for _tp, md in r["avisos"])
    c, = r["blocos_nao_lidos"]
    assert c.value == 400 and c.relevo == 5000 and c.janela_ambigua
    _p, x = _dec(eng, r, _pts(eng, False))
    for k, (la, lo) in _pts(eng, False):
        esperado = la > 41 and eng._terrain_elevation_ft(lo, la) >= 5000
        assert x[k] == ("NO-GO" if esperado else "GO"), k


def test_no_relevo_o_nivel_deixa_de_ser_base(eng, eng751):
    """A única leitura mais permissiva dentro do relevo: a 7.5.1 lia o próprio
    "050HFT AMSL" como base (0 ft contra o MEF → NO-GO)."""
    t = _g("SIG CLD:N OF N3900 MT ABV 050HFT AMSL BKN 006/010HFT AGL")
    pts = _pts(eng, False)
    n = _dec(eng, eng.analisar_gamet(t, "manual", agora=_t(10)), pts)[0]
    o = _dec(eng751, eng751.analisar_gamet(t, "manual", agora=_t(10)), pts)[0]
    assert {k for k, v in n.items() if v == "MARGINAL"} == RELEVO_5000
    assert set(n.values()) == {"GO", "MARGINAL"}
    assert all(o[k] == "NO-GO" for k in RELEVO_5000)


# --------------------------------------------------------------- propriedade

QUALS = ["N OF N4000", "N OF N3900", "E OF W00800", "N OF N3830 AND W OF W00800", "S OF N3930",
         "BTN N3800 AND N4100", "N OF N3900 E OF W00830", ""]
SUPS = ["", "", "", "LAN", "COT", "MAR AND COT"]
LIMS = ["035HFT", "045HFT", "050HFT", "4400FT", "060HFT", "075HFT"]
JAN = ["", "", "09/11", "12/15"]
VALS = {"VIS": ["0200M SN", "LCA 0400-1000M SN/FG", "1200M BR", "LCA 3000M RA", "6000M"],
        "CLD": ["BKN 002-008/010HFT AGL", "LCA BKN 001/010HFT AGL", "OVC 006/020HFT",
                "BKN 012/030HFT AGL", "LCA BKN 004HFT AGL OVC 010HFT AGL"]}
OUTRAS = {"VIS": ["LCA 4000M RA", "12/15 S OF N4000 0800M FG", "N OF N3830 LCA 2000M BR",
                  "09/11 0800M FG 13/15 2000M BR"],
          "CLD": ["N OF N3715 ISOL TCU/CB 020-035/XXXHFT AGL", "S OF N4000 BKN 004/010HFT AGL",
                  "09/11 N OF N4000 BKN 002/006HFT AGL 11/15 MAR BKN 004HFT AGL",
                  "N OF N4030 BKN 008HFT AGL ISOL TCU/CB 020HFT AGL"]}
CONT = {"VIS": ["\n0800M FG"], "CLD": ["\nISOL TCU/CB 020HFT AGL", "\nOVC 004HFT AGL"]}
DEPOIS_MAU = {"VIS": ["OBSC", "IN CLD", "12/15 0200M FG"],
              "CLD": ["ISOL TCU/CB 020HFT AGL", "OBSC", "BKN 060/080HFT AMSL"]}


def _caso(rng):
    """(campo, texto, linha do MT ABV ou None se é uma forma em dúvida, limiar,
    texto sem essa linha ou None se há continuação)."""
    f = rng.choice(["VIS", "CLD"])
    nome = {"VIS": "SFC VIS:", "CLD": "SIG CLD:"}[f]
    q, s = rng.choice(QUALS), rng.choice(SUPS)
    if not (q or s):
        q = "N OF N3900"
    lim = rng.choice(LIMS)
    linha = " ".join(x for x in (rng.choice(JAN) if q else "", q, s,
                                 f"MT ABV {lim} AMSL", rng.choice(VALS[f])) if x)
    mau = rng.random() < 0.2
    if mau:
        linha += " " + rng.choice(DEPOIS_MAU[f])
    # Sem área própria a linha só é lida a abrir o campo
    antes = rng.choice(OUTRAS[f]) if q and rng.random() < 0.6 else ""
    cont = rng.choice(CONT[f]) if rng.random() < 0.25 else ""
    depois = " " + rng.choice([x for x in OUTRAS[f] if " OF " in x[:12]]) \
        if rng.random() < 0.4 else ""
    outro = " TURB:LCA MOD SFC/FL050" if rng.random() < 0.3 else ""
    corpo = nome + (antes + " " if antes else "") + linha + cont + depois + outro
    sem = None
    if not cont:
        resto = (antes + depois).strip()
        sem = _g(((nome + resto) if resto else "") + outro)
    return f, _g(corpo), linha, int(lim[:-3]) * 100 if "HFT" in lim else int(lim[:-2]), sem


def test_propriedade_contra_7_5_1(eng, eng751):
    rng = random.Random(int(os.environ.get("GAMET_SEMENTE", 76)))
    pts = _pts(eng)
    n_ok = n_duv = n_sem = n_perm = 0
    for _ in range(int(os.environ.get("GAMET_CASOS", 120))):
        f, t, linha, lim, sem = _caso(rng)
        leit = [x for x in eng.leituras_relevo(t) if x[0] == "ok"]
        if not leit:
            for agora in (_t(10), _t(13, 30)):
                _identico(eng, eng751, t, agora=agora)
            n_duv += 1
            continue
        parte = leit[0][2]
        assert len(leit) == 1 and parte.endswith(linha[linha.index("MT ABV"):]) and leit[0][3] == lim, t
        bn, bo = eng.parse_gamet(t)[0], eng751.parse_gamet(t)[0]
        # 1. Os blocos das outras linhas são exactamente os da 7.5.1
        assert _assin(b for b in bn if b.parte != parte) == \
            _assin(b for b in bo if b.parte != parte), t
        # 2. Os da linha: os mesmos valores, na mesma área ∩ relevo, sem o nível
        da_linha = [b for b in bo if b.parte == parte
                    and not (b.phenomenon == "BASE_AMSL" and b.value == lim)]
        novos = [b for b in bn if b.parte == parte]
        chave = lambda b: (b.phenomenon, b.value, b.qualifier, b.surface, b.window,
                           b.janela_ambigua, b.base_max, b.precip, b.sem_ref)
        assert [chave(b) for b in novos] == [chave(b) for b in da_linha] and novos, t
        mont = _montanha(eng, lim)
        for a, b in zip(novos, da_linha):
            assert a.relevo == lim
            assert a.polygon.symmetric_difference(b.polygon.intersection(mont)).area < 1e-6, t
        # 3. Decisões, principal e resto do período
        for agora in (_t(10), _t(13, 30)):
            pn, xn = _dec(eng, eng.analisar_gamet(t, "manual", agora=agora), pts)
            po, xo = _dec(eng751, eng751.analisar_gamet(t, "manual", agora=agora), pts)
            ps = xs = None
            if sem:
                ps, xs = _dec(eng751, eng751.analisar_gamet(sem, "manual", agora=agora), pts)
            # A pior decisão que a linha dá por si (sem o nível lido como base)
            pior = max((GRAV[eng.decision([("BASE" if b.phenomenon == "BASE_AGL" else "VIS",
                                            b.value, b.qualifier, "")])[0]] for b in da_linha))
            for k, (la, lo) in pts:
                no_relevo = eng._terrain_elevation_ft(lo, la) >= lim
                if f == "VIS" and no_relevo:
                    assert GRAV[pn[k]] >= GRAV[po[k]], (t, k)
                    assert GRAV[xn[k]] >= GRAV[xo[k]], (t, k)
                if GRAV[pn[k]] < GRAV[po[k]]:
                    n_perm += 1
                    # No relevo só por o nível já não ser uma base
                    assert not no_relevo or (f == "CLD" and GRAV[pn[k]] >= pior), (t, k)
                assert GRAV[pn[k]] <= GRAV[po[k]], (t, k)       # nunca mais severo
                if not no_relevo and ps:
                    assert pn[k] == ps[k], (t, k, pn[k], ps[k])
                    assert xn[k] == xs[k], (t, k, xn[k], xs[k])
                    n_sem += 1
                if no_relevo and any(b.polygon.buffer(-1e-9).contains(Point(lo, la))
                                     for b in novos):
                    assert GRAV[pn[k]] >= min(pior, GRAV[po[k]]), (t, k)
        n_ok += 1
    assert n_ok > 40 and n_duv > 10 and n_sem > 1000 and n_perm > 50, (n_ok, n_duv, n_sem, n_perm)


# ------------------------------------------------------------------- arquivo

def test_arquivo_manual_identico(eng, eng751):
    """Nenhum GAMET do arquivo congelado (até 30-nov-2026) tem a forma nova."""
    if not (DADOS / "gamets").exists():
        pytest.skip("sem dados/")
    n = 0
    for f in sorted((DADOS / "gamets").rglob("*.txt")):
        t = f.read_text(encoding="utf-8")
        agora = (eng.parse_validity(t)[0] or _t(9)) + timedelta(hours=4.5)
        _identico(eng, eng751, t, f.name, agora=agora)
        n += 1
    assert n > 150


def test_arquivo_hist_identico(eng, eng751):
    if not (DADOS / "indice.json").exists():
        pytest.skip("sem dados/")
    indice = json.loads((DADOS / "indice.json").read_text(encoding="utf-8"))
    n = 0
    for entrada in indice.get("gamets", []):
        f, ini = DADOS / entrada["ficheiro"], eng._iso_utc(entrada.get("inicio"))
        if not f.exists() or not ini:
            continue
        _identico(eng, eng751, f.read_text(encoding="utf-8"), f.name, fonte="arquivo_hist",
                  indice=indice, entrada=entrada, agora=ini + timedelta(hours=3.5))
        n += 1
    assert n > 150
