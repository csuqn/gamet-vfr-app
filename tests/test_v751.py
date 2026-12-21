"""
7.5.1 — coordenada com algarismos a mais num qualificador do GAMET (decisão do
Duarte a 18-dez-2026).

Caso real: GAMET 171500/172100 de 17-dez-2026, "SIG CLD:N OF N39300 LAN LCA BKN
002-004/012HFT AGL". A app lia os primeiros algarismos (N3930) e ignorava o
resto em silêncio; a leitura é a provável, mas "S OF N33900" (provável N3900)
ficava N3390, fora da FIR, e o fenómeno era descartado sem aviso (optimista).

Regra (só `N/S OF Nddddd…` e `E/W OF Wdddddd…`): a leitura mantém-se, sempre com
o aviso "Coordenada com algarismos a mais"; se a área ficar vazia (fora da FIR,
ou sem nada em comum com os outros qualificadores/superfície da linha), ou se os
minutos lidos forem ≥ 60, os valores contam em toda a FIR (na superfície escrita).

Comparado com o motor da 7.5 (`tests/referencia/app_7_5.py`, cópia fixa do
`app.py` do main c9119ad; não editar): nunca mais permissivo, nem no resto do
período; idêntico sem coordenadas com algarismos a mais.
"""
import importlib.util
import json
import os
import random
import re
import types
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

import conftest
from conftest import build_gamet

REF = Path(__file__).resolve().parent / "referencia" / "app_7_5.py"
RAIZ = Path(__file__).resolve().parent.parent
DADOS = conftest.DADOS_TESTES
GRAV = {"GO": 0, "GO COND.": 1, "MARGINAL": 2, "NO-GO": 3}
GRELHA = [(36.95 + 0.3 * i, -9.85 + 0.3 * j) for i in range(18) for j in range(12)]
TITULO = "Coordenada com algarismos a mais"

G171500 = (
    'LPPC GAMET VALID 171500/172100 LPPT- LPPC LISBOA FIR/MAINLAND AREA BLW FL150 SECN I '
    'SFC VIS:LCA 3000-5000M RA/BR SIG CLD:N OF N39300 LAN LCA BKN 002-004/012HFT AGL N OF '
    'N3900 ISOL TCU/CB 018-035/XXXHFT AGL ICE:N OF N3830 LCA MOD ABV FL060 TURB:17/21 N OF '
    'N3900 LCA MOD/SEV SFC/FL090 SIGMET APPLICABLE: AT TIME OF ISSUE NIL SECN II PSYS:18 '
    'N5700 W01200 - N4300 W00900 L 973HPA MOV E NC CLD:SCT/BKN SC/CU 012-020/030HFT AGL '
    'SCT/BKN AC/AS 060-090/100-130HFT AMSL WIND/T: BRAGANCA PORTO VISEU N4145 W00645 N4115 '
    'W00840 N4045 W00750 1000FT AGL 230/020KT PS03 200/023KT PS09 230/017KT PS05 2000FT AGL '
    '240/025KT PS01 220/027KT PS07 240/021KT PS03 5000FT AGL 260/030KT MS03 250/029KT PS02 '
    '260/027KT MS02 FL100 280/036KT MS06 290/034KT MS06 290/033KT MS06 FL150 310/043KT MS14 '
    '310/043KT MS13 320/042KT MS12 FZLVL: 5600FT AMSL 6200FT AMSL 5500FT AMSL LISBOA EVORA '
    'FARO N3845 W00908 N3830 W00752 N3700 W00800 1000FT AGL 260/014KT PS10 270/015KT PS09 '
    '290/013KT PS12 2000FT AGL 260/017KT PS08 270/016KT PS06 300/014KT PS09 5000FT AGL '
    '280/020KT PS03 290/018KT PS01 290/020KT PS03 FL100 320/025KT MS06 300/027KT MS07 '
    '300/022KT MS06 FL150 330/029KT MS10 330/026KT MS12 310/023KT MS13 FZLVL: 6600FT AMSL '
    '6600FT AMSL 7100FT AMSL MNM QNH:1007HPA=')


@pytest.fixture(scope="module")
def eng75():
    mod = types.ModuleType("motor_7_5")
    mod.__dict__["__file__"] = str(REF)
    exec(compile(conftest._extract_engine_ref(REF.read_text(encoding="utf-8")), str(REF), "exec"),
         mod.__dict__)
    return mod


