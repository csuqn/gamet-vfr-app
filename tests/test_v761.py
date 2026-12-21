"""
7.6.1 — correcções pequenas do relatório semanal W51 (pedido do Duarte a
21-dez-2026), contra o motor da 7.6 (`tests/referencia/app_7_6.py`, cópia fixa do
app.py do 25126b7; não editar):

1. aviso do SIGMET referido no GAMET que já terminou, com outro em vigor (GAMET
   real 191500/192100: o U02 com o nível do U05) — só texto;
2. tabela de alcance do PDF: nunca "já passou" sobre algo que o resto do período
   ainda conta por causa de um texto não lido (7.5) ou de uma janela ambígua;
3. texto do aviso das coordenadas com algarismos a mais quando há um CB, que
   conta em toda a FIR (4.9);
4. coordenada normal com minutos impossíveis (`S OF N3390`) → toda a FIR + aviso
   (a única que muda decisões: só para mais severo);
5. `comparar_piloto.py`: motivos do fim do período;
6. frase do aviso "MT ABV não interpretado".
O 7.º ponto (docs/regras-piloto.md) está em test_regras_piloto.py.
Outras sementes: GAMET_SEMENTE=n GAMET_CASOS=300.
"""
import json
import os
import random
import re
import shutil
import subprocess
import sys
import types
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

import conftest
from conftest import build_gamet
from test_v75 import G020900
from test_v751 import _nunca_mais_permissivo
from test_v76 import G191500, G200900, _dec, _identico, _pts

RAIZ = Path(__file__).resolve().parent.parent
REF = Path(__file__).resolve().parent / "referencia" / "app_7_6.py"
DADOS = conftest.DADOS_TESTES
GRAV = {"GO": 0, "GO COND.": 1, "MARGINAL": 2, "NO-GO": 3}
MINUTOS = "Coordenada com minutos impossíveis"
A_MAIS = "Coordenada com algarismos a mais"

sys.path.insert(0, str(RAIZ / "scripts"))
import analisar  # noqa: E402
import comparar_piloto as cp  # noqa: E402

U02 = ("LPPC SIGMET U02 VALID 191300/191600 LPPT- LPPC LISBOA FIR SEV TURB FCST WI N3924 "
       "W00838 - N3926 W00919 - N4150 W009 - N4158 W00825 - N3924 W00838 SFC/FL030 STNR INTSF")
U04 = ("LPPC SIGMET U04 VALID 191600/191900 LPPT- LPPC LISBOA FIR SEV TURB FCST WI N3846 "
       "W00938 - N4149 W00856 - N4143 W00813 - N3846 W00910 - N3846 W00938 SFC/FL050 STNR NC")
U05 = ("LPPC SIGMET U05 VALID 191900/192300 LPPT- LPPC LISBOA FIR SEV TURB FCST WI N3832 "
       "W00720 - N39 W01201 - N3627 W01157 - N3619 W00737 - N3832 W00720 FL160/400 MOV SE "
       "30KT NC")


@pytest.fixture(scope="module")
def eng76():
    mod = types.ModuleType("motor_7_6")
    mod.__dict__["__file__"] = str(REF)
    exec(compile(conftest._extract_engine_ref(REF.read_text(encoding="utf-8")), str(REF), "exec"),
         mod.__dict__)
    return mod


def _t(h, m=0, dia=20):
    return datetime(2026, 12, dia, h, m, tzinfo=timezone.utc)


def _g(corpo, **kw):
    return build_gamet("SECN I " + corpo, validity="200900/201500", **kw)


def _av(r, *txt):
    return [(t, md) for t, md in r["avisos"] if any(x in md for x in txt)]


def test_referencia_e_a_7_6(eng, eng76):
    assert eng76.APP_VERSION == "7.6"
    assert tuple(int(x) for x in eng.APP_VERSION.split(".")) >= (7, 6, 1)


# ------------------------------------------------- 1. SIGMET referido terminado

def _ref(r):
    """Avisos sobre o que o GAMET refere (não a lista dos SIGMETs em vigor)."""
    return [(t, md) for t, md in r["avisos"]
            if "O GAMET refere o SIGMET" in md or "SIGMET APLICÁVEL" in md]


def _sig(e, h, boletins, m=30, texto=G191500):
    return e.analisar_gamet(texto, "ipma", boletins=boletins, boletins_at=_t(h, m, 19),
                            agora=_t(h, m, 19))


def _regioes(r):
    return [(g["decision"], g["reasons"], g["notas"], round(g["polygon"].area, 9))
            for g in r["regioes"]]


