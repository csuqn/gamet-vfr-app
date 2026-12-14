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
    tempo = {"tro": eng.linha_da_regiao(r, i), "agora": agora, "fim": r["fim"],
             "activo": r["activo"]}
    h = eng.html_zona(1, reg, 30, regs, notas, eng.resto_par(r, regiao=i), r["blocos"], tempo,
                      r.get("blocos_nao_lidos") or ())
    return r, reg, notas, h


# --- o caso da captura ---------------------------------------------------------

def test_captura_12h37_agora_em_destaque(eng):
    _, reg, _, h = _painel(eng, GAMET_020900, _t(12, 37), INI, ponto="Lisboa (LPPT)")
    t = _texto(h)
    assert reg["decision"] == "NO-GO"
    assert "AGORA ATÉ ÀS 15Z GO" in t
    assert "No mapa a zona fica com o pior do período (NO-GO)" in t
    # linha do tempo: 09–12Z NO-GO (janela 09–11Z + 1 h) esbatido, 12–15Z GO, traço às 12:37
    assert 'gv-tl-s gv-NO-GO gv-tl-p' in h and 'gv-tl-s gv-GO"' in h
    assert "12:37Z" in t and "Cada janela conta até 1 h depois de acabar" in t
    # nada conta agora; a base e a visibilidade em "Já passou", cada uma uma vez
    assert "O QUE CONTA AGORA" not in t
    assert "JÁ PASSOU (09–11Z)" in t
    assert t.count("Base das nuvens") == 1 and t.count("Visibilidade") == 1
    assert "100–500 ft AGL" in t and "200 m" in t
    assert "Horas O que está previsto" not in t
    assert "pior caso de todo o período" not in t
    assert "Resto do período" not in t


def test_captura_10h00_tudo_conta_agora(eng):
    _, _, _, h = _painel(eng, GAMET_020900, _t(10), INI, ponto="Lisboa (LPPT)")
    t = _texto(h)
    assert "AGORA ATÉ ÀS 15Z NO-GO" in t
    assert "No mapa" not in t
    assert "O QUE CONTA AGORA" in t and "JÁ PASSOU" not in t
    assert "Base das nuvens · local · 09–11Z" in t
    assert "gv-tl-p" not in h and "10:00Z" in t


def test_captura_11h30_dentro_da_margem(eng):
    _, _, _, h = _painel(eng, GAMET_020900, _t(11, 30), INI, ponto="Lisboa (LPPT)")
    t = _texto(h)
    # a janela terminou, mas ainda conta (margem de 1 h): continua em "agora"
    assert "AGORA ATÉ ÀS 15Z NO-GO" in t
    assert "O QUE CONTA AGORA" in t and "JÁ PASSOU" not in t
    assert "gv-tl-p" not in h


def test_captura_tras_os_montes(eng):
    # (7.5, pedido do Duarte a 14-dez-2026) A NE (N de N4100 e E de W00730) o
    # SIG CLD tem um texto que a app não lê (o IPMA copiou a linha da VIS):
    # nessa área o resto do período fica igual ao pior caso. Até à 7.4.3: agora
    # MARGINAL, com a base (09–11Z) em "Já passou".
    _, reg, _, h = _painel(eng, GAMET_020900, _t(12, 37), INI, ponto="Bragança (LPBG)")
    t = _texto(h)
    assert reg["decision"] == "NO-GO"
    assert "AGORA ATÉ ÀS 15Z NO-GO" in t and "No mapa" not in t
    assert "JÁ PASSOU" not in t and "O QUE CONTA AGORA" in t
    agora_t = t.split("O QUE CONTA AGORA")[1]
    assert "Base das nuvens · local" in agora_t and "Visibilidade · local" in agora_t
    # nenhum fenómeno da zona fica limitado a horas: sem barra do tempo
    assert "09–11Z" not in t and "gv-tl" not in h


def test_fora_da_validade_pior_do_periodo(eng):
    _, _, _, h = _painel(eng, GAMET_020900, _t(16), INI, ponto="Lisboa (LPPT)")
    t = _texto(h)
    assert "PIOR DO PERÍODO NO-GO" in t
    assert "O QUE CONTA AGORA" not in t and "JÁ PASSOU" not in t
    assert "PREVISTO" in t and "gv-tl-m" not in h


# --- grupos: conservadores --------------------------------------------------

