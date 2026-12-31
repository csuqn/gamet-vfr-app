"""7.7.1 — SIGMET/AIRMET com área "WI" e MOV: a deslocação em longitude usava só
o cosseno da latitude mais a norte da área ANTES de se mover. Num MOV na
diagonal a área deslocada ficava longe demais para E/W (rumos para sul) ou perto
demais (rumos para norte) e a margem de 10 NM ficava curta de um dos lados:
3,9 NM a menos no SIGMET real U02 211100/211500 de 21-dez-2026.

Agora usam-se os cossenos dos dois extremos de latitude por onde a área passa, e
fica a envolvente (como nas linhas e nos qualificadores desde a 4.5/4.5.1). A
área nova contém sempre a da 7.7.

A posição de referência é calculada aqui à parte, vértice a vértice, com o
cosseno da latitude média do percurso, e as distâncias numa esfera em que 1' de
latitude é 1 NM.

tests/referencia/app_7_7.py é cópia fixa do app.py do main b958cb0 (não editar).
"""
import json
import math
import os
import random
import re
import types
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pytest
import shapely
from shapely.geometry import MultiPoint, Point

import conftest
from conftest import build_gamet

REF77 = Path(__file__).resolve().parent / "referencia" / "app_7_7.py"
DADOS = conftest.DADOS_TESTES
GRAV = {"GO": 0, "GO COND.": 0.5, "MARGINAL": 1, "NO-GO": 2}
SEMENTE = int(os.environ.get("GAMET_SEMENTE", "771"))
CASOS = int(os.environ.get("GAMET_CASOS", "160"))
RUMOS = {n: i * 22.5 for i, n in enumerate(
    "N NNE NE ENE E ESE SE SSE S SSW SW WSW W WNW NW NNW".split())}
AGORA = datetime(2026, 12, 21, 11, 0, tzinfo=timezone.utc)

U02_21DEZ = (
    "LPPC SIGMET U02 VALID 211100/211500 LPPT- LPPC LISBOA FIR SEV TURB FCST WI "
    "N3811 W01104 - N4039 W01135 - N4056 W00816 - N3846 W00812 - N3811 W01104 "
    "FL160/410 MOV SE 40KT NC")
U01_30DEZ = (
    "LPPC SIGMET U01 VALID 301600/301900 LPPT- LPPC LISBOA FIR SEV TURB FCST WI "
    "N4154 W00717 - N4201 W00832 - N4211 W01032 - N4107 W01108 - N4037 W00847 - "
    "N4154 W00717 FL160/400 MOV ESE 30KT NC")
# (texto, défice da margem na 7.7 em NM medido no relatório de 31-dez-2026)
REAIS = [
    (U02_21DEZ, 3.9),
    ("LPPC SIGMET U02 VALID 301900/302300 LPPT- LPPC LISBOA FIR SEV TURB FCST WI "
     "N4054 W00702 - N4133 W00617 - N4156 W00644 - N4201 W01004 - N4037 W01151 - "
     "N4001 W00943 - N4054 W00702 FL160/400 MOV SE 30KT WKN", 1.1),
    (U01_30DEZ, 0.6),
    ("LPPC SIGMET I01 VALID 210930/211330 LPPT- LPPC LISBOA FIR SEV ICE OBS WI "
     "N3812 W00838 - N3855 W01101 - N3944 W01017 - N3913 W00811 - N3812 W00838 "
     "FL150/220 MOV SE 35KT NC", 1.4),
    ("LPPC SIGMET U02 VALID 181900/182200 LPPT- LPPC LISBOA FIR SEV TURB FCST WI "
     "N4044 W00652 - N4135 W00611 - N4201 W00637 - N4152 W00811 - N4112 W00919 - "
     "N3942 W00909 - N4044 W00652 FL150/400 MOV SE 30KT NC", 1.65),
    ("LPPC SIGMET U02 VALID 161900/162300 LPPT- LPPC LISBOA FIR SEV TURB FCST WI "
     "N4135 W00611 - N4158 W00634 - N4210 W00817 - N4152 W00855 - N4050 W00855 - "
     "N4050 W00653 - N4135 W00611 FL220/380 MOV ESE 15KT NC", 0.4),
]


@pytest.fixture(scope="module")
def eng77():
    mod = types.ModuleType("motor_7_7")
    mod.__dict__["__file__"] = str(REF77)
    exec(compile(conftest._extract_engine_ref(REF77.read_text(encoding="utf-8")), str(REF77),
                 "exec"), mod.__dict__)
    return mod


