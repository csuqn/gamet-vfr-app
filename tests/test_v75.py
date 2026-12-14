"""
7.5 — texto não lido e «Resto do período» (pedido do Duarte a 14-dez-2026;
recomendação g.3 do relatório semanal W50). Mudança de regra, só no sentido
mais severo do resto do período.

Quando há um texto que a app não conseguiu ler (aviso "Campo não
interpretado"), na área desse texto — ou em toda a FIR, se a área também não se
ler — o «Resto do período» e a linha do tempo do painel da zona (7.4) não ficam
mais brandos do que o pior caso. A decisão principal, o mapa e o veredicto não
mudam; fora dessa área nada muda.

Caso que motivou: GAMET real 120900/121500 de 12-dez-2026. Na 7.4.2 o
"LCA BKN001-BKN003/008HFT AGL" a N de N4030 e E de W00800 não era lido e às
13:30Z o resto dava MARGINAL no NE (LPBG, LPVR, LPCH…) em vez de NO-GO — a base
de 300 ft LAN/COT das 09–12Z deixava de contar. A 7.4.3 já lê essa base; aqui
recria-se a falha com uma gralha que a 7.5 não lê ("…/008HTX AGL"). Outros:
020900/021500 de 2-dez (o IPMA copiou a linha da VIS para o SIG CLD) e
060900/061500 de 6-dez (janela "9/11", que não é lida como janela — por decisão
do Duarte fica como está; não há blocos com janela e nada muda).

Comparado com o motor da 7.4.3 (`tests/referencia/app_7_4_3.py`, cópia fixa do
`app.py` do main 7cce579; não editar): decisão principal e regiões idênticas; o
resto (global, por região, 52 pontos e grelha) e a linha do tempo nunca menos
severos, e só mais severos dentro de alguma área de texto não lido.
"""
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

REFS = Path(__file__).resolve().parent / "referencia"
DADOS = conftest.DADOS_TESTES
GRAV = {"GO": 0, "GO COND.": 1, "MARGINAL": 2, "NO-GO": 3}
GRELHA = [(36.95 + 0.3 * i, -9.85 + 0.3 * j) for i in range(18) for j in range(12)]

G120900 = (
    'LPPC GAMET VALID 120900/121500 LPPT- LPPC LISBOA FIR/MAINLAND AREA BLW FL150 SECN I '
    'SFC VIS:09/12 LAN AND COT LCA 1100-5000M BR N OF N4030 AND E OF W00800 LCA 0500-5000M '
    'BR/FG SIG CLD:09/12 LAN AND COT LCA BKN 003-006/012HFT AGL N OF N4030 AND E OF W00800 '
    'LCA BKN001-BKN003/008HFT AGL SIGMET APPLICABLE: AT TIME OF ISSUE NIL SECN II PSYS:06 '
    'N4100 W00700 H 1030HPA STNR NC CLD: N OF N4000 SCT/BKN SC 012-020/030HFT AGL WIND/T: '
    'BRAGANCA PORTO VISEU N4145 W00645 N4115 W00840 N4045 W00750 1000FT AGL 110/005KT PS05 '
    '140/006KT PS11 070/007KT PS09 2000FT AGL 100/007KT PS05 100/005KT PS11 100/008KT PS09 '
    '5000FT AGL 330/008KT PS04 230/001KT PS07 230/002KT PS06 FL100 340/010KT MS02 240/004KT'
    ' MS02 330/002KT MS02 FL150 320/007KT MS11 310/004KT MS11 310/005KT MS11 FZLVL: 9400FT '
    'AMSL 9200FT AMSL 9000FT AMSL LISBOA EVORA FARO N3845 W00908 N3830 W00752 N3700 W00800 '
    '1000FT AGL 060/004KT PS11 120/006KT PS09 220/002KT PS12 2000FT AGL 030/003KT PS10 '
    '080/002KT PS10 280/007KT PS09 5000FT AGL 010/003KT PS09 030/003KT PS09 300/005KT PS10 '
    'FL100 320/005KT PS00 330/006KT PS01 340/006KT PS00 FL150 300/020KT MS10 310/019KT MS10'
    ' 330/013KT MS09 FZLVL: 9800FT AMSL 10300FT AMSL 10600FT AMSL MNM QNH:1021HPA=')

G020900 = (
    'LPPC GAMET VALID 020900/021500 LPPT- LPPC LISBOA FIR/MAINLAND AREA BLW FL150 SECN I '
    'SFC VIS:09/11 N OF N3800 LCA 0200-5000M FG/BR 11/15 N OF N4100 AND E OF W00730 LCA '
    '0100-5000M FG/BR SIG CLD:09/11 N OF N3800 LCA BKN 001-005/010HFT AGL 11/15 N OF N4100 '
    'AND E OF W00730 LCA 0100-5000M FG/BR SIGMET APPLICABLE: AT TIME OF ISSUE NIL SECN II '
    'PSYS:12 NIL CLD:N OF N3800 SCT/BKN SC/CU 012-030/040HFT AGL WIND/T: BRAGANCA PORTO '
    'VISEU N4145 W00645 N4115 W00840 N4045 W00750 1000FT AGL 130/001KT PS03 160/009KT PS11 '
    '120/001KT PS07 2000FT AGL 250/004KT PS04 180/005KT PS09 170/002KT PS05 5000FT AGL '
    '250/007KT PS08 350/008KT PS07 230/004KT PS09 FL100 260/011KT PS02 240/014KT PS03 '
    '240/011KT PS03 FL150 280/012KT MS07 260/014KT MS07 280/012KT MS07 FZLVL: 11200FT AMSL '
    '11500FT AMSL 10900FT AMSL LISBOA EVORA FARO N3845 W00908 N3830 W00752 N3700 W00800 '
    '1000FT AGL 100/008KT PS12 090/005KT PS11 090/011KT PS14 2000FT AGL 120/004KT PS10 '
    '120/004KT PS09 100/013KT PS11 5000FT AGL 170/002KT PS09 210/003KT PS10 120/007KT PS08 '
    'FL100 220/005KT PS04 180/005KT PS04 080/001KT PS04 FL150 250/011KT MS06 280/008KT MS06'
    ' 090/003KT MS06 FZLVL: 11400FT AMSL 11800FT AMSL 11400FT AMSL MNM QNH:1025HPA=')

