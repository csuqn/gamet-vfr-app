"""
7.2 — precipitação no briefing (pedido do Duarte a 29-nov-2026).

O GAMET escreve a precipitação no SFC VIS ("LCA 0800-5000M DZ/RA/BR/FG").
Até à 7.1 a app lia só o número da visibilidade e o texto da precipitação
ficava de fora. Desde a 7.2 aparece no quadro (linha "Precipitação", a
cinzento), no painel da zona e no PDF — **só informativa, não entra na
decisão** ("a chuva não é algo que por si só impeça o voo"). Decisões do
Duarte: chuva forte ou aguaceiros (+RA, SHRA) levam a nota "pistas de terra
podem estar encharcadas — confirmar o estado da pista" (muitas pistas de UL
são de terra batida); RA/DZ fracos/moderados só como informação; GS também
aparece.
"""
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import conftest
from conftest import build_gamet
from test_v51 import G180900, _app, _gamet_em_vigor, _texto

DADOS = conftest.DADOS_TESTES
_PREC_RE = re.compile(r"(?<![A-Z])[+-]?(?:SH|FZ|TS)?(?:RA|DZ|SN|GS|GR|PL|SG)+(?![A-Z])")


# ------------------------------------------------------------ leitura

@pytest.mark.parametrize("linha,esperado", [
    ("LCA 0800-5000M DZ/RA/BR/FG", "DZ/RA"),
    ("N OF N4000 LCA 3000M RA", "RA"),
    ("4000M +SHRA/BR", "+SHRA"),
    ("LCA 3000M -RA, 5KM", "-RA"),
    ("LCA 4000M GS", "GS"),
    ("LCA 3000M RA RA DZ", "RA/DZ"),
    ("LCA 2000M RASN", "RASN"),
    ("LCA 0800M FG/BR", ""),
    ("LCA 0800M FG MT OBSC", ""),
    ("N OF N4000 AND W OF W00800 3000M HZ", ""),
    ("", ""),
])
def test_precip_da_linha(eng, linha, esperado):
    assert eng.precip_da_linha(linha) == esperado


@pytest.mark.parametrize("tok,pt,nota", [
    ("RA", "chuva", False),
    ("DZ", "chuvisco", False),
    ("-RA", "chuva (intensidade fraca)", False),
    ("+RA", "chuva (forte)", True),
    ("SHRA", "aguaceiros de chuva", True),
    ("+SHRA", "aguaceiros de chuva (forte)", True),
    ("+DZ", "chuvisco (forte)", False),
    ("GS", "granizo pequeno", False),
    ("SHGS", "aguaceiros de granizo pequeno", False),
    ("RASN", "chuva e neve", False),
    ("FZDZ", "chuvisco que gela", False),
    ("TSRA", "trovoada com chuva", False),
])
def test_texto_e_nota_da_pista(eng, tok, pt, nota):
    assert eng._precip_pt(tok) == pt
    assert eng._precip_pede_nota(tok) is nota


def test_blocos_vis_guardam_a_precipitacao(eng):
    g = build_gamet("SECN I SFC VIS:N OF N4000 LCA 3000M RA S OF N3800 0800M FG")
    blocos, *_ = eng.parse_gamet(g)
    vis = sorted(((b.value, b.precip) for b in blocos if b.phenomenon == "VIS"))
    assert vis == [(800, ""), (3000, "RA")]


def test_precipitacao_fora_da_igualdade(eng):
    """O campo novo não entra na igualdade dos blocos: as garantias e os testes
    contra motores anteriores comparam blocos como até à 7.1."""
    a = eng.MetBlock("VIS", eng.FIR_POLYGON, 3000, "LCA")
    b = eng.MetBlock("VIS", eng.FIR_POLYGON, 3000, "LCA")
    b.precip = "RA"
    assert a == b and "precip" not in repr(b)


# ------------------------------------------------------------ briefing

def _regiao_de(eng, r, la, lo):
    return eng.find_region_for_point(r["regioes"], la, lo)