# --- Cálculo independente ----------------------------------------------------

def _vertices(texto):
    return [(-(int(c) + int(f) / 60), int(a) + int(b) / 60)
            for a, b, c, f in re.findall(r"N(\d\d)(\d\d) W(\d{3})(\d\d)", texto)]


def _varrida(vertices, rumo, nm):
    """Envolvente da área e da área deslocada, vértice a vértice (cos da latitude
    média do percurso), com posições intermédias."""
    ang, pts = math.radians(RUMOS[rumo]), []
    for lo, la in vertices:
        for f in (0, .25, .5, .75, 1):
            la2 = la + f * nm * math.cos(ang) / 60
            lo2 = lo + f * nm * math.sin(ang) / 60 / math.cos(math.radians((la + la2) / 2))
            pts.append((lo2, la2))
    return MultiPoint(pts).convex_hull


def _varrida_do_texto(texto):
    m = re.search(r"VALID (\d\d)(\d\d)(\d\d)/(\d\d)(\d\d)(\d\d) .* MOV (\w+) (\d+)KT", texto)
    d1, h1, m1, d2, h2, m2 = (int(x) for x in m.groups()[:6])
    horas = (d2 - d1) * 24 + (h2 - h1) + (m2 - m1) / 60
    return _varrida(_vertices(texto), m.group(7), int(m.group(8)) * horas)


def _grelha(eng, passo):
    x0, y0, x1, y1 = eng.FIR_POLYGON.bounds
    xs, ys = np.meshgrid(np.arange(x0, x1, passo), np.arange(y0, y1, passo))
    xs, ys = xs.ravel(), ys.ravel()
    ok = shapely.contains_xy(eng.FIR_POLYGON, xs, ys)
    return xs[ok], ys[ok]


def _dist_nm(area, xs, ys):
    """Distância (NM, haversine) de cada ponto à área; 0 dentro dela."""
    anel = area.exterior.segmentize(0.02)
    ax, ay = (np.radians(v)[None, :] for v in anel.xy)
    px, py = np.radians(xs)[:, None], np.radians(ys)[:, None]
    h = (np.sin((ay - py) / 2) ** 2
         + np.cos(ay) * np.cos(py) * np.sin((ax - px) / 2) ** 2)
    d = (2 * np.degrees(np.arcsin(np.sqrt(h))) * 60).min(axis=1)
    d[shapely.contains_xy(area, xs, ys)] = 0
    return d


def _defice(area_app, varrida, grelha, margem=10):
    """Quanto falta (NM) à margem no pior ponto da grelha fora da área da app."""
    xs, ys = grelha
    fora = ~shapely.contains_xy(area_app, xs, ys)
    if not fora.any():
        return 0.0
    return max(0.0, margem - _dist_nm(varrida, xs[fora], ys[fora]).min())


def _contem(maior, menor):
    return menor.difference(maior).area < 1e-9


def _area_airmet(eng, texto, ref=AGORA):
    la = eng.ler_airmet(texto, ref)
    assert la["blocos"], texto
    return eng.unary_union([b.polygon for b in la["blocos"]])


def _ref(texto):
    d, h, m = (int(x) for x in re.search(r"VALID (\d\d)(\d\d)(\d\d)/", texto).groups())
    return datetime(2026, 12, d, h, m, tzinfo=timezone.utc)


# --- SIGMETs reais -----------------------------------------------------------

@pytest.mark.parametrize("texto,defice77", REAIS, ids=[t[12:35] for t, _ in REAIS])
def test_reais_com_a_margem_inteira(eng, eng77, texto, defice77):
    grelha, varrida = _grelha(eng, 0.01), _varrida_do_texto(texto)
    g77, d77 = eng77.area_sigmet(texto, _ref(texto))
    assert _defice(g77, varrida, grelha) == pytest.approx(defice77, abs=0.35)   # o erro
    g, d = eng.area_sigmet(texto, _ref(texto))
    assert _defice(g, varrida, grelha) < 0.1
    assert _contem(g, g77) and g.area > g77.area
    assert d == d77


