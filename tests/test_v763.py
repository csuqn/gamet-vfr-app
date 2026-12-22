"""7.6.3 — aviso do GAMET de recurso (pedido do Duarte a 22-dez-2026). Às
17:25Z, com o site do IPMA sem responder, a app mostrava o 15–21Z do arquivo
com a frase "O IPMA ainda não publicou o novo GAMET" — que só faz sentido
quando o seguinte está para sair (≤ 2 h antes do fim do que está em vigor).
Só texto: decisões iguais."""
from datetime import datetime, timezone, timedelta

import pytest

GAMET = """LPPC GAMET VALID 221500/222100 LPPT-
LPPC LISBOA FIR BLW FL150
SECN I
SFC VIS:LCA 3000M RA/BR
SECN II
PSYS:NIL="""


def _avisos(eng, h, m, fonte="arquivo_recurso"):
    agora = datetime(2026, 12, 22, h, m, tzinfo=timezone.utc)
    return eng.analisar_gamet(GAMET, fonte, agora=agora)


def _txt(r):
    return " ".join(t for _, t in r["avisos"])


@pytest.mark.parametrize("h,m", [(15, 5), (17, 25), (18, 59)])
def test_longe_do_fim_nao_diz_que_ainda_nao_publicou(eng, h, m):
    t = _txt(_avisos(eng, h, m))
    assert "Não foi possível obter o GAMET do IPMA" in t
    assert "ainda não publicou" not in t
    assert "último GAMET arquivado, ainda em vigor" in t.replace("**", "")


@pytest.mark.parametrize("h,m", [(19, 0), (20, 10), (20, 59)])
def test_perto_do_fim_diz_que_ainda_nao_publicou(eng, h, m):
    t = _txt(_avisos(eng, h, m))
    assert "ainda não publicou o novo GAMET" in t
    assert "Não foi possível obter" not in t


def test_so_no_recurso_e_decisoes_iguais(eng):
    a = _avisos(eng, 17, 25)
    b = _avisos(eng, 17, 25, fonte="ipma")
    assert "GAMET do IPMA" not in _txt(b) and "ainda não publicou" not in _txt(b)
    assert [x["decision"] for x in a["regioes"]] == [x["decision"] for x in b["regioes"]]


def test_titulo_e_etiqueta(eng):
    (av,) = [x for x in _avisos(eng, 17, 25)["avisos"] if "Não foi possível obter" in x[1]]
    assert av[0] == "aviso"
    assert eng.titulo_aviso(av[1]) == "Não foi possível obter o GAMET do IPMA"
    assert eng.etiqueta_aviso(*av) == "verificar"
