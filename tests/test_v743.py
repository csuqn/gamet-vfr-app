"""
7.4.3 — quantidade de nuvem repetida no intervalo de bases
("BKN001-BKN003/008HFT AGL").

GAMET real 120900/121500 de 12-dez-2026 (recolhido às 08:45Z), Secção I:
"SIG CLD:09/12 LAN AND COT LCA BKN 003-006/012HFT AGL N OF N4030 AND E OF
W00800 LCA BKN001-BKN003/008HFT AGL" — gralha do IPMA de "BKN 001-003/008HFT".
Até à 7.4.2 `_CLD_BASE_RE` não lia a base (o número colado a "BKN" não começa
uma base, e o "-BKN003" não era fim de intervalo): sem bloco BASE_AGL, aviso
"Campo não interpretado" e, às 13:30Z, o «Resto do período» dava MARGINAL em
LPBG/LPVR (só a VIS 500 m LCA) em vez de NO-GO (base 100 ft LCA, sem janela:
vale todo o período). Erro OPTIMISTA.

Desde a 7.4.3 a quantidade (FEW/SCT/BKN/OVC) pode vir colada à base ou repetida
antes do fim do intervalo, colada ou com espaços. A base continua a ser o
primeiro número (o mínimo, como sempre). Um número colado a "-"/"/" continua a
não começar uma base, mesmo com a quantidade pelo meio ("-BKN003"). Comparado
com o motor da 7.4.2 (`tests/referencia/app_7_4_2.py`, cópia fixa do `app.py`
do main e369cf3; não editar): formas já lidas iguais; nunca mais permissivo.
"""
import random
import re
import types
from datetime import datetime, timezone
from pathlib import Path

import pytest

import conftest
from conftest import build_gamet

REF742 = Path(__file__).resolve().parent / "referencia" / "app_7_4_2.py"
GRAV = {"GO": 0, "GO COND.": 0.5, "MARGINAL": 1, "NO-GO": 2}

G120900 = (
    "LPPC GAMET VALID 120900/121500 LPPT- LPPC LISBOA FIR/MAINLAND AREA BLW FL150 SECN I SFC "
    "VIS:09/12 LAN AND COT LCA 1100-5000M BR N OF N4030 AND E OF W00800 LCA 0500-5000M BR/FG "
    "SIG CLD:09/12 LAN AND COT LCA BKN 003-006/012HFT AGL N OF N4030 AND E OF W00800 LCA "
    "BKN001-BKN003/008HFT AGL SIGMET APPLICABLE: AT TIME OF ISSUE NIL SECN II PSYS:06 N4100 "
    "W00700 H 1030HPA STNR NC CLD: N OF N4000 SCT/BKN SC 012-020/030HFT AGL WIND/T: BRAGANCA "
    "PORTO VISEU N4145 W00645 N4115 W00840 N4045 W00750 1000FT AGL 110/005KT PS05 140/006KT "
    "PS11 070/007KT PS09 2000FT AGL 100/007KT PS05 100/005KT PS11 100/008KT PS09 5000FT AGL "
    "330/008KT PS04 230/001KT PS07 230/002KT PS06 FL100 340/010KT MS02 240/004KT MS02 "
    "330/002KT MS02 FL150 320/007KT MS11 310/004KT MS11 310/005KT MS11 FZLVL: 9400FT AMSL "
    "9200FT AMSL 9000FT AMSL LISBOA EVORA FARO N3845 W00908 N3830 W00752 N3700 W00800 1000FT "
    "AGL 060/004KT PS11 120/006KT PS09 220/002KT PS12 2000FT AGL 030/003KT PS10 080/002KT "
    "PS10 280/007KT PS09 5000FT AGL 010/003KT PS09 030/003KT PS09 300/005KT PS10 FL100 "
    "320/005KT PS00 330/006KT PS01 340/006KT PS00 FL150 300/020KT MS10 310/019KT MS10 "
    "330/013KT MS09 FZLVL: 9800FT AMSL 10300FT AMSL 10600FT AMSL MNM QNH:1021HPA=")