def test_gamet_real_180900(eng):
    r = eng.analisar_gamet(G180900, "manual")
    for reg in r["regioes"]:
        ip = eng.info_precip(reg, r["blocos"])
        assert ip and ip["codigos"] == ["DZ", "RA"] and ip["lca"] and not ip["nota_pista"]
        assert eng.precip_legivel(ip, curto=True) == "chuvisco, chuva (local)"
    linhas, _ = eng.quadro_zonas(r["regioes"], blocos=r["blocos"])
    rot = [x for x, _ in linhas]
    assert rot.index("Precipitação") == rot.index("Visibilidade") + 1
    cels = dict(linhas)["Precipitação"]
    assert all(c["nivel"] == "INFO" and c["valor"] == "chuvisco, chuva (local)" for c in cels)


def test_so_na_area_da_linha(eng):
    g = build_gamet("SECN I SFC VIS:N OF N4000 4000M RA S OF N3800 0800M FG")
    r = eng.analisar_gamet(g, "manual")
    norte = _regiao_de(eng, r, 41.80, -6.73)     # Bragança
    sul = _regiao_de(eng, r, 37.01, -7.97)       # Faro
    assert eng.info_precip(norte, r["blocos"])["texto"] == "chuva"
    assert eng.info_precip(sul, r["blocos"]) == {}
    h = _texto(eng.html_quadro(r["regioes"], blocos=r["blocos"]))
    assert "Precipitação" in h and "chuva" in h


def test_nota_da_pista_so_com_chuva_forte_ou_aguaceiros(eng):
    for txt, nota in (("4000M +RA", True), ("4000M SHRA", True), ("LCA 4000M RA", False),
                      ("4000M DZ", False), ("LCA 4000M GS", False)):
        g = build_gamet(f"SECN I SFC VIS:{txt}")
        r = eng.analisar_gamet(g, "manual")
        (reg,) = r["regioes"]
        ip = eng.info_precip(reg, r["blocos"])
        assert ip["nota_pista"] is nota, txt
        longo = eng.precip_legivel(ip)
        assert ("confirmar o estado da pista" in longo) is nota, longo
        assert "informativo, não entra na decisão" in longo


def test_parcial(eng):
    """Uma área de precipitação que cobre só parte da região: "*" no quadro e
    "só em parte da zona" no painel; um toque de menos de 2% não conta."""
    from shapely.geometry import box
    reg = {"polygon": box(-9, 38, -7, 40), "decision": "MARGINAL", "reasons": []}
    meio = eng.MetBlock("VIS", box(-9, 39, -7, 40), 3000, "LCA")
    meio.precip = "RA"
    ip = eng.info_precip(reg, [meio])
    assert ip["parcial"] and "só em parte da zona" in eng.precip_legivel(ip)
    tudo = eng.MetBlock("VIS", box(-10, 37, -6, 41), 3000, "")
    tudo.precip = "DZ"
    ip = eng.info_precip(reg, [tudo])
    assert not ip["parcial"] and not ip["lca"] and ip["texto"] == "chuvisco"
    toque = eng.MetBlock("VIS", box(-9, 38, -8.99, 40), 3000, "")
    toque.precip = "RA"
    assert eng.info_precip(reg, [toque]) == {}
    assert eng.info_precip(reg, None) == {}


def test_painel_da_zona(eng):
    g = build_gamet("SECN I SFC VIS:4000M SHRA")
    r = eng.analisar_gamet(g, "manual")
    (reg,) = r["regioes"]
    h = eng.html_zona(1, reg, 100.0, r["regioes"], blocos=r["blocos"])
    t = _texto(h)
    # 7.6.2: cartão próprio, em destaque (antes uma linha cinzenta gv-zinfo)
    assert "PRECIPITAÇÃO" in t and "Aguaceiros de chuva" in t
    assert "Pistas de terra podem estar encharcadas — confirmar o estado da pista." in t
    assert "Informativo, não entra na decisão." in t
    assert 'class="gv-zprec"' in h and 'class="gv-zprec-v"' in h