def test_u02_ponto_a_7_nm_passa_a_no_go(eng, eng77):
    """Decisão no ponto da FIR em que a margem do U02 real mais faltava."""
    xs, ys = _grelha(eng, 0.01)
    # o mesmo U02 com o limite inferior dentro dos níveis VFR (NO-GO na área)
    texto = U02_21DEZ.replace("FL160/410", "SFC/FL100")
    g77, _ = eng77.area_sigmet(texto, AGORA)
    fora = ~shapely.contains_xy(g77, xs, ys)
    d = _dist_nm(_varrida_do_texto(texto), xs[fora], ys[fora])
    i = int(d.argmin())
    x, y = float(xs[fora][i]), float(ys[fora][i])
    assert d[i] < 7
    calmo = build_gamet("SECN I SFC VIS: N OF N4100 6000M BR", validity="210900/211500")
    dec = []
    for m in (eng77, eng):
        r = m.analisar_gamet(calmo, "ipma", boletins=[texto], boletins_at=AGORA, agora=AGORA)
        dec.append(m.find_region_for_point(r["regioes"], y, x)["decision"])
    assert dec == ["GO", "NO-GO"]


# --- Propriedade: polígonos, círculos e rumos gerados ------------------------

def _txt(lo, la):
    la_m, lo_m = round(la * 60), round(-lo * 60)
    return f"N{la_m // 60:02d}{la_m % 60:02d} W{lo_m // 60:03d}{lo_m % 60:02d}"


def _poligono(rnd):
    """Polígono convexo com 3–7 vértices à volta de um ponto junto à FIR."""
    while True:
        cx, cy = rnd.uniform(-12, -5.5), rnd.uniform(35.5, 43.5)
        pts = [(cx + rnd.uniform(-2, 2), cy + rnd.uniform(-1.5, 1.5))
               for _ in range(rnd.randint(4, 9))]
        ch = MultiPoint(pts).convex_hull
        txt = [_txt(*p) for p in list(ch.exterior.coords)[:-1]]
        if ch.area > 0.2 and len(set(txt)) >= 3:
            return " - ".join(txt + txt[:1])


def _circulo(rnd):
    lo, la = -rnd.randint(360, 690) / 60, rnd.randint(2160, 2580) / 60
    raio = rnd.choice([20, 30, 50, 80])
    verts = []
    for i in range(72):                      # destino numa esfera (1' = 1 NM)
        a, r = math.radians(i * 5), math.radians(raio / 60)
        f = math.radians(la)
        f2 = math.asin(math.sin(f) * math.cos(r) + math.cos(f) * math.sin(r) * math.cos(a))
        dl = math.atan2(math.sin(a) * math.sin(r) * math.cos(f),
                        math.cos(r) - math.sin(f) * math.sin(f2))
        verts.append((lo + math.degrees(dl), math.degrees(f2)))
    return f"{raio}NM OF {_txt(lo, la)}", verts


def _casos(semente, n):
    """(texto com {tipo}, área varrida). Cada rumo aparece n/16 vezes."""
    rnd = random.Random(semente)
    for i in range(n):
        rumo, kt = list(RUMOS)[i % 16], rnd.choice([10, 20, 30, 40, 60])
        forma = rnd.choice(["pol", "pol", "pol", "circ", "obs", "dois"])
        horas, fase = 4, "FCST"
        if forma == "circ":
            area, verts = _circulo(rnd)
        else:
            area = _poligono(rnd)
            verts = _vertices(area)
        if forma == "obs":                  # observada 1 h antes da validade
            horas, fase = 5, "OBS AT 1000Z"
        if forma == "dois":                 # observada + prevista
            b = _poligono(rnd)
            verts += _vertices(b)
            area += f" FCST AT 1500Z WI {b}"
            fase = "OBS"
        yield (f"LPPC {{}} VALID 211100/211500 LPPT- LPPC LISBOA FIR {{}} {fase} WI {area} "
               f"SFC/FL100 MOV {rumo} {kt}KT NC"), _varrida(verts, rumo, kt * horas), rumo


