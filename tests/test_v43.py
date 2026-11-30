"""
4.3 — Uma janela "HH/HH" a meio da linha abre sempre uma subentrada nova
(pedido do Duarte a 28-out-2026).

Até à 4.2 só "HH/HH MAR|LAN|COT" seguido de valores partia a linha (4.1).
Ficavam dois defeitos, iguais aos da 4.0, sem nenhum caso no arquivo:

1. "HH/HH MAR|LAN|COT" no fim da linha, ou seguido de outro qualificador:
       SIG CLD:09/11 N OF N4000 BKN 002/006HFT AGL 11/15 MAR
   A 1.ª subentrada ficava recortada pela superfície da seguinte (MAR): a
   base de 200 ft deixava de contar em terra (OPTIMISTA: GO em Bragança).
2. Valores com janelas diferentes na mesma linha e sem área:
       SFC VIS:09/11 0800M FG 13/15 2000M BR
   O 2000M ficava com a janela 09–11Z (a 4.2 protegia-se com
   MetBlock.janela_ambigua no resto do período).

Desde a 4.3 a parte que começa pela janela fica com a sua janela e com a área
do que vem a seguir: superfície → a superfície em toda a FIR (leitura A, como
na 4.1); qualificador → essa área; só valores → a área da subentrada que a
linha já tinha (com a superfície da parte anterior). A 1.ª parte nunca é
recortada pela superfície de uma parte seguinte. Cada parte é unida com a área
que a 4.2 dava à(s) parte(s) da linha de onde vêm os valores, e um bloco da 4.2
sem bloco novo tão severo que o contenha entra tal como a 4.2 o lia — nunca
mais permissivo. Verificado contra o motor da 4.2
(`tests/referencia/app_4_2.py`, cópia fixa do app.py do main 597a70d; não
editar), no arquivo e em subentradas geradas. Semente: GAMET_SEMENTE (por
omissão 43); GAMET_CASOS (por omissão 300).
"""
import json
import os
import random
import re
import types
from datetime import datetime, timezone, timedelta
from pathlib import Path

import pytest
from shapely.geometry import Point

import conftest
from conftest import avisos_redaccao_43, build_gamet, indice_sem_graus, indice_sem_linhas

GRAV = {"GO": 0, "GO COND.": 0.5, "MARGINAL": 1, "NO-GO": 2}
RAIZ = Path(__file__).resolve().parent.parent
REF = Path(__file__).resolve().parent / "referencia" / "app_4_2.py"
ARQUIVO = conftest.DADOS_TESTES / "gamets"
SIGMETS = conftest.DADOS_TESTES / "sigmets"
INDICE = conftest.DADOS_TESTES / "indice.json"
VAL = "280900/281500"

CASO1 = "SIG CLD:09/11 N OF N4000 BKN 002/006HFT AGL 11/15 MAR"
CASO1B = ("SIG CLD:09/11 N OF N4000 BKN 002/006HFT AGL 11/15 MAR W OF W00800 "
          "BKN 004/008HFT AGL")
CASO2 = "SFC VIS:09/11 0800M FG 13/15 2000M BR"


@pytest.fixture(scope="module")
def eng42(eng):
    src = REF.read_text(encoding="utf-8")
    mod = types.ModuleType("motor_4_2")
    mod.__dict__["__file__"] = str(REF)
    exec(compile(conftest._extract_engine_ref(src), str(REF), "exec"), mod.__dict__)
    # 4.5.2: a faixa COT da 4.5.2 (verificada contra a 4.5.1 em test_v452.py)
    # 4.7.2: a base com dois topos (verificada em test_v472.py)
    return conftest.cld_base_472(conftest.cot_452(mod, eng), eng)


def _t(h, m=0, dia=28):
    return datetime(2026, 10, dia, h, m, tzinfo=timezone.utc)


def _g(corpo):
    return build_gamet(f"SECN I {corpo}", validity=VAL)


def _nome(eng, icao):
    return next(n for n in eng.AERODROMES if f"({icao})" in n)


def _blocos(eng, corpo):
    return eng.parse_gamet(_g(corpo))[0]


def _so(blocos, fen, val):
    r = [b for b in blocos if b.phenomenon == fen and b.value == val]
    assert len(r) == 1, (fen, val, [(b.phenomenon, b.value) for b in blocos])
    return r[0]


# Grelha de 0,3° sobre a FIR (além dos 52 aeródromos)
GRELHA = [(36.95 + 0.3 * i, -9.55 + 0.3 * j) for i in range(18) for j in range(12)]


def _decisoes(e, texto, pontos):
    blocos, *_ = e.parse_gamet(texto)
    regioes = e.compute_dynamic_regions(blocos)
    tem, sig = e.extract_sigmet_applicable(texto)
    if tem:
        regioes = e.apply_sigmet_override(regioes, sig)
    out = {}
    for k, (la, lo) in pontos:
        r = e.find_region_for_point(regioes, la, lo)
        out[k] = r["decision"] if r else None
    return out


def _pontos(eng, grelha=False):
    p = list(eng.AERODROMES.items())
    if grelha:
        p += [(f"grelha {la:.2f} {lo:.2f}", (la, lo)) for la, lo in GRELHA
              if eng.FIR_POLYGON.contains(Point(lo, la))]
    return p


def _blocos_cobertos(eng, bn, bv, ctx):
    """Cada bloco da 4.2 tem um da 4.3 com o mesmo fenómeno, valor igual ou
    pior e área que contém a da 4.2 (WX componente a componente)."""
    for b in bv:
        comps = ([(c, "WX") for c in b.value.split("/")] if b.phenomenon == "WX"
                 else [(b.value, b.phenomenon)])
        for val, fen in comps:
            def serve(n):
                if n.phenomenon != fen or not n.polygon.buffer(1e-6).contains(b.polygon):
                    return False
                if fen == "VIS" and n.qualifier == "LCA" and b.qualifier != "LCA":
                    return False
                if fen == "WX":
                    return val in n.value.split("/")
                if fen in ("TS", "CB"):
                    d = 1 if fen == "TS" else 2
                    return eng.TS_RISK.get(n.value, d) >= eng.TS_RISK.get(val, d)
                if fen in ("VIS", "BASE_AGL", "BASE_AMSL"):
                    return n.value <= val
                if fen == "WSPD":
                    return n.value >= val
                if fen in ("TURB", "ICE", "MTW"):
                    return n.value in (val, "SEV")
                return n.value == val
            assert any(serve(n) for n in bn), (ctx, "bloco da 4.2 perdido", fen, val)


def _comparar(eng, eng42, texto, grelha=False):
    """Nunca mais permissivo do que a 4.2 (aeródromos e, se pedido, grelha),
    nenhum bloco da 4.2 com menos área, nenhum aviso "Campo não interpretado"
    novo. Devolve (novo, antigo)."""
    pts = _pontos(eng, grelha)
    novo, antigo = _decisoes(eng, texto, pts), _decisoes(eng42, texto, pts)
    piores = [(n, antigo[n], novo[n]) for n in antigo
              if antigo[n] and (novo[n] is None or GRAV[novo[n]] < GRAV[antigo[n]])]
    assert not piores, (texto[90:300], piores[:5])
    bn, *_ = eng.parse_gamet(texto)
    bv, *_ = eng42.parse_gamet(texto)
    _blocos_cobertos(eng, bn, bv, texto[90:300])
    _avisos_novos_so_sem_fenomeno(eng, eng42, texto, bn)
    return novo, antigo


_CAMPO_T = re.compile(r"(?:SFC\s+VIS|SIG\s+VIS|VIS|SIG\s+CLD|CLD|SIGWX|TURB|ICE|MT\s+OBSC"
                      r"|SFC\s+WSPD|MTW|VA)\b\s*:?\s*")


def _sem_campo(txt):
    m = _CAMPO_T.match(txt)
    return txt[m.end():] if m else txt


def _avisos_novos_so_sem_fenomeno(eng, eng42, texto, bn=None):
    """Um aviso "Campo não interpretado" que a 4.2 não dava só pode vir de uma
    parte que não gerou nenhum fenómeno (pedido do revisor)."""
    bn = bn if bn is not None else eng.parse_gamet(texto)[0]
    antigos = set(eng42.campos_nao_interpretados(texto))
    partes = {_sem_campo(b.parte).strip() for b in bn}
    for a in eng.campos_nao_interpretados(texto):
        if a in antigos:
            continue
        txt = a.split(": ", 1)[1]
        assert not any(txt == p or txt.startswith(p + " ") for p in partes if p), \
            (texto[90:300], "aviso novo numa parte com fenómenos", a)


def _resto_ponto(eng, r, la, lo):
    """Decisão que conta para o resto no ponto: a do resto, ou a principal se
    não há resto (nenhum bloco ignorado)."""
    reg = eng.find_region_for_point(r["regioes"], la, lo)
    principal = reg["decision"] if reg else None
    return eng.resto_do_ponto(r["resto"], la, lo) if r.get("resto") else principal


_JAN_T = re.compile(r"(?:^|\s)(\d{2})/(\d{2})(?=\s|$)")
_AREA_T = re.compile(
    r"AND|OF|PART|BTN|WI|ALONG|ENTIRE|FIR|LINE|MAR|LAN|COT|LCA|[NS][EW]?|[EW]|-+"
    r"|[NS]\d{2,4}|[WE]\d{3,5}|(?:[NSWE]\d{2,5}-)+[NSWE]\d{2,5}|\d{2}/\d{2}|\d{1,3}NM")