def _so_texto(eng, eng76, h, boletins, texto=G191500):
    """Análise da 7.6.1 com regiões, faixa, resto e os outros avisos da 7.6."""
    rn, ro = _sig(eng, h, boletins, texto=texto), _sig(eng76, h, boletins, texto=texto)
    assert _regioes(rn) == _regioes(ro) and rn["faixa_sig"] == ro["faixa_sig"]
    assert _dec(eng, rn, _pts(eng, False)) == _dec(eng76, ro, _pts(eng, False))
    ref = _ref(rn) + _ref(ro)
    assert [a for a in conftest.avisos_redaccao_761(rn["avisos"]) if a not in ref] == \
        [a for a in ro["avisos"] if a not in ref]
    return rn, ro


def _refere(texto):
    return G191500.replace("SIGMET APPLICABLE:U02", f"SIGMET APPLICABLE:{texto}")


def test_191500_u02_terminado_com_o_u05_em_vigor(eng, eng76):
    rn, ro = _so_texto(eng, eng76, 20, [U02, U05])
    (_, antes), = _ref(ro)                       # a falha: o nível do U05 dado ao U02
    assert "SIGMET U02, a partir do FL160" in antes
    (tipo, md), = _ref(rn)
    assert tipo == "aviso"
    assert "**O GAMET refere o SIGMET U02, que já não está em vigor.**" in md
    assert "expirou às 1600Z" in md and "não conta para a decisão" in md
    assert "FL" not in md and "GO condicional" not in md
    assert eng.titulo_aviso(md) == "O GAMET refere o SIGMET U02, que já não está em vigor"
    assert rn["faixa_sig"] == ("≥ FL160", "GO COND.")


def test_191500_u02_terminado_com_o_u04_no_go(eng, eng76):
    rn, ro = _so_texto(eng, eng76, 17, [U02, U04])
    assert "SIGMET APLICÁVEL A ESTE GAMET (U02)" in _ref(ro)[0][1]
    (tipo, md), = _ref(rn)
    assert tipo == "aviso" and "U02, que já não está em vigor" in md
    assert "APLICÁVEL" not in md
    assert rn["faixa_sig"] == ("ACTIVO", "NO-GO")


@pytest.mark.parametrize("h, boletins", [
    (15, [U02]), (15, [U02, U05]),              # activo
    (17, [U02]), (20, [U02]),                   # terminado e nenhum outro em vigor
    (20, [U05]), (17, [U04]), (17, []),         # estado desconhecido
])
def test_activo_ou_desconhecido_igual_a_7_6(eng, eng76, h, boletins):
    rn, ro = _so_texto(eng, eng76, h, boletins)
    if U02 in boletins and h != 15:
        (_, n), (_, o) = _ref(rn) + _ref(ro)
        assert n == o and "já não está em vigor" in n
    assert rn["avisos"] == ro["avisos"]


def test_varios_referidos_cada_um_com_o_seu(eng, eng76):
    # U02 terminado, U05 em vigor (condicional)
    rn, _ = _so_texto(eng, eng76, 20, [U02, U05], _refere("U02 AND U05"))
    (t1, a), (t2, b) = _ref(rn)
    assert t1 == t2 == "aviso"
    assert "SIGMET U02, que já não está em vigor" in a and "U05" not in a
    assert "SIGMET U05, a partir do FL160" in b and "U02" not in b
    # U02 terminado, U04 em vigor (NO-GO)
    rn, _ = _so_texto(eng, eng76, 17, [U02, U04], _refere("U02 AND U04"))
    (t1, a), (t2, b) = _ref(rn)
    assert (t1, t2) == ("aviso", "erro")
    assert "SIGMET U02, que já não" in a and "SIGMET APLICÁVEL A ESTE GAMET (U04)" in b
    # U02 terminado, U09 desconhecido: continua NO-GO em toda a área, e di-lo dele
    for bol in ([U02], [U02, U05]):
        rn, _ = _so_texto(eng, eng76, 20, bol, _refere("U02 U09"))
        (t1, a), (t2, b) = _ref(rn)
        assert (t1, t2) == ("aviso", "erro")
        assert "SIGMET U02, que já não" in a and "GAMET (U09)" in b and "toda a área" in b
        assert {g["decision"] for g in rn["regioes"]} == {"NO-GO"}
    # o mesmo id repetido: a frase e a linha da lista aparecem uma vez
    rn, ro = (_sig(e, 20, [U02, U05], texto=_refere("U02 U02")) for e in (eng, eng76))
    assert _regioes(rn) == _regioes(ro) and rn["faixa_sig"] == ro["faixa_sig"]
    (_, a), = _ref(rn)
    assert "refere o SIGMET U02, que já não" in a and a.count("expirou às 1600Z") == 1
    assert rn["avisos"][[i for i, (_, m) in enumerate(rn["avisos"]) if "1 SIGMET em vigor" in m][0]][
        1].count("referido no GAMET já não está") == 1
    # os dois terminados
    rn, _ = _so_texto(eng, eng76, 20, [U02, U04, U05], _refere("U02 AND U04"))
    (_, a), = _ref(rn)
    assert "U02 AND U04, que já não está em vigor" in a
    assert "expirou às 1600Z" in a and "expirou às 1900Z" in a