def test_html_escapado(eng):
    from shapely.geometry import box
    reg = {"polygon": box(-9, 38, -7, 40), "decision": "GO", "reasons": []}
    b = eng.MetBlock("VIS", box(-10, 37, -6, 41), 6000, "")
    b.precip = "RA"
    h = eng.html_zona(1, reg, 10.0, [reg], blocos=[b])
    assert "<script" not in h and "chuva" in h.lower()   # 7.6.2: "Chuva" no cartão


def test_sem_precipitacao_nao_ha_linha(eng):
    g = build_gamet("SECN I SFC VIS:N OF N4000 LCA 0800M FG")
    r = eng.analisar_gamet(g, "manual")
    linhas, _ = eng.quadro_zonas(r["regioes"], blocos=r["blocos"])
    assert "Precipitação" not in [x for x, _ in linhas]
    for reg in r["regioes"]:
        assert "Precipitação" not in eng.html_zona(1, reg, 50, r["regioes"], blocos=r["blocos"])


def test_airmet_com_precipitacao(eng):
    """Um AIRMET de visibilidade passa pela mesma leitura (Secção I sintética)."""
    from datetime import datetime, timedelta, timezone
    agora = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    ini, fim = agora - timedelta(hours=1), agora + timedelta(hours=3)
    g = build_gamet("SECN I SIG CLD:NIL", validity=f"{ini:%d%H}00/{fim:%d%H}00")
    airmet = (f"LPPC AIRMET 1 VALID {ini:%d%H%M}/{fim:%d%H%M} LPPT- LPPC LISBOA FIR "
              "SFC VIS 3000M RA OBS N OF N4000 STNR NC=")
    r = eng.analisar_gamet(g, "ipma", boletins=[airmet], agora=agora)
    norte = _regiao_de(eng, r, 41.80, -6.73)
    ip = eng.info_precip(norte, r["blocos"])
    assert ip and ip["texto"] == "chuva"


# ------------------------------------------------------------ decisão igual

def _sem_precip(eng, monkeypatch):
    monkeypatch.setitem(eng.__dict__, "precip_da_linha", lambda texto: "")


def _resumo(r):
    return [(g["decision"], tuple(g["reasons"]), round(g["polygon"].area, 9))
            for g in r["regioes"]]


@pytest.mark.parametrize("corpo", [
    "SECN I SFC VIS:LCA 0800-5000M DZ/RA/BR/FG SIG CLD:LCA BKN 002-004/010HFT AGL",
    "SECN I SFC VIS:N OF N4000 4000M +SHRA S OF N3800 LCA 1200M RA SIGWX:ISOL TSRA",
    "SECN I SFC VIS:LCA 4000M GS SIGWX:FZDZ",
])
def test_decisao_igual_sem_a_precipitacao(eng, monkeypatch, corpo):
    g = build_gamet(corpo)
    com = _resumo(eng.analisar_gamet(g, "manual"))
    _sem_precip(eng, monkeypatch)
    assert _resumo(eng.analisar_gamet(g, "manual")) == com


def _arquivo():
    return sorted((DADOS / "gamets").rglob("*.txt"))


@pytest.mark.skipif(not (DADOS / "gamets").exists(), reason="sem dados/")
def test_arquivo_decisoes_iguais_e_nada_perdido(eng, monkeypatch):
    """Em todo o arquivo: regiões, decisões e motivos iguais sem a
    precipitação; e toda a precipitação escrita na Secção I chega a um bloco
    (nada fica de fora em silêncio)."""
    com, perdidos = {}, []
    for p in _arquivo():
        t = p.read_text(encoding="utf-8")
        r = eng.analisar_gamet(t, "manual")
        com[p.name] = _resumo(r)
        esperado = set(_PREC_RE.findall(t.split("SECN II")[0]))
        lidos = {x for b in r["blocos"] for x in b.precip.split("/") if x}
        if esperado - lidos:
            perdidos.append((p.name, sorted(esperado - lidos)))
    assert perdidos == []
    _sem_precip(eng, monkeypatch)
    for p in _arquivo():
        assert _resumo(eng.analisar_gamet(p.read_text(encoding="utf-8"), "manual")) == com[p.name], p.name


# ------------------------------------------------------------ PDF e app