def _t(h, m=0):
    return datetime(2026, 12, 17, h, m, tzinfo=timezone.utc)


def _sint(corpo):
    return build_gamet("SECN I " + corpo, validity="171500/172100")


def _dec(eng, regioes, p):
    g = eng.find_region_for_point(regioes, *p)
    return g["decision"] if g else None


def _pts(eng, grelha=True):
    pts = list(eng.AERODROMES.items())
    if grelha:
        pts += [(f"g{la:.2f},{lo:.2f}", (la, lo)) for la, lo in GRELHA
                if eng.FIR_POLYGON.contains(eng.Point(lo, la))]
    return pts


def _igual(g, h):
    return g.symmetric_difference(h).area < 1e-6


def _avisos(r):
    return [md for t, md in r["avisos"] if TITULO in md and t == "aviso"]


def _contagem(eng, r):
    ds = [_dec(eng, r["regioes"], p) for p in eng.AERODROMES.values()]
    return {d: ds.count(d) for d in set(ds)}


def _nunca_mais_permissivo(eng, eng75, g, agoras, pts, **kw):
    """Decisão, resto do período e linha do tempo nunca abaixo da 7.5; cada
    bloco da 7.5 está contido num da 7.5.1. Devolve o nº de pontos mais severos."""
    mais = 0
    for agora in agoras:
        rn = eng.analisar_gamet(g, kw.get("fonte", "manual"), agora=agora, **kw.get("args", {}))
        ro = eng75.analisar_gamet(g, kw.get("fonte", "manual"), agora=agora, **kw.get("args", {}))
        for nome, p in pts:
            dn, do = _dec(eng, rn["regioes"], p), _dec(eng75, ro["regioes"], p)
            assert GRAV[dn] >= GRAV[do], (g, nome, do, dn)
            mais += dn != do
            # (sem resto do período vale a decisão principal)
            fn = (eng.resto_par(rn, ponto=p) or (None, dn))[1]
            fo = (eng75.resto_par(ro, ponto=p) or (None, do))[1]
            assert GRAV[fn] >= GRAV[fo], (g, agora, nome, "resto", fo, fn)
            tn = _tempo(eng, rn, p)
            to = _tempo(eng75, ro, p)
            for h in range(12):
                t = rn["ini"] + timedelta(minutes=30 * h + 15)
                assert GRAV[_no_tempo(tn, t)] >= GRAV[_no_tempo(to, t)], (g, nome, t)
        for bo in ro["blocos"]:
            assert any(eng._domina(bn, bo) for bn in rn["blocos"]), (g, bo.phenomenon, bo.value)
    return mais


def _tempo(eng, r, p):
    """[(ini, fim, decisão do ponto)] nos troços da linha do tempo."""
    if "_linha_tempo" not in r:
        eng.linha_da_regiao(r, 0)
    tro = r["_linha_tempo"] or [{"ini": r["ini"], "fim": r["fim"], "regioes": r["regioes"]}]
    return [(t["ini"], t["fim"], _dec(eng, t["regioes"], p)) for t in tro]


def _no_tempo(tro, t):
    return next(d for a, z, d in tro if a <= t < z)


def _identico(rn, ro, nome=""):
    """Resultado igual ao da 7.5 (blocos, regiões, resto, avisos)."""
    def assin(gs):
        return [(g["decision"], sorted(g["reasons"]), sorted(map(str, g["notas"])),
                 round(g["polygon"].area, 9)) for g in gs]
    assert assin(rn["regioes"]) == assin(ro["regioes"]), nome
    assert [(repr(b)) for b in rn["blocos"]] == [(repr(b)) for b in ro["blocos"]], nome
    # (7.6.1) a frase do aviso "MT ABV não interpretado" mudou: só texto
    assert conftest.avisos_redaccao_761(rn["avisos"]) == ro["avisos"], nome
    assert (rn["resto"] is None) == (ro["resto"] is None), nome
    if rn["resto"]:
        assert assin(rn["resto"]["regioes"]) == assin(ro["resto"]["regioes"]), nome


# ---------------------------------------------------------------- GAMET real