def test_nivel_so_o_do_referido(eng, eng76):
    """Referido e em vigor: o nível do aviso é o dele, não o mais baixo de todos."""
    baixo = U05.replace("U05", "U06").replace("FL160", "FL110")
    rn, ro = _so_texto(eng, eng76, 20, [U05, baixo], _refere("U05"))
    assert "U05, a partir do FL110" in _ref(ro)[0][1]
    (_, md), = _ref(rn)
    assert "U05, a partir do FL160" in md and "abaixo do FL150" in md
    alto = U05.replace("U05", "U07").replace("FL160", "FL250")
    rn, _ = _so_texto(eng, eng76, 20, [baixo, alto], _refere("U07"))
    (_, md), = _ref(rn)
    assert "U07, todo acima dos níveis VFR" in md


# --------------------------------------------------- 2. tabela de alcance do PDF
# (completado a 21-dez-2026, revisor da 7.6.1: margem de 1 h, janela fora da
# validade e PDF da NiceGUI). A tabela usa o critério do resto do período.

AG = _t(12, 37, 2)


def _linhas(eng, r, reg, agora):
    notas = eng.annotate_window_notes(reg["notas"], r["ini"], now=agora)
    return eng.tabela_alcance(reg, notas, r["blocos"], r["blocos_nao_lidos"],
                              (r["ini"], r["fim"], agora))[0]


def _estados(eng, r, reg, agora=AG):
    return {j: e for j, _, e in _linhas(eng, r, reg, agora)}


def _zona(eng, r, icao):
    p = next(q for n, q in eng.AERODROMES.items() if f"({icao})" in n)
    return eng.find_region_for_point(r["regioes"], *p)


def test_020900_nunca_ja_passou_no_que_o_resto_conta(eng, eng76):
    """O IPMA repetiu a linha da VIS no SIG CLD (texto não lido): às 12:37Z a base
    das 09–11Z continua a contar no NE; a 7.6 dizia "já passou" no PDF."""
    r = eng.analisar_gamet(G020900, "manual", agora=AG)
    assert r["blocos_nao_lidos"]
    ne = _zona(eng, r, "LPBG")
    assert eng.resto_da_regiao(r["resto"], ne) == "NO-GO"
    assert _estados(eng, r, ne) == {"09–11Z": "ainda conta", "11–15Z": "agora"}
    antes = eng76.tabela_alcance(ne, eng76.annotate_window_notes(ne["notas"], r["ini"], now=AG),
                                 r["blocos"])[0]
    assert {j: e for j, _, e in antes}["09–11Z"] == "já passou"           # a falha
    # fora da validade não há resto do período: como na 7.6
    tarde = _t(16, 0, 2)
    r = eng.analisar_gamet(G020900, "manual", agora=tarde)
    assert r["resto"] is None and r["blocos_nao_lidos"]
    assert set(_estados(eng, r, _zona(eng, r, "LPBG"), tarde).values()) == {"já passou"}


@pytest.mark.parametrize("corpo, janela", [
    ("SFC VIS:09/12 N OF N3900 0800M FG", "09–12Z"),
    ("SIG CLD:10/12 N OF N3900 BKN 002/010HFT AGL", "10–12Z"),
    ("SFC VIS:09/11 N OF N3900 0800M FG", "09–11Z"),
])
def test_margem_na_mesma_hora_do_resto(eng, corpo, janela):
    """Fronteira exacta: "ainda conta" até ao minuto em que o resto deixa de
    contar o bloco, "já passou" a partir daí."""
    fim = _t(int(janela[3:5]))
    vistos = []
    for agora in (fim - timedelta(seconds=1), fim, fim + timedelta(minutes=30),
                  fim + timedelta(minutes=60, seconds=-1), fim + timedelta(minutes=60),
                  _t(14, 59), _t(15)):
        r = eng.analisar_gamet(_g(corpo), "manual", agora=agora)
        e = _estados(eng, r, _zona(eng, r, "LPPR"), agora)[janela]
        vistos.append(e)
        if agora >= fim and agora < _t(15):
            assert (e == "já passou") is (r["resto"] is not None), agora
    assert vistos == ["agora", "ainda conta", "ainda conta", "ainda conta",
                      "já passou", "já passou", "já passou"]


