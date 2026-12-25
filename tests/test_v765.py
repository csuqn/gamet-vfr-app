"""7.6.5 — abrir com o arquivo (pedido do Duarte a 25-dez-2026): com o IPMA sem
responder, a app esperava 10 s por cada um dos 7 endereços antes de mostrar o
último GAMET recolhido. Agora só vai ao IPMA se o arquivo não tiver um GAMET em
vigor, ou com "Recarregar do IPMA"."""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import requests

from test_v16 import RespostaFalsa, _app, _g, _gamet_valido_em, _sig
from test_v764 import AGORA, FRASE, G250300, SIGMET

RECURSO = "último GAMET arquivado, ainda em vigor"


def _rede(monkeypatch, ipma=None, arquivo=True, sigmets=()):
    """ipma: página (texto) ou None = sem ligação. Devolve (gamet, pedidos ao IPMA)."""
    agora = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    gamet, ini, fim = _gamet_valido_em(agora)
    indice = {"gamets": [_g(ini, fim, ini, "gamets/x.txt")] if arquivo else [],
              "sigmets": [{"texto": s, "recolhido": f"{agora:%Y-%m-%dT%H:%MZ}"} for s in sigmets]}
    pedidos = []

    def get(url, **kw):
        if "raw.githubusercontent.com" in url:
            return RespostaFalsa(200, json.dumps(indice) if url.endswith("indice.json") else gamet)
        pedidos.append(url)
        if ipma is None:
            raise requests.ConnectTimeout("sem ligação")
        return RespostaFalsa(200, ipma.replace("@GAMET@", gamet))

    monkeypatch.setattr(requests, "get", get)
    return gamet, pedidos


def _abrir(app_path):
    at = _app(app_path)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def _recarregar(at):
    [b for b in at.button if "Recarregar do IPMA" in b.label][0].click().run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def _avisos(at):
    return " ".join(w.value for w in at.warning).replace("**", "")


def test_abre_sem_ir_ao_ipma(app_path, monkeypatch):
    gamet, pedidos = _rede(monkeypatch)
    at = _abrir(app_path)
    assert pedidos == []
    assert at.session_state["_active_gamet_text"] == gamet
    t = _avisos(at)
    assert t == ""                                # sem alertas
    assert any("N/VERIF." in m.value for m in at.markdown)


def test_botao_vai_ao_ipma(app_path, monkeypatch):
    _, pedidos = _rede(monkeypatch, "<pre>@GAMET@</pre>")
    at = _recarregar(_abrir(app_path))
    assert len(pedidos) == 1 and at.session_state["gamet_fonte"] == "ipma"
    assert _avisos(at) == ""
    assert any("Sem SIGMET/AIRMET" in c.value for c in at.caption)


def test_botao_sem_ligacao_desiste_logo_e_mantem_o_arquivo(app_path, monkeypatch):
    gamet, pedidos = _rede(monkeypatch)
    at = _recarregar(_abrir(app_path))
    assert len(pedidos) == 1                      # e não os 7 endereços
    assert at.session_state["_active_gamet_text"] == gamet
    t = _avisos(at)
    assert RECURSO in t and FRASE not in t        # pediu o IPMA e ele falhou
    assert any("N/VERIF." in m.value for m in at.markdown)


def test_sem_gamet_no_arquivo_vai_ao_ipma(app_path, monkeypatch):
    _, pedidos = _rede(monkeypatch, "<pre>@GAMET@</pre>", arquivo=False)
    at = _abrir(app_path)
    assert pedidos and at.session_state["gamet_fonte"] == "ipma"


def test_nem_arquivo_nem_ipma_falha_em_voz_alta(app_path, monkeypatch):
    _, pedidos = _rede(monkeypatch, arquivo=False)
    at = _abrir(app_path)
    assert len(pedidos) == 1 and "gamet_loaded" not in at.session_state
    erros = " ".join(e.value for e in at.error)
    assert "Não foi possível obter o GAMET" in erros and "Arquivo:" in erros


def test_sigmet_do_arquivo_conta_ao_abrir(app_path, monkeypatch):
    agora = datetime.now(timezone.utc)
    _rede(monkeypatch, sigmets=[_sig(5, agora - timedelta(hours=1), agora + timedelta(hours=2))])
    at = _abrir(app_path)
    assert "SIGMET 5" in " ".join(e.value for e in at.error)
    assert any("ACTIVO" in m.value for m in at.markdown)


def test_airmet_do_arquivo_conta_ao_abrir(app_path, monkeypatch):
    agora = datetime.now(timezone.utc)
    air = (f"LPPC AIRMET 1 VALID {agora - timedelta(hours=1):%d%H%M}/"
           f"{agora + timedelta(hours=2):%d%H%M} LPPT- LPPC LISBOA FIR SFC VIS 0800M FG "
           "OBS ENTIRE FIR STNR NC=")
    _rede(monkeypatch, sigmets=[air])
    at = _abrir(app_path)
    assert "1 AIRMET" in _avisos(at) and any("AIRMET 1" in m.value for m in at.markdown)


@pytest.mark.parametrize("desistir, n", [(True, 1), (False, 7)])
def test_desistir_cedo_so_quando_pedido(net, monkeypatch, desistir, n):
    pedidos = []

    def get(url, **kw):
        pedidos.append(url)
        raise requests.ConnectTimeout("x")
    monkeypatch.setattr(net.requests, "get", get)
    ok, msg = net.fetch_gamet_ipma(desistir_cedo=desistir)
    assert not ok and len(pedidos) == n and "ConnectTimeout" in msg


def test_so_muda_o_aviso_do_recurso(eng):
    for bol in ([], [SIGMET]):
        a, b = (eng.analisar_gamet(G250300, "arquivo_recurso", boletins=bol, agora=AGORA,
                                   ipma_consultado=c) for c in (False, True))
        assert [(g["decision"], g["polygon"].wkt, g["reasons"]) for g in a["regioes"]] == \
               [(g["decision"], g["polygon"].wkt, g["reasons"]) for g in b["regioes"]]
        assert a["faixa_sig"] == b["faixa_sig"]
        assert a["avisos"] == [x for x in b["avisos"] if RECURSO not in x[1].replace("**", "")]


def _ng():
    pytest.importorskip("nicegui")
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "nicegui_app"))
    import main
    return main


def test_nicegui_abre_com_o_arquivo(monkeypatch):
    ng = _ng()
    gamet, pedidos = _rede(monkeypatch, "<pre>@GAMET@</pre>")
    d = ng.obter_gamet_actual()
    assert pedidos == [] and d["texto"] == gamet and d["ipma_consultado"] is False
    r = ng.analisar(d["texto"], d["fonte"], d["boletins"], d["boletins_at"],
                    d["boletins_fonte"], None, None, d["arquivo"], d["ipma_consultado"])
    assert r["faixa_sig"][0] == "N/VERIF." and r["avisos"] == []
    assert ng.obter_gamet_actual(True)["fonte"] == "ipma" and len(pedidos) == 1


def test_nicegui_sem_arquivo_vai_ao_ipma(monkeypatch):
    ng = _ng()
    _, pedidos = _rede(monkeypatch, "<pre>@GAMET@</pre>", arquivo=False)
    assert ng.obter_gamet_actual()["fonte"] == "ipma" and pedidos