def test_referencia(eng, eng75):
    assert eng75.APP_VERSION == "7.5"
    assert tuple(int(x) for x in eng.APP_VERSION.split(".")) >= (7, 5, 1)


def test_texto_real_igual_ao_arquivo():
    f = RAIZ / "dados/gamets/2026/12/20261217T1444Z_171500-172100_d66c3440d3.txt"
    if not f.exists():
        pytest.skip("sem o arquivo (dados/)")
    assert f.read_text(encoding="utf-8").strip() == G171500


def test_gamet_real(eng, eng75):
    rn = eng.analisar_gamet(G171500, "manual", agora=_t(16))
    ro = eng75.analisar_gamet(G171500, "manual", agora=_t(16))
    for nome, p in eng.AERODROMES.items():
        assert _dec(eng, rn["regioes"], p) == _dec(eng75, ro["regioes"], p), nome
    assert _contagem(eng, rn) == {"NO-GO": 32, "MARGINAL": 20}
    (md,) = _avisos(rn)
    assert "SIG CLD: N OF N39300 LAN LCA BKN 002-004/012HFT AGL" in md
    assert "`N39300` lida como **N3930**" in md and "onfirma" in md
    assert "conta com essa leitura" in md and "toda a FIR" not in md
    assert [a for a in rn["avisos"] if TITULO not in a[1]] == ro["avisos"]   # o resto igual
    assert not _avisos(ro)
    assert eng.titulo_aviso(md) == TITULO
    assert eng.etiqueta_aviso("aviso", md) == "verificar"
    assert not eng.aviso_visivel("aviso", md)


