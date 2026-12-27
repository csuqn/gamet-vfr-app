"""7.7 — aviso "Possível gralha no boletim do IPMA" (pedido do Duarte a
27-dez-2026): as palavras da Secção I que a app não conhece aparecem no briefing.
Só aviso: a leitura e as decisões não mudam."""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

import conftest
from conftest import build_gamet

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import analisar  # noqa: E402

TITULO = "Possível gralha no boletim do IPMA"
DADOS = conftest.DADOS_TESTES

# GAMET real 270300/270900 de 27-dez-2026 (Secção I e campo SIGMET completos)
G270300 = (
    "LPPC GAMET VALID 270300/270900 LPPT- LPPC LISBOA FIR/MAINLAND AREA BLW FL150 SECN I "
    "SFC VIS:N OF N4030 AND E OF W00800 LCA 0100-5000M FG/BR SIG CLD:N OF N4030 AND E OF "
    "W00800 LCA BKN 001-004/010HFT AGL TURB:S OF N4100T LCA MOD/SEV SFC/FL060 SIGMET "
    "APPLICABLE:AT TIME OF ISSUE NIL SECN II PSYS:06 NIL CLD:N OF N4030 AND E OF W00800 SCT "
    "SC/CU 012-015/025HFT AGL N OF N3800 AND W OF W00800 SCT/BKN SC/CU 012-025/03HFT AGL "
    "FZLVL: 11900FT AMSL MNM QNH:1027HPA=")
AGORA = datetime(2026, 12, 27, 6, tzinfo=timezone.utc)


def _avisos(r):
    return [md for t, md in r["avisos"] if TITULO in md and t == "aviso"]


def _dec(eng, r):
    return {n: (eng.find_region_for_point(r["regioes"], la, lo) or {}).get("decision")
            for n, (la, lo) in eng.AERODROMES.items()}


def _pal(eng, corpo):
    return eng.palavras_desconhecidas(build_gamet("SECN I " + corpo))


def test_gamet_real_270300(eng):
    r = eng.analisar_gamet(G270300, "manual", agora=AGORA)
    (av,) = _avisos(r)
    assert "`N4100T`" in av and "Confirma no texto original" in av
    assert "03HFT" not in av                       # Secção II não conta
    assert eng.titulo_aviso(av) == TITULO
    assert eng.etiqueta_aviso("aviso", av) == "verificar"
    assert eng.aviso_visivel("aviso", av)          # sempre aberto
    # A leitura é a do texto certo: só muda o aviso
    certo = eng.analisar_gamet(G270300.replace("N4100T", "N4100"), "manual", agora=AGORA)
    assert not _avisos(certo)
    assert _dec(eng, r) == _dec(eng, certo)
    assert list(_dec(eng, r).values()).count("NO-GO") == 47
    assert conftest.avisos_sem_gralha_77(r["avisos"]) == certo["avisos"]


@pytest.mark.parametrize("corpo, palavras", [
    ("TURB:N OF N4000 LCA MOD/SEV SCF/FL060", ["SCF/FL060"]),           # 162100 real
    ("SIG CLD:N OF N3900 ISOL TCU/CB 020-035/XXXHFT AGLL", ["AGLL"]),   # 201500 real
    ("SFC VIS:N OF N3830 LCA 1200-5000M DR/BR/RA", ["DR/BR/RA"]),       # 062100 real
    ("SFC VIS:N OF N3800 LCA 0300-5000 FG/BR", ["0300-5000"]),          # 152100 real
    ("SFC VIS:LCA 5000 RA", ["5000"]),                                  # 161500 real
    ("ICE:18/21 N OF N2300 LCA MOD ABV FL130", ["N2300"]),              # 231500 real
    ("SFC VIS:9/11 S OF N4000 LCA 0800M FG", ["9/11"]),                 # 060900 real
    ("TURB:LCA MOD/SPV SFC/FL060", ["MOD/SPV"]),
    ("SFC VIS:25/31 LCA 0800M FG", ["25/31"]),
    ("TURB:S OF N8300 MOD SFC/FL060 TURB:S OF N8300 SVE", ["N8300", "SVE"]),
    ("SIG CLD:BTN N3860 AND N4000 BKN 008/012HFT AGL", ["N3860"]),
])
def test_palavras_desconhecidas(eng, corpo, palavras):
    assert _pal(eng, corpo) == palavras
    (av,) = _avisos(eng.analisar_gamet(build_gamet("SECN I " + corpo), "manual"))
    assert all(f"`{p}`" in av for p in palavras)


