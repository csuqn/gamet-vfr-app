"""7.8 — TURB/ICE/MTW sem intensidade escrita contam como severos (decisão do
Duarte a 1-jan-2027). GAMET real 211500/212100 de 21-dez-2026."""
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

from conftest import build_gamet

G211500 = ("LPPC GAMET VALID 211500/212100 LPPT- LPPC LISBOA FIR/MAINLAND AREA BLW FL150 SECN I "
           "SFC VIS:N OF N4000 LCA 2000-5000M BR/RA SIG CLD:N OF N4000 LCA BKN 004-008/012HFT AGL "
           "ICE:N OF N4000 LAN LCA MOD/SEV ABV FL070 TURB:18/21 N OF N4000 LAN AND COT LCA SFC/FL100 "
           "MTW:N OF N3930 MOD ABV FL040 SIGMET APPLICABLE: AT TIME OF ISSUE NIL SECN II")
NOTA = "(intensidade não escrita)"
GRAV = {"GO": 0, "GO COND.": 1, "MARGINAL": 2, "NO-GO": 3}
T = datetime(2026, 12, 21, 16, 0, tzinfo=timezone.utc)


def _bl(eng, g):
    return [b for b in eng.parse_gamet(g)[0] if b.phenomenon in ("TURB", "ICE", "MTW")]


def _pontos(eng, r, regioes="regioes"):
    return {n: eng.find_region_for_point(r[regioes], la, lo)["decision"]
            for n, (la, lo) in eng.AERODROMES.items()}


def _sem_regra(eng, monkeypatch):
    monkeypatch.setattr(eng, "_camada_sem_intensidade", lambda c: "")


def test_gamet_real_211500(eng, monkeypatch):
    b, = [b for b in _bl(eng, G211500) if b.phenomenon == "TURB"]
    assert (b.value, b.layer, b.window, b.surface, b.qualifier) == (
        "SEV", f"SFC/FL100 {NOTA}", "18–21Z", "COT/LAN", "LCA")
    r = eng.analisar_gamet(G211500, agora=T)
    a = [md for _, md in r["avisos"] if "Intensidade não escrita" in md]
    assert len(a) == 1 and "TURB: 18/21 N OF N4000 LAN AND COT LCA SFC/FL100" in a[0]
    assert not any("Campo não interpretado" in md for _, md in r["avisos"])
    assert eng.etiqueta_aviso("aviso", a[0]) == "conta para a decisão"
    novo = _pontos(eng, r)
    _sem_regra(eng, monkeypatch)
    assert novo == _pontos(eng, eng.analisar_gamet(G211500, agora=T))   # já era NO-GO


@pytest.mark.parametrize("campo", ["TURB", "ICE", "MTW"])
@pytest.mark.parametrize("nivel", ["SFC/FL100", "ABV FL120", "FL100/FL150", "FL050/090", "FL080",
                                   "BLW FL050", "SFC/XXX", "SFC/050", "SFC/FL050 INTSF",
                                   "SFC/FL050 MOV E 20KT", "SFC/FL050 STNR NC"])
def test_sozinha_da_no_go_so_na_area(eng, campo, nivel):
    r = eng.analisar_gamet(build_gamet(f"SECN I {campo}:N OF N4000 LCA {nivel}"), agora=T)
    p = _pontos(eng, r)
    for n, (la, _) in eng.AERODROMES.items():
        assert p[n] == ("NO-GO" if la > 40 else "GO"), n
    reg = eng.find_region_for_point(r["regioes"], 41.3, -7.7)
    m, = reg["reasons"]
    assert m.startswith(f"{campo} SEV ") and NOTA in m
    c = eng.classificar_motivo(m)
    assert (c["linha"], c["nivel"]) == (campo, "NO-GO") and NOTA in c["valor"]