def test_janela_fora_da_validade_conta_sempre(eng):
    g = _g("SFC VIS:03/05 N OF N3900 0800M FG")
    for agora in (_t(9), _t(12, 30), _t(14, 59)):
        r = eng.analisar_gamet(g, "manual", agora=agora)
        assert r["resto"] is None
        assert _estados(eng, r, _zona(eng, r, "LPPR"), agora) == {"03–05Z": "ainda conta"}
    assert _estados(eng, r, _zona(eng, r, "LPPR"), _t(15)) == {"03–05Z": "já passou"}


def test_mesma_janela_dois_estados_duas_linhas(eng):
    """Um fenómeno que ainda conta não arrasta o outro com a mesma janela."""
    vis = eng.MetBlock("VIS", eng.FIR_POLYGON, 800, "", window="09–11Z", janela_ambigua=True)
    ts = eng.MetBlock("TS", eng.FIR_POLYGON, "OCNL", "", window="09–11Z")
    reg = {"polygon": eng.FIR_POLYGON, "decision": "NO-GO", "reasons": []}
    notas = [f"{x}: apenas 09–11Z — já terminou às 11Z" for x in ("VIS", "TS")]
    per = (_t(9), _t(15), _t(13))
    assert eng.tabela_alcance(reg, notas, [vis, ts], (), per)[0] == [
        ("09–11Z", "Visibilidade 800 m", "ainda conta"),
        ("09–11Z", "Trovoada OCNL", "já passou")]
    # sem o período (ou fora dele), como na 7.6: uma linha, "já passou"
    for p in (None, (_t(9), _t(15), _t(15)), (None, None, _t(13))):
        assert eng.tabela_alcance(reg, notas, [vis, ts], (), p)[0] == [
            ("09–11Z", "Visibilidade 800 m · Trovoada OCNL", "já passou")]
    # sem blocos decide a janela; um AIRMET conta sempre
    assert eng.tabela_alcance(reg, notas, None, (), per)[0][0][2] == "já passou"
    assert eng.tabela_alcance(reg, notas, None, (), (_t(9), _t(15), _t(11, 59)))[0][0][2] == \
        "ainda conta"
    a = eng.MetBlock("VIS", eng.FIR_POLYGON, 800, "", window="09–11Z", origem="AIRMET 1")
    assert eng.tabela_alcance(reg, ["AIRMET 1 VIS: apenas 09–11Z — já terminou às 11Z"], [a],
                              (), per)[0][0][2] == "ainda conta"


def _coerente(eng, r, agora, nome=""):
    """Cada fenómeno/janela de cada zona: "já passou" exactamente quando todos
    os blocos dele que tocam a zona estão nos ignorados do resto do período e
    não há cópia de texto não lido; senão nunca "já passou"."""
    ign = {id(b) for b in (r["resto"] or {}).get("ignorados", [])}
    n = {"já passou": 0, "ainda conta": 0}
    for reg in r["regioes"]:
        notas = eng.annotate_window_notes(reg.get("notas"), r["ini"], now=agora)
        for nota in notas:
            m = eng._NOTA_RE.match(nota)
            mj = re.match(r"(\d\d–\d\dZ)", m.group("resto")) if m else None
            if not mj:
                continue
            (_, _, estado), = eng.tabela_alcance(reg, [nota], r["blocos"], r["blocos_nao_lidos"],
                                                 (r["ini"], r["fim"], agora))[0]
            contam = tocam = 0
            for b in r["blocos"] + r["blocos_nao_lidos"]:
                rot = " ".join(x for x in (b.origem, eng._PHENOM_LABEL.get(b.phenomenon,
                                                                         b.phenomenon)) if x)
                if (rot, b.window) != (m.group("rot"), mj.group(1)) or \
                        not b.polygon.intersection(reg["polygon"]).area > 0:
                    continue
                tocam += 1
                contam += id(b) not in ign
            assert tocam, (nome, nota)
            assert (estado == "já passou") is (contam == 0), (nome, agora, nota, estado)
            if estado in n:
                assert "já terminou" in nota
                n[estado] += 1
    return n


def test_coerente_nos_reais(eng):
    for g, horas in ((G020900, [(h, m, 2) for h in range(9, 15) for m in (0, 37)]),
                     (G200900, [(h, m) for h in range(9, 15) for m in (0, 30, 59)])):
        tot = {"já passou": 0, "ainda conta": 0}
        for h in horas:
            for k, v in _coerente(eng, eng.analisar_gamet(g, "manual", agora=_t(*h)), _t(*h)).items():
                tot[k] += v
        assert min(tot.values()) > 0, tot