@pytest.mark.skipif(not shutil.which("pdftotext"), reason="sem pdftotext")
def test_pdf_mostra_a_precipitacao(eng, tmp_path):
    g = build_gamet("SECN I SFC VIS:4000M +RA")
    r = eng.analisar_gamet(g, "manual")
    pdf = eng.generate_pdf(r["regioes"], g, r["fz"], r["qnh"], r["validity_label"],
                           r["wind"], r["blocos"])
    f = tmp_path / "b.pdf"
    f.write_bytes(pdf)
    txt = " ".join(subprocess.run(["pdftotext", "-layout", str(f), "-"], capture_output=True,
                                  text=True).stdout.split())
    assert "Precipitação" in txt and "chuva (forte)" in txt
    assert "confirmar o estado da pista" in txt


def test_app_streamlit_mostra_a_precipitacao(app_path):
    at = _app(app_path, _gamet_em_vigor("SECN I SFC VIS:LCA 3000M RA/BR"))
    md = [m.value for m in at.markdown]
    zona = next(m for m in md if 'class="gv-zona"' in m)
    quadro = next(m for m in md if 'class="gv-quadro"' in m)
    assert "PRECIPITAÇÃO Chuva (local)" in _texto(zona)    # 7.6.2: cartão próprio
    assert "Precipitação" in _texto(quadro)


# ------------------------------------------------------------ intervalo da base
# (7.2, pedido do Duarte a 29-nov-2026) O quadro, o painel e o PDF mostram o
# intervalo de bases escrito ("200–800 ft AGL"); a decisão continua a usar a
# base mais baixa. Uma base que não decide (≥ 1000 ft AGL) aparece a cinzento.

@pytest.mark.parametrize("cld,base,fim", [
    ("BKN 002-008/010HFT AGL", 200, 800),
    ("BKN 004/010HFT AGL", 400, 400),
    ("BKN 002 - 008/010HFT AGL", 200, 800),
    ("BKN 008-002/010HFT AGL", 800, 800),
    ("OVC SFC/010HFT AGL", 0, 0),
    ("BKN 800-1500/2000FT AGL", 800, 1500),
    ("BKN 050-070/090HFT AMSL", 5000, 7000),
])
def test_fim_do_intervalo(eng, cld, base, fim):
    blocos, *_ = eng.parse_gamet(build_gamet(f"SECN I SIG CLD:{cld}"))
    (b,) = [b for b in blocos if b.phenomenon.startswith("BASE")]
    assert (b.value, b.base_max) == (base, fim)


def test_base_max_fora_da_igualdade(eng):
    a = eng.MetBlock("BASE_AGL", eng.FIR_POLYGON, 200)
    b = eng.MetBlock("BASE_AGL", eng.FIR_POLYGON, 200)
    b.base_max = 800
    assert a == b and "base_max" not in repr(b)


def _celula_base(eng, corpo, la=41.80, lo=-6.73):
    r = eng.analisar_gamet(build_gamet(corpo), "manual")
    reg = _regiao_de(eng, r, la, lo)
    linhas, _ = eng.quadro_zonas([reg], blocos=r["blocos"])
    cel = dict(linhas).get("Base das nuvens")
    return r, reg, (cel[0] if cel else None)


def test_intervalo_no_quadro_e_decisao_pela_mais_baixa(eng):
    r, reg, c = _celula_base(eng, "SECN I SIG CLD:N OF N4000 BKN 002-008/010HFT AGL")
    assert reg["decision"] == "NO-GO" and reg["base"] == 200
    assert c["valor"] == "200–800 ft AGL" and c["nivel"] == "NO-GO"
    t = _texto(eng.html_zona(1, reg, 50, r["regioes"], blocos=r["blocos"]))
    assert "Base das nuvens 200–800 ft AGL abaixo de 500 ft" in t     # 7.4


def test_sem_intervalo_fica_como_antes(eng):
    _, reg, c = _celula_base(eng, "SECN I SIG CLD:BKN 004/010HFT AGL")
    assert c["valor"] == "400 ft AGL" and reg["decision"] == "NO-GO"


