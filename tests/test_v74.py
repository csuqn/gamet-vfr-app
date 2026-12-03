"""
7.4 — painel da zona "claro e simples" (pedido do Duarte a 3-dez-2026, captura
da Zona 3 às 12:37: um NO-GO grande de uma janela 09–11Z que já tinha passado,
o GO de agora numa linha pequena e a mesma informação três vezes).

O painel passa a mostrar em cima o que vale agora (o resto do período, quando é
menos severo) e o pior do período por baixo; os motivos vão agrupados pelas
horas, cada um uma vez. Só o painel: decisões, motivos, notas das regiões,
mapa, veredicto, quadro e PDF iguais. Um motivo só vai para um grupo de horas
se todos os blocos desse fenómeno que tocam a zona têm essa janela e nenhum é
de janela ambígua; senão fica em "Todo o período" (leitura conservadora).
"""
import html as _html
import re
from datetime import datetime, timedelta, timezone

import pytest

import conftest
from conftest import build_gamet

# GAMET real 020900/021500 de 2-dez-2026 (o da captura do Duarte); texto
# copiado aqui porque o arquivo dos testes está congelado a 30-nov.
GAMET_020900 = (
    "LPPC GAMET VALID 020900/021500 LPPT- LPPC LISBOA FIR/MAINLAND AREA BLW FL150 "
    "SECN I SFC VIS:09/11 N OF N3800 LCA 0200-5000M FG/BR 11/15 N OF N4100 AND E OF "
    "W00730 LCA 0100-5000M FG/BR SIG CLD:09/11 N OF N3800 LCA BKN 001-005/010HFT AGL "
    "11/15 N OF N4100 AND E OF W00730 LCA 0100-5000M FG/BR SIGMET APPLICABLE: AT TIME "
    "OF ISSUE NIL SECN II PSYS:12 NIL CLD:N OF N3800 SCT/BKN SC/CU 012-030/040HFT AGL "
    "MNM QNH:1025HPA=")
INI = datetime(2026, 12, 2, 9, tzinfo=timezone.utc)


def _t(h, m=0, dia=2):
    return datetime(2026, 12, dia, h, m, tzinfo=timezone.utc)