def test_arquivo_tabela_coerente_com_o_resto(eng):
    if not (DADOS / "gamets").exists():
        pytest.skip("sem dados/")
    tot = {"já passou": 0, "ainda conta": 0}
    for f in sorted((DADOS / "gamets").rglob("*.txt")):
        t = f.read_text(encoding="utf-8")
        ini, fim, _ = eng.parse_validity(t)
        if not ini or not any(b.window for b in eng.parse_gamet(t)[0]):
            continue
        for h in (2.5, 3, 3.5, 4, 5.9):
            agora = ini + timedelta(hours=h)
            r = eng.analisar_gamet(t, "manual", agora=agora)
            for k, v in _coerente(eng, r, agora, f.name).items():
                tot[k] += v
    assert min(tot.values()) > 20, tot


@pytest.mark.skipif(not shutil.which("pdftotext"), reason="sem pdftotext")
@pytest.mark.parametrize("corpo, estado", [
    ("SFC VIS:09/12 N OF N3900 0800M FG", "ainda conta"),
    ("SFC VIS:03/05 N OF N3900 0800M FG", "ainda conta"),
    ("SFC VIS:09/11 N OF N3900 0800M FG 11/12 BR", "ainda conta"),
    ("SFC VIS:09/11 N OF N3900 0800M FG", "já passou"),
])
def test_pdf(eng, tmp_path, corpo, estado):
    """Os três casos do revisor às 12:30Z, com os argumentos das interfaces (a
    NiceGUI não passa o vento)."""
    agora = _t(12, 30)
    r = eng.analisar_gamet(_g(corpo), "manual", agora=agora)
    f = tmp_path / "b.pdf"
    for vento in (r["wind"], None):
        f.write_bytes(eng.generate_pdf(r["regioes"], r["texto"], r["fz"], r["qnh"],
                                       r["validity_label"], vento, r["blocos"],
                                       r["blocos_nao_lidos"], (r["ini"], r["fim"], agora)))
        txt = subprocess.run(["pdftotext", "-layout", str(f), "-"], capture_output=True,
                             text=True).stdout
        assert f"({estado})" in txt
        assert ("(já passou)" in txt) is (estado == "já passou")


def test_as_interfaces_passam_tudo(app_path):
    """O PDF das duas interfaces recebe os blocos, as cópias e o período."""
    src = app_path.read_text(encoding="utf-8")
    assert re.search(r'generate_pdf\(dynamic_regions,[^#]*?_r\.get\("blocos"\),\s*'
                     r'_r\.get\("blocos_nao_lidos"\) or \(\),\s*'
                     r'\(_r\.get\("ini"\), _r\.get\("fim"\), _agora\)', src)
    ng = (RAIZ / "nicegui_app" / "main.py").read_text(encoding="utf-8")
    assert re.search(r'_gerar_pdf, r\["regioes"\],[^#]*?None, r\["blocos"\], '
                     r'r\["blocos_nao_lidos"\],\s*\(r\["ini"\], r\["fim"\], datetime\.now', ng)


# ------------------------------------------------- 3. o CB no aviso da coordenada

@pytest.mark.parametrize("corpo, so_cb", [
    ("SIG CLD:N OF N39300 ISOL TCU/CB 018-030/XXXHFT AGL", True),
    ("SIG CLD:N OF N39300 LAN BKN 006/010HFT AGL ISOL TCU/CB 018-030/XXXHFT AGL", False),
    ("SIG CLD:N OF N38900 LAN BKN 006/010HFT AGL ISOL TCU/CB 018-030/XXXHFT AGL", False),
])
def test_aviso_diz_que_o_cb_conta_em_toda_a_fir(eng, eng76, corpo, so_cb):
    g = _g(corpo)
    rn, ro = (e.analisar_gamet(g, "manual", agora=_t(10)) for e in (eng, eng76))
    assert _regioes(rn) == _regioes(ro)
    cb = [b for b in rn["blocos"] if b.phenomenon == "CB"]
    assert cb and all(b.polygon.symmetric_difference(eng.FIR_POLYGON).area < 1e-9 for b in cb)
    (_, md), = _av(rn, A_MAIS)
    assert "o CB (com a base que tiver) conta em **toda a FIR**" in md.replace("O CB", "o CB")
    assert ("A decisão conta com essa leitura" in md) is (not so_cb and "N39300" in corpo)
    assert "o CB" not in _av(ro, A_MAIS)[0][1]


@pytest.mark.parametrize("corpo", [
    "SIG CLD:N OF N39300 LAN BKN 006/010HFT AGL",               # sem CB
    "SIG CLD:N OF N39300 BKN 006/010HFT AGL N OF N4000 ISOL TCU/CB 018/XXXHFT AGL",
    "SIG CLD:N OF N38900 BKN 006/010HFT AGL ISOL TCU/CB 018/XXXHFT AGL",   # já é toda a FIR
])
def test_sem_cb_em_toda_a_fir_o_aviso_e_o_da_7_6(eng, eng76, corpo):
    _identico(eng, eng76, _g(corpo), agora=_t(10))