def _janela_propria(eng, b, ini, fim):
    """O bloco ignorado no resto vem de uma parte com janela própria: a 1.ª
    "HH/HH" da parte, só com área antes, válida e sem unidade a seguir, é a
    janela do bloco; a parte não tem outra janela; a janela cai dentro da
    validade; e não é ambígua. (Reimplementado aqui, de propósito.)"""
    if b.janela_ambigua or not b.window:
        return False
    txt = _sem_campo(b.parte)
    js = list(_JAN_T.finditer(txt))
    if len(js) != 1:
        return False
    m = js[0]
    h1, h2 = int(m.group(1)), int(m.group(2))
    if h1 > 24 or h2 > 24 or f"{h1:02d}–{h2:02d}Z" != b.window:
        return False
    if re.match(r"\s*(?:HFT|HTF|FT|KT|KMH|MPS|KM|M|HPA|AGL|AMSL|NM|FL)\b", txt[m.end():]):
        return False
    if not all(_AREA_T.fullmatch(t) for t in re.findall(r"[^\s:,;.=]+", txt[:m.start()])):
        return False
    iv = eng.janela_intervalo(b.window, ini)
    return iv is not None and ini <= iv[0] and iv[1] <= fim


def _resto_contra_42(eng, eng42, texto, agora, ctx="", estrito=False, **kw):
    """O resto da 4.3 só é menos severo do que o da 4.2 (em algum aeródromo ou
    no global) se todos os blocos que a 4.3 ignora vierem de uma parte com
    janela própria que gerou fenómenos. `estrito`: nunca menos severo."""
    rn = eng.analisar_gamet(texto, agora=agora, **kw)
    rv = eng42.analisar_gamet(texto, agora=agora, **kw)
    _verifica_resto(eng, rn)
    menos = [n for n, (la, lo) in eng.AERODROMES.items()
             if GRAV.get(_resto_ponto(eng, rn, la, lo), -1) < GRAV.get(_resto_ponto(eng42, rv, la, lo), -1)]
    gn = rn["resto"]["decisao"] if rn["resto"] else max(rn["por_dec"], key=GRAV.get)
    gv = rv["resto"]["decisao"] if rv["resto"] else max(rv["por_dec"], key=GRAV.get)
    if GRAV[gn] < GRAV[gv]:
        menos.append("global")
    if menos:
        assert not estrito, (ctx, f"{agora:%H:%M}", menos[:4])
        maus = [(b.phenomenon, b.value, b.window, b.parte) for b in rn["resto"]["ignorados"]
                if not _janela_propria(eng, b, rn["ini"], rn["fim"])]
        assert not maus, (ctx, f"{agora:%H:%M}", menos[:4], maus[:3])
    return bool(menos), rn, rv


def _dec_ponto(eng, r, nome):
    reg = eng.find_region_for_point(r["regioes"], *eng.AERODROMES[nome])
    return reg["decision"] if reg else None


def _verifica_resto(eng, r):
    """O resto do período nunca é mais severo do que a decisão principal."""
    resto = r["resto"]
    if resto is None:
        return 0
    assert GRAV[resto["decisao"]] <= GRAV[max(r["por_dec"], key=GRAV.get)]
    for g, d in zip(r["regioes"], resto["por_regiao"]):
        assert d is not None and GRAV[d] <= GRAV[g["decision"]], (g["label"], d)
    for nome, (la, lo) in eng.AERODROMES.items():
        principal = _dec_ponto(eng, r, nome)
        if principal is not None:
            assert GRAV[eng.resto_do_ponto(resto, la, lo)] <= GRAV[principal], nome
    return 1


# --- Referência e versão ---------------------------------------------------------

def test_referencia_e_a_4_2(eng42):
    assert eng42.APP_VERSION == "4.2"
    assert not hasattr(eng42, "_cortes_janela")


def test_versao(eng):
    assert tuple(int(x) for x in eng.APP_VERSION.split(".")) >= (4, 3)


# --- Defeito 1: "HH/HH MAR" no fim da linha (optimista na 4.2) -------------------

def test_caso1_primeira_parte_sem_recorte(eng, eng42):
    b = _so(_blocos(eng, CASO1), "BASE_AGL", 200)
    n4000 = eng.extract_polygon("N OF N4000")
    assert b.polygon.symmetric_difference(n4000).area < 1e-6
    assert b.surface == "" and b.window == "09–11Z"
    # "11/15 MAR" sozinho não gerou fenómeno: a linha não foi lida por
    # inteiro, o bloco conta sempre no resto do período (revisor da 4.3)
    assert b.janela_ambigua
    # Na 4.2 só no mar
    v = _so(_blocos(eng42, CASO1), "BASE_AGL", 200)
    assert v.surface == "MAR"
    assert not v.polygon.contains(Point(eng.AERODROMES[_nome(eng, "LPBG")][::-1]))


@pytest.mark.parametrize("icao", ["LPBG", "LPVR", "LPCH", "LPVZ", "LPMU", "LPPR"])
def test_caso1_terra_a_n_de_n4000_no_go(eng, eng42, icao):
    novo, antigo = _comparar(eng, eng42, _g(CASO1))
    assert novo[_nome(eng, icao)] == "NO-GO"
    assert antigo[_nome(eng, icao)] in ("GO", "NO-GO")      # 4.2: GO em terra


def test_caso1_4_2_dava_go_em_terra(eng, eng42):
    _novo, antigo = _comparar(eng, eng42, _g(CASO1))
    assert antigo[_nome(eng, "LPBG")] == "GO"
    assert antigo[_nome(eng, "LPPT")] == "GO"


def test_caso1_a_sul_continua_go(eng, eng42):
    novo, _ = _comparar(eng, eng42, _g(CASO1))
    for icao in ("LPPT", "LPFR", "LPEV", "LPBJ"):
        assert novo[_nome(eng, icao)] == "GO"


def test_caso1_avisa_a_parte_sem_fenomeno(eng):
    t = _g(CASO1)
    assert eng.campos_nao_interpretados(t) == ["SIG CLD: 11/15 MAR"]
    assert eng.subentradas_sem_area(t) == []
    r = eng.analisar_gamet(t, agora=_t(12, 30))
    assert r["resto"] is None                       # o bloco 09–11Z conta sempre


@pytest.mark.parametrize("sup", ["MAR", "COT", "LAN", "MAR AND COT", "COT AND LAN", "LAN MAR"])
def test_caso1_superficies(eng, eng42, sup):
    corpo = f"SIG CLD:09/11 N OF N4000 BKN 002/006HFT AGL 11/15 {sup}"
    _comparar(eng, eng42, _g(corpo))
    b = _so(_blocos(eng, corpo), "BASE_AGL", 200)
    assert b.polygon.symmetric_difference(eng.extract_polygon("N OF N4000")).area < 1e-6
    assert b.janela_ambigua
    assert eng.campos_nao_interpretados(_g(corpo)) == [f"SIG CLD: 11/15 {sup}"]


def test_caso1_com_and_antes_da_janela(eng, eng42):
    corpo = "SIG CLD:09/11 N OF N4000 BKN 002/006HFT AGL AND 11/15 COT AND LAN"
    _comparar(eng, eng42, _g(corpo))
    b = _so(_blocos(eng, corpo), "BASE_AGL", 200)
    assert b.surface == "" and b.window == "09–11Z"


def test_caso1b_superficie_e_qualificador(eng, eng42):
    """"… 11/15 MAR W OF W00800 BKN 004/008HFT AGL": a quebra antes de W OF
    deixava "11/15 MAR" no fim da 1.ª linha; passa para o início da seguinte."""
    _comparar(eng, eng42, _g(CASO1B))
    bl = _blocos(eng, CASO1B)
    b200, b400 = _so(bl, "BASE_AGL", 200), _so(bl, "BASE_AGL", 400)
    assert b200.polygon.symmetric_difference(eng.extract_polygon("N OF N4000")).area < 1e-6
    assert b200.window == "09–11Z"
    assert b400.window == "11–15Z" and not b400.janela_ambigua
    # Nunca menos do que a 4.2 dava (W OF W00800, todas as superfícies)
    assert b400.polygon.buffer(1e-6).contains(eng.extract_polygon("W OF W00800"))
    assert eng.campos_nao_interpretados(_g(CASO1B)) == []
    assert eng.subentradas_sem_area(_g(CASO1B)) == []


def test_caso1b_linha_que_cede_a_superficie_conta_sempre_no_resto(eng, eng42):
    """Decisão do Duarte (28-out-2026), leitura conservadora: o "11/15 MAR"
    passa para a linha seguinte (área e janela dela), mas o BKN 002 das 09–11Z
    da linha de onde saiu fica janela_ambigua — o resto nunca o ignora."""
    t = _g(CASO1B)
    bl, *_ = eng.parse_gamet(t)
    b200, b400 = _so(bl, "BASE_AGL", 200), _so(bl, "BASE_AGL", 400)
    assert b200.window == "09–11Z" and b200.janela_ambigua
    assert b400.window == "11–15Z" and not b400.janela_ambigua
    novo, antigo = _comparar(eng, eng42, t, grelha=True)
    assert eng.campos_nao_interpretados(t) == eng42.campos_nao_interpretados(t) == []
    assert eng.subentradas_sem_area(t) == eng42.subentradas_sem_area(t) == []
    principal = None
    for agora in (_t(12, 30), _t(13, 0), _t(14, 0)):
        r = eng.analisar_gamet(t, agora=agora)
        ignorados = (r["resto"] or {}).get("ignorados", [])
        assert all(not (b.phenomenon == "BASE_AGL" and b.value == 200) for b in ignorados)
        # A decisão principal não muda com a hora e é igual à da 4.2 ou pior
        dec = [g["decision"] for g in r["regioes"]]
        principal = principal or dec
        assert dec == principal
        for nome, (la, lo) in eng.AERODROMES.items():
            if b200.polygon.contains(Point(lo, la)):
                assert _resto_ponto(eng, r, la, lo) == "NO-GO", (nome, f"{agora:%H:%M}")
        _resto_contra_42(eng, eng42, t, agora, CASO1B, estrito=True)
        assert avisos_redaccao_43(r["avisos"]) == eng42.analisar_gamet(t, agora=agora)["avisos"]


