"""
docs/regras-piloto.md — as regras que os agentes `piloto` lêem em vez do
CLAUDE.md (pedido do Duarte a 21-dez-2026, g.4 do relatório W51). O ficheiro não
pode divergir da app em silêncio: a tabela de regras, os limiares, os 52 pontos,
as superfícies e o MEF são comparados aqui com o motor. Se um teste falha porque
uma regra da app mudou, actualiza o ficheiro (e a lista CASOS), nunca só o teste.
"""
import itertools
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from conftest import build_gamet

RAIZ = Path(__file__).resolve().parent.parent
DOC = (RAIZ / "docs" / "regras-piloto.md").read_text(encoding="utf-8")
PLANO = " ".join(DOC.split())
GRAV = {"GO": 0, "GO COND.": 1, "MARGINAL": 2, "NO-GO": 3}
ALTO = [("SIGMET_ALTO", "U01", "", "")]


def _linhas(cabecalho):
    """Células das linhas da tabela cujo cabeçalho começa por `cabecalho`."""
    ls = DOC.splitlines()
    i = next(k for k, l in enumerate(ls) if l.startswith(cabecalho))
    out = []
    for l in ls[i + 2:]:
        if not l.startswith("|"):
            break
        out.append([c.strip() for c in l.strip().strip("|").split("|")])
    return out


REGRAS = {c: d for c, d in _linhas("| Condição | Decisão |")}


def _ev(t, valores, q="", layer=""):
    return [[(t, v, q, layer)] for v in valores]


# condição do ficheiro → conjuntos de eventos que ela cobre (até ao limiar)
CASOS = {
    "VIS < 1500 m": _ev("VIS", [0, 800, 1499]),
    "VIS < 1500 m com `LCA`": _ev("VIS", [0, 800, 1499], "LCA"),
    "VIS < 5000 m (com ou sem `LCA`)":
        _ev("VIS", [1500, 3000, 4999]) + _ev("VIS", [1500, 3000, 4999], "LCA"),
    "Base das nuvens < 500 ft AGL (com ou sem `LCA`)":
        _ev("BASE", [0, 200, 499]) + _ev("BASE", [0, 200, 499], "LCA"),
    "Base das nuvens < 1000 ft AGL (com ou sem `LCA`)":
        _ev("BASE", [500, 800, 999]) + _ev("BASE", [500, 800, 999], "LCA"),
    "TS `ISOL`": _ev("TS", ["ISOL"]),
    "TS `OCNL`, `FRQ`, `EMBD`, `ISOL/EMBD` ou sem qualificador":
        _ev("TS", ["OCNL", "FRQ", "EMBD", "ISOL_EMBD", "GEN"]),
    "CB `ISOL`": _ev("CB", ["ISOL"]),
    "CB `OCNL`, `FRQ`, `EMBD`, `ISOL/EMBD` ou sem qualificador":
        _ev("CB", ["OCNL", "FRQ", "EMBD", "ISOL_EMBD", "GEN"]),
    "TURB, ICE ou MTW severo (`SEV`, `MOD/SEV`, `HVY`)":
        [e for t in ("TURB", "ICE", "MTW")
         for c in ("", "SFC/FL070", "ABV FL050", "ABV FL099", "FL090/FL150", "FL080/FL120")
         for e in _ev(t, ["SEV"], "", c)]
        + [[("ICE", "SEV", "", "ABV FL120"), ("ICE", "SEV", "", "SFC/FL050")]],
    "TURB, ICE ou MTW severo só a partir do FL100 ou mais alto":
        [e for t in ("TURB", "ICE", "MTW") for c in ("ABV FL100", "FL100/FL150", "ABV FL120")
         for e in _ev(t, ["SEV"], "", c)],
    "TURB ou ICE `MOD`": [e for t in ("TURB", "ICE") for c in ("", "SFC/FL070", "ABV FL100")
                          for e in _ev(t, ["MOD"], "", c)],
    "MTW `MOD`": [e for c in ("", "SFC/FL070", "ABV FL100") for e in _ev("MTW", ["MOD"], "", c)],
    "TURB, ICE ou MTW sem intensidade escrita, só com o nível":
        [e for t in ("TURB", "ICE", "MTW") for c in ("SFC/FL070", "ABV FL120")
         for e in _ev(t, ["SEV"], "", f"{c} (intensidade não escrita)")],
    "Vento à superfície ≥ 30 kt": _ev("WSPD", [30, 31, 60]),
    "SIGWX `SQL`, `FZRA`, `FZDZ`, `DS`, `SS`, `FC`, `TC` ou `GR`":
        _ev("WX", ["SQL", "FZRA", "FZDZ", "DS", "SS", "FC", "TC", "GR"]),
    "`MT OBSC`": _ev("MT_OBSC", ["OBSC"]),
    "Cinzas vulcânicas (`VA`)": _ev("VA", ["VA"]),
    "SIGMET em vigor": _ev("SIGMET", ["U01"]),
    "SIGMET só de TURB, ICE ou MTW severo, todo acima do FL195": [ALTO],
    "SIGMET só de TURB, ICE ou MTW severo, com o limite inferior do FL100 ao FL195":
        [e for c in ("FL100", "FL195") for e in _ev("SIGMET_COND", ["U01"], "", c)],
}
# do outro lado de cada limiar: GO
FORA = (_ev("VIS", [5000, 9999]) + _ev("VIS", [5000], "LCA") + _ev("BASE", [1000, 5000])
        + _ev("BASE", [1000], "LCA") + _ev("WSPD", [0, 29]) + [[]])