def test_propriedade_margem_inteira_e_contem_a_7_7(eng, eng77):
    grelha = _grelha(eng, 0.04)
    verificados, curtos77, rumos_curtos = 0, 0, set()
    for modelo, varrida, rumo in _casos(SEMENTE, CASOS):
        s = modelo.format("SIGMET U02", "SEV TURB")
        g, d = eng.area_sigmet(s, AGORA)
        g77, d77 = eng77.area_sigmet(s, AGORA)
        assert g is not None and g77 is not None and d == d77, s
        assert _contem(g, g77), s
        assert _defice(g, varrida, grelha) <= 0.1, s
        if _defice(g77, varrida, grelha) > 0.1:
            curtos77 += 1
            rumos_curtos.add(rumo)
        verificados += not g.is_empty
        # AIRMET: a mesma área, sem margem
        a = modelo.format("AIRMET 3", "SEV TURB")
        ga = [m.ler_airmet(a, AGORA)["blocos"] for m in (eng, eng77)]
        ga, ga77 = (eng.unary_union([b.polygon for b in bs]) for bs in ga)
        assert _contem(ga, ga77), a
        falta = varrida.intersection(eng.FIR_POLYGON).difference(ga.buffer(0.002))
        assert falta.area < 1e-6, a
        assert _contem(g, ga), a
    assert verificados > CASOS / 2
    if CASOS >= 160:                         # a propriedade apanha o erro da 7.7,
        assert curtos77 > 20                 # também em rumos para norte
        assert rumos_curtos & {"NNE", "NE", "ENE", "NNW", "NW", "WNW"}
        assert rumos_curtos & {"SSE", "SE", "ESE", "SSW", "SW", "WSW"}


def test_margem_nova_contem_a_antiga_ao_metro(eng, eng77):
    """Os arcos dos 10 NM são segmentos: sem juntar a área da 7.7, a nova perdia
    até ~10 m dela nalguns vértices. Aqui a diferença tem de ser só numérica."""
    for modelo, *_ in _casos(SEMENTE + 2, CASOS):
        s = modelo.format("SIGMET U02", "SEV TURB")
        g, g77 = eng.area_sigmet(s, AGORA)[0], eng77.area_sigmet(s, AGORA)[0]
        assert g77.difference(g.buffer(1e-9)).is_empty, s


def test_airmet_wi_com_mov_sem_margem(eng, eng77):
    a = (U02_21DEZ.replace("SIGMET U02", "AIRMET 2").replace("SEV TURB", "SFC VIS 0800M FG")
         .replace("FL160/410 ", ""))
    varrida = _varrida_do_texto(a).intersection(eng.FIR_POLYGON)
    g, g77 = _area_airmet(eng, a), _area_airmet(eng77, a)
    assert varrida.difference(g77).area > 0.01                    # o erro da 7.7
    assert varrida.difference(g).area < 1e-6
    assert _contem(g, g77)
    # sem os 10 NM do SIGMET
    s, _ = eng.area_sigmet(U02_21DEZ, AGORA)
    assert s.area > g.area + 0.1 and _contem(s, g)
    assert {b.phenomenon for b in eng.ler_airmet(a, AGORA)["blocos"]} == {"VIS"}


def test_deslocacao_absurda_nao_rebenta(eng, eng77):
    """999 KT para NE passa dos 90° de latitude: nunca menos área do que a 7.7."""
    for rumo in ("NE", "SW", "N"):
        s = U02_21DEZ.replace("MOV SE 40KT", f"MOV {rumo} 999KT")
        g, g77 = eng.area_sigmet(s, AGORA)[0], eng77.area_sigmet(s, AGORA)[0]
        assert _contem(g, g77), s


# --- O que fica exactamente igual --------------------------------------------

AREA = "WI N3811 W01104 - N4039 W01135 - N4056 W00816 - N3846 W00812 - N3811 W01104"


@pytest.mark.parametrize("area,mov", [
    (AREA, "STNR NC"), (AREA, "NC"), ("WI 30NM OF N3830 W00900", "STNR"),
    (AREA, "MOV XX 20KT"), (AREA, "MOV SE"),                       # ilegíveis
    ("S OF N3800", "MOV NE 20KT"), ("N OF N40", "MOV SE 30KT"),
    ("BTN N3800 AND N3900", "MOV ESE 30KT"), ("E OF W00800", "MOV WNW 20KT"),
    ("S BTN N3720 - N3800", "MOV NE 15KT"), ("S OF N3800 AND W OF W00800", "STNR"),
    ("W OF LINE N4300 W01000 - N3600 W01000", "MOV SE 20KT"),
    ("SW OF LINE N3508 W01641 - N35 W01628 AND W OF LINE N35 W01628 - N3149 W01734",
     "MOV NE 25KT"),
    ("ENTIRE FIR", "MOV SE 20KT"),
])
def test_sem_mov_linhas_e_qualificadores_iguais(eng, eng77, area, mov):
    for tipo, fen in (("SIGMET U02", "SEV TURB"), ("AIRMET 2", "SFC VIS 0800M FG")):
        s = (f"LPPC {tipo} VALID 211100/211500 LPPT- LPPC LISBOA FIR {fen} FCST {area} "
             f"SFC/FL100 {mov}")
        (g, d), (g77, d77) = (m._area_boletim(*m._corpo_boletim(s), AGORA) for m in (eng, eng77))
        assert d == d77, s
        assert (g is None) == (g77 is None), s
        if g is not None:
            assert g.equals_exact(g77, 0), s
        if tipo[0] == "S":
            a, a77 = eng.area_sigmet(s, AGORA)[0], eng77.area_sigmet(s, AGORA)[0]
            assert (a is None and a77 is None) or a.equals_exact(a77, 0), s