QUAL_DEPOIS_SUP = [
    "WI N4000 W00900 - N4000 W00800 - N3900 W00800 - N3900 W00900 - N4000 W00900",
    "N4000 W00900 - N4000 W00800 - N3900 W00800",
    "WI 30NM OF N3850 W00900",
    "ENTIRE FIR",
    "N PART",
    "ALONG COT",
    "NE OF N4000",
    "W OF W00800",          # cedido à linha seguinte (quebra antes de W OF)
]


def _sem_resto_menor(eng, eng42, corpo, valores):
    """O resto (12:30 e 14:00) nunca ignora os blocos da subentrada anterior,
    nunca é menos severo do que o da 4.2, a decisão principal não muda e não
    há avisos novos."""
    t = _g(corpo)
    bl, *_ = eng.parse_gamet(t)
    for v in valores:
        b = _so(bl, "BASE_AGL", v)
        assert b.window == "09–11Z" and b.janela_ambigua, (corpo, v)
    _comparar(eng, eng42, t, grelha=True)
    assert eng.campos_nao_interpretados(t) == eng42.campos_nao_interpretados(t)
    # "Área não reconhecida": o mesmo aviso, agora só com o texto da parte
    # (a diagonal "NE OF" já avisava na 4.2, com a linha inteira)
    antigos = eng42.subentradas_sem_area(t)
    novos = eng.subentradas_sem_area(t)
    assert len(novos) == len(antigos)
    assert all(any(n.split(": ", 1)[1] in a for a in antigos) for n in novos)
    titulo = lambda av: [(k, re.findall(r"\*\*[^*]+\*\*", m)[:1]) for k, m in av]  # noqa: E731
    principal = None
    for agora in (_t(12, 30), _t(14, 0)):
        _m, rn, rv = _resto_contra_42(eng, eng42, t, agora, corpo, estrito=True)
        assert not any(b.phenomenon == "BASE_AGL" and b.value in valores
                       for b in (rn["resto"] or {}).get("ignorados", []))
        dec = [g["decision"] for g in rn["regioes"]]
        principal = principal or dec
        assert dec == principal
        assert titulo(rn["avisos"]) == titulo(rv["avisos"])


@pytest.mark.parametrize("qual", QUAL_DEPOIS_SUP)
def test_janela_superficie_e_qualificador_parte_anterior_conta_sempre(eng, eng42, qual):
    """Decisão do Duarte (leitura conservadora) e revisor: uma parte que abre
    com "HH/HH SUP" + qualificador geográfico — na mesma linha ou cedida à
    seguinte — deixa a subentrada anterior janela_ambigua."""
    _sem_resto_menor(eng, eng42, "SIG CLD:09/11 N OF N4000 BKN 002/006HFT AGL 11/15 MAR "
                     f"{qual} BKN 004/008HFT AGL", [200])


@pytest.mark.parametrize("qual", ["W OF W00800", "WI 30NM OF N3850 W00900", "N PART"])
def test_janela_superficie_e_qualificador_subentrada_inteira(eng, eng42, qual):
    """Também a linha que abre a subentrada, quando a que cede o "HH/HH SUP"
    é uma linha de continuação dela."""
    _sem_resto_menor(eng, eng42, "SIG CLD:09/11 N OF N4000 BKN 002/006HFT AGL\nOVC "
                     f"003/008HFT AGL 11/15 MAR {qual} BKN 004/008HFT AGL", [200, 300])


def test_caso1_superficie_e_coordenadas(eng, eng42):
    corpo = ("SIG CLD:09/11 N OF N4000 BKN 002/006HFT AGL 11/15 MAR WI N4000 W00900 - "
             "N4000 W00800 - N3900 W00800 - N3900 W00900 - N4000 W00900 BKN 004/008HFT AGL")
    _comparar(eng, eng42, _g(corpo))
    bl = _blocos(eng, corpo)
    assert _so(bl, "BASE_AGL", 200).surface == ""
    assert _so(bl, "BASE_AGL", 400).window == "11–15Z"


# --- Defeito 2: valores com janelas diferentes na mesma linha ---------------------

def test_caso2_cada_valor_com_a_sua_janela(eng, eng42):
    _comparar(eng, eng42, _g(CASO2))
    bl = _blocos(eng, CASO2)
    assert [(b.value, b.window, b.janela_ambigua) for b in bl] == [
        (800, "09–11Z", False), (2000, "13–15Z", False)]
    # A 4.2 dava 09–11Z aos dois (protegida por janela_ambigua)
    assert {(b.window, b.janela_ambigua) for b in _blocos(eng42, CASO2)} == {("09–11Z", True)}
    assert eng.campos_nao_interpretados(_g(CASO2)) == []


def test_caso2_decisao_principal_igual(eng, eng42):
    novo, antigo = _comparar(eng, eng42, _g(CASO2), grelha=True)
    assert novo == antigo
    assert set(novo.values()) == {"NO-GO"}


def test_caso2_resto_do_periodo_as_1230(eng):
    """Às 12:30 o 0800M (09–11Z, terminou há mais de 1 h) sai; o 2000M (13–15Z,
    ainda não começou) conta: resto MARGINAL, principal NO-GO."""
    r = eng.analisar_gamet(_g(CASO2), agora=_t(12, 30))
    assert {g["decision"] for g in r["regioes"]} == {"NO-GO"}
    assert [b.value for b in r["resto"]["ignorados"]] == [800]
    assert r["resto"]["decisao"] == "MARGINAL"
    assert eng.resto_par(r) == ("12–15Z", "MARGINAL")
    assert _verifica_resto(eng, r)
    # Às 11:30 (dentro da margem de 1 h) ainda nada sai
    assert eng.analisar_gamet(_g(CASO2), agora=_t(11, 30))["resto"] is None
    # Às 16:00 o GAMET já expirou
    assert eng.analisar_gamet(_g(CASO2), agora=_t(16, 0))["resto"] is None


def test_caso2_resto_na_4_2_nao_ignorava_nada(eng42):
    assert eng42.analisar_gamet(_g(CASO2), agora=_t(12, 30))["resto"] is None


def test_caso2_com_qualificador_herda_area_e_superficie(eng, eng42):
    corpo = "SFC VIS:09/11 N OF N4000 MAR 0800M FG 13/15 2000M BR"
    _comparar(eng, eng42, _g(corpo))
    bl = _blocos(eng, corpo)
    b800, b2000 = _so(bl, "VIS", 800), _so(bl, "VIS", 2000)
    assert b2000.window == "13–15Z" and b2000.surface == "MAR"
    assert b2000.polygon.symmetric_difference(b800.polygon).area < 1e-9
    v = _so(_blocos(eng42, corpo), "VIS", 2000)
    assert b2000.polygon.buffer(1e-6).contains(v.polygon)


def test_caso2_tres_janelas_e_lca(eng, eng42):
    corpo = "SFC VIS:09/11 W OF W00800 0800M FG 11/13 LCA 1200M BR 13/15 3000M RA"
    _comparar(eng, eng42, _g(corpo))
    bl = _blocos(eng, corpo)
    assert {b.value: (b.window, b.qualifier) for b in bl} == {
        800: ("09–11Z", ""), 1200: ("11–13Z", "LCA"), 3000: ("13–15Z", "")}
    w = eng.extract_polygon("W OF W00800")
    assert all(b.polygon.symmetric_difference(w).area < 1e-6 for b in bl)


def test_caso2_janela_ate_as_24(eng, eng42):
    t = build_gamet("SECN I SFC VIS:18/21 0800M FG 21/24 2000M BR", validity="281800/290000")
    _comparar(eng, eng42, t)
    bl, *_ = eng.parse_gamet(t)
    assert [(b.value, b.window) for b in bl] == [(800, "18–21Z"), (2000, "21–24Z")]


def test_caso2_linha_de_continuacao(eng, eng42):
    corpo = "SFC VIS:09/11 N OF N3700 0800M FG 13/15 2000M BR\nLCA 1000M FG"
    _comparar(eng, eng42, _g(corpo))
    bl = _blocos(eng, corpo)
    assert {b.value: b.window for b in bl} == {800: "09–11Z", 2000: "13–15Z", 1000: "13–15Z"}
    assert not any(b.janela_ambigua for b in bl)


@pytest.mark.parametrize("corpo", [
    "SIG CLD:09/11 BKN 004/010HFT AGL 13/15 BKN 008/012HFT AGL",
    "SIGWX:09/11 ISOL TS 13/15 OCNL TSRA",
    "TURB:09/11 MOD SFC/FL050 13/15 SEV SFC/FL080",
    "ICE:09/11 MOD FL050/FL100 13/15 SEV FL060/FL120",
    "SFC WSPD:09/11 25KT 13/15 32KT",
    "MTW:09/11 MOD FL050/100 13/15 SEV FL050/100",
])
def test_outros_campos_partidos(eng, eng42, corpo):
    _comparar(eng, eng42, _g(corpo))
    bl = _blocos(eng, corpo)
    assert sorted({b.window for b in bl}) == ["09–11Z", "13–15Z"], corpo
    assert not any(b.janela_ambigua for b in bl)
    assert eng.campos_nao_interpretados(_g(corpo)) == []


def test_resto_com_janelas_partidas_nunca_mais_severo(eng):
    for corpo in (CASO2, CASO1, CASO1B, "SIG CLD:09/11 BKN 002/006HFT AGL 13/15 BKN 004/008HFT AGL",
                  "SIGWX:09/11 OCNL TS 11/13 ISOL TS"):
        for agora in (_t(9, 30), _t(12, 0), _t(12, 30), _t(13, 30), _t(14, 50)):
            _verifica_resto(eng, eng.analisar_gamet(_g(corpo), agora=agora))