def _analisar_mod():
    spec = importlib.util.spec_from_file_location("analisar_751", RAIZ / "scripts" / "analisar.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_script_analisar(eng):
    an = _analisar_mod()
    assert an.analisar(eng, G171500)["alertas"] == [
        "Coordenada com algarismos a mais (N39300 lida como N3930) → "
        "SIG CLD: N OF N39300 LAN LCA BKN 002-004/012HFT AGL"]
    (a,) = an.analisar(eng, _sint("SIG CLD:S OF N33900 BKN 002/010HFT AGL"))["alertas"]
    assert a.startswith("Coordenada com algarismos a mais (N33900 sem leitura possível; "
                        "conta em toda a FIR) → ")
    # Um BTN com algarismos a mais não é lido por esta regra: continua assinalado
    al = an.analisar(eng, _sint("SIG CLD:BTN N38000 AND N3900 BKN 002/010HFT AGL"))["alertas"]
    assert "Palavras desconhecidas: N38000" in al
    assert not any(TITULO in x for x in al)


# ---------------------------------------------------------------- toda a FIR

@pytest.mark.parametrize("qual, lida, texto", [
    ("S OF N33900", "N3390", "não tem leitura possível"),          # minutos ≥ 60
    ("N OF N38900", "N3890", "não tem leitura possível"),
    ("E OF W007700", "W00770", "não tem leitura possível"),
    ("S OF N33000", "N3300", "fora da área do GAMET"),             # fora da FIR
    ("N OF N430000", "N4300", "fora da área do GAMET"),
    ("W OF W012000", "W01200", "fora da área do GAMET"),
    ("E OF W0050000", "W00500", "fora da área do GAMET"),
])
def test_sem_area_toda_a_fir(eng, eng75, qual, lida, texto):
    g = _sint(f"SIG CLD:{qual} BKN 002/010HFT AGL")
    r = eng.analisar_gamet(g, "manual", agora=_t(16))
    (b,) = r["blocos"]
    assert (b.phenomenon, b.value) == ("BASE_AGL", 200) and _igual(b.polygon, eng.FIR_POLYGON)
    assert _contagem(eng, r) == {"NO-GO": 52}
    (md,) = _avisos(r)
    assert lida in md and texto in md and "contam em **toda a FIR**." in md
    _nunca_mais_permissivo(eng, eng75, g, [_t(16)], _pts(eng))


def test_a_falha_na_7_5(eng75):
    r = eng75.analisar_gamet(_sint("SIG CLD:S OF N33900 BKN 002/010HFT AGL"), "manual",
                             agora=_t(16))
    assert r["blocos"] == [] and _contagem(eng75, r) == {"GO": 52}
    assert [t for t, _ in r["avisos"]] == ["info"]         # só "SIGMETs não verificados"


@pytest.mark.parametrize("sup, rotulo", [("LAN", "terra"), ("MAR", "o mar"),
                                         ("COT", "a faixa costeira"),
                                         ("MAR AND COT", "a costa e o mar")])
@pytest.mark.parametrize("qual", ["S OF N33900", "S OF N33000"])
def test_toda_a_fir_na_superficie_escrita(eng, qual, sup, rotulo):
    r = eng.analisar_gamet(_sint(f"SIG CLD:{qual} {sup} BKN 002/010HFT AGL"), "manual",
                           agora=_t(16))
    sp = eng.surface_polygon("/".join(s for s in ("COT", "LAN", "MAR") if s in sup))
    assert r["blocos"]
    for b in r["blocos"]:
        assert _igual(b.polygon, eng.FIR_POLYGON.intersection(sp))
    (md,) = _avisos(r)
    assert f"contam em **toda a FIR** (só sobre {rotulo})" in md


def test_vazia_so_com_a_superficie(eng, eng75):
    # E de W00630 só há terra (nenhum mar): MAR fica vazio → MAR em toda a FIR
    g = _sint("SIG CLD:E OF W006300 MAR BKN 002/010HFT AGL")
    assert eng75.parse_gamet(g)[0] == []
    (b,) = eng.parse_gamet(g)[0]
    assert _igual(b.polygon, eng.FIR_POLYGON.intersection(eng.surface_polygon("MAR")))
    # Parte com área + parte sem área, na mesma linha
    g = _sint("SIG CLD:E OF W006300 LAN LCA BKN 002/010HFT AGL MAR BKN 003/010HFT AGL")
    r = eng.analisar_gamet(g, "manual", agora=_t(16))
    por = {b.value: b.polygon for b in r["blocos"]}
    assert por[300].contains(eng.FIR_POLYGON.intersection(eng.surface_polygon("MAR")).buffer(-1e-6))
    assert por[200].area < 0.5
    (md,) = _avisos(r)
    assert "os valores sem área contam em **toda a FIR**" in md
    assert "os outros contam com essa leitura" in md


# ---------------------------------------------------------------- leitura mantida

@pytest.mark.parametrize("mais, normal, lida", [
    ("N OF N39300", "N OF N3930", "N3930"), ("S OF N393000", "S OF N3930", "N3930"),
    ("E OF W008000", "E OF W00800", "W00800"), ("W OF W0083000", "W OF W00830", "W00830"),
    ("N OF N4000 AND E OF W008000", "N OF N4000 AND E OF W00800", "W00800"),
    ("N OF N39300 AND E OF W00800", "N OF N3930 AND E OF W00800", "N3930"),
    ("N OF N39300 E OF W008000", "N OF N3930 AND E OF W00800", "N3930"),
])
def test_leitura_mantida(eng, eng75, mais, normal, lida):
    g = _sint(f"SFC VIS:{mais} 0800M FG")
    r = eng.analisar_gamet(g, "manual", agora=_t(16))
    (b,) = r["blocos"]
    assert _igual(b.polygon, eng.extract_polygon(normal))
    (md,) = _avisos(r)
    assert f"lida como **{lida}**" in md and "toda a FIR" not in md
    if mais.endswith("W008000") and "N39300" in mais:
        assert "`N39300` lida como **N3930**; `W008000` lida como **W00800**" in md
    assert _nunca_mais_permissivo(eng, eng75, g, [_t(16)], _pts(eng)) == 0


@pytest.mark.parametrize("qual", [
    # sem área comum (a 7.5 dava a união, ou só a outra coordenada)
    "S OF N33000 AND E OF W00800", "N OF N40000 AND S OF N3900",
    "N OF N4000 AND S OF N39000", "S OF N33900 AND E OF W00800",
    "E OF W00800 AND N OF N38900",
    # mais algarismos do que a junção por AND conhece: a área fica noutra linha
    "S OF N330000 AND E OF W00800", "S OF N339000 E OF W00800",
    "N OF N400000 AND S OF N3900", "E OF W006300 AND W OF W00900",
])
def test_duas_coordenadas_sem_area_comum(eng, eng75, qual):
    g = _sint(f"SIG CLD:{qual} BKN 002/010HFT AGL")
    r = eng.analisar_gamet(g, "manual", agora=_t(16))
    assert all(_igual(b.polygon, eng.FIR_POLYGON) for b in r["blocos"]) and r["blocos"]
    (md,) = _avisos(r)
    assert "contam em **toda a FIR**" in md and qual.split()[-1] in md
    assert _nunca_mais_permissivo(eng, eng75, g, [_t(16)], _pts(eng)) > 0


@pytest.mark.parametrize("qual, conta", [
    ("N OF N393000 AND E OF W00800", "E OF W00800"),
    ("E OF W008000 AND N OF N4000", "N OF N4000"),
    ("N OF N4000 AND E OF W008000 AND S OF N4100", "S OF N4100"),
])
def test_coordenada_separada_do_resto_da_area(eng, eng75, qual, conta):
    # A junção por AND só conhece até 5 algarismos: como na 7.5, conta só a
    # área da linha seguinte (maior do que a intersecção); o aviso di-lo
    g = _sint(f"SIG CLD:{qual} BKN 002/010HFT AGL")
    r = eng.analisar_gamet(g, "manual", agora=_t(16))
    (b,) = r["blocos"]
    assert _igual(b.polygon, eng.extract_polygon(conta))
    (md,) = _avisos(r)
    assert "conta só com as outras coordenadas da linha (área maior)" in md
    assert _nunca_mais_permissivo(eng, eng75, g, [_t(16)], _pts(eng)) == 0


def test_dois_campos_dois_avisos(eng):
    r = eng.analisar_gamet(_sint("SFC VIS:N OF N39300 0800M FG SIG CLD:S OF N33900 LAN BKN "
                                 "002/010HFT AGL"), "manual", agora=_t(16))
    a, b = _avisos(r)
    assert "SFC VIS: N OF N39300" in a and "toda a FIR" not in a
    assert "SIG CLD: S OF N33900" in b and "toda a FIR" in b


# ---------------------------------------------------------------- herança, janelas, partes

def test_heranca_da_area(eng, eng75):
    # Linha de continuação e parte cortada por janela herdam a área
    for corpo in ("SIG CLD:S OF N33900 BKN 008/010HFT AGL\nBKN 002/010HFT AGL",
                  "SIG CLD:S OF N33000 BKN 008/010HFT AGL 18/20 BKN 002/010HFT AGL"):
        blocos = eng.parse_gamet(_sint(corpo))[0]
        assert sorted(b.value for b in blocos) == [200, 800]
        assert all(_igual(b.polygon, eng.FIR_POLYGON) for b in blocos)
        _nunca_mais_permissivo(eng, eng75, _sint(corpo), [_t(16)], _pts(eng))
    # Mas não passa para a subentrada nem para o campo seguintes
    blocos = eng.parse_gamet(_sint(
        "SIG CLD:S OF N33900 BKN 002/010HFT AGL N OF N4100 BKN 003/010HFT AGL ICE:MAR MOD "
        "FL060/FL090"))[0]
    por = {b.value: b.polygon for b in blocos}
    assert _igual(por[300], eng.extract_polygon("N OF N4100"))
    assert _igual(por["MOD"], eng.FIR_POLYGON.intersection(eng.surface_polygon("MAR")))


def test_janelas(eng, eng75):
    g = _sint("SIG CLD:15/17 S OF N33000 BKN 002/010HFT AGL 18/20 LAN BKN 008/010HFT AGL")
    blocos = eng.parse_gamet(g)[0]
    assert [(b.value, b.window, b.janela_ambigua) for b in blocos] == [
        (200, "15–17Z", False), (800, "18–20Z", False)]
    r = eng.analisar_gamet(g, "manual", agora=_t(19))
    assert r["resto"]["decisao"] == "MARGINAL"             # o BKN 002 das 15–17Z já passou
    _nunca_mais_permissivo(eng, eng75, g, [_t(16), _t(18, 30), _t(19), _t(20, 30)], _pts(eng))


def test_cb_colado_continua_todo_o_periodo(eng, eng75):
    # 4.9: o CB colado a outra nuvem vale em toda a FIR e todo o período. Com
    # N38900 (minutos impossíveis) a área passa a toda a FIR, mas o CB não pode
    # ficar com a janela 18–21Z (a 7.5 contava-o sempre no resto do período)
    g = _sint("SIG CLD:15/17 N OF N38900 LCA BKN 002-008/010HFT AGL ISOL TCU/CB "
              "018-030/XXXHFT AGL")
    (cb,) = [b for b in eng.parse_gamet(g)[0] if b.phenomenon == "CB"]
    assert cb.window == "" and cb.janela_ambigua and cb.cb_solto
    r = eng.analisar_gamet(g, "manual", agora=_t(19))
    assert r["resto"]["decisao"] == "MARGINAL"
    _nunca_mais_permissivo(eng, eng75, g, [_t(16), _t(19)], _pts(eng))


@pytest.mark.parametrize("qual", ["S OF N36900", "S OF N33000", "N OF N38900", "N OF N39300"])
def test_mt_abv(eng, eng75, qual):
    # Sem área conhecida o valor do MT ABV conta em toda ela, sem LCA
    g = _sint(f"SFC VIS:{qual} LAN LCA 6000M MT ABV 035HFT AMSL 0200M SN")
    (b,) = [b for b in eng.parse_gamet(g)[0] if b.value == 200]
    assert b.qualifier == ""
    lan = eng.FIR_POLYGON.intersection(eng.surface_polygon("LAN"))
    if qual == "N OF N39300":
        assert b.relevo == 3500 and b.polygon.area < lan.area / 2   # como na 7.5
    else:
        assert _igual(b.polygon, lan)
    _nunca_mais_permissivo(eng, eng75, g, [_t(16)], _pts(eng))


def test_texto_nao_lido_na_area(eng, eng75):
    # 7.5: a área do texto não lido também passa a toda a FIR
    g = _sint("SFC VIS:15/17 0800M FG SIG CLD:S OF N33000 BKN 002/010HTX AGL")
    r = eng.analisar_gamet(g, "manual", agora=_t(19))
    ((txt, area),) = r["areas_nao_lidas"]
    assert "N33000" in txt and _igual(area, eng.FIR_POLYGON)
    assert r["blocos_nao_lidos"]
    (md,) = _avisos(r)
    assert "não leu nenhum valor nessa área" in md
    _nunca_mais_permissivo(eng, eng75, g, [_t(16), _t(19)], _pts(eng))


# ---------------------------------------------------------------- Secção II

def _sec2(cld):
    return (conftest.HDR.format(v="171500/172100") + "SECN I SIG CLD:NIL SIGMET APPLICABLE: AT "
            f"TIME OF ISSUE NIL SECN II PSYS:18 N5700 W001500 - N43000 W00900 L 973HPA CLD:{cld} "
            "MNM QNH:1013HPA=")


def test_secao_2_nunca_perde_bases(eng, eng75):
    def pontos(m, t):
        return {(b, ref, p) for b, ref, _, _, ps, *_ in m.nuvens_baixas_secn2(t)[1] for p in ps}
    for cld in ("S OF N33900 SCT ST 004/010HFT AGL", "N OF N39300 SCT ST 004/010HFT AGL",
                "S OF N33000 LAN BKN ST 006/010HFT AGL N OF N4000 SCT ST 005/010HFT AGL",
                "N OF LINE N3800 W01000 - N4000 W00630 SCT SC 004/010HFT AGL S OF N33000 "
                "BKN AC 006/010HFT AGL"):
        t = _sec2(cld)
        assert pontos(eng, t) >= pontos(eng75, t), cld
        r = eng.analisar_gamet(t, "manual", agora=_t(16))
        assert not _avisos(r) and _contagem(eng, r) == {"GO": 52}
        (nota,) = [md for _, md in r["avisos"] if "Nuvens baixas na Secção II" in md]
        assert "**algarismos a mais**" in nota
        assert ("foi lida como **toda a FIR**" in nota) is ("N33" in cld), cld
    assert len(pontos(eng, _sec2("S OF N33900 SCT ST 004/010HFT AGL"))) == 52


def test_psys_nao_avisa(eng, eng75):
    t = _sec2("SCT SC 020/030HFT AGL")
    assert eng.coordenadas_a_mais(t) == []
    _identico(eng.analisar_gamet(t, "manual", agora=_t(16)),
              eng75.analisar_gamet(t, "manual", agora=_t(16)))


# ---------------------------------------------------------------- o que não muda

@pytest.mark.parametrize("corpo", [
    "SIG CLD:N OF N3930 LAN BKN 002/010HFT AGL", "SIG CLD:E OF W00800 BKN 002/010HFT AGL",
    "SIG CLD:W OF W0800 BKN 002/010HFT AGL", # ("S OF N3390", minutos impossíveis: desde a 7.6.1 toda a FIR — test_v761.py)
    "SIG CLD:S OF N38 BKN 002/010HFT AGL", "SIG CLD:NW OF N39300 BKN 002/010HFT AGL",
    "SIG CLD:BTN N3800 AND N3900 BKN 002/010HFT AGL",
    "SIG CLD:BTN N38000 AND N39000 BKN 002/010HFT AGL",
    "SIG CLD:BTN N3800 AND N39300 BKN 002/010HFT AGL",
    "SIG CLD:S BTN N3720 - N38000 BKN 002/010HFT AGL",
    "SIG CLD:N OF LINE N3800 W01000 - N4000 W00630 BKN 002/010HFT AGL",
    "SIG CLD:N OF LINE N38000 W01000 - N4000 W006300 BKN 002/010HFT AGL",
    "SFC WIND:N OF N3900 320/035G045KT", "SFC VIS:15/17 N OF N3900 1200-5000M FG",
    "TURB:MOD SFC/FL090 ICE:MOD FL060/FL100", "SIG CLD:ENTIRE FIR BKN 010/015HFT AGL",
])
def test_formas_que_nao_mudam(eng, eng75, corpo):
    g = _sint(corpo)
    assert eng.coordenadas_a_mais(g) == []
    for h in (16, 19):
        _identico(eng.analisar_gamet(g, "manual", agora=_t(h)),
                  eng75.analisar_gamet(g, "manual", agora=_t(h)), corpo)


@pytest.mark.parametrize("qual", ["S OF N33900", "N OF N39300", "E OF W008000",
                                  "W OF W0120000", "S OF N33900 AND E OF W00800"])
@pytest.mark.parametrize("tipo, fen", [("SIGMET U01", "SEV TURB FCST {} SFC/FL080"),
                                       ("AIRMET 1", "SFC VIS 0800M FG FCST {}")])
def test_boletins_iguais_a_7_5(eng, eng75, tipo, fen, qual):
    b = (f"LPPC {tipo} VALID 171500/171900 LPPT- LPPC LISBOA FIR {fen.format(qual)} "
         "STNR NC=")
    kw = dict(boletins=[b], boletins_at=_t(16), agora=_t(16))
    g = _sint("SFC VIS:NIL")
    _identico(eng.analisar_gamet(g, "ipma", **kw), eng75.analisar_gamet(g, "ipma", **kw), b)


# ---------------------------------------------------------------- casos gerados

_COORD_NORMAL = ["N OF N4000", "S OF N3900", "E OF W00800", "W OF W00830"]
_COORD_A_MAIS = ["N OF N39300", "S OF N33900", "S OF N33000", "N OF N38900", "S OF N390000",
                 "N OF N410000", "E OF W008000", "W OF W008300", "E OF W006300", "W OF W0120000",
                 "E OF W007900", "S OF N339000"]
_SUP = ["", "", "", "LAN", "MAR", "COT", "LAN AND COT"]
_JAN = ["", "", "15/17", "17/19", "18/21"]
_VALORES = {
    "SFC VIS": ["0800M FG", "LCA 0500-5000M BR", "3000M BR", "LCA 6000M MT ABV 035HFT AMSL "
                "0200M SN", "XYZ 12"],
    "SIG CLD": ["BKN 002/010HFT AGL", "LCA BKN 004-008/012HFT AGL", "BKN 060/090HFT AMSL",
                "ISOL TCU/CB 020/XXXHFT AGL", "LCA BKN 008/010HFT AGL ISOL TCU/CB 018/XXXHFT AGL",
                "OVC 001/HTX"],
    "TURB": ["MOD SFC/FL060", "SEV SFC/FL060"],
    "ICE": ["SEV ABV FL120", "MOD FL060/FL100"],
}


def _qual(rnd, a_mais):
    n = rnd.choice([0, 1, 1, 1, 2, 2])
    qs = [rnd.choice(_COORD_A_MAIS if a_mais and rnd.random() < 0.6 else _COORD_NORMAL)
          for _ in range(n)]
    return rnd.choice([" AND ", " "]).join(qs)


def _caso(rnd, a_mais):
    corpo = []
    for campo in rnd.sample(list(_VALORES), rnd.randint(1, 3)):
        subs = [" ".join(x for x in (rnd.choice(_JAN), _qual(rnd, a_mais), rnd.choice(_SUP),
                                     rnd.choice(_VALORES[campo])) if x)
                for _ in range(rnd.randint(1, 3))]
        corpo.append(f"{campo}:" + rnd.choice([" ", "\n"]).join(subs))
    return _sint(" ".join(corpo))


def test_casos_gerados_contra_7_5(eng, eng75):
    rnd = random.Random(int(os.environ.get("GAMET_SEMENTE", "751")))
    pts = _pts(eng)
    com = mais = 0
    for i in range(int(os.environ.get("GAMET_CASOS", "80"))):
        g = _caso(rnd, True)
        cs = eng.coordenadas_a_mais(g)
        com += bool(cs)
        escritas = set(re.findall(r"\b[NSEW]\s+OF\s+(N\d{5,}|W\d{6,})", g))
        assert {c for x in cs for c, _, _ in x["coords"]} == escritas, g
        mais += _nunca_mais_permissivo(eng, eng75, g, [_t(16), _t(18, 30), _t(20, 30)], pts)
    assert com > 30 and mais > 0


def test_casos_gerados_sem_coordenadas_a_mais_iguais(eng, eng75):
    rnd = random.Random(int(os.environ.get("GAMET_SEMENTE", "752")))
    for _ in range(int(os.environ.get("GAMET_CASOS", "60"))):
        g = _caso(rnd, False)
        for agora in (_t(16), _t(19)):
            _identico(eng.analisar_gamet(g, "manual", agora=agora),
                      eng75.analisar_gamet(g, "manual", agora=agora), g)


# ---------------------------------------------------------------- arquivo congelado

def test_arquivo_contra_7_5(eng, eng75):
    # Nenhum GAMET do arquivo congelado tem coordenadas com algarismos a mais
    if not (DADOS / "gamets").exists():
        pytest.skip("sem dados/")
    n = 0
    for f in sorted((DADOS / "gamets").rglob("*.txt")):
        t = f.read_text(encoding="utf-8")
        assert eng.coordenadas_a_mais(t) == [], f.name
        ini = eng.parse_validity(t)[0]
        agora = (ini or _t(16)) + timedelta(hours=4.5)
        _identico(eng.analisar_gamet(t, "manual", agora=agora),
                  eng75.analisar_gamet(t, "manual", agora=agora), f.name)
        n += 1
    assert n > 150


def test_arquivo_hist_contra_7_5(eng, eng75):
    if not (DADOS / "indice.json").exists():
        pytest.skip("sem dados/")
    indice = json.loads((DADOS / "indice.json").read_text(encoding="utf-8"))
    n = 0
    for entrada in indice.get("gamets", [])[::4]:
        f, ini = DADOS / entrada["ficheiro"], eng._iso_utc(entrada.get("inicio"))
        if not f.exists() or not ini:
            continue
        kw = dict(indice=indice, entrada=entrada, agora=ini + timedelta(hours=3.5))
        t = f.read_text(encoding="utf-8")
        _identico(eng.analisar_gamet(t, "arquivo_hist", **kw),
                  eng75.analisar_gamet(t, "arquivo_hist", **kw), f.name)
        n += 1
    assert n > 30


# ---------------------------------------------------------------- app completa

def test_app_streamlit(app_path):
    testing = pytest.importorskip("streamlit.testing.v1")
    import streamlit
    streamlit.cache_data.clear()
    at = testing.AppTest.from_file(str(app_path), default_timeout=180)
    at.session_state["gamet_loaded"] = "outro texto"
    at.session_state["_active_gamet_text"] = G171500
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert any(TITULO in w.value and "N39300" in w.value for w in at.warning)
    assert any(TITULO in e.label and "verificar" in e.label for e in at.expander)