@pytest.mark.parametrize("txt, valores", [
    ("TURB:N OF N4000 LCA MOD SFC/FL050", ["MOD"]),
    ("ICE:N OF N4000 LCA MOD/SEV ABV FL100", ["SEV"]),
    ("TURB:N OF N4000 MOD\nSFC/FL050", ["MOD"]),            # linha partida ao colar
    ("TURB:N OF N4000 LCA\nMOD SFC/FL050", ["MOD"]),
    ("TURB:NIL", []),
    ("TURB:N OF N4000 LAN", []),                            # sem nível: só o aviso de sempre
    ("TURB:N OF N4000 XYZ SFC/FL050", []),                  # palavra por ler
    ("ICE:N OF N4000 M0D FL050/090", []),
    ("TURB:N OF N4300 SFC/FL050", []),                      # fora da FIR
])
def test_formas_que_nao_mudam(eng, monkeypatch, txt, valores):
    g = build_gamet("SECN I " + txt)
    novo = [(b.value, b.layer) for b in _bl(eng, g)]
    assert [v for v, _ in novo] == valores and not any(NOTA in l for _, l in novo)
    av = eng.analisar_gamet(g, agora=T)["avisos"]
    _sem_regra(eng, monkeypatch)
    assert novo == [(b.value, b.layer) for b in _bl(eng, g)]
    assert av == eng.analisar_gamet(g, agora=T)["avisos"]


def test_cada_subentrada_por_si(eng):
    g = build_gamet("SECN I TURB:09/11 N OF N4000 SFC/FL050 13/15 S OF N3800 MOD SFC/FL060")
    assert [(b.value, b.window) for b in _bl(eng, g)] == [("SEV", "09–11Z"), ("MOD", "13–15Z")]


@pytest.mark.parametrize("txt, esperado", [
    ("TURB:MAR SFC/FL050 LAN SFC/FL100", [("SEV", "MAR"), ("SEV", "LAN")]),
    ("TURB:18/21 MAR AND COT SFC/FL050 LAN SFC/FL100", [("SEV", "COT/MAR"), ("SEV", "LAN")]),
    ("TURB:MAR SFC/FL050\nLAN SFC/FL100", [("SEV", "MAR"), ("SEV", "LAN")]),
    ("ICE:N OF N4000 MAR ABV FL050 LAN ABV FL070", [("SEV", "MAR"), ("SEV", "LAN")]),
    # Com um valor escrito na linha, cada parte leva também a área que a 4.7.5 dava
    # à linha inteira (garantia da 4.7.6): mais severo, nunca menos
    ("TURB:MAR MOD SFC/FL050 LAN SFC/FL100", [("MOD", "LAN/MAR"), ("SEV", "LAN/MAR")]),
    ("TURB:MAR SFC/FL050 LAN MOD SFC/FL100", [("SEV", "LAN/MAR"), ("MOD", "LAN/MAR")]),
    ("TURB:MOD LAN SFC/FL050", [("MOD", "")]),          # a intensidade está escrita
])
def test_cada_parte_com_superficie_propria(eng, txt, esperado):
    g = build_gamet("SECN I " + txt)
    assert [(b.value, b.surface) for b in _bl(eng, g)] == esperado
    avisos = [md for _, md in eng.analisar_gamet(g, agora=T)["avisos"] if "Intensidade não escrita" in md]
    assert len(avisos) == sum(v == "SEV" for v, _ in esperado)


@pytest.mark.parametrize("txt", ["TURB:MAR SFC/FL050 LAN XYZ SFC/FL100",
                                 "ICE:N OF N4000 MAR ABV FL050 LAN M0D ABV FL070"])
def test_parte_por_ler_continua_a_avisar(eng, txt):
    g = build_gamet("SECN I " + txt)
    assert len(eng.campos_nao_interpretados(g)) == 1 and len(eng.linhas_sem_intensidade(g)) == 1
    r = eng.analisar_gamet(g, agora=T)
    assert r["areas_nao_lidas"] and any("Campo não interpretado" in md for _, md in r["avisos"])