# --- Revisão da 4.3: o resto do período nunca optimista em silêncio -----------------

SEM_FENOMENO = [
    ("SFC VIS:09/11 0800M FG 11/15 FG", "SFC VIS: 11/15 FG"),
    ("SFC VIS:09/11 0800M FG 11/15 BR", "SFC VIS: 11/15 BR"),
    ("SFC VIS:09/11 0800M FG 11/15 BR LAN", "SFC VIS: 11/15 BR LAN"),
    ("SFC VIS:09/11 0800M FG 11/15 IMPR", "SFC VIS: 11/15 IMPR"),
    ("SIG CLD:09/11 N OF N4000 BKN 002/006HFT AGL 11/15 BKN ST", "SIG CLD: 11/15 BKN ST"),
    ("SIG CLD:09/11 N OF N4000 BKN 002/006HFT AGL 11/15 BKN", "SIG CLD: 11/15 BKN"),
    ("SIG CLD:09/11 N OF N4000 BKN 002/006HFT AGL 11/15 XYZ", "SIG CLD: 11/15 XYZ"),
    ("SIG CLD:09/11 N OF N4000 BKN 002/006HFT AGL 11/15 BKN 00X/006HFT",
     "SIG CLD: 11/15 BKN 00X/006HFT"),
    ("SIGWX:09/11 OCNL TS 11/15 OCNL", "SIGWX: 11/15 OCNL"),
    ("SIG CLD:09/11 MAR AND COT BKN 002/006HFT AGL 11/15 LAN", "SIG CLD: 11/15 LAN"),
    ("SFC VIS:09/11 0800M FG 11/13 BR 13/15 2000M BR", "SFC VIS: 11/13 BR"),
]


@pytest.mark.parametrize("corpo,aviso", SEM_FENOMENO)
def test_parte_sem_fenomeno_avisa_e_conta_sempre(eng, eng42, corpo, aviso):
    """A parte cortada não gera fenómeno: avisa (regra da 3.9) e os blocos da
    linha ficam janela_ambigua — às 12:30 o resto não diz GO em silêncio."""
    t = _g(corpo)
    _comparar(eng, eng42, t)
    assert aviso in eng.campos_nao_interpretados(t)
    bl, *_ = eng.parse_gamet(t)
    assert bl and all(b.janela_ambigua for b in bl)
    r = eng.analisar_gamet(t, agora=_t(12, 30))
    assert r["resto"] is None
    for agora in (_t(10, 30), _t(12, 0), _t(12, 30), _t(14, 0), _t(14, 50)):
        _resto_contra_42(eng, eng42, t, agora, corpo, estrito=True)


def test_parte_nil_nao_torna_a_linha_ambigua(eng):
    t = _g("SFC VIS:09/11 0800M FG 13/15 NIL")
    assert eng.campos_nao_interpretados(t) == []
    (b,) = eng.parse_gamet(t)[0]
    assert (b.window, b.janela_ambigua) == ("09–11Z", False)


def test_continuacao_de_linha_com_parte_vazia_fica_ambigua(eng):
    t = _g("SFC VIS:09/11 N OF N3700 0800M FG 11/15 BR\nLCA 1000M FG")
    bl, *_ = eng.parse_gamet(t)
    assert {b.value for b in bl} == {800, 1000}
    assert all(b.janela_ambigua for b in bl)


@pytest.mark.parametrize("corpo", [
    "SIGWX:EMBD 10/12 ISOL TS",
    "SIG CLD:ISOL 10/12 EMBD TCU/CB 008/ABV100HFT AGL",
    "SIGWX:W OF W00800 OCNL 11/15 OCNL TSRA LAN FZRA",
    "ICE:06/ 11/15 SEV FL060/FL120",
    "SIG CLD:09/11 BKN 010/15 HFT 13/15 BKN 002-004/010-015HFT AGL",
])
def test_parte_inicial_que_qualifica_a_seguinte_nao_avisa(eng, eng42, corpo):
    """O texto antes do 1.º corte sem fenómeno, seguido de uma parte com
    fenómenos, não avisa (a 4.2 leu fenómenos nessa linha). Os blocos da
    linha contam sempre no resto."""
    t = _g(corpo)
    _comparar(eng, eng42, t)
    assert eng.campos_nao_interpretados(t) == eng42.campos_nao_interpretados(t) == []
    bl, *_ = eng.parse_gamet(t)
    assert bl and all(b.janela_ambigua for b in bl)


def test_janela_fora_da_validade_nunca_e_ignorada(eng, eng42):
    """"21/24" num GAMET 0900/1500 (o dia da janela é incerto): nunca é
    ignorada no resto do período. A 4.2 lia-a como já terminada."""
    corpo = "SFC VIS:09/11 2000M BR 21/24 0800M FG"
    t = _g(corpo)
    bl, *_ = eng.parse_gamet(t)
    assert {b.value: b.window for b in bl} == {2000: "09–11Z", 800: "21–24Z"}
    for agora in (_t(9, 30), _t(12, 30), _t(14, 50)):
        r = eng.analisar_gamet(t, agora=agora)
        assert all(b.value != 800 for b in (r["resto"] or {}).get("ignorados", []))
        assert r["resto"] is None or r["resto"]["decisao"] == "NO-GO"
        _resto_contra_42(eng, eng42, t, agora, corpo, estrito=True)
    # Dentro da validade conta como qualquer outra
    t = build_gamet("SECN I SFC VIS:18/21 0800M FG 21/24 2000M BR", validity="281800/290000")
    r = eng.analisar_gamet(t, agora=datetime(2026, 10, 28, 22, 30, tzinfo=timezone.utc))
    assert [b.value for b in r["resto"]["ignorados"]] == [800]
    assert eng.janela_intervalo("21–24Z", _t(9)) is not None
    assert eng.janela_intervalo("", _t(9)) is None


@pytest.mark.parametrize("corpo", [
    "TURB:SEV 05/10 FL 10/12 MOD",
    "ICE:SEV 05/08 FL080 10/12 MOD",
    "SFC VIS:0800M FG 13/15",
    "SFC VIS:09/11 0800M FG 13/15",
    "SFC WSPD:N OF N4000 20/24 KT",
])
def test_janela_dentro_da_parte_com_o_criterio_dos_cortes(eng, eng42, corpo):
    """"05/10 FL" não é janela para os cortes, logo também não é a janela do
    bloco: o bloco fica janela_ambigua e conta sempre no resto."""
    t = _g(corpo)
    _comparar(eng, eng42, t)
    bl, *_ = eng.parse_gamet(t)
    primeiro = bl[0]
    assert primeiro.janela_ambigua, [(b.value, b.window, b.janela_ambigua) for b in bl]
    for agora in (_t(11, 15), _t(12, 30), _t(14, 0)):
        _resto_contra_42(eng, eng42, t, agora, corpo)
        r = eng.analisar_gamet(t, agora=agora)
        assert all(b is not primeiro for b in (r["resto"] or {}).get("ignorados", []))


def test_revisor_casos_manuais_resto_contra_4_2(eng, eng42):
    """Casos-limite do revisor da 4.3 (fuzz43.py): o resto só é menos severo
    do que o da 4.2 com blocos de partes com janela própria."""
    casos = [
        "SFC VIS:09/10 0800M FG 10/11 1200M BR 11/12 2000M BR 12/15 4000M BR",
        "SFC VIS:09/10 0800M FG 10/11 NE OF N4000 1000M BR",
        "SFC VIS:N OF N3840 AND W OF W00815 AND S OF N4130 09/10 0800M FG",
        "SFC VIS:09/11 0800M FG 11/15 BECMG 3000M",
        "SIGWX:09/11 OCNL TS 13/15 ISOL TS",
        "SIGWX:09/11 FZDZ 13/15 ISOL TS",
        "SFC WSPD:N OF N4000 20/24 KT 10/12 32KT",
        "SFC VIS:NE OF N4000 MAR AND COT 09/10 2000M BR 4000M RA 2000M BR W OF W00800 13/15 "
        "MAR AND COT",
        "ICE:MAR 14/15 MAR AND COT MOD FL050/FL100 09/10 ENTIRE FIR LCA MAR SEV FL060/FL120",
        "MTW:MOD FL050/100 24/03 MOD FL050/100 11/15 MOD FL050/100 10/12 ENTIRE FIR SEV "
        "FL050/100 AND 10/12 E OF W00800 MOD FL050/100",
        "SIG CLD:BTN N3840 AND N4100 10/12 LCA OVC 004/010HFT AGL AND 21/24 LCA BKN "
        "012/020HFT AMSL",
    ]
    for corpo in casos:
        t = _g(corpo)
        _comparar(eng, eng42, t)
        for h in (9.75, 10.5, 11.25, 12.0, 12.5, 13.5, 14.75):
            _resto_contra_42(eng, eng42, t, _t(9) + timedelta(hours=h), corpo)
    noite = [("SFC VIS:21/23 0800M FG 23/03 2000M BR", True),
             ("ICE:09/11 ENTIRE FIR SEV FL060/FL120 13/15 SEV FL060/FL120 11/15 LAN MOD "
              "FL050/FL100", False),
             ("TURB:25/30 BTN N3840 AND N4100 MOD FL020/FL050 11/15 SW OF W00800 11/15 SEV "
              "ABV FL070", False)]
    for corpo, pode in noite:
        t = build_gamet(f"SECN I {corpo}", validity="282100/290300")
        for h in (1.5, 2.25, 3.0, 4.5, 5.5):
            agora = datetime(2026, 10, 28, 21, tzinfo=timezone.utc) + timedelta(hours=h)
            _resto_contra_42(eng, eng42, t, agora, corpo, estrito=not pode)