# ------------------------------------------------- 4. minutos impossíveis

IMPOSSIVEIS = ["S OF N3390", "N OF N3970", "S OF N3860", "N OF N4199", "E OF W00890",
               "W OF W00760", "E OF W0790", "W OF W0999"]


@pytest.mark.parametrize("qual", IMPOSSIVEIS)
def test_minutos_impossiveis_toda_a_fir(eng, eng76, qual):
    g = _g(f"SIG CLD:{qual} BKN 002/010HFT AGL")
    r = eng.analisar_gamet(g, "manual", agora=_t(10))
    (b,) = r["blocos"]
    assert (b.phenomenon, b.value) == ("BASE_AGL", 200)
    assert b.polygon.symmetric_difference(eng.FIR_POLYGON).area < 1e-9
    assert set(_dec(eng, r, _pts(eng))[0].values()) == {"NO-GO"}
    (tipo, md), = _av(r, "Coordenada com")
    coord = qual.split()[-1]
    assert tipo == "aviso" and eng.titulo_aviso(md) == MINUTOS and A_MAIS not in md
    assert f"`{coord}` não tem leitura possível (teria {coord[-2:]} minutos)" in md
    assert "contam em **toda a FIR**." in md
    assert eng.etiqueta_aviso(tipo, md) == "verificar"
    _nunca_mais_permissivo(eng, eng76, g, [_t(10)], _pts(eng))
    a, = analisar.analisar(eng, g)["alertas"]
    assert a.startswith(f"{MINUTOS} ({coord} sem leitura possível; conta em toda a FIR) → ")


def test_a_falha_na_7_6(eng76):
    r = eng76.analisar_gamet(_g("SIG CLD:S OF N3390 BKN 002/010HFT AGL"), "manual", agora=_t(10))
    assert r["blocos"] == [] and {g["decision"] for g in r["regioes"]} == {"GO"}
    assert [t for t, _ in r["avisos"]] == ["info"]          # só "SIGMETs não verificados"


@pytest.mark.parametrize("sup, chave", [("LAN", "LAN"), ("MAR", "MAR"), ("MAR AND COT", "COT/MAR")])
def test_na_superficie_escrita(eng, sup, chave):
    r = eng.analisar_gamet(_g(f"SFC VIS:S OF N3390 {sup} 0800M FG"), "manual", agora=_t(10))
    esperado = eng.FIR_POLYGON.intersection(eng.surface_polygon(chave))
    assert r["blocos"]
    for b in r["blocos"]:
        assert b.polygon.symmetric_difference(esperado).area < 1e-6
    assert "**toda a FIR** (só sobre " in _av(r, MINUTOS)[0][1]


@pytest.mark.parametrize("corpo, valor", [
    ("SIG CLD:S OF N3390 AND E OF W00800 BKN 002/010HFT AGL", 200),   # com outro qualificador
    ("SIG CLD:N OF N4100 BKN 020/030HFT AGL S OF N3390 BKN 002/010HFT AGL", 200),
    ("SFC VIS:12/15 S OF N3390 0800M FG", 800),
    ("SFC VIS:N OF N3970 LCA 5000M RA MT ABV 050HFT AMSL 0400M SN", 400),   # sem o recorte
    ("SIG CLD:N OF N3970 MT ABV 050HFT AMSL BKN 002/010HFT AGL", 200),
    ("SFC VIS:S OF N3690 MT ABV 035HFT AMSL 0400-1000M SN/FG", 400),
])
def test_outros_textos(eng, eng76, corpo, valor):
    g = _g(corpo)
    r = eng.analisar_gamet(g, "manual", agora=_t(10))
    bl = [b for b in r["blocos"] if b.value == valor]
    assert bl and all(b.polygon.symmetric_difference(eng.FIR_POLYGON).area < 1e-9 for b in bl)
    assert _av(r, MINUTOS)
    _nunca_mais_permissivo(eng, eng76, g, [_t(10), _t(14, 30)], _pts(eng))


def test_com_algarismos_a_mais_na_mesma_linha(eng):
    r = eng.analisar_gamet(_g("SIG CLD:N OF N39300 AND W OF W00890 BKN 002/010HFT AGL"),
                           "manual", agora=_t(10))
    (_, md), = _av(r, "Coordenada com")
    assert A_MAIS in md and "`N39300` lida como **N3930**" in md and "teria 90 minutos" in md
    assert "**toda a FIR**" in md


