"""
7.9 — zonas vizinhas com a mesma decisão numa só mancha do mapa, com as partes
1A, 1B… (pedido do Duarte a 2-jan-2027: "para um país como Portugal, são muitas
zonas"; maquetas aprovadas por ele no mesmo dia). Só apresentação: regiões,
decisões e motivos do motor iguais. Uma faixa só de mar, sem aeródromos, junta-se
à parte do lado só se tudo o que lá conta também contar nessa parte.
"""
import html as _html
import re
import shutil
import subprocess
from datetime import datetime, timedelta, timezone

import pytest

import conftest
from conftest import build_gamet

# GAMET real 020900/021500 de 2-jan-2027 (7 zonas) e o SIGMET I01 em vigor
G = (
    'LPPC GAMET VALID 020900/021500 LPPT- LPPC LISBOA FIR/MAINLAND AREA BLW FL150 SECN I '
    'SFC VIS:N OF N3820 LCA 1200-5000M RA/DZ/BR MT OBSC:N OF N3900 ABV 025HFT AMSL SIG '
    'CLD:N OF N3820 LCA BKN 002-008/010HFT AGL TURB:N OF N3900 LAN AND COT LCA MOD/SEV '
    'SFC/FL070 MTW:N OF N3940 MOD ABV FL025 SIGMET APPLICABLE:I01 SECN II PSYS:12 N3600 '
    'W02430 H 1033HPA STNR NC CLD:SCT/BKN SC/CU 012-030/040-055HFT AGL SCT/BKN AS/AC '
    '060-090/120-150HFT AMSL WIND/T: BRAGANCA PORTO VISEU N4145 W00645 N4115 W00840 N4045 '
    'W00750 1000FT AGL 280/031KT PS08 290/027KT PS12 280/028KT PS10 2000FT AGL 290/038KT '
    'PS07 300/027KT PS10 290/035KT PS08 5000FT AGL 290/046KT PS01 290/032KT PS06 290/038KT '
    'PS03 FL100 300/051KT MS03 300/040KT MS02 290/047KT MS02 FL150 310/059KT MS12 300/049KT '
    'MS11 300/053KT MS11 FZLVL: 8300FT AMSL 8500FT AMSL 8400FT AMSL LISBOA EVORA FARO N3845 '
    'W00908 N3830 W00752 N3700 W00800 1000FT AGL 280/024KT PS12 270/023KT PS11 280/023KT '
    'PS13 2000FT AGL 290/030KT PS10 280/028KT PS09 280/023KT PS10 5000FT AGL 310/030KT PS06 '
    '310/033KT PS05 300/028KT PS07 FL100 300/045KT PS00 300/049KT PS01 300/040KT PS02 FL150 '
    '300/052KT MS09 300/053KT MS08 310/039KT MS09 FZLVL: 10600FT AMSL 10300FT AMSL 10600FT '
    'AMSL MNM QNH:1010HPA= '
).strip()
I01 = ("LPPC SIGMET I01 VALID 020700/021100 LPPT- LPPC LISBOA FIR SEV ICE FCST N OF N4059 "
       "AND E OF W00941 FL120/240 STNR WKN")
AGORA = datetime(2027, 1, 2, 9, 25, tzinfo=timezone.utc)


def _t(h):
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def _real(eng):
    r = eng.analisar_gamet(G, "ipma", boletins=[I01], boletins_at=AGORA, agora=AGORA)
    return r, eng.zonas_mapa(r)


def _reg(eng, r, icao):
    nome = next(n for n in eng.AERODROMES if f"({icao})" in n)
    reg = eng.find_region_for_point(r["regioes"], *eng.AERODROMES[nome])
    return next(i for i, g in enumerate(r["regioes"]) if g is reg)


def _rotulo(z, i):
    return z["rotulos"][z["ordem"].index(i)]