# --- Garantia: um bloco que a partição tornaria menos severo ----------------------

def test_qualificador_que_ficava_na_outra_parte(eng, eng42):
    """"ISOL TCU/CB … 13/15 EMBD …": na 4.2 o EMBD da linha inteira tornava o
    CB ISOL_EMBD (NO-GO); partida, a 1.ª parte só tem ISOL. O bloco da 4.2
    entra tal como era (e conta sempre no resto do período)."""
    corpo = "SIG CLD:09/11 ISOL TCU/CB 030/XXXHFT AGL 13/15 EMBD BKN 020HFT AGL"
    novo, antigo = _comparar(eng, eng42, _g(corpo))
    assert novo == antigo and set(novo.values()) == {"NO-GO"}
    cb = [b for b in _blocos(eng, corpo) if b.phenomenon == "CB"]
    assert any(b.value == "ISOL_EMBD" and b.janela_ambigua for b in cb)


def test_ts_sem_ts_na_segunda_parte(eng, eng42):
    corpo = "SIGWX:09/11 ISOL TS 13/15 OCNL"
    novo, antigo = _comparar(eng, eng42, _g(corpo))
    assert novo == antigo and set(novo.values()) == {"NO-GO"}


# --- Casos que ficam iguais à 4.2 -------------------------------------------------

IGUAIS = [
    # sem janela a meio
    "SIG CLD:09/11 N OF N4000 BKN 002/006HFT AGL",
    "SFC VIS:W OF W00715 0800M BR MAR AND COT",
    # janela a abrir o campo, com ou sem superfície
    "SIG CLD:11/15 MAR AND COT BKN 002/006HFT AGL",
    "SIG CLD 11/15 MAR BKN 002/006HFT AGL",
    # janela no fim da linha (sem nada a seguir)
    "SFC VIS:09/11 0800M FG 13/15",
    # janela depois de um qualificador ou de LCA (é a da própria subentrada)
    "SIG CLD:N OF N4000 11/15 BKN 002/006HFT AGL",
    "SFC VIS:LCA 09/11 0800M FG",
    # duas janelas seguidas
    "SFC VIS:09/11 13/15 0800M FG",
    # qualificador depois do valor (quebra injectada, como sempre)
    "SIG CLD:09/11 N OF N4000 BKN 002/006HFT AGL 11/15 S OF N4000 BKN 004/008HFT AGL",
    "SFC VIS:09/11 W OF W00800 0800M FG 11/15 BTN N3840 AND N4000 2000M BR",
    # GAMET real 270900 (4.1): igual à 4.2
    "SFC VIS:09/11 W OF W00715 LCA 0200-5000M FG/BR 11/15 MAR AND COT LCA 0400-5000M FG/BR",
    # MT OBSC: só áreas e superfícies — não parte
    "MT OBSC:09/11 N OF N4100 LAN 13/15 MAR",
    "MT OBSC:N OF N4100 LAN S OF N3800 LAN",
]


@pytest.mark.parametrize("corpo", IGUAIS)
def test_inalterados(eng, eng42, corpo):
    t = _g(corpo)
    novo, antigo = _comparar(eng, eng42, t, grelha=True)
    assert novo == antigo
    sig = lambda bl: [(b.phenomenon, b.value, b.qualifier, b.window, b.surface,  # noqa: E731
                       b.janela_ambigua, round(b.polygon.area, 9)) for b in bl]
    assert sig(eng.parse_gamet(t)[0]) == sig(eng42.parse_gamet(t)[0])
    assert eng.campos_nao_interpretados(t) == eng42.campos_nao_interpretados(t)
    assert eng.subentradas_sem_area(t) == eng42.subentradas_sem_area(t)


def test_janela_depois_de_area_comprida(eng, eng42):
    """A janela depois de uma área com mais de 24 caracteres é a da subentrada
    e não parte a linha. A 4.2 lia-a porque a 4.1 cortava em "11/15 MAR", mas
    deixava a área sozinha como subentrada e avisava "Campo não interpretado"
    (aviso falso, que desaparece)."""
    corpo = "SIG CLD:N OF N4000 AND W OF W00800 11/15 MAR BKN 004/010HFT AGL"
    t = _g(corpo)
    novo, antigo = _comparar(eng, eng42, t, grelha=True)
    assert novo == antigo
    (b,) = _blocos(eng, corpo)
    (v,) = _blocos(eng42, corpo)
    assert (b.value, b.window, b.surface, b.janela_ambigua) == (400, "11–15Z", "MAR", False)
    assert b.polygon.symmetric_difference(v.polygon).area < 1e-9
    assert eng42.campos_nao_interpretados(t) == ["SIG CLD: N OF N4000 AND W OF W00800"]
    assert eng.campos_nao_interpretados(t) == []


# --- Falsos positivos: números que parecem janela ---------------------------------

FALSOS = [
    "SIG CLD:N OF N4000 BKN 002/006HFT AGL OVC 010/015HFT AGL",
    "SIG CLD:N OF N4000 ISOL TCU/CB 06/ 090HFT AGL",
    "SIG CLD:N OF N4000 BKN 002-004/010-015HFT AGL",
    "SIG CLD:N OF N4000 BKN 10/15 HFT AGL",
    "SFC WSPD:N OF N4000 20/24 KT",
    "SFC WSPD:N OF N4000 30/35KT",
    "TURB:N OF N4000 MOD SFC/FL050 SEV ABV FL070",
    "ICE:N OF N4000 MOD FL050/FL100",
    "SFC VIS:N OF N4000 0800M BR 25/30 FG",
    "SFC VIS:N OF N4000 0800M BR 12/30 FG",
    "SIG CLD:N OF N4000 BKN 002/ABV 030HFT AGL",
    "MTW:N OF N4000 SEV FL050/100 10/20 M",
]


@pytest.mark.parametrize("corpo", FALSOS)
def test_falsos_positivos_de_janela(eng, eng42, corpo):
    t = _g(corpo)
    linha = eng.normalize(corpo).split(":", 1)[1]
    assert eng._cortes_janela(linha) == []
    novo, antigo = _comparar(eng, eng42, t)
    assert novo == antigo
    sig = lambda bl: [(b.phenomenon, b.value, b.window, b.janela_ambigua,  # noqa: E731
                       round(b.polygon.area, 9)) for b in bl]
    assert sig(eng.parse_gamet(t)[0]) == sig(eng42.parse_gamet(t)[0])


def test_cortes_janela(eng):
    c = eng._cortes_janela
    assert c("SFC VIS:09/11 0800M FG 13/15 2000M BR") == [(23, 13, 15)]
    assert c("09/11 N OF N4000 BKN 002/006HFT AGL 11/15 MAR") == [(36, 11, 15)]
    assert c("SFC VIS:09/11 0800M FG 21/24 2000M") == [(23, 21, 24)]
    assert c("SFC VIS:09/11 0800M FG 21/25 2000M") == []
    assert c("SFC VIS:09/11 0800M FG 13/15") == []
    assert c("SFC VIS: LCA 09/11 0800M FG") == []
    assert c("N OF N4000 AND W OF W00800 11/15 BKN 004HFT") == []


# --- Secção II, AIRMET, MT OBSC/VA --------------------------------------------------

def test_secn2_janela_no_fim(eng, eng42):
    t = ("LPPC GAMET VALID 280900/281500 LPPT- LPPC LISBOA FIR/MAINLAND AREA BLW FL150 "
         "SECN I SIGMET APPLICABLE: AT TIME OF ISSUE NIL SECN II CLD:09/11 N OF N4000 "
         "SCT ST 002/006HFT AGL 11/15 MAR MNM QNH:1020HPA=")
    _c, nuvens = eng.nuvens_baixas_secn2(t)
    (n,) = nuvens
    assert n[0] == 200 and n[2] == "09–11Z" and n[3] == ""
    assert _nome(eng, "LPBG") in n[4]
    _c, antigas = eng42.nuvens_baixas_secn2(t)
    assert antigas[0][3] == "MAR" and _nome(eng, "LPBG") not in antigas[0][4]
    assert set(antigas[0][4]) <= set(n[4])


def test_secn2_duas_janelas(eng):
    t = ("LPPC GAMET VALID 280900/281500 LPPT- LPPC LISBOA FIR/MAINLAND AREA BLW FL150 "
         "SECN I SIGMET APPLICABLE: AT TIME OF ISSUE NIL SECN II CLD:09/11 SCT ST "
         "002/006HFT AGL 13/15 SCT ST 004/008HFT AGL MNM QNH:1020HPA=")
    _c, nuvens = eng.nuvens_baixas_secn2(t)
    assert {n[0]: n[2] for n in nuvens} == {200: "09–11Z", 400: "13–15Z"}


def _airmets():
    from test_v40 import AIR1_25, AIR2_25, AIR1_17
    txt = [AIR1_25, AIR2_25, AIR1_17,
           "LPPC AIRMET 5 VALID 281000/281300 LPPT- LPPC LISBOA FIR/MAINLAND AREA SFC VIS "
           "0800M FG OBS N OF N4000 STNR NC=",
           "LPPC AIRMET 6 VALID 281000/281300 LPPT- LPPC LISBOA FIR/MAINLAND AREA BKN CLD "
           "002/010HFT AGL FCST N OF N4000 AND W OF W00800 STNR NC="]
    if SIGMETS.exists():
        txt += [p.read_text(encoding="utf-8") for p in sorted(SIGMETS.rglob("*AIRMET*.txt"))]
    return txt


def test_airmet_sintetico_igual_a_4_2(eng, eng42):
    sig = lambda bl: [(b.phenomenon, b.value, b.qualifier, b.window, b.surface,  # noqa: E731
                       b.origem, round(b.polygon.area, 9)) for b in bl]
    for a in _airmets():
        for ref in (_t(10, 30), datetime(2026, 10, 25, 19, 0, tzinfo=timezone.utc),
                    datetime(2026, 10, 17, 11, 0, tzinfo=timezone.utc)):
            assert sig(eng.blocos_airmet([a], ref)[0]) == sig(eng42.blocos_airmet([a], ref)[0]), a[:60]