# Depois do corte do arquivo congelado (30-nov): lê-se do arquivo real.
G120900_F = (Path(__file__).resolve().parent.parent / "dados" / "gamets" / "2026" / "12"
             / "20261212T0845Z_120900-121500_290d294d42.txt")
AS_1330 = datetime(2026, 12, 12, 13, 30, tzinfo=timezone.utc)
NE = {"LPBG", "LPVR"}     # os dois pontos verificados pelo relatório (7.4.2: MARGINAL)


def _na_area_ne(la, lo):
    """N OF N4030 AND E OF W00800"""
    return la > 40.5 and lo > -8.0


@pytest.fixture(scope="module")
def eng742():
    mod = types.ModuleType("motor_7_4_2")
    mod.__dict__["__file__"] = str(REF742)
    exec(compile(conftest._extract_engine_ref(REF742.read_text(encoding="utf-8")),
                 str(REF742), "exec"), mod.__dict__)
    return mod


def _icao(nome):
    return nome.rsplit("(", 1)[1].rstrip(")")


def _decisoes(eng, regioes):
    return {_icao(n): eng.find_region_for_point(regioes, la, lo)["decision"]
            for n, (la, lo) in eng.AERODROMES.items()}


def _bases(eng, texto, **kw):
    blocos, *_ = eng.parse_gamet(texto, **kw)
    return [b for b in blocos if b.phenomenon in ("BASE_AGL", "BASE_AMSL")]


def _sig(sig_cld, validity="120900/121500"):
    return build_gamet(f"SECN I SIG CLD:{sig_cld}", validity=validity)


# ---------------------------------------------------------------- GAMET real

def test_referencia_e_a_7_4_2(eng, eng742):
    assert eng742.APP_VERSION == "7.4.2"
    assert tuple(int(x) for x in eng.APP_VERSION.split(".")) >= (7, 4, 3)


def test_texto_real_igual_ao_arquivo():
    if not G120900_F.exists():
        pytest.skip("sem o arquivo (dados/)")
    assert G120900_F.read_text(encoding="utf-8").strip() == G120900


def test_real_base_100_lca_na_area_ne(eng):
    bases = _bases(eng, G120900)
    ne = [b for b in bases if b.value == 100]
    assert len(ne) == 1, [(b.phenomenon, b.value) for b in bases]
    b = ne[0]
    assert b.phenomenon == "BASE_AGL" and b.qualifier == "LCA"
    assert not b.window and not b.janela_ambigua and not b.surface
    assert b.base_max == 300 and not b.sem_ref
    # Mesma área da VIS 500 m da mesma subentrada (N OF N4030 AND E OF W00800)
    vis = [x for x in eng.parse_gamet(G120900)[0] if x.phenomenon == "VIS" and x.value == 500]
    assert len(vis) == 1
    assert b.polygon.symmetric_difference(vis[0].polygon).area < 1e-9
    for nome, (la, lo) in eng.AERODROMES.items():
        dentro = b.polygon.buffer(1e-9).contains(eng.Point(lo, la))
        assert dentro == _na_area_ne(la, lo), nome
    # A base LAN/COT 09–12Z continua igual
    assert [(x.value, x.window, x.qualifier) for x in bases if x.value != 100] == \
        [(300, "09–12Z", "LCA")]


def test_real_sem_campo_nao_interpretado(eng):
    assert eng.campos_nao_interpretados(G120900) == []
    r = eng.analisar_gamet(G120900, "manual", agora=AS_1330)
    assert not any("Campo não interpretado" in m for _, m in r["avisos"])


def test_real_resto_1330_no_go_no_nordeste(eng, eng742):
    r = eng.analisar_gamet(G120900, "manual", agora=AS_1330)
    r0 = eng742.analisar_gamet(G120900, "manual", agora=AS_1330)
    assert {_icao(n) for n, p in eng.AERODROMES.items() if _na_area_ne(*p)} >= NE
    for nome, p in eng.AERODROMES.items():
        if _icao(nome) in NE:
            # na 7.4.2 o erro: só a VIS 500 m LCA
            assert eng742.resto_par(r0, ponto=p) == ("13–15Z", "MARGINAL"), nome
        if _na_area_ne(*p):
            # base 100 ft LCA, sem janela: conta todo o período
            assert eng.resto_par(r, ponto=p) == ("13–15Z", "NO-GO"), nome
        else:
            # Fora da área NE o resto não muda
            assert eng.resto_par(r, ponto=p) == eng742.resto_par(r0, ponto=p), nome