def _verificar(eng, r):
    """Propriedades que valem para qualquer GAMET."""
    regs, z = r["regioes"], eng.zonas_mapa(r)
    absorvidas = {k for ks in z["faixas"].values() for k in ks}
    # Cada região aparece uma vez: ou tem rótulo ou é uma faixa absorvida
    assert sorted(z["ordem"] + sorted(absorvidas)) == list(range(len(regs)))
    assert len(set(z["rotulos"])) == len(z["ordem"])
    assert sorted(i for g in z["grupos"] for i in g) == sorted(z["ordem"])
    # O mapa continua a cobrir o mesmo, sem sobreposições
    a = sum(p.area for p in z["poligono"].values())
    assert a == pytest.approx(sum(g["polygon"].area for g in regs), abs=2e-4)
    for i, p in z["poligono"].items():
        # A área desenhada só tem área de regiões com a mesma decisão
        fora = [g for g in regs if g["decision"] != regs[i]["decision"]]
        assert all(p.intersection(g["polygon"]).area < 1e-4 for g in fora)
        assert p.intersection(regs[i]["polygon"]).area == pytest.approx(
            regs[i]["polygon"].area, abs=1e-6)
    for g in z["grupos"]:
        assert len({(regs[i]["decision"], tuple(eng.linha_da_regiao(r, i) or ())) for i in g}) == 1
        c = eng.contorno_grupo(z, g)
        assert eng._geoms_zona(None, c)
        assert c.area == pytest.approx(sum(z["poligono"][i].area for i in g), rel=0.02, abs=5e-3)
        rot = [_rotulo(z, i) for i in g]
        assert len({re.match(r"\d+", x)[0] for x in rot}) == 1
        assert all(x.isdigit() for x in rot) == (len(g) == 1)
    for k in absorvidas:
        donas = [i for i, ks in z["faixas"].items() if k in ks]
        assert not eng._pontos_da_regiao(regs, regs[k])
        assert regs[k]["polygon"].intersection(eng.LAND_POLYGON).area <= 0.01 * regs[k]["polygon"].area
        assert all(regs[i]["decision"] == regs[k]["decision"] for i in donas)
        # Nenhum motivo da faixa desaparece; os plenos são plenos em todas as donas
        la = set().union(*(eng._motivos_sem_prefixo(regs[i]) for i in donas))
        assert eng._motivos_sem_prefixo(regs[k]) <= la
        assert all(eng._motivos_plenos(regs[k]) <= set(regs[i]["reasons"]) for i in donas)
        assert all(eng.nota_faixa_mar(r, i) for i in donas)
    # Cada aeródromo continua numa zona com rótulo
    for nome, (la_, lo) in eng.AERODROMES.items():
        reg = eng.find_region_for_point(regs, la_, lo)
        assert any(regs[i] is reg for i in z["ordem"]), nome
    return z


def test_gamet_real_020900(eng):
    r, z = _real(eng)
    assert len(r["regioes"]) == 7                 # o motor não muda
    assert z["rotulos"] == ["1A", "1B", "1C", "1D", "2"]
    _verificar(eng, r)
    for icao, rot in (("LPBG", "1A"), ("LPVZ", "1B"), ("LPSR", "1C"), ("LPPT", "1D"), ("LPFR", "2")):
        assert _rotulo(z, _reg(eng, r, icao)) == rot, icao
    # As duas faixas de mar juntam-se; a única coisa que lá falta é a turbulência
    i = _reg(eng, r, "LPBG")
    nota = eng.nota_faixa_mar(r, i)
    assert nota.endswith("(NO-GO); lá não está prevista esta condição: turbulência.")
    assert nota in _t(eng.html_zona("1A", r["regioes"][i], 17, r["regioes"], nota_mar=nota))
    assert eng.nota_faixa_mar(r, _reg(eng, r, "LPPT")) == ""
    q = _t(eng.html_quadro(r["regioes"], z["ordem"], 1, r["wind"], r["blocos"], z["rotulos"]))
    assert "ZONA 1A ZONA 1B ZONA 1C ZONA 1D ZONA 2" in q


def test_arquivo_e_propriedades(eng):
    d = conftest.DADOS_TESTES / "gamets"
    if not d.exists():
        pytest.skip("sem dados/")
    juntas = 0
    for f in sorted(d.rglob("*.txt")):
        t = f.read_text(encoding="utf-8")
        ini, fim = eng.parse_validity(t)[:2]
        r = eng.analisar_gamet(t, "manual", agora=ini + timedelta(hours=3) if ini else None)
        juntas += len(_verificar(eng, r)["grupos"]) < len(r["regioes"])
    assert juntas > 20


def test_fenomeno_so_no_mar_fica_com_letra(eng):
    """Um CB só no mar não se esconde numa parte que não o tem."""
    g = build_gamet("SECN I SFC VIS: N OF N3900 0800M FG SIG CLD: N OF N3900 MAR ISOL TCU/CB "
                    "020/XXXHFT AGL")
    r = eng.analisar_gamet(g, "manual")
    z = _verificar(eng, r)
    com_cb = [i for i, x in enumerate(r["regioes"])
              if any(m.startswith("CB ISOL") for m in x["reasons"])]
    assert com_cb and all(i in z["ordem"] for i in com_cb)
    assert not z["faixas"]


