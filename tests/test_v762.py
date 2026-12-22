"""7.6.2 — precipitação em destaque no painel da zona (pedido do Duarte a
22-dez-2026; só apresentação). Cartão próprio: o que cai em destaque, a nota
das pistas de terra (só +RA/SHRA), "só em parte da zona" e "informativo, não
entra na decisão". Decisões iguais."""
import re
from conftest import build_gamet


def _t(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))


def _painel(eng, linha):
    r = eng.analisar_gamet(build_gamet(f"SECN I SFC VIS:{linha}"), "manual")
    (reg,) = r["regioes"]
    return r, reg, eng.html_zona(1, reg, 100.0, r["regioes"], blocos=r["blocos"])


def test_cartao_com_local_e_sem_nota(eng):
    r, reg, h = _painel(eng, "LCA 0800-5000M DZ/RA/BR")
    assert h.count('class="gv-zprec"') == 1
    v = re.search(r'class="gv-zprec-v">([^<]*)<', h).group(1)
    assert v == "Chuvisco, chuva (local)"
    assert "gv-zprec-n" not in h
    assert "Informativo, não entra na decisão." in _t(h)
    assert "Precipitação:" not in _t(h)          # já não é a linha cinzenta


def test_nota_da_pista_so_com_chuva_forte_ou_aguaceiros(eng):
    for txt, nota in (("4000M +RA", True), ("4000M SHRA", True), ("4000M RA", False),
                      ("LCA 4000M DZ", False), ("LCA 4000M GS", False)):
        _, _, h = _painel(eng, txt)
        assert ("gv-zprec-n" in h) is nota, txt
        assert ("confirmar o estado da pista" in h) is nota, txt


def test_sem_precipitacao_sem_cartao(eng):
    _, _, h = _painel(eng, "LCA 0800-5000M BR/FG")
    assert "gv-zprec" not in h


def test_parcial(eng):
    from shapely.geometry import box
    reg = {"polygon": box(-9, 38, -7, 40), "decision": "GO", "reasons": []}
    b = eng.MetBlock("VIS", box(-9, 38, -8, 40), 4000, "")
    b.precip = "RA"
    h = eng.html_precip(eng.info_precip(reg, [b]))
    assert "Só em parte da zona · Informativo, não entra na decisão." in _t(h)


def test_escapado_e_vazio(eng):
    assert eng.html_precip({}) == ""
    ip = {"texto": "<b>chuva</b>", "lca": False, "parcial": False, "nota_pista": False}
    assert "<b>chuva" not in eng.html_precip(ip)


def test_decisoes_iguais(eng):
    for linha in ("LCA 0800-5000M DZ/RA/BR", "4000M SHRA", "1200M +RA"):
        r, reg, h = _painel(eng, linha)
        r2 = eng.analisar_gamet(build_gamet(f"SECN I SFC VIS:{linha.split()[0]} "
                                            f"{linha.split()[1]}"), "manual")
        assert [x["decision"] for x in r["regioes"]] == [x["decision"] for x in r2["regioes"]]