def test_real_decisao_principal_igual(eng, eng742):
    r = eng.analisar_gamet(G120900, "manual", agora=AS_1330)
    r0 = eng742.analisar_gamet(G120900, "manual", agora=AS_1330)
    d, d0 = _decisoes(eng, r["regioes"]), _decisoes(eng742, r0["regioes"])
    assert d == d0
    assert set(d.values()) == {"NO-GO"}


def test_real_motivo_e_quadro(eng):
    r = eng.analisar_gamet(G120900, "manual", agora=AS_1330)
    p = eng.AERODROMES["Bragança (LPBG)"]
    reg = eng.find_region_for_point(r["regioes"], *p)
    assert any(m.startswith("BASE 100ft") for m in reg["reasons"]), reg["reasons"]


def test_real_analisar_py_sem_palavras_desconhecidas(eng):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "analisar_743", Path(__file__).resolve().parent.parent / "scripts" / "analisar.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    secn1 = re.split(r"SIGMET APPLICABLE|SECN II", G120900.split("SECN I", 1)[1])[0]
    assert mod.palavras_desconhecidas(secn1) == []
    # Uma gralha nova continua a ser assinalada
    assert mod.palavras_desconhecidas("SIG CLD:BKN001-BKX003/008HFT AGL") != []


# ---------------------------------------------------------------- variantes

@pytest.mark.parametrize("forma,base,fim", [
    ("BKN001-BKN003/008HFT AGL", 100, 300),
    ("OVC001-OVC004/008HFT AGL", 100, 400),
    ("SCT002-SCT006/010HFT AGL", 200, 600),
    ("FEW001-FEW003/008HFT AGL", 100, 300),
    ("BKN 001-BKN 003/008HFT AGL", 100, 300),
    ("BKN001-OVC003/008HFT AGL", 100, 300),
    ("BKN 001-OVC 003/008HFT AGL", 100, 300),
    ("BKN001 - BKN003/008HFT AGL", 100, 300),
    ("BKN 001 - BKN 003/008HFT AGL", 100, 300),
    ("BKN001- BKN003/008HFT AGL", 100, 300),
    ("BKN001/008HFT AGL", 100, 100),
    ("OVC002-OVC004/XXXHFT AGL", 200, 400),
    ("BKN001-BKN003/008HFT", 100, 300),       # sem referência → AGL
    ("BKN001-BKN003/008HTF AGL", 100, 300),   # HTF (3.7)
])
def test_variantes(eng, eng742, forma, base, fim):
    texto = _sig(f"N OF N4030 AND E OF W00800 LCA {forma}")
    bases = _bases(eng, texto)
    assert [(b.phenomenon, b.value, b.base_max) for b in bases] == [("BASE_AGL", base, fim)]
    assert bases[0].qualifier == "LCA"
    assert eng.campos_nao_interpretados(texto) == []
    # A forma sem a quantidade repetida dá o mesmo bloco
    limpa = re.sub(r"(?:FEW|SCT|BKN|OVC)\s*(?=\d)", "", forma)
    ref = _bases(eng, _sig(f"N OF N4030 AND E OF W00800 LCA BKN {limpa}"))
    assert [(b.phenomenon, b.value, b.base_max, b.qualifier) for b in ref] == \
        [(b.phenomenon, b.value, b.base_max, b.qualifier) for b in bases]
    assert ref[0].polygon.equals(bases[0].polygon)
    # O motor da 7.4.2 lê a forma limpa da mesma maneira
    ref0 = _bases(eng742, _sig(f"N OF N4030 AND E OF W00800 LCA BKN {limpa}"))
    assert [(b.phenomenon, b.value) for b in ref0] == [(b.phenomenon, b.value) for b in ref]