G060900 = (
    'LPPC GAMET VALID 060900/061500 LPPT- LPPC LISBOA FIR/MAINLAND AREA BLW FL150 SECN I '
    'SFC VIS:9/11 S OF N4000 AND E OF W00800 LAN LCA 0100-5000M FG/BR N OF N4000 AND E OF '
    'W00800 LAN LCA 0100-5000M FG/BR SIG CLD:9/11 S OF N4000 AND E OF W00800 LAN LCA BKN '
    '001-004/008HFT AGL N OF N4000 AND E OF W00800 LAN LCA OVC 001-004/008HFT AGL SIGMET '
    'APPLICABLE: AT TIME OF ISSUE NIL SECN II PSYS:12 NIL CLD: 9/11 S OF N4000 AND E OF '
    'W00800 LAN SCT/BKN SC 012-020/030HFT AGL N OF N4000 AND E OF W00800 LAN SCT/BKN SC '
    '012-020/030HFT AGL WIND/T: BRAGANCA PORTO VISEU N4145 W00645 N4115 W00840 N4045 W00750'
    ' 1000FT AGL 080/010KT PS04 100/025KT PS11 080/018KT PS06 2000FT AGL 090/018KT PS03 '
    '120/021KT PS12 090/023KT PS08 5000FT AGL 080/019KT MS00 070/006KT PS05 080/015KT PS03 '
    'FL100 070/025KT MS02 040/027KT PS01 050/023KT MS02 FL150 050/042KT MS09 040/033KT MS09'
    ' 040/041KT MS09 FZLVL: 7700FT AMSL 11500FT AMSL 8400FT AMSL LISBOA EVORA FARO N3845 '
    'W00908 N3830 W00752 N3700 W00800 1000FT AGL 070/010KT PS11 080/014KT PS10 110/003KT '
    'PS13 2000FT AGL 080/012KT PS10 100/013KT PS09 010/002KT PS11 5000FT AGL 060/014KT PS06'
    ' 060/011KT PS04 290/002KT PS05 FL100 020/022KT PS02 010/018KT MS01 320/019KT PS01 '
    'FL150 360/033KT MS07 350/037KT MS09 340/031KT MS07 FZLVL: 11400FT AMSL 8300FT AMSL '
    '10600FT AMSL MNM QNH:1025HPA=')

G230900 = (
    'LPPC GAMET VALID 230900/231500 LPPT- LPPC LISBOA FIR/MAINLAND AREA BLW FL150 SECN I '
    'SFC WIND:09/11 N OF N3930 AND E OF W00835 LCA 0200-5000M FG/BR SIG CLD:09/11 N OF '
    'N3930 AND E OF W00835 LCA BKN 002-008/010HFT AGL SIGMET APPLICABLE: AT TIME OF ISSUE '
    'NIL SECN II PSYS:12 N4215 W00130 H 1026HPA STNR WKN CLD:09/11 N OF N3930 AND E OF '
    'W00835 SCT/BKN SC/CU 012-035/040-050HFT AGL WIND/T: BRAGANCA PORTO VISEU N4145 W00645 '
    'N4115 W00840 N4045 W00750 1000FT AGL 110/005KT PS05 140/008KT PS12 110/004KT PS09 '
    '2000FT AGL 150/010KT PS03 160/009KT PS10 090/003KT PS06 5000FT AGL 210/013KT PS03 '
    '190/012KT PS04 190/016KT PS05 FL100 230/019KT PS00 220/026KT MS00 230/022KT PS01 FL150'
    ' 240/034KT MS10 230/037KT MS10 220/031KT MS10 FZLVL: 10600FT AMSL 10000FT AMSL 10200FT'
    ' AMSL LISBOA EVORA FARO N3845 W00908 N3830 W00752 N3700 W00800 1000FT AGL 080/006KT '
    'PS12 090/010KT PS11 090/007KT PS14 2000FT AGL 090/005KT PS10 110/009KT PS11 120/008KT '
    'PS12 5000FT AGL 170/012KT PS08 200/013KT PS09 200/014KT PS12 FL100 220/023KT PS02 '
    '220/023KT PS03 250/027KT PS04 FL150 240/030KT MS08 240/030KT MS08 250/037KT MS07 '
    'FZLVL: 11300FT AMSL 11100FT AMSL 12100FT AMSL MNM QNH:1022HPA=')