def test_sem_janela_fica_todo_o_periodo_e_vem_primeiro(eng):
    g = build_gamet("SECN I SFC VIS:09/11 LCA 0800M FG SIG CLD:LAN BKN 002/010HFT AGL",
                    validity="020900/021500")
    _, reg, _, h = _painel(eng, g, _t(12, 30), INI, dec="NO-GO")
    t = _texto(h)
    assert "Base das nuvens · todo o período" in t
    assert "JÁ PASSOU (09–11Z)" in t and "Visibilidade" in t.split("JÁ PASSOU")[1]
    # a base não tem janela: agora continua NO-GO, sem "No mapa …"
    assert "AGORA ATÉ ÀS 15Z NO-GO" in t and "No mapa" not in t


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


def test_sem_blocos_sem_horas(eng):
    r = eng.analisar_gamet(GAMET_020900, "manual", agora=_t(12, 37))
    reg = next(x for x in r["regioes"] if x["decision"] == "NO-GO")
    assert all(gr["janelas"] == () for gr in eng.grupos_zona(reg, reg["notas"], None))
    h = eng.html_zona(1, reg, 30, r["regioes"], reg["notas"])
    assert "gv-tl" not in h and "Base das nuvens" in _texto(h)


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


def test_destaque_so_desce_com_resto_menos_severo(eng):
    r = eng.analisar_gamet(GAMET_020900, "manual", agora=_t(12, 37))
    reg = next(x for x in r["regioes"] if x["decision"] == "NO-GO")
    tempo = {"agora": _t(12, 37), "fim": r["fim"], "activo": True}
    for resto in [None, ("12–15Z", "NO-GO"), ("12–15Z", "XYZ")]:
        t = _texto(eng.html_zona(1, reg, 30, r["regioes"], reg["notas"], resto, r["blocos"], tempo))
        assert "AGORA ATÉ ÀS 15Z NO-GO" in t
    t = _texto(eng.html_zona(1, reg, 30, r["regioes"], reg["notas"], ("12–15Z", "MARGINAL"),
                             r["blocos"], tempo))
    assert "AGORA ATÉ ÀS 15Z MARGINAL" in t


def test_escape(eng):
    reg = {"polygon": eng.FIR_POLYGON, "decision": "NO-GO", "reasons": ["<script>x</script>"],
           "notas": []}
    h = eng.html_zona(1, reg, 100, [reg], [], ("12–15Z", "GO"), [])
    assert "<script>" not in h and "&lt;script&gt;" in h


def test_go_cond_continua_com_tecto(eng):
    g = build_gamet("SECN I ICE:SEV ABV FL120", validity="020900/021500")
    r = eng.analisar_gamet(g, "manual", agora=_t(10))
    reg = r["regioes"][0]
    t = _texto(eng.html_zona(1, reg, 100, r["regioes"]))
    assert "PIOR DO PERÍODO GO COND." in t and "abaixo do FL110" in t


# --- propriedades no arquivo ---------------------------------------------------

def _gamets_arquivo():
    d = conftest.DADOS_TESTES / "gamets"
    return sorted(d.rglob("*.txt")) if d.exists() else []


@pytest.mark.skipif(not _gamets_arquivo(), reason="sem arquivo")
def test_arquivo_cada_motivo_uma_vez_e_grupos_conservadores(eng):
    vistos = com_horas = 0
    linhas_tempo = [0]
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
                nl = r.get("blocos_nao_lidos") or ()
                grupos = eng.grupos_zona(reg, notas, r["blocos"], nl)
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
                        for b in list(r["blocos"]) + list(nl):
                            rb = eng._PHENOM_LABEL.get(b.phenomenon, b.phenomenon)
                            rb = f"{b.origem} {rb}" if getattr(b, "origem", "") else rb
                            if rb != rot:
                                continue
                            if b.polygon.intersection(reg["polygon"]).area <= 0:
                                continue
                            assert b.window in g["janelas"] and not b.janela_ambigua, f.name
                # linha do tempo: nenhum troço passa a decisão da zona, o
                # pior troço é a decisão da zona, e os troços de agora em
                # diante nunca passam o resto do período
                tro = eng.linha_da_regiao(r, i)
                if tro:
                    g = [eng._DEC_GRAV[d] for _, _, d in tro]
                    assert max(g) == eng._DEC_GRAV[reg["decision"]], f.name
                    assert tro[0][0] == r["ini"] and tro[-1][1] == r["fim"], f.name
                    rp = eng.resto_par(r, regiao=i)
                    if rp:
                        for a, z, d in tro:
                            if z > agora:
                                assert eng._DEC_GRAV[d] <= eng._DEC_GRAV[rp[1]], f.name
                    linhas_tempo[0] += 1
                tempo = {"tro": tro, "agora": agora, "fim": r["fim"], "activo": r["activo"]}
                h = eng.html_zona(1, reg, 30, r["regioes"], notas,
                                  eng.resto_par(r, regiao=i), r["blocos"], tempo, nl)
                t = _texto(h)
                rp = eng.resto_par(r, regiao=i)
                dest = re.search(r"AGORA ATÉ ÀS \d\dZ (GO COND\.|NO-GO|MARGINAL|GO)", t)
                if dest and dest.group(1) != reg["decision"]:
                    assert rp and rp[1] == dest.group(1), f.name
                vistos += 1
    assert vistos > 100 and com_horas > 10 and linhas_tempo[0] > 10