def test_seccao_ii(eng, eng76):
    g = _g("SFC VIS:NIL").replace("SECN II ", "SECN II CLD:S OF N3390 BKN ST 004/010HFT AGL ")
    assert not [1 for _, md in eng76.analisar_gamet(g, "manual", agora=_t(10))["avisos"]
                if "LPPT" in md]
    r = eng.analisar_gamet(g, "manual", agora=_t(10))
    (tipo, md), = _av(r, "Nuvens baixas na Secção II")
    assert tipo == "info" and "**minutos impossíveis**" in md and "LPPT" in md
    assert "algarismos a mais" not in md
    assert {x["decision"] for x in r["regioes"]} == {"GO"}


@pytest.mark.parametrize("corpo", [
    "SIG CLD:S OF N3500 BKN 002/010HFT AGL", "SIG CLD:N OF N4300 BKN 002/010HFT AGL",
    "SIG CLD:S OF N3359 BKN 002/010HFT AGL",                 # válidas, fora da FIR
    "SIG CLD:W OF W01200 BKN 002/010HFT AGL", "SIG CLD:W OF W0859 BKN 002/010HFT AGL",
    "SIG CLD:E OF W00800 LAN BKN 002/010HFT AGL", "SIG CLD:S OF N38 BKN 002/010HFT AGL",
    "SIG CLD:BTN N3890 AND N3990 BKN 002/010HFT AGL",
    "SIG CLD:BTN W00790 AND W00890 BKN 002/010HFT AGL",
    "SIG CLD:S BTN N3720 - N3790 BKN 002/010HFT AGL",
    "SIG CLD:N OF LINE N3890 W01000 - N4000 W00690 BKN 002/010HFT AGL",
    "SIG CLD:NW OF N3390 BKN 002/010HFT AGL",
    "SIG CLD:N OF N39300 BKN 002/010HFT AGL", "SIG CLD:S OF N33900 BKN 002/010HFT AGL",
])
def test_o_que_nao_muda(eng, eng76, corpo):
    for h in (10, 14):
        _identico(eng, eng76, _g(corpo), agora=_t(h))
    assert not any(eng._so_minutos(c["coords"]) for c in eng.coordenadas_a_mais(_g(corpo)))


@pytest.mark.parametrize("qual", ["S OF N3390", "N OF N3970", "E OF W00890",
                                  "S OF N3390 AND E OF W00800"])
@pytest.mark.parametrize("tipo, fen", [("SIGMET U01", "SEV TURB FCST {} SFC/FL080"),
                                       ("AIRMET 1", "SFC VIS 0800M FG FCST {}")])
def test_boletins_iguais(eng, eng76, tipo, fen, qual):
    b = (f"LPPC {tipo} VALID 200900/201300 LPPT- LPPC LISBOA FIR {fen.format(qual)} STNR NC=")
    kw = dict(boletins=[b], boletins_at=_t(10), agora=_t(10))
    rn = eng.analisar_gamet(_g("SFC VIS:NIL"), "ipma", **kw)
    ro = eng76.analisar_gamet(_g("SFC VIS:NIL"), "ipma", **kw)
    assert _regioes(rn) == _regioes(ro) and rn["avisos"] == ro["avisos"]


_NORMAIS = ["N OF N4000", "S OF N3900", "E OF W00800", "W OF W00830", "BTN N3800 AND N3930",
            "N OF N39300", "S OF N3500", ""]
_SUP = ["", "", "", "LAN", "MAR", "COT", "LAN AND COT"]
_JAN = ["", "", "09/11", "11/15"]
_VAL = {"SFC VIS": ["0800M FG", "LCA 0400-1000M BR", "3000M RA", "LCA 5000M RA MT ABV 050HFT AMSL 0400M SN",
                    "MT ABV 050HFT AMSL 0400M SN"],
        "SIG CLD": ["BKN 002/010HFT AGL", "LCA BKN 006-008/010HFT AGL", "BKN 060/080HFT AMSL",
                    "BKN 008/012HFT AGL ISOL TCU/CB 020/XXXHFT AGL", "OCNL CB 030/XXXHFT AGL",
                    "MT ABV 045HFT AMSL LCA BKN 002-008/010HFT AGL", "BKN 002/010HTX AGL"],
        "TURB": ["SEV SFC/FL070", "MOD SFC/FL080"], "SFC WSPD": ["32KT"],
        "ICE": ["SEV ABV FL120", "SEV FL050/FL100"]}


def _gerar(rnd, impossiveis):
    campos, usou = [], False
    for campo in rnd.sample(list(_VAL), rnd.randint(1, 3)):
        subs = []
        for _ in range(rnd.randint(1, 3)):
            q = rnd.choice(IMPOSSIVEIS if impossiveis and rnd.random() < 0.5 else _NORMAIS)
            if q and rnd.random() < 0.25:
                q += rnd.choice([" AND ", " "]) + rnd.choice(_NORMAIS[:4])
            usou = usou or any(i in q for i in IMPOSSIVEIS)
            subs.append(" ".join(x for x in (rnd.choice(_JAN), q, rnd.choice(_SUP),
                                             rnd.choice(_VAL[campo])) if x))
        campos.append(f"{campo}:{' '.join(subs)}")
    return _g(" ".join(campos)), usou


