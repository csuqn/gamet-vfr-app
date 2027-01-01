"""7.8 — sinal de vida da recolha (pedido do Duarte a 1-jan-2027; W52, g.2): cada
volta com resposta do IPMA grava a hora em recolha/<origem>.json. Com um sinal
recente a faixa pode dizer "NIL"; com mais de 45 min a app avisa que parou."""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import requests

from test_v16 import RespostaFalsa, _app, _g, _gamet_valido_em
from test_v764 import AGORA, AIRMET, G250300, SIGMET, _dec, _txt

RAIZ = Path(__file__).resolve().parent.parent
PARADA = "Recolha do IPMA parada há"
FICH = "sigmets/2026/12/a.txt"
CAB = '<h1 class="sigmet-heading">SIGMET/AIRMET/GAMET</h1>'


def _h(dt):
    return f"{dt:%Y-%m-%dT%H:%MZ}"


def _sinal(em, boletins="igual", ultimo=FICH):
    return {"em": _h(em), "boletins_em": _h(em) if boletins == "igual" else boletins,
            "ultimo_boletim": ultimo}


def _min(n):
    return AGORA - timedelta(minutes=n)


# ---- estado_recolha ----
def test_estado_usa_o_sinal_mais_recente(net):
    e = net.estado_recolha([_sinal(_min(50)), _sinal(_min(5))], [FICH], AGORA)
    assert e == {"em": _min(5), "boletins_em": _min(5)}


@pytest.mark.parametrize("sinais", [[], None, [{}], [{"em": "ontem"}], [{"em": None}],
                                    [_sinal(AGORA + timedelta(hours=1))]])
def test_sem_sinal_legivel(net, sinais):
    assert net.estado_recolha(sinais, [FICH], AGORA) is None


def test_boletim_que_a_app_ainda_nao_tem(net):
    """O sinal já refere um SIGMET que não está no índice lido: vivo, mas não
    serve para dizer NIL."""
    for s in (_sinal(_min(5), ultimo="sigmets/novo.txt"), {"em": _h(_min(5)), "boletins_em": _h(_min(5))}):
        assert net.estado_recolha([s], [FICH], AGORA) == {"em": _min(5), "boletins_em": None}


@pytest.mark.parametrize("resp", [(404, ""), (200, "{"), (200, "[]"), None])
def test_fetch_sinais_nunca_rebenta(net, monkeypatch, resp):
    def get(url, **k):
        if resp is None:
            raise requests.ConnectTimeout("x")
        return RespostaFalsa(*resp)
    monkeypatch.setattr(net.requests, "get", get)
    assert net.fetch_sinais_recolha() == []


def test_dois_sinais_o_mais_antigo_nao_desmente_o_mais_recente(net):
    novo = _sinal(_min(5), ultimo="sigmets/novo.txt")
    falta = dict(_sinal(_min(5), None), falta=True)
    for s in (novo, falta):
        for par in ([s, _sinal(_min(20))], [_sinal(_min(20)), s]):
            assert net.estado_recolha(par, [FICH], AGORA) == {"em": _min(5), "boletins_em": None}
    # A página toda guardada depois da falta já serve
    antiga = dict(_sinal(_min(20), None), falta=True)
    assert net.estado_recolha([antiga, _sinal(_min(5))], [FICH], AGORA)["boletins_em"] == _min(5)


# ---- analisar_gamet ----
def _r(eng, rec, bol=(), at=None, fonte="arquivo_recurso"):
    return eng.analisar_gamet(G250300, fonte, boletins=list(bol), boletins_at=at,
                              boletins_fonte="arquivo", agora=AGORA, ipma_consultado=False,
                              recolha=rec)


def _rec(em, bol=None):
    return {"em": _min(em), "boletins_em": None if bol is None else _min(bol)}