# Recolhidos depois do corte do arquivo congelado (30-nov): o texto vai aqui.
_REAIS = Path(__file__).resolve().parent.parent / "dados" / "gamets"


def _carregar(nome):
    p = REFS / nome
    mod = types.ModuleType("motor_" + p.stem)
    mod.__dict__["__file__"] = str(p)
    exec(compile(conftest._extract_engine_ref(p.read_text(encoding="utf-8")), str(p), "exec"),
         mod.__dict__)
    return mod


@pytest.fixture(scope="module")
def eng743():
    return _carregar("app_7_4_3.py")


@pytest.fixture(scope="module")
def eng742():
    return _carregar("app_7_4_2.py")


def _t(dia, h, m=0):
    return datetime(2026, 12, dia, h, m, tzinfo=timezone.utc)


def _icao(nome):
    return nome.rsplit("(", 1)[1].rstrip(")")


def _pts(eng):
    pts = [(_icao(n), p) for n, p in eng.AERODROMES.items()]
    pts += [(f"g{la:.2f},{lo:.2f}", (la, lo)) for la, lo in GRELHA
            if eng.FIR_POLYGON.contains(eng.Point(lo, la))]
    return pts


def _dec(eng, regioes, p):
    g = eng.find_region_for_point(regioes, *p)
    return g["decision"] if g else None


def _area_nao_lida(eng, r):
    areas = [a for _, a in r.get("areas_nao_lidas") or []]
    return eng.unary_union(areas) if areas else eng.Polygon()


def _ne_4030(la, lo):
    """N OF N4030 AND E OF W00800"""
    return la > 40.5 and lo > -8.0


def _ne_4100(la, lo):
    """N OF N4100 AND E OF W00730"""
    return la > 41.0 and lo > -7.5


def _assin_regioes(regioes):
    return [(g["decision"], sorted(g.get("reasons") or []), sorted(map(str, g.get("notas") or [])),
             round(g["polygon"].area, 9)) for g in regioes]


def _principal_igual(eng, eng743, rn, ro, nome=""):
    """Decisão principal, regiões, blocos e avisos iguais aos da 7.4.3."""
    assert _assin_regioes(rn["regioes"]) == _assin_regioes(ro["regioes"]), nome
    for gn, go in zip(rn["regioes"], ro["regioes"]):
        assert gn["polygon"].symmetric_difference(go["polygon"]).area < 1e-9, nome
    assert len(rn["blocos"]) == len(ro["blocos"]), nome
    for bn, bo in zip(rn["blocos"], ro["blocos"]):
        assert (bn.phenomenon, bn.value, bn.qualifier, bn.layer, bn.surface, bn.window,
                bn.origem, bn.janela_ambigua, bn.parte) == \
            (bo.phenomenon, bo.value, bo.qualifier, bo.layer, bo.surface, bo.window,
             bo.origem, bo.janela_ambigua, bo.parte), nome
        assert bn.polygon.symmetric_difference(bo.polygon).area < 1e-9, nome
        assert not bn.nao_lido, nome
    assert rn["por_dec"].keys() == ro["por_dec"].keys(), nome
    assert conftest.avisos_redaccao_75(rn["avisos"]) == ro["avisos"], nome
    assert rn["faixa_sig"] == ro["faixa_sig"], nome


def _dec_no_tempo(tro, t):
    for a, z, d in tro or ():
        if a <= t < z:
            return d
    return None


def _compara(eng, eng743, rn, ro, pts, nome=""):
    """O resto e a linha do tempo da 7.5 nunca menos severos do que os da 7.4.3;
    mais severos só dentro (ou a tocar) de uma área de texto não lido; dentro
    dessa área (longe da fronteira), o resto é o pior caso. Devolve o nº de
    diferenças (mais severas)."""
    _principal_igual(eng, eng743, rn, ro, nome)
    A = _area_nao_lida(eng, rn)
    perto = A.buffer(1e-6) if not A.is_empty else A
    dentro = A.buffer(-0.02) if not A.is_empty else A
    if not rn["blocos_nao_lidos"]:
        # Sem cópias: o resto é exactamente o da 7.4.3
        assert (rn["resto"] is None) == (ro["resto"] is None), nome
    mais = 0
    rs, rso = rn["resto"], ro["resto"]
    assert (rs is None) == (rso is None), nome
    if rs:
        assert rs["janela"] == rso["janela"], nome
        assert GRAV[rs["decisao"]] >= GRAV[rso["decisao"]], nome
        for i, (dn, do) in enumerate(zip(rs["por_regiao"], rso["por_regiao"])):
            assert GRAV[dn] >= GRAV[do], (nome, i, dn, do)
            if dn != do:
                mais += 1
                assert rn["regioes"][i]["polygon"].distance(A) < 1e-6, (nome, i)
        for k, p in pts:
            a = eng.resto_par(rn, ponto=p)
            b = eng743.resto_par(ro, ponto=p)
            if a is None or b is None:
                assert a == b, (nome, k)
                continue
            assert GRAV[a[1]] >= GRAV[b[1]], (nome, k, a, b)
            if a != b:
                mais += 1
                assert perto.contains(eng.Point(p[1], p[0])), (nome, k, a, b)
            if not dentro.is_empty and dentro.contains(eng.Point(p[1], p[0])):
                # Dentro da área do texto não lido: o resto é o pior caso
                assert a[1] == _dec(eng, rn["regioes"], p), (nome, k)
    # Linha do tempo de cada zona (as regiões são as mesmas)
    for i in range(len(rn["regioes"])):
        tn, to = eng.linha_da_regiao(rn, i), eng743.linha_da_regiao(ro, i)
        assert (tn is None) == (to is None), (nome, i)
        if not tn:
            continue
        cortes = sorted({a for a, _, _ in tn + to} | {z for _, z, _ in tn + to})
        for a, z in zip(cortes, cortes[1:]):
            meio = a + (z - a) / 2
            dn, do = _dec_no_tempo(tn, meio), _dec_no_tempo(to, meio)
            assert GRAV[dn] >= GRAV[do], (nome, i, meio, dn, do)
            if dn != do:
                mais += 1
                assert rn["regioes"][i]["polygon"].distance(A) < 1e-6, (nome, i)
    return mais