@pytest.mark.parametrize("corpo", [
    "HAZARDOUS WX NIL", "SFC VIS:NIL SIG CLD:NIL",
    "SFC VIS:LCA 1,5KM BR", "SFC VIS:1200M,5KM BR", "SFC VIS:0800M BR, 5KM", "SFC VIS:1.5KM BR",
    "SFC VIS:LCA 0800-5000M +RA/SHRA/BR", "SFC VIS:LCA 0800 M FG", "SFC WSPD:35 KT",
    "SFC WIND:N OF N3900 AND W OF W00935 150/30KT", "SFC WSPD:250/35G45KT",
    "SIG CLD:N OF N4000 AND E OF W0800 BKN 002-008/010HFT AGL ISOL/EMBD TCU/CB 020/XXXHFT AGL",
    "SIG CLD:LCA BKN001-BKN003/008HFT AGL", "SIG CLD:BKN 008/010HTF AGL",
    "SIG CLD:BKN 050-090/100-130HFT AMSL", "SIG CLD:BKN 3000 FT AGL",
    "TURB:LCA MOD/SEV SFC/XXX", "ICE:LCA MOD FL050/090", "ICE:MOD/SEV ABV FL100/FL120",
    "TURB:ENTIRE FIR MOD SFC/FL060 MOV NE 15KT INTSF", "MT OBSC:NW OF LINE N3800 W01000 - N4000 W00630",
    "SIGWX:17/21 MAR AND COT ISOL/EMBD TS", "TURB:WI 30NM OF N3900 W00800 MOD SFC/050HFT",
    "SFC VIS:LAN LCA 3000-5000M BR/RA/DZ MT ABV 035HFT AMSL 0200-5000M SN",
    "ICE:N OF LINE N3600 W01000 - N4200 W00600 MOD ABV FL090", "SFC VIS:21/24 LCA 0800M FG",
])
def test_formas_conhecidas_sem_aviso(eng, corpo):
    assert _pal(eng, corpo) == []
    assert not _avisos(eng.analisar_gamet(build_gamet("SECN I " + corpo), "manual"))


@pytest.mark.parametrize("corpo, outro", [
    ("SIG CLD:N OF N39300 LCA BKN 002-004/012HFT AGL", "algarismos a mais"),
    ("SIG CLD:S OF N3390 LCA BKN 002-004/012HFT AGL", "minutos impossíveis"),
    ("SFC VIS:LCA 3000M RA SFC WINDS:S OF N3800 35KT", "Campo desconhecido"),
])
def test_nao_repete_os_outros_avisos(eng, corpo, outro):
    r = eng.analisar_gamet(build_gamet("SECN I " + corpo), "manual")
    assert any(outro in md for _, md in r["avisos"])
    assert not _avisos(r)


def test_lista_cortada_e_escape(eng):
    r = eng.analisar_gamet(build_gamet("SECN I TURB:MOD SFC/FL060 QA QB QC QD QE QF Q`G"), "manual")
    (av,) = _avisos(r)
    assert "`QE` e mais 2" in av and "QF" not in av
    assert eng.palavras_desconhecidas("texto sem secções") == []


def test_decisao_igual_com_palavra_ilegivel(eng):
    """"MOD/SPV": a app continua a ler só MOD — o aviso é o que há de novo."""
    r = eng.analisar_gamet(build_gamet("SECN I TURB:LCA MOD/SPV SFC/FL060"), "manual")
    assert set(_dec(eng, r).values()) == {"GO"} and _avisos(r)


# Conjunto fixo dos GAMETs do arquivo congelado (até 30-nov-2026) com aviso
ARQUIVO = {
    "160900-161500": ["5000"], "161500-162100": ["5000"],
    "060300-060900": ["2000-5000"], "060900-061500": ["2000-5000"],
    "062100-070300": ["DR/BR/RA"], "150300-150900": ["N3030"], "151500-152100": ["0800-5000"],
    "152100-160300": ["0300-5000"], "160300-160900": ["0200-5000"],
    "162100-170300": ["SCF/FL060"], "170300-170900": ["SCF/FL060"],
    "170900-171500": ["SCF/FL060"], "201500-202100": ["AGLL"], "231500-232100": ["N2300"],
}


def test_arquivo_conjunto_fixo(eng):
    fich = sorted((DADOS / "gamets").rglob("*.txt")) if DADOS.exists() else []
    if not fich:
        pytest.skip("sem dados/")
    com = {}
    for f in fich:
        ps = eng.palavras_desconhecidas(f.read_text(encoding="utf-8"))
        if ps:
            com[f.name.split("_")[1]] = ps
    assert com == ARQUIVO, json.dumps(com)


def test_script_usa_o_mesmo_vocabulario(eng):
    r = analisar.analisar(eng, G270300)
    assert r["alertas"] == ["Palavras desconhecidas: N4100T"]


def test_streamlit_aviso_sempre_aberto(app_path):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(app_path), default_timeout=120)
    at.session_state["gamet_loaded"] = G270300
    at.session_state["_active_gamet_text"] = G270300
    at.run()
    assert not at.exception
    assert len([w for w in at.warning if TITULO in w.value]) == 1
    assert not [e for e in at.expander if TITULO in e.label]     # não vai para "A ter em conta"