@pytest.mark.parametrize("idade", [0, 12, 45])
def test_recente_diz_nil_com_a_hora_da_recolha(eng, idade):
    r = _r(eng, _rec(idade, idade))
    assert r["faixa_sig"] == ("NIL", "GO")
    # 7.8.2: uma só linha (pedido do Duarte: duas diziam o mesmo)
    assert [t for k, t in r["avisos"] if k == "ok"] == [
        f"✅ Sem SIGMET/AIRMET em vigor · IPMA lido há {idade} min ({_min(idade):%H:%MZ})."]
    assert PARADA not in _txt(r)


@pytest.mark.parametrize("idade, texto", [(46, "46 min"), (80, "1h20m")])
def test_parada_avisa_sempre_aberto(eng, idade, texto):
    r = _r(eng, _rec(idade, idade))
    assert r["faixa_sig"] == ("N/VERIF.", None) and "Sem SIGMET/AIRMET" not in _txt(r)
    a = [x for x in r["avisos"] if PARADA in x[1]]
    assert len(a) == 1 and texto in a[0][1] and eng.aviso_visivel(*a[0])


@pytest.mark.parametrize("bol", [None, 60])
def test_viva_mas_pagina_sem_boletins(eng, bol):
    """~45 min antes de cada emissão a página vem vazia: sem alerta e sem NIL."""
    r = _r(eng, _rec(5, bol))
    assert r["faixa_sig"] == ("N/VERIF.", None) and PARADA not in _txt(r)
    assert [t for k, t in r["avisos"] if k == "ok"] == [f"📡 IPMA lido há 5 min ({_min(5):%H:%MZ})."]


def test_a_hora_e_a_da_pagina_com_boletins(eng):
    """Página vazia há 5 min e com boletins há 30: os SIGMETs foram vistos há 30."""
    r = _r(eng, _rec(5, 30))
    assert [t for k, t in r["avisos"] if k == "ok"] == [
        f"✅ Sem SIGMET/AIRMET em vigor · IPMA lido há 30 min ({_min(30):%H:%MZ})."]


def test_com_sigmet_so_a_hora(eng):
    r = _r(eng, _rec(5, 5), [SIGMET])
    assert [t for k, t in r["avisos"] if k == "ok"] == [f"📡 IPMA lido há 5 min ({_min(5):%H:%MZ})."]


def test_sem_sinal_igual_a_7_7_1(eng):
    r = _r(eng, None)
    assert r["faixa_sig"] == ("N/VERIF.", None) and r["avisos"] == []


@pytest.mark.parametrize("fonte, at", [("arquivo_recurso", AGORA), ("ipma", AGORA), ("manual", None)])
def test_so_conta_sem_pagina_vista(eng, fonte, at):
    a, b = _r(eng, _rec(500, 500), at=at, fonte=fonte), _r(eng, None, at=at, fonte=fonte)
    assert a["avisos"] == b["avisos"] and a["faixa_sig"] == b["faixa_sig"]


@pytest.mark.parametrize("bol", [[], [SIGMET], [AIRMET]])
def test_decisoes_iguais(eng, bol):
    base = _r(eng, None, bol)
    for rec in (_rec(5, 5), _rec(5), _rec(500, 500)):
        r = _r(eng, rec, bol)
        assert _dec(r) == _dec(base)
        if SIGMET in bol:
            assert r["faixa_sig"] == ("ACTIVO", "NO-GO")