def test_fim_menor_com_quantidade_entra_no_minimo(eng, eng742):
    """'FEW008-SCT 006/012HFT': a 7.4.2 lia 600 ft (o número depois de 'SCT ');
    a base nunca fica mais alta do que essa leitura."""
    for forma in ("FEW008-SCT 006/012HFT AGL", "FEW008-SCT006/012HFT AGL"):
        assert [b.value for b in _bases(eng, _sig(forma))] == [600], forma
    assert [b.value for b in _bases(eng742, _sig("FEW008-SCT 006/012HFT AGL"))] == [600]
    # Sem quantidade repetida, a regra de sempre: colado, o fim não é base
    assert [b.value for b in _bases(eng, _sig("FEW 008-006/012HFT AGL"))] == [800]


def test_com_espacos_a_7_4_2_lia_o_fim_como_base(eng, eng742):
    """'BKN 001-BKN 003/008HFT': a 7.4.2 lia 300 ft (o fim) — agora 100 ft."""
    texto = _sig("BKN 001-BKN 003/008HFT AGL")
    assert [b.value for b in _bases(eng742, texto)] == [300]
    assert [b.value for b in _bases(eng, texto)] == [100]


@pytest.mark.parametrize("forma,esperado", [
    # Número colado a "-" ou "/" nunca começa uma base (3.10), mesmo com a
    # quantidade pelo meio
    ("TCU/CB-BKN003/008HFT AGL", []),
    ("020/BKN002HFT AGL", []),
    # Com espaços conta, como "- 002HFT" (3.10)
    ("ISOL TCU/CB - BKN002/008HFT AGL", [200]),
    # Quantidade colada a outra palavra não é quantidade
    ("XBKN002/008HFT AGL", []),
])
def test_regra_do_numero_colado(eng, forma, esperado):
    assert [b.value for b in _bases(eng, _sig(forma))] == esperado


def test_janela_e_superficie_iguais_a_forma_limpa(eng):
    a = _bases(eng, _sig("09/12 LAN AND COT LCA BKN001-BKN003/008HFT AGL"))
    b = _bases(eng, _sig("09/12 LAN AND COT LCA BKN 001-003/008HFT AGL"))
    assert [(x.value, x.window, x.surface, x.qualifier) for x in a] == \
        [(x.value, x.window, x.surface, x.qualifier) for x in b] == [(100, "09–12Z", "COT/LAN", "LCA")]


# ---------------------------------------------------------------- formas já lidas

FORMAS_LIDAS = [
    "BKN 002-008/010HFT AGL", "LCA BKN 003-006/012HFT AGL", "BKN 008/010HTF AGL",
    "AS/AC 050-090/100-130HTF AMSL", "BKN 002/ABV 030HFT AGL", "BKN 002 / 030HFT AGL",
    "BKN 002 - 004/010HFT AGL", "OVC 060-090/100/130HFT AMSL", "BKN 002-008/010/015HFT AGL",
    "ISOL TCU/CB 018-030/XXXHFT AGL", "TCU/CB 020HFT AGL", "BKN SFC/010HFT AGL",
    "SCT/BKN SC 012-020/030HFT AGL", "BKN 020/002HFT AGL", "BKN 1000FT AGL",
    "FEW/SCT AC/AS 080/100HFT AMSL", "ISOL TCU/CB - 002HFT AGL", "BKN 06/ 090HFT AGL",
    "OVC 002/006HFT", "BKN 004 - 008/010 / 015HFT AGL",
]


@pytest.mark.parametrize("forma", FORMAS_LIDAS)
def test_formas_ja_lidas_iguais(eng, eng742, forma):
    texto = _sig(f"N OF N4030 LCA {forma}")
    novo = [(b.phenomenon, b.value, b.base_max, b.qualifier, b.window) for b in _bases(eng, texto)]
    velho = [(b.phenomenon, b.value, b.base_max, b.qualifier, b.window)
             for b in _bases(eng742, texto)]
    assert novo == velho


# ---------------------------------------------------------------- Secção II e AIRMET