# ---------------------------------------------------------------- referências

def test_referencias(eng, eng742, eng743):
    assert eng743.APP_VERSION == "7.4.3" and eng742.APP_VERSION == "7.4.2"
    assert tuple(int(x) for x in eng.APP_VERSION.split(".")) >= (7, 5)


@pytest.mark.parametrize("nome, ficheiro", [
    ("G120900", "2026/12/20261212T0845Z_120900-121500_290d294d42.txt"),
    ("G020900", "2026/12/20261202T0850Z_020900-021500_cf13444039.txt"),
    ("G060900", "2026/12/20261206T0842Z_060900-061500_3a88f7ac6b.txt"),
    ("G230900", "2026/11/20261123T0847Z_230900-231500_4f1944bc65.txt"),
])
def test_textos_reais_iguais_ao_arquivo(nome, ficheiro):
    f = _REAIS / ficheiro
    if not f.exists():
        pytest.skip("sem o arquivo (dados/)")
    assert f.read_text(encoding="utf-8").strip() == globals()[nome]


# ---------------------------------------------------------------- 120900 de 12-dez

G120900_HTX = G120900.replace("BKN001-BKN003/008HFT AGL", "BKN001-BKN003/008HTX AGL")
AS_1330 = _t(12, 13, 30)


def test_120900_a_falha_na_7_4_2(eng742):
    # O que acontecia: a base de 100 ft não era lida e às 13:30Z o resto dava
    # MARGINAL no NE (a base de 300 ft das 09–12Z já não contava)
    assert any("BKN001-BKN003/008HFT" in s for s in eng742.campos_nao_interpretados(G120900))
    r = eng742.analisar_gamet(G120900, "manual", agora=AS_1330)
    for k in ("Bragança (LPBG)", "Vila Real (LPVR)", "Chaves (LPCH)"):
        assert eng742.resto_par(r, ponto=eng742.AERODROMES[k]) == ("13–15Z", "MARGINAL"), k
        assert _dec(eng742, r["regioes"], eng742.AERODROMES[k]) == "NO-GO"


def test_120900_texto_nao_lido_resto_no_go_no_nordeste(eng, eng743):
    # A mesma falha recriada com uma gralha que a 7.5 não lê
    assert eng.campos_nao_interpretados(G120900_HTX) == [
        "SIG CLD: N OF N4030 AND E OF W00800 LCA BKN001-BKN003/008HTX AGL"]
    rn = eng.analisar_gamet(G120900_HTX, "manual", agora=AS_1330)
    ro = eng743.analisar_gamet(G120900_HTX, "manual", agora=AS_1330)
    # Área do texto: a da subentrada
    A = _area_nao_lida(eng, rn)
    ref = eng.extract_polygon("N OF N4030 AND E OF W00800")
    assert A.symmetric_difference(ref).area < 1e-6
    # Cópias: os dois blocos 09–12Z LAN/COT, recortados ao NE, contam sempre
    cop = rn["blocos_nao_lidos"]
    assert sorted((b.phenomenon, b.value, b.window) for b in cop) == [
        ("BASE_AGL", 300, "09–12Z"), ("VIS", 1100, "09–12Z")]
    assert all(b.nao_lido and b.janela_ambigua for b in cop)
    assert all(b.polygon.difference(A.buffer(1e-9)).area < 1e-9 for b in cop)
    n_ne = 0
    for nome, p in eng.AERODROMES.items():
        a, b = eng.resto_par(rn, ponto=p), eng743.resto_par(ro, ponto=p)
        if _ne_4030(*p):
            n_ne += 1
            assert a == ("13–15Z", "NO-GO"), nome      # igual ao pior caso
            assert a[1] == _dec(eng, rn["regioes"], p)
        else:
            assert a == b, nome                         # fora da área: igual à 7.4.3
    assert n_ne >= 5
    for k in ("Bragança (LPBG)", "Vila Real (LPVR)", "Chaves (LPCH)"):
        assert eng743.resto_par(ro, ponto=eng743.AERODROMES[k]) == ("13–15Z", "MARGINAL")
    assert _compara(eng, eng743, rn, ro, _pts(eng), "120900 HTX") > 0