def test_va_e_mt_obsc_partidos_nunca_menos(eng, eng42):
    for corpo in ("VA:09/11 VA CLD FL050/100 13/15 MAR VA CLD FL100/150",
                  "MT OBSC:09/11 N OF N4100 BY CLD 13/15 S OF N3800 LAN",
                  "MT OBSC:09/11 N OF N4100 BY CLD 13/15 MAR"):
        _comparar(eng, eng42, _g(corpo), grelha=True)


# --- Contra o motor da 4.2: arquivo -------------------------------------------------

def _arquivo():
    return sorted(ARQUIVO.rglob("*.txt")) if ARQUIVO.exists() else []


# GAMETs do arquivo em que a nota "Nuvens baixas na Secção II" difere da 4.1/4.2
# só na janela de uma base: desde a 4.3 a janela a meio da linha abre parte
# (`_cortes_janela`, comportamento documentado no CLAUDE.md) e a base antes dela
# fica com a janela da parte; a 4.1/4.2 davam-lhe todo o período (janela '').
# Conjunto fixo: {ficheiro: {índice da base na nota: janela nova}} — os testes
# do arquivo contra a 4.1/4.2 falham se aparecer outro GAMET lido de outra
# forma ou se este deixar de o ser. A nota é informativa (não entra na decisão).
# 250300/250900 de 25-nov-2026: `CLD:SCT/BKN SC/CU 012-030/045HFT AGL 03/06
# FEW/SCT AS/AC 060-090/100-130HFT AMSL 06/09 N OF N3730 SCT/BKN AS/AC
# 060-090/120-150HFT AMSL` — a 1.ª base AS/AC 6000 ft AMSL fica 03–06Z (na
# 4.2 sem janela); mesmos pontos (LPBG, LPSE, LP66), valores e referências.
SECN2_JANELA_43 = {"20261125T0241Z_250300-250900_98469ed44c.txt": {0: "03–06Z"}}


def secn2_como_42(nome, nuvens):
    """`nuvens_baixas_secn2` da 4.3+ com as janelas de SECN2_JANELA_43 repostas
    como a 4.2 as lia (''). Verifica que a janela nova é a esperada; o resto
    (valor, referência, superfície, pontos, área lida, LCA) fica por comparar."""
    if nome not in SECN2_JANELA_43:
        return nuvens
    conteudo, saida = nuvens
    saida = list(saida)
    for i, janela in SECN2_JANELA_43[nome].items():
        base = saida[i]
        assert base[2] == janela, (nome, i, base)
        saida[i] = base[:2] + ("",) + base[3:]
    return conteudo, saida


def avisos_secn2_como_42(nome, avisos):
    """Avisos da 4.3+ com a janela das bases de SECN2_JANELA_43 tirada da linha
    da nota "Nuvens baixas na Secção II" (como na 4.1/4.2). Cada janela tem de
    lá estar exactamente uma vez, na linha da base certa."""
    if nome not in SECN2_JANELA_43:
        return avisos
    out, achou = [], 0
    for tipo, texto in avisos:
        if "Nuvens baixas na Secção II" in texto:
            linhas = texto.split("\n")
            bases = [k for k, ln in enumerate(linhas) if ln.startswith("- base ")]
            for i, janela in SECN2_JANELA_43[nome].items():
                k = bases[i]
                assert linhas[k].count(f", {janela} — ") == 1, (nome, linhas[k])
                linhas[k] = linhas[k].replace(f", {janela} — ", " — ")
            texto = "\n".join(linhas)
            achou += 1
        out.append((tipo, texto))
    assert achou == 1, nome
    return out


def test_arquivo_igual_a_4_2(eng, eng42):
    """Nenhum GAMET do arquivo tem janelas a meio da linha que mudem: os
    blocos, as decisões e os avisos são iguais aos da 4.2. Única diferença: a
    janela "21/24" (GAMET real 232100/240300, TURB MOD), que a 4.2 não lia
    (só até 23) e a 4.3 lê com o critério de _cortes_janela (até 24)."""
    fich = _arquivo()
    if not fich:
        pytest.skip("arquivo (ramo dados) não disponível")
    sig = lambda bl: [(b.phenomenon, b.value, b.qualifier, b.surface,  # noqa: E731
                       round(b.polygon.area, 9)) for b in bl]
    lidas_24 = 0
    secn2_janela = set()
    for p in fich:
        t = conftest.sfc_wind_475(p.read_text(encoding="utf-8").strip())  # 4.7.5
        if conftest.superficie_476(eng, t):
            continue  # 4.7.6: verificado em test_v476.py
        if conftest.linha_48(t):
            continue  # 4.8: "D OF LINE" no GAMET, verificado em test_v48.py
        if conftest.cb_49(eng, t):
            continue  # 4.9: CB/TCU colado em toda a FIR, verificado em test_v49.py
        novo, antigo = _comparar(eng, eng42, t)
        assert novo == antigo, p.name
        bn, bv = eng.parse_gamet(t)[0], eng42.parse_gamet(t)[0]
        assert sig(bn) == sig(bv), p.name
        for n, v in zip(bn, bv):
            if (n.window, n.janela_ambigua) != (v.window, v.janela_ambigua):
                assert v.window == "" and v.janela_ambigua and n.window.endswith("–24Z"), p.name
                lidas_24 += 1
        assert eng.campos_nao_interpretados(t) == eng42.campos_nao_interpretados(t)
        assert eng.subentradas_sem_area(t) == eng42.subentradas_sem_area(t)
        nuvens = eng.nuvens_baixas_secn2(t)
        if nuvens != eng42.nuvens_baixas_secn2(t):
            secn2_janela.add(p.name)
        assert secn2_como_42(p.name, nuvens) == eng42.nuvens_baixas_secn2(t), p.name
    assert secn2_janela == {n for n in SECN2_JANELA_43 if any(p.name == n for p in fich)}


# GAMETs do arquivo com uma janela `HH/24` que a 4.2 não lia (só lia até 23:
# deixava a subentrada sem janela, ambígua, a contar sempre no resto) e que a
# 4.3 lê (`test_arquivo_igual_a_4_2` já aceita `–24Z`). Aí, passada a janela e
# a margem de 1 h, o resto do período da 4.3 pode ser menos severo do que o da
# 4.2 — só se todos os blocos ignorados tiverem janela própria terminada a
# `–24Z`. Conjunto fixo (o teste falha se aparecer outro ou se este deixar de o
# ser). 212100/220300 de 21-nov-2026: `SIG CLD:21/24 E OF W00800 LCA BKN
# 002-008/010HFT AGL` e `SIGWX:21/24 N OF N3920 AND E OF W00800 EMBD TS`; às
# 02:45Z (2h45 depois do fim da janela) os 17 pontos a E de W00800 ficam GO no
# resto (na 4.2 NO-GO).
RESTO_JANELA_24 = {"20261121T2040Z_212100-220300_254d1e725a.txt"}


# GAMETs do arquivo em que a mesma janela `21/24` (a 4.1/4.2 só liam até 23 e
# deixavam a subentrada sem janela; a 4.3 lê-a) muda as REGIÕES: a subentrada
# 21–24Z fica com a nota "apenas 21–24Z" e a região NO-GO parte-se em duas com
# notas diferentes (por_dec igual a menos do último algarismo, por somar duas
# áreas). Conjunto fixo (os testes contra a 4.1/4.2 falham se aparecer outro).
# 292100/300300 de 29-nov-2026: `SFC VIS:21/24 BTN N3900 AND N4100 LAN LCA
# 0100-5000M FG/BR 00/03 S OF N4100 LAN LCA …` e o mesmo em SIG CLD (`LCA BKN
# 002-008/012HFT AGL`): 3 regiões (2 NO-GO + GO); na 4.1/4.2, 2. Verificado a
# 30-nov-2026: o texto com `20/23` (que as três versões lêem) ou sem a janela
# dá regiões iguais às da 4.1/4.2 — a diferença é só a leitura da janela.
REGIOES_JANELA_24 = {"20261129T2053Z_292100-300300_bf59dba6b4.txt"}


def regioes_iguais_salvo_janela_24(eng, novo, antigo, nome):
    """Para os GAMETs de REGIOES_JANELA_24: as decisões (52 aeródromos e
    grelha de 0,3°) e a área de cada decisão (geometria, 1e-12) são iguais às
    da 4.1/4.2; cada região nova cabe numa antiga com a mesma decisão, os
    mesmos valores e motivos e, sem as notas "apenas HH–24Z", as mesmas notas.
    Avisos e faixa comparam-se à parte (iguais)."""
    from shapely.ops import unary_union
    assert nome in REGIOES_JANELA_24, (nome, "regiões diferentes das da 4.1/4.2")
    assert len(novo["regioes"]) > len(antigo["regioes"]), nome
    assert set(novo["por_dec"]) == set(antigo["por_dec"]), nome
    for d in novo["por_dec"]:
        assert abs(novo["por_dec"][d] - antigo["por_dec"][d]) < 1e-9, (nome, d)
        un = unary_union([g["polygon"] for g in novo["regioes"] if g["decision"] == d])
        uv = unary_union([g["polygon"] for g in antigo["regioes"] if g["decision"] == d])
        assert un.symmetric_difference(uv).area < 1e-12, (nome, d)
    for k, (la, lo) in _pontos(eng, grelha=True):
        rn = eng.find_region_for_point(novo["regioes"], la, lo)
        rv = eng.find_region_for_point(antigo["regioes"], la, lo)
        assert (rn or {}).get("decision") == (rv or {}).get("decision"), (nome, k)
    so_24 = 0
    for a in novo["regioes"]:
        cabe = [b for b in antigo["regioes"]
                if a["polygon"].difference(b["polygon"]).area < 1e-12]
        assert len(cabe) == 1, (nome, a["label"])
        b = cabe[0]
        assert set(a) == set(b), nome
        for k in a:
            if k in ("polygon", "label"):
                continue
            if k == "notas":
                sem = [n for n in conftest.notas_sem_parcial_474(a[k])
                       if not re.search(r"apenas \d{2}–24Z", n)]
                assert sem == b[k], (nome, a[k], b[k])
                so_24 += len(sem) < len(a[k])
            elif k == "reasons":
                assert (conftest.motivos_sem_parcial_473(conftest.motivos_sem_camada_471(a[k]))
                        == sorted(conftest.motivos_sem_camada_471(b[k]))), (nome, k)
            else:
                assert a[k] == b[k], (nome, k)
    assert so_24 > 0, nome      # a diferença vem da nota da janela 21–24Z