def test_com_a_correccao_desligada_e_a_7_7(eng, eng77, monkeypatch):
    """`conftest.cos_wi_77`, usada nos módulos que comparam com motores
    anteriores, repõe exactamente a área da 7.7."""
    monkeypatch.setattr(eng, "_cos_deslocacao_wi", conftest.cos_wi_77)
    casos = [t for t, _ in REAIS] + [
        m.format("SIGMET U02", "SEV TURB") for m, *_ in _casos(SEMENTE + 1, 48)]
    for s in casos:
        assert eng.area_sigmet(s, _ref(s))[0].equals_exact(eng77.area_sigmet(s, _ref(s))[0], 0), s


# --- Arquivo -----------------------------------------------------------------

def _indice():
    f = DADOS / "indice.json"
    if not f.exists():
        pytest.skip("sem dados/")
    return json.loads(f.read_text(encoding="utf-8"))


def test_boletins_do_arquivo(eng, eng77):
    """Só mudam os boletins WI com MOV, e nunca para menos área."""
    mudaram = 0
    for e in _indice().get("sigmets", []):
        txt = e.get("texto", "")
        ref = eng._iso_utc(e.get("inicio")) or AGORA
        t, corpo = eng._corpo_boletim(txt)
        (g, d), (g77, d77) = (m._area_boletim(t, corpo, ref) for m in (eng, eng77))
        assert d == d77 and (g is None) == (g77 is None), txt
        if g is None:
            continue
        if re.search(r"\bWI\b", corpo) and re.search(r"\bMOV\b", corpo):
            assert _contem(g, g77), txt
            mudaram += g.area > g77.area + 1e-9
        else:
            assert g.equals_exact(g77, 0), txt
    assert mudaram > 0


def test_arquivo_nunca_mais_permissivo(eng, eng77):
    indice, n = _indice(), 0
    xs, ys = _grelha(eng, 0.3)
    pontos = [*eng.AERODROMES.values(), *eng.ULTRALIGHT_STRIPS.values(),
              *zip(ys.tolist(), xs.tolist())]
    com_mov = [e for e in indice["sigmets"]
               if re.search(r"\bWI\b.*\bMOV\b", " ".join(e.get("texto", "").split()))]
    for entrada in indice.get("gamets", []):
        f = DADOS / entrada["ficheiro"]
        ini, fim = eng._iso_utc(entrada.get("inicio")), eng._iso_utc(entrada.get("fim"))
        if not f.exists() or not ini or not fim:
            continue
        # sem um boletim WI com MOV no período, a correcção não entra em jogo
        if not any(eng._iso_utc(e.get("inicio")) and eng._iso_utc(e.get("fim"))
                   and eng._iso_utc(e["inicio"]) < fim and ini < eng._iso_utc(e["fim"])
                   for e in com_mov):
            continue
        texto = f.read_text(encoding="utf-8")
        kw = dict(indice=indice, entrada=entrada, agora=ini + timedelta(hours=1))
        rn = eng.analisar_gamet(texto, "arquivo_hist", **kw)
        rv = eng77.analisar_gamet(texto, "arquivo_hist", **kw)
        for la, lo in pontos:
            a, b = (m.find_region_for_point(r["regioes"], la, lo)
                    for m, r in ((eng, rn), (eng77, rv)))
            if a and b:
                assert GRAV[a["decision"]] >= GRAV[b["decision"]], (f.name, la, lo)
        n += 1
    assert n > 0


def test_versoes(eng, eng77):
    assert eng77.APP_VERSION == "7.7"
    assert tuple(int(x) for x in eng.APP_VERSION.split(".")) >= (7, 7, 1)