# --- linha do tempo ------------------------------------------------------------

def test_linha_do_tempo_020900(eng):
    r = eng.analisar_gamet(GAMET_020900, "manual", agora=_t(12, 37))
    i = next(k for k, x in enumerate(r["regioes"])
             if x is eng.find_region_for_point(r["regioes"], *eng.AERODROMES["Lisboa (LPPT)"]))
    assert eng.linha_da_regiao(r, i) == [(_t(9), _t(12), "NO-GO"), (_t(12), _t(15), "GO")]
    j = next(k for k, x in enumerate(r["regioes"])
             if x is eng.find_region_for_point(r["regioes"], *eng.AERODROMES["Bragança (LPBG)"]))
    # (7.5) texto não lido a NE: a linha do tempo fica no pior caso (até à
    # 7.4.3: 09–12Z NO-GO, 12–15Z MARGINAL)
    assert eng.linha_da_regiao(r, j) == [(_t(9), _t(15), "NO-GO")]


def test_linha_do_tempo_sem_janelas(eng):
    g = build_gamet("SECN I SIG CLD:LAN BKN 002/010HFT AGL", validity="020900/021500")
    r = eng.analisar_gamet(g, "manual", agora=_t(12))
    assert eng.linha_da_regiao(r, 0) is None


def test_linha_do_tempo_sigmet_conta_sempre(eng):
    g = build_gamet("SECN I SFC VIS:09/11 0800M FG", validity="020900/021500", sigmet="T01")
    r = eng.analisar_gamet(g, "manual", agora=_t(12))
    for i, reg in enumerate(r["regioes"]):
        tro = eng.linha_da_regiao(r, i)
        assert tro and all(d == "NO-GO" for _, _, d in tro)


def test_linha_do_tempo_janela_ambigua_conta_sempre(eng):
    g = build_gamet("SECN I SFC VIS:09/11 0800M FG 11/15 BR", validity="020900/021500")
    r = eng.analisar_gamet(g, "manual", agora=_t(13))
    reg_i = next(k for k, x in enumerate(r["regioes"]) if x["decision"] == "NO-GO")
    tro = eng.linha_da_regiao(r, reg_i)
    assert tro is None or all(d == "NO-GO" for _, _, d in tro)


def test_linha_do_tempo_janela_futura(eng):
    g = build_gamet("SECN I SFC VIS:13/15 0800M FG", validity="020900/021500")
    r = eng.analisar_gamet(g, "manual", agora=_t(10))
    reg_i = next(k for k, x in enumerate(r["regioes"]) if x["decision"] == "NO-GO")
    assert eng.linha_da_regiao(r, reg_i) == [(_t(9), _t(13), "GO"), (_t(13), _t(15), "NO-GO")]
    h = eng.html_linha_tempo(eng.linha_da_regiao(r, reg_i), _t(10))
    assert "gv-tl-p" not in h and "10:00Z" in h


def test_html_linha_tempo_vazio(eng):
    assert eng.html_linha_tempo(None) == "" and eng.html_linha_tempo([]) == ""