def test_arquivo_analise_completa_e_resto(eng, eng42):
    fich = _arquivo()
    if not fich:
        pytest.skip("arquivo (ramo dados) não disponível")
    indice = conftest.indice_sem_altos_60(conftest.indice_sem_margem_451(indice_sem_graus(indice_sem_linhas(
        json.loads(INDICE.read_text(encoding="utf-8")) if INDICE.exists() else None)),
        eng))  # 4.5, 4.6, 4.5.1
    entradas = {e["ficheiro"]: e for e in (indice or {}).get("gamets", [])}
    menos_severos = set()
    regioes_24 = set()
    for f in fich:
        texto = conftest.sfc_wind_475(f.read_text(encoding="utf-8"))  # 4.7.5
        if conftest.linha_48(texto):
            continue  # 4.8: "D OF LINE" no GAMET, verificado em test_v48.py
        if conftest.cb_49(eng, texto):
            continue  # 4.9: CB/TCU colado em toda a FIR, verificado em test_v49.py
        m = re.match(r"(\d{8})T", f.name)
        if not m:
            continue
        ref = datetime.strptime(m.group(1), "%Y%m%d").replace(tzinfo=timezone.utc)
        ini, fim, _ = eng.parse_validity(texto, ref + timedelta(hours=12))
        if ini is None:
            continue
        entrada = entradas.get(str(f.relative_to(conftest.DADOS_TESTES)))
        for agora in (ini + timedelta(minutes=30), ini + timedelta(hours=3, minutes=30),
                      fim - timedelta(minutes=15)):
            for args, kw in ((("manual",), {}),
                             (("arquivo_hist",), {"indice": indice, "entrada": entrada})):
                if args[0] == "arquivo_hist" and not entrada:
                    continue
                # Sem janelas a meio da linha no arquivo: o resto nunca é
                # menos severo do que o da 4.2 (estrito), excepto nos GAMETs com
                # janela `HH/24` de RESTO_JANELA_24 (só com janela própria
                # `–24Z` terminada há mais da margem de 1 h)
                janela_24 = f.name in RESTO_JANELA_24
                menos, novo, antigo = _resto_contra_42(eng, eng42, texto, agora, f.name,
                                                       estrito=not janela_24,
                                                       fonte=args[0], **kw)
                if menos:
                    menos_severos.add(f.name)
                    for b in novo["resto"]["ignorados"]:
                        assert b.window.endswith("–24Z"), (f.name, b.window, b.parte)
                        iv = eng.janela_intervalo(b.window, ini)
                        assert iv[1] + eng._RESTO_MARGEM <= agora, (f.name, b.window)
                # SECN2_JANELA_43: só a janela da base na nota da Secção II
                assert (avisos_secn2_como_42(f.name, avisos_redaccao_43(novo["avisos"]))
                        == antigo["avisos"]), f.name
                if len(novo["regioes"]) != len(antigo["regioes"]):
                    # REGIOES_JANELA_24: a janela 21/24 parte uma região
                    regioes_iguais_salvo_janela_24(eng, novo, antigo, f.name)
                    regioes_24.add(f.name)
                    continue
                assert novo["por_dec"] == antigo["por_dec"], f.name
                assert [g["decision"] for g in novo["regioes"]] == \
                       [g["decision"] for g in antigo["regioes"]]
    assert menos_severos == {n for n in RESTO_JANELA_24 if any(f.name == n for f in fich)}
    assert regioes_24 == {n for n in REGIOES_JANELA_24 if any(f.name == n for f in fich)}


def test_arquivo_212100_janela_24_ignorada_as_0245(eng, eng42):
    """GAMET real 212100/220300 (RESTO_JANELA_24): às 02:45Z a 4.3+ ignora no
    resto os blocos das 21–24Z (terminados há 2h45) e os 17 pontos a E de W00800
    ficam menos severos do que na 4.2, que deixava o `21/24` sem janela
    (ambíguo)."""
    f = conftest.DADOS_TESTES / "gamets" / "2026" / "11" / "20261121T2040Z_212100-220300_254d1e725a.txt"
    if not f.exists():
        pytest.skip("arquivo (ramo dados) não disponível")
    texto = f.read_text(encoding="utf-8")
    agora = datetime(2026, 11, 22, 2, 45, tzinfo=timezone.utc)
    menos, rn, rv = _resto_contra_42(eng, eng42, texto, agora, f.name, fonte="manual")
    assert menos
    # A 4.2 deixava todos os blocos 21/24 sem janela e ambíguos
    bv = eng42.parse_gamet(texto)[0]
    assert all(b.window == "" for b in bv if b.phenomenon in ("BASE_AGL", "TS", "CB"))
    ign = rn["resto"]["ignorados"]
    assert ign and {b.window for b in ign} == {"21–24Z"}
    assert {b.phenomenon for b in ign} >= {"BASE_AGL", "TS"}
    menos_pts = {n for n, (la, lo) in eng.AERODROMES.items()
                 if GRAV[_resto_ponto(eng, rn, la, lo)] < GRAV[_resto_ponto(eng42, rv, la, lo)]}
    # Os 17 pontos a E de W00800 (todos GO no resto; na 4.2 NO-GO)
    assert menos_pts == {
        "Faro (LPFR)", "Beja (LPBJ)", "Évora (LPEV)", "Vila Real (LPVR)", "Bragança (LPBG)",
        "Castelo Branco (LPCB)", "Chaves (LPCH)", "Mirandela (LPMI)", "Mogadouro (LPMU)",
        "Proença-a-Nova (LPPN)", "Seia (LPSE)", "Viseu (LPVZ)", "Beja UL (LP51)",
        "Cabeceiras de Basto (LP53)", "Campinho (LP54)", "Herdade da Lameira (LP57)",
        "Cabeço da Vaca (LP66)"}
    assert all(eng.AERODROMES[n][1] > -8.0 for n in menos_pts)
    # A decisão principal (pior caso do período) não muda
    assert rn["por_dec"] == rv["por_dec"]



def test_arquivo_292100_janela_24_parte_a_regiao(eng, eng42):
    """GAMET real 292100/300300 de 29-nov-2026 (REGIOES_JANELA_24): a 4.3+ dá
    aos blocos `21/24 BTN N3900 AND N4100 LAN …` a janela 21–24Z (a 4.2 deixava-
    -os sem janela) e a região NO-GO parte-se em duas (notas diferentes), com as
    mesmas decisões e a mesma área. A causa é só a janela: com `20/23` (que a
    4.2 lê) ou sem janela, as regiões são iguais às da 4.2."""
    f = conftest.DADOS_TESTES / "gamets" / "2026" / "11" / "20261129T2053Z_292100-300300_bf59dba6b4.txt"
    if not f.exists():
        pytest.skip("arquivo (ramo dados) não disponível")
    texto = f.read_text(encoding="utf-8")
    assert texto.count("21/24 BTN N3900 AND N4100 LAN LCA") == 2   # SFC VIS e SIG CLD
    agora = datetime(2026, 11, 29, 21, 30, tzinfo=timezone.utc)
    bn, bv = eng.parse_gamet(texto)[0], eng42.parse_gamet(texto)[0]
    assert sorted(b.window for b in bn) == ["00–03Z", "00–03Z", "21–24Z", "21–24Z"]
    assert sorted(b.window for b in bv) == ["", "", "00–03Z", "00–03Z"]
    rn, rv = eng.analisar_gamet(texto, agora=agora), eng42.analisar_gamet(texto, agora=agora)
    assert [g["decision"] for g in rn["regioes"]] == ["NO-GO", "NO-GO", "GO"]
    assert [g["decision"] for g in rv["regioes"]] == ["NO-GO", "GO"]
    regioes_iguais_salvo_janela_24(eng, rn, rv, f.name)
    for outra in ("20/23 BTN", "BTN"):
        t = texto.replace("21/24 BTN", outra)
        rn, rv = eng.analisar_gamet(t, agora=agora), eng42.analisar_gamet(t, agora=agora)
        assert rn["por_dec"] == rv["por_dec"], outra
        assert [(g["decision"], g["notas"]) for g in rn["regioes"]] == \
               [(g["decision"], g["notas"]) for g in rv["regioes"]], outra