def test_a_tabela_tem_exactamente_estas_regras():
    assert set(REGRAS) == set(CASOS)
    assert set(REGRAS.values()) == set(GRAV)


@pytest.mark.parametrize("cond", list(CASOS))
def test_cada_regra_e_a_da_app(eng, cond):
    for ev in CASOS[cond]:
        assert eng.decision(ev)[0] == REGRAS[cond], ev


def test_fora_dos_limiares_da_go(eng):
    for ev in FORA:
        assert eng.decision(ev)[0] == "GO", ev


def test_combinacoes_a_pior(eng):
    """"Em cada ponto conta a pior de todas as condições" — pares de regras.
    Excepção de sempre: a VIS usa a geral ou a LCA, e a mais baixa decide."""
    um = [(ev, REGRAS[c]) for c, evs in CASOS.items() for ev in evs[:2]]
    for (a, da), (b, db) in itertools.combinations(um, 2):
        assert eng.decision(a + b)[0] == max((da, db), key=GRAV.get), (a, b)


def test_a_app_nao_tem_fenomenos_fora_do_ficheiro(eng, app_path):
    """Um fenómeno novo em `decision()` obriga a uma regra nova no ficheiro."""
    src = app_path.read_text(encoding="utf-8")
    i = src.index("\ndef decision(events):")
    corpo = src[i:src.index("\ndef ", i + 5)]
    na_app = set(re.findall(r'\bt == "([A-Z_]+)"', corpo))
    no_doc = {ev[0][0] for evs in CASOS.values() for ev in evs}
    assert na_app == no_doc | {"AIRMET"}      # AIRMET ilegível: texto da secção 1
    assert eng.decision([("AIRMET", "1", "", "")])[0] == "MARGINAL"
    assert "Fenómeno que não se perceba: MARGINAL" in PLANO
    assert set(eng.TS_RISK) == {"ISOL", "OCNL", "FRQ", "EMBD", "ISOL_EMBD", "GEN"}
    linha, = [c for c in REGRAS if c.startswith("SIGWX")]
    assert set(re.findall(r"`([A-Z]+)`", linha)) == set(eng._SIGWX_SEVEROS)


def test_constantes_do_texto(eng):
    assert f"alargada **{eng._SIGMET_MARGEM_NM} NM**" in PLANO
    assert f"**{eng._COT_KM:g} km** para cada lado da costa" in PLANO
    assert f"a partir do FL{eng._COND_MIN_FL}" in PLANO
    assert f"{eng._COND_MARGEM_FL * 100} ft abaixo do limite inferior" in PLANO
    lim = eng._COND_MIN_FL + 20
    assert f"`ABV FL{lim}` → \"GO abaixo do FL{lim - eng._COND_MARGEM_FL}\"" in PLANO
    assert f"acima do FL{eng._SIGMET_VFR_MAX_FL}" in PLANO
    assert eng._RESTO_MARGEM == timedelta(hours=1) and "conta durante **1 h** depois de acabar" in PLANO


def test_os_52_pontos(eng):
    linhas = _linhas("| Nome | Indicativo |")
    assert len(linhas) == len(eng.AERODROMES) == 52
    doc = {f"{n} ({c})": (la, lo, gm, sup, mef) for n, c, la, lo, gm, sup, mef in linhas}
    assert set(doc) == set(eng.AERODROMES)
    for nome, (la, lo) in eng.AERODROMES.items():
        dla, dlo, gm, sup, mef = doc[nome]
        assert (float(dla), float(dlo)) == (la, lo), nome
        g = [int(x) for x in re.fullmatch(r"(\d\d)°(\d\d)'N (\d{3})°(\d\d)'W", gm).groups()]
        assert abs(g[0] + g[1] / 60 - la) <= 0.0084 and abs(g[2] + g[3] / 60 + lo) <= 0.0084, nome
        na_app = [s for s in ("LAN", "COT", "MAR")
                  if eng.surface_polygon(s).contains(eng.Point(lo, la))]
        assert sup.split(" + ") == na_app, nome
        assert int(mef) == eng._terrain_elevation_ft(lo, la), nome