def test_seccao_ii_le_a_base(eng, eng742):
    texto = G120900.replace(
        "CLD: N OF N4000 SCT/BKN SC 012-020/030HFT AGL",
        "CLD: N OF N4000 SCT/BKN SC 012-020/030HFT AGL N OF N4100 BKN001-BKN003/008HFT AGL")
    assert eng742.nuvens_baixas_secn2(texto)[1] == []
    _, linhas = eng.nuvens_baixas_secn2(texto)
    assert linhas, "a base de 100 ft da Secção II perdia-se"
    txt = " ".join(str(x) for x in linhas)
    assert "100" in txt and "LPBG" in txt
    # A Secção II real (sem a gralha) não muda
    assert eng.nuvens_baixas_secn2(G120900) == eng742.nuvens_baixas_secn2(G120900)


def test_airmet_le_a_base(eng, eng742):
    a = ("LPPC AIRMET 1 VALID 251810/252100 LPPT- LPPC LISBOA FIR/MAINLAND AREA BKN CLD OBS "
         "N OF N3930 COT BKN001-BKN003/008HFT AGL STNR NC")
    agora = datetime(2026, 10, 25, 18, 30, tzinfo=timezone.utc)
    novo = eng.ler_airmet(a, agora)
    velho = eng742.ler_airmet(a, agora)
    assert not any(b.phenomenon == "BASE_AGL" for b in velho["blocos"])
    assert [(b.phenomenon, b.value) for b in novo["blocos"] if b.phenomenon == "BASE_AGL"] == \
        [("BASE_AGL", 100)]
    # Os blocos da 7.4.2 continuam lá (só se acrescenta)
    for b in velho["blocos"]:
        assert any(x.phenomenon == b.phenomenon and x.value == b.value for x in novo["blocos"])


# ---------------------------------------------------------------- propriedade

def _linha_gerada(rnd):
    q = rnd.choice(["FEW", "SCT", "BKN", "OVC"])
    q2 = rnd.choice(["FEW", "SCT", "BKN", "OVC", ""])
    b = rnd.choice(["001", "002", "003", "004", "006", "008", "010", "015"])
    f = rnd.choice(["003", "004", "006", "008", "010", "012", "020"])
    t = rnd.choice(["010", "012", "015", "020", "XXX"])
    sp = rnd.choice(["", " "])
    sh = rnd.choice(["-", " - ", "- ", " -"])
    sp2 = rnd.choice(["", " "])
    rng = rnd.random() < 0.7
    base = f"{q}{sp}{b}" + (f"{sh}{q2}{sp2}{f}" if rng else "") + f"/{t}HFT"
    ref = rnd.choice([" AGL", " AMSL", ""])
    area = rnd.choice(["N OF N4030 AND E OF W00800", "S OF N3900", "LAN AND COT", "MAR",
                       "N OF N4100", ""])
    lca = rnd.choice(["LCA ", ""])
    jan = rnd.choice(["09/12 ", ""])
    extra = rnd.choice(["", " ISOL TCU/CB 020-030/XXXHFT AGL", " BKN 006-008/010HFT AGL"])
    return f"{jan}{area} {lca}{base}{ref}{extra}".strip()


def test_propriedade_nunca_mais_permissivo(eng, eng742):
    rnd = random.Random(743)
    for _ in range(80):
        linha = _linha_gerada(rnd)
        texto = _sig(linha)
        novo, velho = _bases(eng, texto), _bases(eng742, texto)
        # Cada base da 7.4.2 tem uma no novo, com a mesma área ou maior, e valor ≤
        for v in velho:
            assert any(n.phenomenon == v.phenomenon and n.value <= v.value
                       and n.polygon.buffer(1e-9).contains(v.polygon) for n in novo), linha
        r = eng.analisar_gamet(texto, "manual")
        r0 = eng742.analisar_gamet(texto, "manual")
        d, d0 = _decisoes(eng, r["regioes"]), _decisoes(eng742, r0["regioes"])
        for k in d:
            assert GRAV[d[k]] >= GRAV[d0[k]], (linha, k, d[k], d0[k])