def test_arquivo_250300_secn2_janela_a_meio_da_linha(eng, eng42):
    """GAMET real 250300/250900 de 25-nov-2026 (SECN2_JANELA_43): na Secção II
    `… AGL 03/06 FEW/SCT AS/AC 060-090/100-130HFT AMSL 06/09 N OF N3730 SCT/BKN
    AS/AC 060-090/120-150HFT AMSL` a 4.3+ lê as duas bases AS/AC 6000 ft AMSL
    com as janelas 03–06Z e 06–09Z (a 4.2 dava à 1.ª todo o período). A nota é
    informativa: as decisões nos 52 pontos são iguais às da 4.2."""
    nome = "20261125T0241Z_250300-250900_98469ed44c.txt"
    f = conftest.DADOS_TESTES / "gamets" / "2026" / "11" / nome
    if not f.exists():
        pytest.skip("arquivo (ramo dados) não disponível")
    texto = f.read_text(encoding="utf-8")
    pontos = ["Bragança (LPBG)", "Seia (LPSE)", "Cabeço da Vaca (LP66)"]
    conteudo, nuvens = eng.nuvens_baixas_secn2(texto)
    assert conteudo.startswith("SCT/BKN SC/CU 012-030/045HFT AGL 03/06 FEW/SCT AS/AC")
    # A base AGL de 1200 ft não é baixa (≥ 1000 ft): só as duas AMSL
    assert nuvens == [(6000, "AMSL", "03–06Z", "", pontos, True, False),
                      (6000, "AMSL", "06–09Z", "", pontos, True, False)]
    # A 4.2 lia a 1.ª sem janela; o resto igual
    _c, nuvens42 = eng42.nuvens_baixas_secn2(texto)
    assert nuvens42 == [(6000, "AMSL", "", "", pontos, True, False),
                        (6000, "AMSL", "06–09Z", "", pontos, True, False)]
    for agora in (datetime(2026, 11, 25, h, m, tzinfo=timezone.utc)
                  for h, m in ((3, 30), (6, 30), (8, 45))):
        rn = eng.analisar_gamet(texto, agora=agora)
        rv = eng42.analisar_gamet(texto, agora=agora)
        (nota,) = [x for t, x in rn["avisos"] if "Nuvens baixas na Secção II" in x]
        assert "6000 ft AMSL**, 03–06Z — " in nota
        assert "6000 ft AMSL**, 06–09Z — " in nota
        assert all(c in nota for c in ("LPBG", "LPSE", "LP66"))
        assert rn["por_dec"] == rv["por_dec"]
        for n, (la, lo) in eng.AERODROMES.items():
            assert (eng.find_region_for_point(rn["regioes"], la, lo)["decision"]
                    == eng42.find_region_for_point(rv["regioes"], la, lo)["decision"]), n
            assert _resto_ponto(eng, rn, la, lo) == _resto_ponto(eng42, rv, la, lo), n
        # Fora a janela da nota, os avisos são os da 4.2
        assert avisos_secn2_como_42(nome, avisos_redaccao_43(rn["avisos"])) == rv["avisos"]

# --- Contra o motor da 4.2: subentradas geradas -------------------------------------

QUALS = ["", "", "W OF W00715 ", "N OF N4000 ", "S OF N3900 AND W OF W00800 ",
         "BTN N3840 AND N4000 ", "E OF W00800 ", "N OF N4100 AND E OF W00800 "]
SUPS = ["MAR", "LAN", "COT", "MAR AND COT", "COT AND LAN", "LAN AND MAR", "COT MAR"]
VALORES = {
    "SFC VIS": ["LCA 0200-5000M FG/BR", "0800M BR", "3000M RA", "LCA 1,5KM BR", "1200M BR",
                "2000M BR", "LCA 5000 RA"],
    "SIG CLD": ["LCA BKN 001-004/008HFT AGL", "BKN 004/010HFT AGL", "OVC 002/006HFT",
                "ISOL TCU/CB 020/XXXHFT AGL", "BKN 008/015HFT AMSL", "OCNL CB 030/XXXHFT AGL",
                "BKN 002/ABV 030HFT AGL", "SCT 010-020/030-040HFT AGL"],
    "SIGWX": ["ISOL TS", "OCNL TSRA", "SQL", "FZDZ", "FRQ CB", "ISOL EMBD TS"],
    "TURB": ["SEV SFC/FL080", "MOD SFC/FL050", "MOD ABV FL070", "SEV FL050/100 MOV E 10KT"],
    "ICE": ["SEV FL060/FL120", "MOD FL050/FL100"],
    "SFC WSPD": ["30KT", "25-35KT", "32KT", "20KT"],
    "MTW": ["SEV FL050/100", "MOD SFC/FL080"],
    "MT OBSC": ["", "BY CLD"],
}


def _jan(rng, h):
    return f"{h:02d}/{min(h + 2, 24):02d}"


def _subentrada(rng):
    campo = rng.choice(list(VALORES))
    val = lambda: rng.choice(VALORES[campo])  # noqa: E731
    h = rng.choice([9, 10, 11])
    jan0 = rng.choice(["", f"{_jan(rng, h)} "])
    sup0 = rng.choice(["", "", f"{rng.choice(SUPS)} "])
    lca0 = rng.choice(["", "", "", "LCA "])
    partes = [f"{jan0}{lca0}{rng.choice(QUALS)}{sup0}{val()}"]
    for _ in range(rng.choice([1, 1, 2])):
        h = min(h + rng.choice([1, 2]), 22)
        sep = rng.choice(["", "", "AND "])
        tipo = rng.choice(["sup", "valores", "valores", "sup_fim", "qual", "sup_qual", "lca"])
        if tipo == "sup":
            resto = f"{rng.choice(SUPS)} {val()}"
        elif tipo == "valores":
            resto = val()
        elif tipo == "sup_fim":
            resto = rng.choice(SUPS)
        elif tipo == "qual":
            resto = f"{rng.choice(QUALS[2:])}{val()}"
        elif tipo == "sup_qual":
            resto = f"{rng.choice(SUPS)} {rng.choice(QUALS[2:])}{val()}"
        else:
            resto = f"LCA {val()}"
        partes.append(f"{sep}{_jan(rng, h)} {resto}".rstrip())
    if rng.random() < 0.15:
        partes.append(f"{rng.choice(QUALS[2:])}{val()}")
    texto = " ".join(p for p in partes if p.strip())
    if rng.random() < 0.1:
        texto += f"\n{val()}"
    return f"{campo}{rng.choice([':', ': ', ' '])}{texto}"


def test_geradas_contra_4_2(eng, eng42):
    rng = random.Random(int(os.environ.get("GAMET_SEMENTE", "43")))
    n = int(os.environ.get("GAMET_CASOS", "300"))
    mudaram = partidos = com_resto = menos = 0
    for k in range(n):
        corpo = " ".join(_subentrada(rng) for _ in range(rng.choice([1, 1, 2])))
        t = _g(corpo)
        novo, antigo = _comparar(eng, eng42, t, grelha=(k % 3 == 0))
        mudaram += novo != antigo
        partidos += any(eng._cortes_janela(l) for l in eng.normalize(corpo).splitlines())
        if k % 2 == 0:
            for agora in (_t(11, 15), _t(12, 30), _t(14, 0)):
                m, rn, _rv = _resto_contra_42(eng, eng42, t, agora, corpo)
                com_resto += rn["resto"] is not None
                menos += m
    # O gerador exercita de facto a mudança
    assert partidos > n // 2
    assert mudaram > 0
    assert com_resto > 0
    assert menos > 0          # o defeito 2 corrigido (janela própria) aparece


# Partes sem fenómeno (revisor da 4.3): a linha não é lida por inteiro, os
# blocos dela contam sempre no resto e a parte avisa.
VAZIAS = {
    "SFC VIS": ["FG", "BR", "BR LAN", "IMPR", "XYZ"],
    "SIG CLD": ["BKN ST", "BKN", "XYZ", "BKN 00X/006HFT"],
    "SIGWX": ["OCNL", "XYZ"],
    "TURB": ["FL050/100", "XYZ"],
    "SFC WSPD": ["XYZ", "KTS"],
}
# Só superfície: só no fim (seguida de uma janela seria a janela dela)
VAZIAS_FIM = ["MAR", "LAN", "COT AND LAN", "MAR AND COT"]


def test_geradas_parte_sem_fenomeno_nunca_menos_severo(eng, eng42):
    """Linha só com janelas e valores, com pelo menos uma parte sem fenómeno:
    em nenhuma hora o resto da 4.3 é menos severo do que o da 4.2, todos os
    blocos da linha ficam janela_ambigua e há um aviso para a parte vazia."""
    rng = random.Random(int(os.environ.get("GAMET_SEMENTE", "43")) + 1)
    n = int(os.environ.get("GAMET_CASOS", "300")) // 3
    for _ in range(n):
        campo = rng.choice(list(VAZIAS))
        h = rng.choice([9, 10])
        partes = [f"{h:02d}/{h + 1:02d} {rng.choice(VALORES[campo])}"]
        vazias = []
        for _ in range(rng.choice([1, 2, 3])):
            h += 1
            if rng.random() < 0.5 or (not vazias and h >= 12):
                v = f"{h:02d}/{min(h + 2, 15):02d} {rng.choice(VAZIAS[campo])}"
                vazias.append(v)
            else:
                v = f"{h:02d}/{min(h + 2, 15):02d} {rng.choice(VALORES[campo])}"
            partes.append(rng.choice(["", "AND "]) + v)
        if rng.random() < 0.3:
            h += 1
            v = f"{h:02d}/{min(h + 2, 15):02d} {rng.choice(VAZIAS_FIM)}"
            vazias.append(v)
            partes.append(v)
        if not vazias:
            continue
        corpo = f"{campo}:" + " ".join(partes)
        t = _g(corpo)
        _comparar(eng, eng42, t)
        bl, *_ = eng.parse_gamet(t)
        assert bl and all(b.janela_ambigua for b in bl), corpo
        avisos = eng.campos_nao_interpretados(t)
        assert any(f": {vazias[-1]}" in a for a in avisos), (corpo, avisos)
        for agora in (_t(10, 30), _t(12, 0), _t(13, 30), _t(14, 50)):
            _resto_contra_42(eng, eng42, t, agora, corpo, estrito=True)
