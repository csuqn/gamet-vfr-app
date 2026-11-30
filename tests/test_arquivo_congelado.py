"""
Arquivo congelado numa data (pedido do Duarte a 30-nov-2026; recomendação do
relatório semanal W48). Os testes do arquivo lêem uma cópia de `dados/` só com
os ficheiros recolhidos até `conftest.ARQUIVO_CONGELADO_ATE`: os conjuntos
fixos deixam de falhar com cada GAMET novo (3–4 PRs de manutenção por semana).
Os GAMETs mais recentes ficam com o relatório diário e com a comparação de
versões do revisor, que usam o arquivo real.
"""
import json
import re

import pytest

import conftest


@pytest.mark.parametrize("nome,dentro", [
    ("20261130T2043Z_302100-010300_4dcf0fed2a.txt", True),
    ("20261201T0240Z_010300-010900_aaaa.txt", False),
    ("20261130T2359Z_x.txt", True),
    ("20261201T0000Z_x.txt", False),
    ("20260321T1500Z_211500-212100_historico.txt", True),
    ("sem_carimbo.txt", True),
])
def test_dentro_do_corte(nome, dentro, monkeypatch):
    monkeypatch.setattr(conftest, "ARQUIVO_CONGELADO_ATE", "20261130T2359Z")
    assert conftest._dentro_do_corte(nome) is dentro


def test_copia_so_ate_ao_corte(tmp_path, monkeypatch):
    monkeypatch.setattr(conftest, "ARQUIVO_CONGELADO_ATE", "20261130T2359Z")
    real = tmp_path / "dados"
    for rel in ("gamets/2026/11/20261130T2043Z_a.txt", "gamets/2026/12/20261201T0240Z_b.txt",
                "gamets/20260321T1500Z_historico.txt",
                "sigmets/2026/11/20261129T1922Z_SIGMETU01_c.txt",
                "sigmets/2026/12/20261201T1000Z_SIGMETU01_d.txt"):
        f = real / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(rel, encoding="utf-8")
    (real / "relatorios").mkdir()
    (real / "relatorios" / "2026-12-01.md").write_text("x", encoding="utf-8")
    indice = {"gamets": [{"ficheiro": "gamets/2026/11/20261130T2043Z_a.txt"},
                         {"ficheiro": "gamets/2026/12/20261201T0240Z_b.txt"}],
              "sigmets": [{"ficheiro": "sigmets/2026/11/20261129T1922Z_SIGMETU01_c.txt"},
                          {"ficheiro": "sigmets/2026/12/20261201T1000Z_SIGMETU01_d.txt"}]}
    (real / "indice.json").write_text(json.dumps(indice), encoding="utf-8")
    copia = conftest._arquivo_congelado(real)
    assert copia != real
    nomes = sorted(str(p.relative_to(copia)) for p in copia.rglob("*") if p.is_file())
    assert nomes == ["gamets/2026/11/20261130T2043Z_a.txt", "gamets/20260321T1500Z_historico.txt",
                     "indice.json", "sigmets/2026/11/20261129T1922Z_SIGMETU01_c.txt"]
    ind = json.loads((copia / "indice.json").read_text(encoding="utf-8"))
    assert [e["ficheiro"] for e in ind["gamets"]] == ["gamets/2026/11/20261130T2043Z_a.txt"]
    assert [e["ficheiro"] for e in ind["sigmets"]] == ["sigmets/2026/11/20261129T1922Z_SIGMETU01_c.txt"]
    # o arquivo real fica intacto
    assert (real / "gamets/2026/12/20261201T0240Z_b.txt").exists()


def test_sem_arquivo_fica_o_caminho_real(tmp_path):
    assert conftest._arquivo_congelado(tmp_path / "nao_existe") == tmp_path / "nao_existe"


@pytest.mark.skipif(not (conftest.DADOS_TESTES / "gamets").exists(), reason="sem dados/")
def test_testes_leem_a_copia_congelada():
    """Nenhum ficheiro do arquivo que os testes lêem passa do corte, e todos
    os do arquivo real até ao corte estão lá."""
    assert conftest.DADOS_TESTES != conftest._DADOS_REAIS
    carimbo = re.compile(r"(\d{8}T\d{4}Z)")
    for pasta in ("gamets", "sigmets"):
        copia = {p.relative_to(conftest.DADOS_TESTES) for p in
                 (conftest.DADOS_TESTES / pasta).rglob("*") if p.is_file()}
        reais = {p.relative_to(conftest._DADOS_REAIS) for p in
                 (conftest._DADOS_REAIS / pasta).rglob("*") if p.is_file()
                 and conftest._dentro_do_corte(p)}
        assert copia == reais
        for p in copia:
            m = carimbo.search(p.name)
            assert m is None or m.group(1) <= conftest.ARQUIVO_CONGELADO_ATE, p