def test_120900_real_sem_copias(eng, eng743):
    # A 7.4.3 já lê a base: não há texto não lido e nada muda
    rn = eng.analisar_gamet(G120900, "manual", agora=AS_1330)
    ro = eng743.analisar_gamet(G120900, "manual", agora=AS_1330)
    assert rn["blocos_nao_lidos"] == [] and rn["areas_nao_lidas"] == []
    assert _compara(eng, eng743, rn, ro, _pts(eng), "120900") == 0


# ---------------------------------------------------------------- 020900 de 2-dez

def test_020900_linha_da_vis_no_sig_cld(eng, eng743):
    agora = _t(2, 12, 37)
    rn = eng.analisar_gamet(G020900, "manual", agora=agora)
    ro = eng743.analisar_gamet(G020900, "manual", agora=agora)
    assert eng.campos_nao_interpretados(G020900) == [
        "SIG CLD: 11/15 N OF N4100 AND E OF W00730 LCA 0100-5000M FG/BR"]
    A = _area_nao_lida(eng, rn)
    assert A.symmetric_difference(eng.extract_polygon("N OF N4100 AND E OF W00730")).area < 1e-6
    mudam = set()
    for nome, p in eng.AERODROMES.items():
        a, b = eng.resto_par(rn, ponto=p), eng743.resto_par(ro, ponto=p)
        if _ne_4100(*p):
            assert a == ("12–15Z", "NO-GO"), nome
        else:
            assert a == b, nome
        if a != b:
            mudam.add(_icao(nome))
    assert mudam == {"LPBG", "LPCH", "LPMI", "LPMU"}
    # Linha do tempo: a zona do NE fica NO-GO todo o período; a de Lisboa igual
    regs = rn["regioes"]
    bra = regs.index(eng.find_region_for_point(regs, *eng.AERODROMES["Bragança (LPBG)"]))
    lis = regs.index(eng.find_region_for_point(regs, *eng.AERODROMES["Lisboa (LPPT)"]))
    assert eng.linha_da_regiao(rn, bra) == [(_t(2, 9), _t(2, 15), "NO-GO")]
    assert eng743.linha_da_regiao(ro, bra) == [(_t(2, 9), _t(2, 12), "NO-GO"),
                                               (_t(2, 12), _t(2, 15), "MARGINAL")]
    assert eng.linha_da_regiao(rn, lis) == eng743.linha_da_regiao(ro, lis)
    assert _compara(eng, eng743, rn, ro, _pts(eng), "020900") > 0


def test_020900_painel_coerente(eng):
    agora = _t(2, 12, 37)
    r = eng.analisar_gamet(G020900, "manual", agora=agora)
    regs = r["regioes"]
    nl = r["blocos_nao_lidos"]
    for ponto, passou in (("Bragança (LPBG)", False), ("Lisboa (LPPT)", True)):
        i = regs.index(eng.find_region_for_point(regs, *eng.AERODROMES[ponto]))
        reg = regs[i]
        notas = eng.annotate_window_notes(reg.get("notas"), r["ini"], agora)
        grupos = eng.grupos_zona(reg, notas, r["blocos"], nl)
        assert any(g["passou"] for g in grupos) is passou, ponto
        tempo = {"tro": eng.linha_da_regiao(r, i), "agora": agora, "fim": r["fim"],
                 "activo": r["activo"]}
        h = eng.html_zona(1, reg, 30, regs, notas, eng.resto_par(r, regiao=i), r["blocos"],
                          tempo, nl)
        t = re.sub(r"\s+", " ", eng.html.unescape(re.sub(r"<[^>]+>", " ", h)))
        assert ("JÁ PASSOU" in t) is passou, ponto
        if not passou:
            # o destaque é o resto, igual ao pior caso
            assert "AGORA ATÉ ÀS 15Z NO-GO" in t and "No mapa" not in t
    # Sem as cópias (como na 7.4.3) a base da zona do NE ia para "Já passou"
    i = regs.index(eng.find_region_for_point(regs, *eng.AERODROMES["Bragança (LPBG)"]))
    notas = eng.annotate_window_notes(regs[i].get("notas"), r["ini"], agora)
    assert any(g["passou"] for g in eng.grupos_zona(regs[i], notas, r["blocos"]))


def test_020900_aviso_com_a_frase(eng):
    r = eng.analisar_gamet(G020900, "manual", agora=_t(2, 12, 37))
    av = [md for _, md in r["avisos"] if "Campo não interpretado" in md]
    assert len(av) == 1 and av[0].endswith(conftest.FRASE_NAO_LIDO_75)
    assert eng._FRASE_NAO_LIDO_75 == conftest.FRASE_NAO_LIDO_75
    assert not any(conftest.FRASE_NAO_LIDO_75 in md for _, md in r["avisos"]
                   if "Campo não interpretado" not in md)


# ---------------------------------------------------------------- 060900 de 6-dez

def test_060900_janela_9_11_nada_muda(eng, eng743):
    # "9/11" não é lido como janela (decisão do Duarte): os textos "SFC VIS: 9/11"
    # e "SIG CLD: 9/11" avisam, mas nenhum bloco tem janela — nada muda
    assert eng.campos_nao_interpretados(G060900) == ["SFC VIS: 9/11", "SIG CLD: 9/11"]
    for h in (10, 12, 14):
        rn = eng.analisar_gamet(G060900, "manual", agora=_t(6, h, 30))
        ro = eng743.analisar_gamet(G060900, "manual", agora=_t(6, h, 30))
        assert rn["blocos_nao_lidos"] == []
        assert rn["resto"] is None and ro["resto"] is None
        assert _compara(eng, eng743, rn, ro, _pts(eng), "060900") == 0
        # o texto do campo de abertura não tem área: toda a FIR
        for _, a in rn["areas_nao_lidas"]:
            assert a.symmetric_difference(eng.FIR_POLYGON).area < 1e-9