def test_decisao_que_muda_nao_se_junta(eng):
    """NO-GO até às 12Z ao lado de NO-GO todo o período: manchas separadas."""
    g = build_gamet("SECN I SFC VIS: 09/11 N OF N4000 0800M FG BTN N3800 AND N4000 0800M FG",
                    validity="020900/021500")
    r = eng.analisar_gamet(g, "manual")
    z = _verificar(eng, r)
    a, b = _reg(eng, r, "LPBG"), _reg(eng, r, "LPSR")
    assert r["regioes"][a]["decision"] == r["regioes"][b]["decision"] == "NO-GO"
    if a != b:
        ga = next(x for x in z["grupos"] if a in x)
        assert b not in ga
    else:
        pytest.fail("o motor fundiu as duas: o caso não testa nada")


def test_separadas_nao_se_juntam(eng):
    g = build_gamet("SECN I SFC VIS: N OF N4100 0800M FG S OF N3800 0800M FG")
    r = eng.analisar_gamet(g, "manual")
    for grupo in _verificar(eng, r)["grupos"]:
        geoms = eng._geoms_zona(None, eng.contorno_grupo(eng.zonas_mapa(r), grupo))
        assert geoms
    z = eng.zonas_mapa(r)
    a, b = _reg(eng, r, "LPBG"), _reg(eng, r, "LPFR")
    if a != b:
        assert not any(a in x and b in x for x in z["grupos"])


@pytest.mark.parametrize("dica, pos", [("Zona 1A: NO-GO", 1), ("Zona 1D: NO-GO · agora", 4),
                                       ("Zona 2: GO", 5), ("Zona 1: NO-GO", None),
                                       ("Zona 3: GO", None), ("Faro (LPFR)", None), (None, None)])
def test_toque_no_mapa(eng, dica, pos):
    rot = ["1A", "1B", "1C", "1D", "2"]
    assert eng.zona_do_clique(dica, 5, rot) == pos
    assert eng.zona_do_clique("Zona 1A: NO-GO", 5) is None


def test_letras(eng):
    assert [eng._letra_parte(k) for k in (0, 1, 25, 26, 27, 52)] == ["A", "B", "Z", "AA", "AB", "BA"]


def test_mapa_contorno_e_legenda(eng):
    pytest.importorskip("folium")
    r, z = _real(eng)
    m = eng.mapa_zonas(r["regioes"], z["ordem"], None, None, None, z)
    linhas = [c for c in m._children.values() if type(c).__name__ == "PolyLine"]
    assert len(linhas) == 1 and linhas[0].options["color"] == eng._DEC_BARRA["NO-GO"]
    h = eng.mapa_zonas_html(r["regioes"], z["ordem"], 2, None, None, z)
    for rot in z["rotulos"]:
        assert f"Zona {rot}: " in h
    assert "1A, 1B…" in _t(eng.html_legenda_mapa(False, True))
    assert "1A" not in _t(eng.html_legenda_mapa())


@pytest.mark.skipif(not shutil.which("pdftotext"), reason="sem pdftotext")
def test_pdf(eng, tmp_path):
    r, z = _real(eng)
    f = tmp_path / "b.pdf"
    f.write_bytes(eng.generate_pdf(r["regioes"], G, r["fz"], r["qnh"], r["validity_label"], r["wind"],
                                   r["blocos"], (), (r["ini"], r["fim"], AGORA), z,
                                   {i: eng.nota_faixa_mar(r, i) for i in z["faixas"]}))
    t = subprocess.run(["pdftotext", "-layout", str(f), "-"], capture_output=True, text=True).stdout
    for x in ("Zona 1A — NO-GO", "Zona 1D — NO-GO", "Zona 2 — GO", "faixa de mar ao largo"):
        assert x in t, x
    assert "Zona 3" not in t


def test_app_completa(app_path):
    from test_v51 import _app, _gamet_em_vigor
    t = _gamet_em_vigor("SECN I SFC VIS: N OF N3820 0800M FG MTW: N OF N3940 MOD ABV FL025")
    at = _app(app_path, t, "Bragança (LPBG)")
    md = [m.value for m in at.markdown]
    assert "ZONA 1A" in _t(next(m for m in md if 'class="gv-meu"' in m))
    assert "Zona 1A" in _t(next(m for m in md if 'class="gv-zona"' in m))
    assert "ZONA 1A ZONA 1B ZONA 2" in _t(next(m for m in md if 'class="gv-quadro"' in m))
    at.session_state["zona_sel"] = 3
    at.run()
    assert not at.exception
    assert "Zona 2" in _t(next(m.value for m in at.markdown if 'class="gv-zona"' in m.value))
