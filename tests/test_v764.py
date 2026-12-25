"""7.6.4 — GAMET do arquivo sem se ter visto a página do IPMA (decisão do Duarte
a 25-dez-2026). Com o IPMA inacessível a app dizia "SIGMET NIL" e "Sem SIGMET/
AIRMET … verificado às …", só com o arquivo, que pode estar parado. Agora diz
"N/VERIF." com um aviso sempre aberto. Decisões iguais."""
import json
from datetime import datetime, timedelta, timezone

import pytest

from test_v16 import RespostaFalsa, _app, _g, _gamet_valido_em, _sig

# GAMET real de 25-dez-2026 (recolha em casa, GitHub sem ligação ao IPMA)
G250300 = ("LPPC GAMET VALID 250300/250900 LPPT- LPPC LISBOA FIR/MAINLAND AREA BLW FL150 "
           "SECN I SFC VIS:N OF N4000 AND E OF W00800 LCA 0100-5000M FG/BR SIG CLD:N OF "
           "N4000 AND E OF W00800 LCA BKN 001-006/010HFT AGL TURB:S OF N4000 LCA MOD/SEV "
           "SFC/FL050 SIGMET APPLICABLE:AT TIME OF ISSUE NIL SECN II PSYS:06 N4200 W00730 "
           "H 1035HPA STNR NC MNM QNH:1027HPA=")
AGORA = datetime(2026, 12, 25, 6, 0, tzinfo=timezone.utc)
SIGMET = ("LPPC SIGMET U01 VALID 250500/250900 LPPT- LPPC LISBOA FIR SEV TURB FCST "
          "N OF N4000 SFC/FL100 STNR NC=")
SIGMET_FIM = SIGMET.replace("250500/250900", "250100/250500")
AIRMET = ("LPPC AIRMET 1 VALID 250500/250900 LPPT- LPPC LISBOA FIR SFC VIS 0800M FG "
          "OBS N OF N4100 STNR NC=")
FRASE = "SIGMET/AIRMET não verificados no IPMA"


def _r(eng, bol, at=None, fonte="arquivo_recurso"):
    return eng.analisar_gamet(G250300, fonte, boletins=bol, boletins_at=at,
                              boletins_fonte="arquivo", agora=AGORA)


def _txt(r):
    return " ".join(t for _, t in r["avisos"])


def _dec(r):
    return [(g["decision"], g["polygon"].wkt, g["reasons"]) for g in r["regioes"]]


@pytest.mark.parametrize("bol", [[], [SIGMET_FIM]])
def test_sem_pagina_nunca_nil(eng, bol):
    r = _r(eng, bol)
    assert r["faixa_sig"] == ("N/VERIF.", None)
    assert "Sem SIGMET/AIRMET" not in _txt(r) and "verificado às" not in _txt(r)
    (av,) = [a for a in r["avisos"] if FRASE in a[1]]
    assert av[0] == "aviso" and eng.aviso_visivel(*av)
    assert eng.titulo_aviso(av[1]) == FRASE and eng.etiqueta_aviso(*av) == "verificar"
    assert not any(t == "ok" for t, _ in r["avisos"])
    assert _dec(r) == _dec(_r(eng, bol, AGORA))


@pytest.mark.parametrize("fonte", ["arquivo_recurso", "ipma"])
def test_com_pagina_igual(eng, fonte):
    r = _r(eng, [], AGORA, fonte)
    assert r["faixa_sig"] == ("NIL", "GO")
    assert "Sem SIGMET/AIRMET" in _txt(r) and FRASE not in _txt(r)


def test_sigmet_do_arquivo_conta_na_mesma(eng):
    a, b = _r(eng, [SIGMET]), _r(eng, [SIGMET], AGORA)
    assert a["faixa_sig"] == b["faixa_sig"] == ("ACTIVO", "NO-GO")
    assert _dec(a) == _dec(b) and a["avisos"] == b["avisos"]


def test_so_airmet_no_arquivo(eng):
    a, b = _r(eng, [AIRMET]), _r(eng, [AIRMET], AGORA)
    assert a["airmets"] and _dec(a) == _dec(b)
    assert a["faixa_sig"] == ("N/VERIF.", None) and FRASE in _txt(a)
    assert "1 AIRMET em vigor" in _txt(a)


def _rede(monkeypatch, pagina):
    """IPMA com `pagina` (None = sem ligação); arquivo com um GAMET em vigor."""
    import requests
    agora = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    gamet, ini, fim = _gamet_valido_em(agora)
    indice = {"gamets": [_g(ini, fim, ini, "gamets/2026/10/x.txt")], "sigmets": []}

    def falso_get(url, **kw):
        if url.endswith("indice.json"):
            return RespostaFalsa(200, json.dumps(indice))
        if url.endswith("x.txt"):
            return RespostaFalsa(200, gamet)
        if pagina is None:
            raise requests.ConnectTimeout("sem ligação")
        return RespostaFalsa(200, pagina)

    monkeypatch.setattr(requests, "get", falso_get)
    return agora


@pytest.mark.parametrize("pagina", [None, "<html>sem nada</html>"])
def test_app_sem_pagina(app_path, monkeypatch, pagina):
    _rede(monkeypatch, pagina)
    at = _app(app_path)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.session_state["gamet_fonte"] == "arquivo_recurso"
    assert any("N/VERIF." in m.value for m in at.markdown)
    assert not any("Sem SIGMET/AIRMET" in c.value for c in at.caption)
    assert any(FRASE in w.value for w in at.warning)
    assert not any(FRASE in e.label for e in at.expander)      # sempre aberto


def test_app_pagina_com_boletim_expirado_e_vista(app_path, monkeypatch):
    agora = datetime.now(timezone.utc)
    _rede(monkeypatch, "<pre>" + _sig(5, agora - timedelta(hours=5),
                                      agora - timedelta(hours=2)) + "</pre>")
    at = _app(app_path)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert any("Sem SIGMET/AIRMET" in c.value for c in at.caption)
    assert not any(FRASE in w.value for w in at.warning)


@pytest.mark.parametrize("com_pagina", [False, True])
def test_nicegui_diz_se_viu_a_pagina(monkeypatch, com_pagina):
    pytest.importorskip("nicegui")
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "nicegui_app"))
    import main
    agora = datetime.now(timezone.utc)
    _rede(monkeypatch, "<pre>" + _sig(5, agora - timedelta(hours=5), agora - timedelta(hours=2))
          + "</pre>" if com_pagina else None)
    d = main.obter_gamet_actual()
    assert d["fonte"] == "arquivo_recurso"
    assert (d["boletins_at"] is not None) == com_pagina