# ---------------------------------------------------------------- 230900 de 23-nov

def test_230900_vis_no_campo_do_vento(eng, eng743):
    # No arquivo congelado: "SFC WIND:09/11 … LCA 0200-5000M FG/BR" não é lido;
    # a base de 200 ft 09–11Z da mesma área passa a contar sempre no resto
    assert eng.campos_nao_interpretados(G230900) == [
        "SFC WIND: 09/11 N OF N3930 AND E OF W00835 LCA 0200-5000M FG/BR"]
    agora = _t(23, 12, 30).replace(month=11)
    rn = eng.analisar_gamet(G230900, "manual", agora=agora)
    ro = eng743.analisar_gamet(G230900, "manual", agora=agora)
    assert [(b.phenomenon, b.value, b.window) for b in rn["blocos_nao_lidos"]] == [
        ("BASE_AGL", 200, "09–11Z")]
    for nome, p in eng.AERODROMES.items():
        la, lo = p
        if la > 39.5 and lo > -8.5833:
            assert eng.resto_par(rn, ponto=p) == ("12–15Z", "NO-GO"), nome
            assert eng743.resto_par(ro, ponto=p) == ("12–15Z", "GO"), nome
        else:
            assert eng.resto_par(rn, ponto=p) == eng743.resto_par(ro, ponto=p), nome
    assert _compara(eng, eng743, rn, ro, _pts(eng), "230900") > 0


# ---------------------------------------------------------------- área do texto

def _sint(corpo):
    return build_gamet(corpo, validity="020900/021500")


def _areas(eng, texto):
    nl, sf = [], []
    eng.parse_gamet(texto, sem_fenomeno=sf, nao_lidos=nl)
    assert [t for t, _ in nl] == sf
    return [a for _, a in nl]


def test_texto_sem_area_toda_a_fir(eng, eng743):
    g = _sint("SECN I SFC VIS:09/11 N OF N4000 0800M FG SIG CLD:XYZ 123")
    (a,) = _areas(eng, g)
    assert a.symmetric_difference(eng.FIR_POLYGON).area < 1e-9
    rn = eng.analisar_gamet(g, "manual", agora=_t(2, 12, 30))
    ro = eng743.analisar_gamet(g, "manual", agora=_t(2, 12, 30))
    for nome, p in eng.AERODROMES.items():
        a = eng.resto_par(rn, ponto=p)[1]
        assert a == _dec(eng, rn["regioes"], p) == ("NO-GO" if p[0] > 40 else "GO"), nome
        assert eng743.resto_par(ro, ponto=p)[1] == "GO", nome
    assert _compara(eng, eng743, rn, ro, _pts(eng), "sem área") > 0


@pytest.mark.parametrize("corpo", [
    # área ilegível (regra da 3.4: toda a FIR + aviso "Área não reconhecida")
    "SECN I SFC VIS:09/11 0800M FG SIG CLD:BTN N4050 ~ N3840 BKN 002/010HTX AGL",
    # parte cortada por uma janela, só com valores: herdava a área → toda a FIR
    "SECN I SFC VIS:09/11 0800M FG SIG CLD:N OF N4100 BKN 008/012HFT AGL 11/13 BKN 002/010HTX AGL",
])
def test_texto_sem_area_propria_toda_a_fir(eng, corpo):
    (a,) = _areas(eng, _sint(corpo))
    assert a.symmetric_difference(eng.FIR_POLYGON).area < 1e-9


@pytest.mark.parametrize("qual, sup", [
    ("", "MAR"), ("", "LAN"), ("", "COT"), ("", "MAR AND COT"),
    ("N OF N4000 ", "LAN"), ("S OF N3900 AND W OF W00800 ", "MAR"),
])
def test_superficie(eng, eng743, qual, sup):
    g = _sint(f"SECN I SFC VIS:09/11 0800M FG SIG CLD:{qual}{sup} BKN 002/010HTX AGL")
    (a,) = _areas(eng, g)
    esperado = eng.FIR_POLYGON
    if qual:
        esperado = eng.extract_polygon(qual.strip())
    sp = eng.surface_polygon("/".join(s for s in ("COT", "LAN", "MAR") if s in sup))
    esperado = esperado.intersection(sp)
    assert a.symmetric_difference(esperado).area < 1e-6
    rn = eng.analisar_gamet(g, "manual", agora=_t(2, 12, 30))
    ro = eng743.analisar_gamet(g, "manual", agora=_t(2, 12, 30))
    assert _compara(eng, eng743, rn, ro, _pts(eng), f"{qual}{sup}") > 0
    # Num ponto do interior da área: NO-GO; longe dela: igual à 7.4.3 (GO)
    dentro = esperado.buffer(-0.05)
    p_in = dentro.representative_point()
    assert eng.resto_do_ponto(rn["resto"], p_in.y, p_in.x) == "NO-GO"
    assert eng743.resto_do_ponto(ro["resto"], p_in.y, p_in.x) == "GO"