@pytest.mark.parametrize("txt", [
    "TURB:15/17 LAN M0D SFC/FL100 MAR SFC/FL050",                    # por ler no início
    "TURB:15/17 MAR SFC/FL050 LAN M0D SFC/FL100",                    # no fim
    "TURB:15/17 MAR SFC/FL050 LAN M0D SFC/FL100 COT SFC/FL050",      # no meio
    "TURB:15/17 LAN M0D SFC/FL100 16/17 SFC/FL050",                  # cortada por janela
    "MTW:LAN XYZ SFC/FL050 MAR SFC/FL100",
])
def test_parte_por_ler_em_qualquer_posicao(eng, monkeypatch, txt):
    """(revisor do PR #97) O texto por ler mantém o aviso e a protecção da 7.5:
    o resto do período não fica mais brando do que na 7.7.1."""
    g = build_gamet("SECN I SFC VIS:15/17 0800M FG " + txt, validity="211500/212100")
    agora = datetime(2026, 12, 21, 18, 30, tzinfo=timezone.utc)

    def ver():
        r = eng.analisar_gamet(g, agora=agora)
        p = {n: eng.resto_par(r, ponto=xy) for n, xy in eng.AERODROMES.items()}
        return r, {n: GRAV[x[1]] if x else None for n, x in p.items()}, _pontos(eng, r)
    r, resto, _ = ver()
    assert any("Campo não interpretado" in md for _, md in r["avisos"]) and r["areas_nao_lidas"]
    _sem_regra(eng, monkeypatch)
    _, antes, dec = ver()
    for n in resto:
        a = antes[n] if antes[n] is not None else GRAV[dec[n]]
        assert resto[n] is None or resto[n] >= a, n


def test_airmet_fica_como_estava(eng):
    for corpo in ("TURB FCST N OF N4000 SFC/FL050", "MTW FCST N OF N4000 ABV FL050"):
        la = eng.ler_airmet(f"LPPC AIRMET 1 VALID 211500/211900 LPPT- LPPC LISBOA FIR {corpo} STNR NC=")
        assert [b.phenomenon for b in la["blocos"]] == ["AIRMET"] and not la["lido"]


def test_nunca_mais_permissivo(eng, monkeypatch):
    rnd = random.Random(78)
    areas = ["", "N OF N4000 ", "S OF N3900 LAN ", "N OF N4000 AND E OF W00800 ", "BTN N3800 AND N3930 ",
             "MAR AND COT "]
    ints = ["", "", "MOD ", "SEV ", "MOD/SEV ", "XYZ "]
    nivs = ["SFC/FL050", "ABV FL100", "FL050/090", "FL120/FL150"]
    textos = []
    for _ in range(40):
        campos = []
        for c in ("TURB", "ICE", "MTW"):
            subs = [rnd.choice(["", "09/11 ", "13/15 "]) + rnd.choice(areas) + rnd.choice(["", "LCA "])
                    + rnd.choice(ints) + rnd.choice(nivs) for _ in range(rnd.choice([1, 2]))]
            campos.append(f"{c}:" + " ".join(subs))
        textos.append(build_gamet("SECN I " + " ".join(campos)))
    novos = [_pontos(eng, eng.analisar_gamet(t, agora=T)) for t in textos]
    mudou = 0
    _sem_regra(eng, monkeypatch)
    for t, n in zip(textos, novos):
        v = _pontos(eng, eng.analisar_gamet(t, agora=T))
        assert all(GRAV[n[k]] >= GRAV[v[k]] for k in v), t
        mudou += n != v
    assert mudou


def test_script_assinala(eng):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
    import analisar
    al = analisar.analisar(eng, G211500)["alertas"]
    assert [a for a in al if "Sem intensidade escrita" in a] and not any("Campo sem" in a for a in al)