def test_base_que_nao_decide_aparece_a_cinzento(eng):
    r, reg, c = _celula_base(eng, "SECN I SIG CLD:BKN 010-015/030HFT AGL")
    assert reg["decision"] == "GO" and not reg["reasons"]
    assert c["valor"] == "1000–1500 ft AGL" and c["nivel"] == "INFO"
    t = _texto(eng.html_zona(1, reg, 100, r["regioes"], blocos=r["blocos"]))
    assert "Base das nuvens 1000–1500 ft AGL — informativo, não entra na decisão" in t


def test_base_amsl_com_intervalo(eng):
    r, reg, c = _celula_base(eng, "SECN I SIG CLD:N OF N4100 BKN 050-070/090HFT AMSL")
    assert c is not None and c["valor"].startswith(f"{reg['base']}–")
    t = _texto(eng.html_zona(1, reg, 50, r["regioes"], blocos=r["blocos"]))
    assert "5000–7000 ft AMSL no GAMET, junto ao relevo" in t


@pytest.mark.skipif(not shutil.which("pdftotext"), reason="sem pdftotext")
def test_pdf_mostra_o_intervalo(eng, tmp_path):
    g = build_gamet("SECN I SIG CLD:BKN 002-008/010HFT AGL")
    r = eng.analisar_gamet(g, "manual")
    pdf = eng.generate_pdf(r["regioes"], g, r["fz"], r["qnh"], r["validity_label"],
                           r["wind"], r["blocos"])
    f = tmp_path / "b.pdf"
    f.write_bytes(pdf)
    txt = subprocess.run(["pdftotext", "-layout", str(f), "-"], capture_output=True,
                         text=True).stdout
    assert "200–800 ft AGL" in txt


@pytest.mark.skipif(not (DADOS / "gamets").exists(), reason="sem dados/")
def test_arquivo_intervalo_nunca_abaixo_da_base(eng):
    """Em todo o arquivo o fim do intervalo nunca fica abaixo da base que
    decide, e o quadro mostra a base mais baixa da região em primeiro lugar."""
    for p in _arquivo():
        r = eng.analisar_gamet(p.read_text(encoding="utf-8"), "manual")
        for b in r["blocos"]:
            if b.phenomenon in ("BASE_AGL", "BASE_AMSL"):
                assert b.base_max >= b.value, (p.name, b)
        linhas, ordem = eng.quadro_zonas(r["regioes"], blocos=r["blocos"])
        for c, i in zip(dict(linhas).get("Base das nuvens", []), ordem):
            if c:
                assert c["valor"].startswith(f"{r['regioes'][i]['base']} ft") or \
                    c["valor"].startswith(f"{r['regioes'][i]['base']}–"), (p.name, c)


# ------------------------------------------------------------ legenda (7.2.1)

def test_app_legenda_actualizada(app_path):
    """(7.2.1, pedido do Duarte a 29-nov-2026) A legenda explica a
    precipitação, o intervalo da base, os níveis dos SIGMET e o CB."""
    at = _app(app_path, _gamet_em_vigor("SECN I SFC VIS:LCA 3000M RA/BR"))
    leg = next(m.value for m in at.markdown if "Referência técnica" in m.value)
    for txt in ("Precipitação", "pistas de terra podem estar encharcadas",
                "200–800 ft AGL", "a mais baixa", "FL195", "CB ISOL → MARGINAL",
                "TCU sozinho não conta", "Resto do período", "MT ABV",
                "SFC WIND", "conta para a decisão"):
        assert txt in leg, txt
    assert "SIGMET em vigor → NO-GO\n" not in leg


def test_nicegui_le_a_mesma_legenda(app_path):
    """A NiceGUI tira a legenda do app.py por uma expressão regular: tem de
    continuar a encontrá-la, inteira."""
    src = Path(app_path).read_text(encoding="utf-8")
    m = re.search(r'st\.markdown\("""\n(### 📐 Referência técnica.*?)"""\)', src, re.S)
    assert m and "Abreviaturas" in m.group(1) and "Precipitação" in m.group(1)