def test_texto_com_area_e_continuacao(eng):
    # Linha de continuação da subentrada (sem qualificador): a área é a dela
    g = _sint("SECN I SFC VIS:09/11 0800M FG SIG CLD:N OF N4100 BKN 002/010HTX AGL\n"
              "OVC 003/HTX")
    (a,) = _areas(eng, g)
    assert a.symmetric_difference(eng.extract_polygon("N OF N4100")).area < 1e-6


@pytest.mark.parametrize("corpo", [
    # nenhum bloco com janela
    "SECN I SFC VIS:N OF N4000 0800M FG SIG CLD:XYZ 123",
    # janela ambígua (parte sem fenómeno, regra da 4.3): já conta sempre
    "SECN I SFC VIS:09/11 0800M FG 11/15 BR",
    # janela fora da validade: já conta sempre
    "SECN I SFC VIS:21/24 0800M FG SIG CLD:XYZ 123",
    # sem texto não lido
    "SECN I SFC VIS:09/11 0800M FG SIG CLD:BKN 002/010HFT AGL",
])
def test_nada_muda(eng, eng743, corpo):
    g = _sint(corpo)
    for h in (10, 12, 14):
        rn = eng.analisar_gamet(g, "manual", agora=_t(2, h, 30))
        ro = eng743.analisar_gamet(g, "manual", agora=_t(2, h, 30))
        assert rn["blocos_nao_lidos"] == []
        assert _compara(eng, eng743, rn, ro, _pts(eng), corpo) == 0


def test_bloco_que_nao_toca_a_area(eng, eng743):
    # A VIS a S de N3800 não toca a área do texto (N de N4100): sem cópia
    g = _sint("SECN I SFC VIS:09/11 S OF N3800 0800M FG SIG CLD:N OF N4100 BKN 002/010HTX AGL")
    rn = eng.analisar_gamet(g, "manual", agora=_t(2, 12, 30))
    ro = eng743.analisar_gamet(g, "manual", agora=_t(2, 12, 30))
    assert rn["blocos_nao_lidos"] == []
    assert _compara(eng, eng743, rn, ro, _pts(eng)) == 0


def test_fora_da_validade_sem_resto(eng):
    g = _sint("SECN I SFC VIS:09/11 0800M FG SIG CLD:XYZ 123")
    r = eng.analisar_gamet(g, "manual", agora=_t(2, 16))
    assert r["resto"] is None and r["blocos_nao_lidos"]     # as cópias não decidem nada


def test_blocos_nao_lidos_funcao(eng):
    g = _sint("SECN I SFC VIS:09/11 N OF N3900 0800M FG SIG CLD:N OF N4100 XYZ")
    blocos = eng.parse_gamet(g)[0]
    ini, fim = _t(2, 9), _t(2, 15)
    assert eng.blocos_nao_lidos(blocos, [], ini, fim) == []
    assert eng.blocos_nao_lidos(blocos, [("x", eng.FIR_POLYGON)], None, fim) == []
    (c,) = eng.blocos_nao_lidos(blocos, [("x", eng.extract_polygon("N OF N4100"))], ini, fim)
    assert c == eng.MetBlock("VIS", c.polygon, 800, window="09–11Z", janela_ambigua=True,
                             parte=c.parte)
    assert c.nao_lido and not blocos[0].nao_lido and not blocos[0].janela_ambigua
    assert c.polygon.symmetric_difference(
        blocos[0].polygon.intersection(eng.extract_polygon("N OF N4100"))).area < 1e-9
    assert "nao_lido" not in repr(c)


# ---------------------------------------------------------------- app completa

def test_app_streamlit_painel_e_resto(app_path):
    testing = pytest.importorskip("streamlit.testing.v1")
    import streamlit
    agora = datetime.now(timezone.utc)
    ini = agora.replace(minute=0, second=0, microsecond=0) - timedelta(hours=4)
    fim = ini + timedelta(hours=6)
    h2 = ini.hour + 2
    jan = f"{ini.hour:02d}/{h2 if h2 <= 24 else h2 - 24:02d}"
    texto = build_gamet(f"SECN I SIG CLD:{jan} N OF N3800 BKN 002/010HFT AGL "
                        "N OF N4100 AND E OF W00730 BKN 002/010HTX AGL",
                        validity=f"{ini:%d%H}00/{fim:%d%H}00")
    streamlit.cache_data.clear()
    at = testing.AppTest.from_file(str(app_path), default_timeout=180)
    at.session_state["gamet_loaded"] = "outro texto"
    at.session_state["_active_gamet_text"] = texto
    at.session_state["aerodromo_preferido"] = "Bragança (LPBG)"
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    md = [m.value for m in at.markdown]
    zona = next(m for m in md if 'class="gv-zona"' in m)
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", zona))
    assert "Bragança (LPBG)" in t
    assert f"AGORA ATÉ ÀS {fim:%H}Z NO-GO" in t and "JÁ PASSOU" not in t
    meu = next(m for m in md if 'class="gv-meu"' in m)
    assert "Resto" not in re.sub(r"<[^>]+>", " ", meu)
    assert any(conftest.FRASE_NAO_LIDO_75 in w.value for w in at.warning)


# ---------------------------------------------------------------- arquivo congelado