def _texto(h):
    return re.sub(r"\s+", " ", _html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def _painel(eng, g, agora, ini, ponto=None, dec=None):
    r = eng.analisar_gamet(g, "manual", agora=agora)
    regs = r["regioes"]
    if ponto:
        i = next(k for k, x in enumerate(regs)
                 if x is eng.find_region_for_point(regs, *eng.AERODROMES[ponto]))
    else:
        i = next(k for k, x in enumerate(regs) if x["decision"] == dec)
    reg = regs[i]
    notas = eng.annotate_window_notes(reg.get("notas"), ini, agora)
    h = eng.html_zona(1, reg, 30, regs, notas, eng.resto_par(r, regiao=i), r["blocos"])
    return r, reg, notas, h


# --- o caso da captura ---------------------------------------------------------

def test_captura_12h37_agora_em_destaque(eng):
    _, reg, _, h = _painel(eng, GAMET_020900, _t(12, 37), INI, ponto="Lisboa (LPPT)")
    t = _texto(h)
    assert reg["decision"] == "NO-GO"
    assert "Agora, até às 15Z GO" in t
    assert "Pior do período (09–11Z, já passou) NO-GO" in t
    assert t.index("Agora, até às 15Z") < t.index("Pior do período")
    assert "09–11Z · já passou" in t
    assert 'gv-grupo gv-passou' in h
    # cada motivo uma vez; sem a tabela, sem a frase do pior caso, sem a linha
    # pequena do resto do período
    assert t.count("Base das nuvens") == 1 and t.count("Visibilidade 200 m") == 1
    assert "Horas O que está previsto" not in t
    assert "pior caso de todo o período" not in t
    assert "Resto do período" not in t
    assert "Todo o período" not in t


def test_captura_10h00_sem_caixa_do_agora(eng):
    _, _, _, h = _painel(eng, GAMET_020900, _t(10), INI, ponto="Lisboa (LPPT)")
    t = _texto(h)
    assert "Agora, até" not in t and "Pior do período" not in t
    assert "09–11Z · agora" in t
    assert "gv-passou" not in h
    assert 'gv-chip gv-NO-GO' in h


def test_captura_11h30_dentro_da_margem(eng):
    _, _, _, h = _painel(eng, GAMET_020900, _t(11, 30), INI, ponto="Lisboa (LPPT)")
    t = _texto(h)
    # a janela terminou, mas o resto do período ainda a conta (margem de 1 h)
    assert "09–11Z · terminou às 11Z, ainda conta até às 12Z" in t
    assert "Agora, até" not in t
    assert "gv-passou" not in h


def test_captura_tras_os_montes(eng):
    # A NE a VIS continua 11–15Z: agora MARGINAL, a base (09–11Z) já passou
    _, reg, _, h = _painel(eng, GAMET_020900, _t(12, 37), INI, ponto="Bragança (LPBG)")
    t = _texto(h)
    assert "Agora, até às 15Z MARGINAL" in t
    assert "Pior do período (09–11Z, já passou) NO-GO" in t
    assert "09–11Z (já passou) e 11–15Z (agora)" in t


# --- grupos: conservadores --------------------------------------------------

def test_sem_janela_fica_todo_o_periodo_e_vem_primeiro(eng):
    g = build_gamet("SECN I SFC VIS:09/11 LCA 0800M FG SIG CLD:LAN BKN 002/010HFT AGL",
                    validity="020900/021500")
    _, reg, _, h = _painel(eng, g, _t(12, 30), INI, dec="NO-GO")
    t = _texto(h)
    assert "Todo o período" in t and "09–11Z · já passou" in t
    assert t.index("Todo o período") < t.index("Base das nuvens") < t.index("09–11Z")
    # a base não tem janela: o agora continua NO-GO e não há caixa do agora
    assert "Agora, até" not in t


def test_mesmo_fenomeno_com_e_sem_janela_fica_todo_o_periodo(eng):
    g = build_gamet("SECN I SIG CLD:BKN 008/012HFT AGL 09/11 BKN 002/010HFT AGL",
                    validity="020900/021500")
    r = eng.analisar_gamet(g, "manual", agora=_t(12, 30))
    reg = next(x for x in r["regioes"] if x["decision"] == "NO-GO")
    grupos = eng.grupos_zona(reg, eng.annotate_window_notes(reg["notas"], INI, _t(12, 30)),
                             r["blocos"])
    base = [gr for gr in grupos if any(c["linha"] == "BASE" for c in gr["motivos"])]
    assert len(base) == 1 and base[0]["janelas"] == ()


def test_janela_ambigua_fica_todo_o_periodo(eng):
    # parte sem fenómeno (regra da 4.3): os blocos da linha ficam ambíguos
    g = build_gamet("SECN I SFC VIS:09/11 0800M FG 11/15 BR", validity="020900/021500")
    r = eng.analisar_gamet(g, "manual", agora=_t(13))
    assert any(b.janela_ambigua for b in r["blocos"] if b.phenomenon == "VIS")
    reg = next(x for x in r["regioes"] if x["decision"] == "NO-GO")
    grupos = eng.grupos_zona(reg, eng.annotate_window_notes(reg["notas"], INI, _t(13)),
                             r["blocos"])
    assert [gr["janelas"] for gr in grupos] == [()]


def test_sigmet_fica_todo_o_periodo(eng):
    g = build_gamet("SECN I SFC VIS:09/11 0800M FG", validity="020900/021500", sigmet="T01")
    r = eng.analisar_gamet(g, "manual", agora=_t(12, 30))
    reg = next(x for x in r["regioes"] if x["decision"] == "NO-GO")
    grupos = eng.grupos_zona(reg, eng.annotate_window_notes(reg["notas"], INI, _t(12, 30)),
                             r["blocos"])
    sig = [gr for gr in grupos if any(c["linha"] == "SIGMET" for c in gr["motivos"])]
    assert sig and sig[0]["janelas"] == ()


def test_sem_blocos_sem_grupos_de_horas(eng):
    r = eng.analisar_gamet(GAMET_020900, "manual", agora=_t(12, 37))
    reg = next(x for x in r["regioes"] if x["decision"] == "NO-GO")
    assert all(gr["janelas"] == () for gr in eng.grupos_zona(reg, reg["notas"], None))
    t = _texto(eng.html_zona(1, reg, 30, r["regioes"], reg["notas"]))
    assert "Todo o período" not in t   # sem horas, sem títulos


def test_noite_por_ordem_cronologica(eng):
    g = build_gamet("SECN I SFC VIS:00/03 LAN 3000M BR 21/24 LAN 0800M FG",
                    validity="292100/300300")
    ini = datetime(2026, 11, 29, 21, tzinfo=timezone.utc)
    agora = datetime(2026, 11, 30, 1, 20, tzinfo=timezone.utc)
    r = eng.analisar_gamet(g, "manual", agora=agora)
    reg = next(x for x in r["regioes"] if x["decision"] != "GO")
    grupos = eng.grupos_zona(reg, eng.annotate_window_notes(reg["notas"], ini, agora),
                             r["blocos"])
    assert grupos[0]["janelas"] == ("21–24Z", "00–03Z")
    assert grupos[0]["titulo"] == "21–24Z (já passou) e 00–03Z (agora)"


def test_caixa_do_agora_so_se_menos_severo(eng):
    r = eng.analisar_gamet(GAMET_020900, "manual", agora=_t(12, 37))
    reg = next(x for x in r["regioes"] if x["decision"] == "NO-GO")
    for resto in [None, ("12–15Z", "NO-GO"), ("12–15Z", "XYZ")]:
        t = _texto(eng.html_zona(1, reg, 30, r["regioes"], reg["notas"], resto, r["blocos"]))
        assert "Agora, até" not in t
    t = _texto(eng.html_zona(1, reg, 30, r["regioes"], reg["notas"], ("12–15Z", "MARGINAL"),
                             r["blocos"]))
    assert "Agora, até às 15Z MARGINAL" in t


def test_escape(eng):
    reg = {"polygon": eng.FIR_POLYGON, "decision": "NO-GO", "reasons": ["<script>x</script>"],
           "notas": []}
    h = eng.html_zona(1, reg, 100, [reg], [], ("12–15Z<b>", "GO"), [])
    assert "<script>" not in h and "&lt;script&gt;" in h and "<b>" not in h


def test_go_cond_continua_com_tecto(eng):
    g = build_gamet("SECN I ICE:SEV ABV FL120", validity="020900/021500")
    r = eng.analisar_gamet(g, "manual", agora=_t(10))
    reg = r["regioes"][0]
    assert "abaixo do FL110".upper() in eng.html_zona(1, reg, 100, r["regioes"])


# --- propriedades no arquivo ---------------------------------------------------

def _gamets_arquivo():
    d = conftest.DADOS_TESTES / "gamets"
    return sorted(d.rglob("*.txt")) if d.exists() else []


@pytest.mark.skipif(not _gamets_arquivo(), reason="sem arquivo")
def test_arquivo_cada_motivo_uma_vez_e_grupos_conservadores(eng):
    vistos = com_horas = 0
    for f in _gamets_arquivo():
        txt = f.read_text(encoding="utf-8")
        m = re.match(r"(\d{8}T\d{4})Z", f.name)
        if not m:
            continue
        recolha = datetime.strptime(m.group(1), "%Y%m%dT%H%M").replace(tzinfo=timezone.utc)
        ini = eng.analisar_gamet(txt, "manual", agora=recolha).get("ini")
        if not ini:
            continue
        for horas in (2, 4):
            agora = ini + timedelta(hours=horas)
            r = eng.analisar_gamet(txt, "manual", agora=agora)
            for i, reg in enumerate(r["regioes"]):
                notas = eng.annotate_window_notes(reg.get("notas"), ini, agora)
                grupos = eng.grupos_zona(reg, notas, r["blocos"])
                motivos = [c["texto"] for g in grupos for c in g["motivos"]]
                assert sorted(motivos) == sorted(reg.get("reasons") or []), f.name
                for g in grupos:
                    if not g["janelas"]:
                        continue
                    com_horas += 1
                    for c in g["motivos"]:
                        # todos os blocos do fenómeno que tocam a zona têm
                        # uma destas janelas e nenhum é ambíguo
                        lab = eng._LINHA_ROT[c["linha"]]
                        rot = f'{c["origem"]} {lab}' if c["origem"] else lab
                        for b in r["blocos"]:
                            rb = eng._PHENOM_LABEL.get(b.phenomenon, b.phenomenon)
                            rb = f"{b.origem} {rb}" if getattr(b, "origem", "") else rb
                            if rb != rot:
                                continue
                            if b.polygon.intersection(reg["polygon"]).area <= 0:
                                continue
                            assert b.window in g["janelas"] and not b.janela_ambigua, f.name
                h = eng.html_zona(1, reg, 30, r["regioes"], notas,
                                  eng.resto_par(r, regiao=i), r["blocos"])
                t = _texto(h)
                if "Agora, até" in t:
                    j, d = eng.resto_par(r, regiao=i)
                    assert eng._DEC_GRAV[d] < eng._DEC_GRAV[reg["decision"]]
                vistos += 1
    assert vistos > 100 and com_horas > 10