def test_gerados(eng, eng76):
    rnd = random.Random(int(os.environ.get("GAMET_SEMENTE", 761)))
    pts, com, sem, mais = _pts(eng), 0, 0, 0
    for i in range(int(os.environ.get("GAMET_CASOS", 70))):
        g, usou = _gerar(rnd, i % 3 != 0)
        if usou:
            mais += _nunca_mais_permissivo(eng, eng76, g, [_t(10), _t(13, 30)], pts)
            assert _av(eng.analisar_gamet(g, "manual", agora=_t(10)), MINUTOS, A_MAIS), g
            com += 1
        else:
            rn, ro = (e.analisar_gamet(g, "manual", agora=_t(13, 30)) for e in (eng, eng76))
            assert _regioes(rn) == _regioes(ro), g
            assert _dec(eng, rn, pts) == _dec(eng76, ro, pts), g
            sem += 1
    assert com > 15 and sem > 15 and mais > 200, (com, sem, mais)


# ------------------------------------------------- 5. comparar_piloto.py

def test_motivos_do_fim_sao_os_do_resto(eng):
    """200900/201500: às 14:59Z LPBG continua NO-GO, mas só pela base no relevo —
    o script mostrava também a TURB SEV (09/11) e a VIS 400 m (09/12)."""
    agora = _t(8, 43)
    principal = cp.decisoes_app(eng, G200900, agora)
    _, fim = cp.decisoes_app_fim(eng, G200900, agora)
    lpbg = next(n for n in fim if "LPBG" in n)
    assert principal[lpbg][0] == fim[lpbg][0] == "NO-GO"
    assert any("TURB SEV" in m for m in principal[lpbg][1])
    assert fim[lpbg][1] and all("BASE" in m for m in fim[lpbg][1]), fim[lpbg]
    # As decisões são as que a app mostra (nunca mais severas do que a principal)
    r = eng.analisar_gamet(G200900, "manual", agora=_t(14, 59))
    for n, p in eng.AERODROMES.items():
        x = eng.resto_par(r, ponto=p)
        assert fim[n][0] == min(x[1], principal[n][0], key=GRAV.get), n
    assert sum(d == "NO-GO" for d, _ in fim.values()) == 9


def test_sem_resto_os_motivos_sao_os_principais(eng):
    g = _g("SIG CLD:N OF N4000 BKN 002/010HFT AGL")
    assert cp.decisoes_app_fim(eng, g, _t(9))[1] == cp.decisoes_app(eng, g, _t(9))


def test_analisar_conhece_os_niveis_sem_o_segundo_fl():
    assert analisar.palavras_desconhecidas(
        "ICE:12/15 N OF N3700 LCA MOD FL050/090 BTN FL040/130 MOD FL050/FL090") == []


# ------------------------------------------------- 6. frase do MT ABV

def test_frase_do_mt_abv(eng, eng76):
    g = _g("ICE:N OF N3900 MT ABV 050HFT AMSL SEV ABV FL050")
    (_, md), = _av(eng.analisar_gamet(g, "manual", agora=_t(10)), "MT ABV não interpretado")
    assert "(só na SFC VIS)" not in md
    assert "só o lê na SFC VIS e, logo a seguir à área, no SIG CLD" in md
    _identico(eng, eng76, g, agora=_t(10))           # com a frase antiga, tudo igual


# ------------------------------------------------- arquivo congelado

def test_arquivo_manual_identico(eng, eng76):
    if not (DADOS / "gamets").exists():
        pytest.skip("sem dados/")
    n = 0
    for f in sorted((DADOS / "gamets").rglob("*.txt")):
        t = f.read_text(encoding="utf-8")
        agora = (eng.parse_validity(t)[0] or _t(9)) + timedelta(hours=4.5)
        _identico(eng, eng76, t, f.name, agora=agora)
        n += 1
    assert n > 150


def test_arquivo_hist_identico(eng, eng76):
    if not (DADOS / "indice.json").exists():
        pytest.skip("sem dados/")
    indice = json.loads((DADOS / "indice.json").read_text(encoding="utf-8"))
    n = 0
    for entrada in indice.get("gamets", []):
        f, ini = DADOS / entrada["ficheiro"], eng._iso_utc(entrada.get("inicio"))
        if not f.exists() or not ini:
            continue
        _identico(eng, eng76, f.read_text(encoding="utf-8"), f.name, fonte="arquivo_hist",
                  indice=indice, entrada=entrada, agora=ini + timedelta(hours=3.5))
        n += 1
    assert n > 150