def test_741_linhas_com_filete_sem_etiqueta(eng):
    # 7.4.1 (pedido do Duarte a 5-dez-2026): cada linha de fenómeno sem a
    # etiqueta NO-GO/MARGINAL, com um filete da cor do nível à esquerda
    _, _, _, h = _painel(eng, GAMET_020900, _t(10), INI, ponto="Bragança (LPBG)")
    linhas = re.findall(r'<div class="gv-lin"[^>]*>.*?</div></div>', h)
    assert len(linhas) == 2 and all("gv-chip" not in x for x in linhas)
    base = next(x for x in linhas if "Base das nuvens" in x)
    vis = next(x for x in linhas if "Visibilidade" in x)
    assert f'border-left:4px solid {eng._DEC_BARRA["NO-GO"]}' in base and 'title="NO-GO"' in base
    assert f'border-left:4px solid {eng._DEC_BARRA["MARGINAL"]}' in vis and 'title="MARGINAL"' in vis
    assert '<span class="gv-zdec-d"' in h


# --- 7.4.1: zonas que mudam ao longo do período, marcadas no mapa -------------

def _ordem_r(eng, agora):
    r = eng.analisar_gamet(GAMET_020900, "manual", agora=agora)
    return r, r["regioes"], eng.zonas_ordem(r["regioes"])


def test_741_zonas_que_mudam_020900(eng):
    r, regs, ordem = _ordem_r(eng, _t(12, 37))
    m = eng.zonas_que_mudam(r)
    lis = regs.index(eng.find_region_for_point(regs, *eng.AERODROMES["Lisboa (LPPT)"]))
    bra = regs.index(eng.find_region_for_point(regs, *eng.AERODROMES["Bragança (LPBG)"]))
    assert m[lis] == "agora até às 15Z: GO — vê o painel da zona"
    # (7.5) a NE há um texto não lido: a linha do tempo fica no pior caso
    # (NO-GO todo o período) e a zona deixa de mudar (até à 7.4.3: "agora até
    # às 15Z: MARGINAL")
    assert bra not in m
    # a zona sempre GO (sem janelas) não muda
    assert all(regs[i]["decision"] != "GO" for i in m)


def test_741_antes_de_acabar_a_janela_muda_mas_sem_agora(eng):
    # às 10:00 a decisão ainda vai mudar (NO-GO → GO às 12Z): marcada, sem "agora"
    r, regs, _ = _ordem_r(eng, _t(10))
    m = eng.zonas_que_mudam(r)
    lis = regs.index(eng.find_region_for_point(regs, *eng.AERODROMES["Lisboa (LPPT)"]))
    assert m[lis] == "muda ao longo do período — vê o painel da zona"


def test_741_sem_janelas_nada_muda(eng):
    g = build_gamet("SECN I SIG CLD:LAN BKN 002/010HFT AGL", validity="020900/021500")
    r = eng.analisar_gamet(g, "manual", agora=_t(12))
    assert eng.zonas_que_mudam(r) == {}


def test_741_mapa_marca_so_as_zonas_que_mudam(eng):
    r, regs, ordem = _ordem_r(eng, _t(12, 37))
    m = eng.zonas_que_mudam(r)
    h = eng.mapa_zonas_html(regs, ordem, 1, "Lisboa (LPPT)", m)
    relogio = "left:24px;top:-6px"     # o relógio ao lado do número
    assert h.count(relogio) == len(m) + (1 if ordem[0] in m else 0)   # + o da zona escolhida
    assert '"dashArray": "6 5"' in h
    sem = eng.mapa_zonas_html(regs, ordem, 1, "Lisboa (LPPT)")
    assert relogio not in sem and '"dashArray": "6 5"' not in sem
    # a cor continua a ser a do pior do período
    for z, i in enumerate(ordem, 1):
        assert f"Zona {z}: {regs[i]['decision']}" in h
    # o toque continua a escolher a zona com o tooltip novo
    for z, i in enumerate(ordem, 1):
        dica = f"Zona {z}: {regs[i]['decision']}" + (f" · {m[i]}" if i in m else "")
        assert eng.zona_do_clique(dica, len(ordem)) == z


def test_741_camada_da_zona_escolhida_com_relogio(eng):
    import folium
    r, regs, ordem = _ordem_r(eng, _t(12, 37))
    m = eng.zonas_que_mudam(r)
    z = next(z for z, i in enumerate(ordem, 1) if i in m)
    fmap = folium.Map()
    eng.camada_zona(regs, ordem, z, m).add_to(fmap)
    assert "left:24px;top:-6px" in fmap.get_root().render()


def test_741_legenda(eng):
    assert "muda durante o período" not in eng.html_legenda_mapa()
    t = _texto(eng.html_legenda_mapa(True))
    assert "⏱ muda durante o período: a cor é o pior; toca na zona" in t