# ---- recolha ----
@pytest.fixture
def rec(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("recolher_v78", RAIZ / "scripts/recolher_gamet.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.DESTINO = tmp_path / "gamets"
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.delenv("RECOLHA_ORIGEM", raising=False)
    return m


def _volta(rec, monkeypatch, pagina, status=200):
    def get(*a, **k):
        if pagina is None:
            raise requests.ConnectTimeout("x")
        return RespostaFalsa(status, pagina)
    monkeypatch.setattr(requests, "get", get)
    rec.main()
    f = rec.DESTINO.parent / "recolha" / "casa.json"
    return json.loads(f.read_text()) if f.exists() else None


def test_grava_com_boletins(rec, monkeypatch):
    s = _volta(rec, monkeypatch, f"{CAB}<pre>{G250300}</pre><pre>{SIGMET}</pre>")
    assert s["em"] == s["boletins_em"]
    indice = json.loads((rec.DESTINO.parent / "indice.json").read_text())
    assert s["ultimo_boletim"] == indice["sigmets"][-1]["ficheiro"]


def test_pagina_sem_boletins_mantem_os_anteriores(rec, monkeypatch):
    assert _volta(rec, monkeypatch, CAB)["boletins_em"] is None
    f = rec.DESTINO.parent / "recolha" / "casa.json"
    f.write_text(json.dumps({"em": "x", "boletins_em": "ANTES", "ultimo_boletim": "U"}))
    s = _volta(rec, monkeypatch, CAB)
    assert s["em"] != "x" and (s["boletins_em"], s["ultimo_boletim"]) == ("ANTES", "U")


@pytest.mark.parametrize("pagina, status", [(None, 200), ("<html>manutenção</html>", 200), (CAB, 503)])
def test_sem_pagina_certa_nao_grava(rec, monkeypatch, pagina, status):
    assert _volta(rec, monkeypatch, pagina, status) is None


@pytest.mark.parametrize("extra", ["<pre>LPPC SIGMET texto estranho</pre>", "<pre>outra coisa</pre>",
                                   f"<pre>{SIGMET} {AIRMET}</pre>", f"<p>{SIGMET}</p>"])
def test_boletim_por_guardar_nao_da_nil(rec, monkeypatch, extra):
    s = _volta(rec, monkeypatch, f"{CAB}<pre>{G250300}</pre>{extra}")
    assert s["em"] and s["boletins_em"] is None


@pytest.mark.parametrize("extra", ["<pre>LPPC SIGMET U01 VALID 01 1200/011600 texto</pre>",
                                   f"<pre>{SIGMET} {AIRMET}</pre>"])
def test_boletim_por_guardar_apaga_o_nil_da_volta_anterior(rec, net, monkeypatch, extra):
    boa = f"{CAB}<pre>{G250300}</pre>"
    assert _volta(rec, monkeypatch, boa)["boletins_em"]
    s = _volta(rec, monkeypatch, boa + extra)
    assert s["falta"] is True and s["boletins_em"] is None
    s = _volta(rec, monkeypatch, CAB)                 # página vazia: continua a faltar
    assert s["falta"] is True and s["boletins_em"] is None
    s = _volta(rec, monkeypatch, boa)
    assert s["falta"] is False and s["boletins_em"]


def test_so_o_gamet_noutro_endereco_nao_da_nil(rec, monkeypatch):
    s = _volta(rec, monkeypatch, f"<pre>{G250300}</pre>")
    assert s["em"] and s["boletins_em"] is None


def test_falha_a_guardar_nao_grava_sinal(rec, monkeypatch):
    def rebenta(*a, **k):
        raise OSError("disco cheio")
    monkeypatch.setattr(rec, "recolher_sigmets", rebenta)
    assert _volta(rec, monkeypatch, f"{CAB}<pre>{G250300}</pre>") is None


def test_uma_origem_por_maquina(rec, monkeypatch):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    assert _volta(rec, monkeypatch, CAB) is None
    assert (rec.DESTINO.parent / "recolha" / "github.json").exists()


# ---- da recolha à app ----
@pytest.fixture
def sem_cache():
    import streamlit as st
    st.cache_data.clear()
    yield
    st.cache_data.clear()


def _rede(monkeypatch, sinal):
    agora = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    gamet, ini, fim = _gamet_valido_em(agora)
    indice = {"gamets": [_g(ini, fim, ini, "gamets/x.txt")], "sigmets": []}

    def get(url, **k):
        if url.endswith("recolha/casa.json") and sinal is not None:
            return RespostaFalsa(200, json.dumps(_sinal(agora - timedelta(minutes=sinal), ultimo=None)))
        if "/recolha/" in url:
            return RespostaFalsa(404, "")
        if "raw.githubusercontent.com" in url:
            return RespostaFalsa(200, json.dumps(indice) if url.endswith("indice.json") else gamet)
        raise requests.ConnectTimeout("sem ligação")
    monkeypatch.setattr(requests, "get", get)


@pytest.mark.parametrize("sinal, faixa, parada", [(10, "NIL", False), (90, "N/VERIF.", True),
                                                  (None, "N/VERIF.", False)])
def test_app(app_path, monkeypatch, sem_cache, sinal, faixa, parada):
    _rede(monkeypatch, sinal)
    at = _app(app_path)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    assert any(f">{faixa}<" in m.value for m in at.markdown)
    assert any(PARADA in w.value.replace("**", "") for w in at.warning) == parada


@pytest.mark.parametrize("sinal, faixa", [(10, "NIL"), (90, "N/VERIF."), (None, "N/VERIF.")])
def test_nicegui(monkeypatch, sinal, faixa):
    pytest.importorskip("nicegui")
    sys.path.insert(0, str(RAIZ / "nicegui_app"))
    import main
    _rede(monkeypatch, sinal)
    for ir in (False, True):
        d = main.obter_gamet_actual(ir)
        r = main.analisar(d["texto"], d["fonte"], d["boletins"], d["boletins_at"], d["boletins_fonte"],
                          None, None, d["arquivo"], d.get("ipma_consultado", True), d["recolha"])
        assert r["faixa_sig"][0] == faixa
        assert (PARADA in _txt(r)) == (sinal == 90)


# ---- programa de casa, com git real ----
def test_programa_de_casa(tmp_path):
    def git(pasta, *a):
        r = subprocess.run(["git", "-C", str(pasta), *a], text=True, capture_output=True)
        assert r.returncode == 0, r.stderr
        return r.stdout
    remoto, semente, casa = tmp_path / "r.git", tmp_path / "s", tmp_path / "casa"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remoto)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(semente)], check=True)
    git(semente, "config", "user.name", "x")
    git(semente, "config", "user.email", "x@x")
    (semente / "scripts").mkdir()
    shutil.copy(RAIZ / "scripts/recolha_casa.sh", semente / "scripts")
    (semente / "scripts/recolher_gamet.py").write_text(
        "import os, pathlib\n"
        "assert os.environ['RECOLHA_ORIGEM'] == 'casa'\n"
        "b = pathlib.Path(os.environ['GAMET_DIR']).parent / 'recolha'\n"
        "b.mkdir(exist_ok=True)\n"
        "f = b / 'casa.json'\n"
        "f.write_text((f.read_text() if f.exists() else '') + 'v')\n")
    (semente / ".gitignore").write_text("dados/\n")
    git(semente, "add", "-A")
    git(semente, "commit", "-qm", "codigo")
    git(semente, "push", "-q", str(remoto), "main", "main:dados")
    subprocess.run(["git", "clone", "-q", str(remoto), str(casa)], check=True)

    def volta():
        return subprocess.run(["bash", str(casa / "scripts/recolha_casa.sh")], text=True,
                              capture_output=True, env={**os.environ})
    for n in (1, 2):
        r = volta()
        assert r.returncode == 0, r.stdout + r.stderr
        assert git(remoto, "show", "dados:recolha/casa.json") == "v" * n
    # Sem conseguir enviar: fica gravado cá e segue na volta seguinte
    remoto.rename(tmp_path / "fora.git")
    assert volta().returncode == 1
    (tmp_path / "fora.git").rename(remoto)
    assert volta().returncode == 0
    assert git(remoto, "show", "dados:recolha/casa.json") == "v" * 4
    assert "recolha-gamet-casa" in git(remoto, "log", "-1", "--format=%an", "dados")