def test_mef_por_quadricula(eng):
    cab = next(l for l in DOC.splitlines() if l.startswith("| Latitude (de – a)"))
    lons = [-int(x) for x in re.findall(r"(\d+)–\d+°W", cab)]
    doc = {}
    for la_txt, *vals in _linhas("| Latitude (de – a)"):
        g, m = re.match(r"(\d\d)°(\d\d)'", la_txt).groups()
        assert len(vals) == len(lons)
        doc.update({(int(g) + int(m) / 60, lo): int(v) for lo, v in zip(lons, vals) if v != "—"})
    assert doc == eng._TERRAIN_MAX_FT
    assert (eng._TILE_LAT, eng._TILE_LON) == (0.5, 1.0)


# -------------------------------------------- as regras em texto, na app

def _dec(eng, corpo, h=10, **kw):
    r = eng.analisar_gamet(build_gamet("SECN I " + corpo, validity="200900/201500", **kw),
                           "manual", agora=datetime(2026, 12, 20, h, tzinfo=timezone.utc))
    return r, {n: eng.find_region_for_point(r["regioes"], *p)["decision"]
               for n, p in eng.AERODROMES.items()}


def test_cb_colado_e_lca_na_app(eng):
    # O exemplo do ficheiro: o CB conta em toda a FIR
    ex = "N OF N4000 BKN 008/012HFT AGL ISOL TCU/CB 020/XXXHFT AGL"
    assert ex in PLANO
    r, d = _dec(eng, f"SIG CLD:{ex}")
    assert set(d.values()) == {REGRAS["CB `ISOL`"]}
    # Com área própria, só nela
    _, d = _dec(eng, "SIG CLD:N OF N4100 BKN 012/020HFT AGL N OF N4000 ISOL TCU/CB 020/XXXHFT AGL")
    assert all((x == "MARGINAL") == (eng.AERODROMES[n][0] > 40) for n, x in d.items())


def test_mt_abv_na_app(eng):
    assert "MEF ≥ esse nível" in PLANO and "sem folga" in PLANO
    for corpo in ("SFC VIS:N OF N3900 MT ABV 050HFT AMSL 0400-1000M SN",
                  "SIG CLD:N OF N3900 MT ABV 050HFT AMSL LCA BKN 002-008/010HFT AGL",
                  "SFC VIS:N OF N3900 LCA 5000M RA MT ABV 050HFT AMSL 0400M SN"):
        _, d = _dec(eng, corpo)
        mef = {f"{n} ({c})": int(m) for n, c, *_, m in _linhas("| Nome | Indicativo |")}
        assert d == {n: "NO-GO" if la > 39 and mef[n] >= 5000 else "GO"
                     for n, (la, _) in eng.AERODROMES.items()}, corpo


def test_sigmet_so_referido_e_coordenada_impossivel(eng):
    _, d = _dec(eng, "SFC VIS:NIL", sigmet="U02")
    assert set(d.values()) == {"NO-GO"}
    _, d = _dec(eng, "SIG CLD:S OF N3390 BKN 002/010HFT AGL")
    assert set(d.values()) == {"NO-GO"}


# ------------------------------------------------ o ficheiro serve os pilotos

def test_nao_conta_como_a_app_le():
    baixo = DOC.lower()
    for proibido in ("a app", "parser", "app.py", "claude.md", "versão", "duarte", "aviso",
                     "limiar", "regex", "test_"):
        assert proibido not in baixo, proibido
    assert not re.search(r"\b\d\.\d(?:\.\d)?\b(?!\d)", "\n".join(
        l for l in DOC.splitlines() if not l.startswith("|")))      # nem números de versão
    assert not re.search(r"\b\d{6}/\d{6}\b|\b(?:jan|fev|mar|abr|mai|jun|jul|ago|set|out|nov|dez)-20", baixo)


def test_o_agente_piloto_so_le_este_ficheiro():
    ag = (RAIZ / ".claude" / "agents" / "piloto.md").read_text(encoding="utf-8")
    assert "docs/regras-piloto.md" in ag
    proib = ag[ag.index("**Proibido**"):ag.index("- **Às cegas.**")]
    for f in ("CLAUDE.md", "app.py", "tests/", "dados/", "scripts/"):
        assert f in proib
    assert not re.search(r"CLAUDE\.md|app\.py", ag.replace(proib, ""))