# GAMETs do arquivo congelado em que a 7.5 faz cópias (texto não lido + blocos
# com janela que o tocam). Se aparecer outro, este teste falha de propósito:
# confirma a leitura e acrescenta-o aqui.
COM_COPIAS = {"20261123T0847Z_230900-231500_4f1944bc65.txt"}


def _gamets():
    if not (DADOS / "gamets").exists():
        pytest.skip("sem dados/")
    return sorted((DADOS / "gamets").rglob("*.txt"))


def test_arquivo_manual_contra_7_4_3(eng, eng743):
    pts = _pts(eng)
    com, n, mais = set(), 0, 0
    for f in _gamets():
        t = f.read_text(encoding="utf-8")
        ini = eng.analisar_gamet(t, "manual").get("ini")
        if not ini:
            continue
        for h in (1.5, 2.5, 3.5, 4.5, 5.5):
            agora = ini + timedelta(hours=h)
            rn = eng.analisar_gamet(t, "manual", agora=agora)
            ro = eng743.analisar_gamet(t, "manual", agora=agora)
            if rn["blocos_nao_lidos"]:
                com.add(f.name)
            mais += _compara(eng, eng743, rn, ro, pts, f"{f.name} +{h}h")
        n += 1
    assert n > 150
    assert com == COM_COPIAS
    assert mais > 0


def test_arquivo_hist_contra_7_4_3(eng, eng743):
    if not (DADOS / "indice.json").exists():
        pytest.skip("sem dados/")
    indice = json.loads((DADOS / "indice.json").read_text(encoding="utf-8"))
    pts = list((_icao(k), p) for k, p in eng.AERODROMES.items())
    n = 0
    rnd = random.Random(75)
    for entrada in indice.get("gamets", []):
        f = DADOS / entrada["ficheiro"]
        ini = eng._iso_utc(entrada.get("inicio"))
        if not f.exists() or not ini:
            continue
        t = f.read_text(encoding="utf-8")
        # os que têm texto não lido, e uma amostra dos outros
        if not eng.campos_nao_interpretados(t) and rnd.random() > 0.1:
            continue
        for h in (2.5, 4.5):
            agora = ini + timedelta(hours=h)
            kw = dict(indice=indice, entrada=entrada, agora=agora)
            rn = eng.analisar_gamet(t, "arquivo_hist", **kw)
            ro = eng743.analisar_gamet(t, "arquivo_hist", **kw)
            _compara(eng, eng743, rn, ro, pts, f"{f.name} hist +{h}h")
        n += 1
    assert n > 5


# ---------------------------------------------------------------- casos gerados

_QUAL = ["", "N OF N4000 ", "S OF N3900 ", "E OF W00800 ", "W OF W00800 ",
         "N OF N3830 AND E OF W00800 ", "BTN N3840 AND N4100 ", "N OF N4100 AND E OF W00730 "]
_SUP = ["", "", "LAN ", "MAR ", "COT ", "LAN AND COT ", "MAR AND COT "]
_JAN = ["09/11 ", "09/12 ", "11/13 ", "12/15 ", "", ""]
_VIS = ["0800M FG", "LCA 0500-5000M BR", "3000M BR", "LCA 1100-5000M BR/FG"]
_CLD = ["BKN 002/010HFT AGL", "LCA BKN 004-008/012HFT AGL", "OVC 006/010HFT AGL",
        "ISOL TCU/CB 020/XXXHFT AGL"]
_NAO_LIDO = ["BKN 002/010HTX AGL", "XYZ 123", "LCA 0100-5000M FG/BR", "OVC 001/HTX"]


def _subs(rnd, valores, n):
    return " ".join(f"{rnd.choice(_JAN)}{rnd.choice(_QUAL)}{rnd.choice(_SUP)}{rnd.choice(valores)}"
                    for _ in range(n)).strip()


def _caso(rnd):
    vis = _subs(rnd, _VIS, rnd.randint(1, 2))
    cld = _subs(rnd, _CLD, rnd.randint(0, 2))
    nl = f"{rnd.choice(_JAN)}{rnd.choice(_QUAL)}{rnd.choice(_SUP)}{rnd.choice(_NAO_LIDO)}".strip()
    if rnd.random() < 0.5:
        cld = f"{cld} {nl}".strip()
    else:
        vis = f"{vis} {nl}".replace("LCA 0100-5000M FG/BR", "BKN 002/010HTX AGL")
    corpo = f"SECN I SFC VIS:{vis}" + (f" SIG CLD:{cld}" if cld else "")
    return _sint(corpo)


def test_casos_gerados_contra_7_4_3(eng, eng743):
    rnd = random.Random(int(os.environ.get("GAMET_SEMENTE", "75")))
    pts = _pts(eng)
    n = int(os.environ.get("GAMET_CASOS", "60"))
    com = mais = 0
    for _ in range(n):
        g = _caso(rnd)
        for h in (11, 12.5, 13.5, 14.5):
            agora = _t(2, 9) + timedelta(hours=h - 9)
            rn = eng.analisar_gamet(g, "manual", agora=agora)
            ro = eng743.analisar_gamet(g, "manual", agora=agora)
            com += bool(rn["blocos_nao_lidos"])
            mais += _compara(eng, eng743, rn, ro, pts, g)
    assert com > n // 2 and mais > 0, (com, mais)
