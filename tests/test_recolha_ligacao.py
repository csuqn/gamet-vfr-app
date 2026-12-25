"""Recolha: sem ligação ao IPMA → código 3 e o ciclo passa a outra máquina."""
import importlib.util
import os
import subprocess
from pathlib import Path

import pytest
import requests

RAIZ = Path(__file__).resolve().parent.parent


@pytest.fixture
def rec(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location(
        "recolher_gamet_t", RAIZ / "scripts" / "recolher_gamet.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.DESTINO = tmp_path / "gamets"
    return m


class _R:
    def __init__(self, status, text):
        self.status_code, self.text = status, text


def _timeout(*a, **k):
    raise requests.ConnectTimeout("x")


def test_sem_ligacao_da_codigo_3_e_regista(rec, monkeypatch):
    monkeypatch.setattr(requests, "get", _timeout)
    assert rec.main() == 3
    assert "ConnectTimeout" in (rec.DESTINO / "falhas.log").read_text(encoding="utf-8")


@pytest.mark.parametrize("resp", [_R(200, "<html>sem boletins</html>"), _R(404, "")])
def test_ipma_respondeu_da_codigo_0(rec, monkeypatch, resp):
    monkeypatch.setattr(requests, "get", lambda *a, **k: resp)
    assert rec.main() == 0


def test_basta_um_endereco_responder(rec, monkeypatch):
    def get(url, **k):
        if "gamet.php" in url:
            return _R(404, "")
        return _timeout()
    monkeypatch.setattr(requests, "get", get)
    assert rec.main() == 0


def _ciclo(tmp_path, codigos):
    """Corre o ciclo do workflow com comandos simulados; devolve nº de voltas."""
    yaml = pytest.importorskip("yaml")
    wf = yaml.safe_load((RAIZ / ".github/workflows/recolha-gamet.yml").read_text(encoding="utf-8"))
    passo = next(p for p in wf["jobs"]["recolher"]["steps"] if p.get("name") == "Recolher em ciclo")
    (tmp_path / "dados").mkdir()
    (tmp_path / "codigos").write_text("\n".join(map(str, codigos)) + "\n")
    pre = '''
git() { return 0; }
sleep() { return 0; }
date() { if [ "$1" = "+%s" ]; then wc -l < voltas; else echo x; fi; }
python() { echo v >> voltas; return "$(sed -n "$(wc -l < voltas)p" codigos)"; }
: > voltas
'''
    # 1 volta simulada = 1 s; a duração acaba quando os códigos acabam
    corpo = passo["run"].replace("DURACAO_MIN * 60", str(len(codigos)))
    r = subprocess.run(["bash", "-e", "-c", pre + corpo], cwd=tmp_path, text=True,
                       capture_output=True, env={**os.environ, "DURACAO_MIN": "1", "INTERVALO_S": "0"})
    assert r.returncode == 0, r.stderr
    return len((tmp_path / "voltas").read_text().split())


@pytest.mark.parametrize("codigos, voltas", [
    ([3, 3, 0, 0, 0], 2),       # máquina sem ligação: pára à 2.ª
    ([0, 3, 0, 3, 0], 5),       # falhas isoladas: continua
    ([0, 1, 1, 1, 0], 5),       # outro erro não conta
    ([0, 0, 3, 3, 0, 0], 4),    # começa a meio
])
def test_ciclo_do_workflow(tmp_path, codigos, voltas):
    assert _ciclo(tmp_path, codigos) == voltas


def _git(pasta, *args):
    r = subprocess.run(["git", "-C", str(pasta), *args], text=True, capture_output=True)
    assert r.returncode == 0, r.stderr
    return r.stdout


def _duas_recolhas(tmp_path, momento, voltas=3):
    """O ciclo real, com git real, enquanto outra máquina grava o mesmo GAMET.

    `momento`: "antes" (já lá está quando a volta 2 começa) ou "durante" (é
    gravado entre a recolha da volta 2 e o push dela). Na volta 3 há um GAMET
    novo, que tem de chegar ao ramo. Devolve os ficheiros e o índice do ramo.
    """
    yaml = pytest.importorskip("yaml")
    wf = yaml.safe_load((RAIZ / ".github/workflows/recolha-gamet.yml").read_text(encoding="utf-8"))
    passo = next(p for p in wf["jobs"]["recolher"]["steps"] if p.get("name") == "Recolher em ciclo")
    remoto = tmp_path / "remoto.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "dados", str(remoto)], check=True)
    casa = tmp_path / "casa"
    subprocess.run(["git", "clone", "-q", str(remoto), str(casa)], check=True, capture_output=True)
    _git(casa, "config", "user.name", "casa")
    _git(casa, "config", "user.email", "casa@x")
    _git(casa, "checkout", "-q", "-B", "dados")
    (casa / "indice.json").write_text("a\n")
    (casa / "a.txt").write_text("a\n")
    _git(casa, "add", "-A")
    _git(casa, "commit", "-qm", "inicio")
    _git(casa, "push", "-q", "-u", "origin", "dados")
    subprocess.run(["git", "clone", "-q", str(remoto), str(tmp_path / "dados")], check=True)
    (tmp_path / "recolher.sh").write_text("""
n=$(wc -l < voltas)
outra() { ( cd casa; echo G1 > casa_G1.txt; printf 'a\\ncasa_G1\\n' > indice.json
            git add -A; git commit -qm casa; git push -q ); }
[ "$n" = 1 ] && [ "$MOMENTO" = antes ] && outra
if [ "$n" = 1 ]; then exit 0; fi
g=G1; [ "$n" -ge 3 ] && g=G2
cd dados
grep -lqx $g ./*.txt || { echo $g > gh_$g.txt; ls ./*.txt > indice.json; }
cd ..
[ "$n" = 2 ] && [ "$MOMENTO" = durante ] && outra
exit 0
""")
    pre = """
sleep() { return 0; }
date() { if [ "$1" = "+%s" ]; then wc -l < voltas; else echo x; fi; }
python() { echo v >> voltas; bash recolher.sh; }
: > voltas
"""
    corpo = passo["run"].replace("DURACAO_MIN * 60", str(voltas))
    r = subprocess.run(["bash", "-e", "-c", pre + corpo], cwd=tmp_path, text=True, capture_output=True,
                       env={**os.environ, "DURACAO_MIN": "1", "INTERVALO_S": "0", "MOMENTO": momento})
    assert r.returncode == 0, r.stderr
    return (set(_git(remoto, "ls-tree", "--name-only", "dados").split()),
            _git(remoto, "show", "dados:indice.json"))


@pytest.mark.parametrize("momento", ["antes", "durante"])
def test_duas_recolhas_nao_encravam_nem_repetem(tmp_path, momento):
    ficheiros, indice = _duas_recolhas(tmp_path, momento)
    assert ficheiros == {"a.txt", "indice.json", "casa_G1.txt", "gh_G2.txt"}
    assert "casa_G1" in indice and "gh_G2" in indice
