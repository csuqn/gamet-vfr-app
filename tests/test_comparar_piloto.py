"""
scripts/comparar_piloto.py — comparação ponto a ponto app × piloto
(relatório W46, recomendação g.4).

O script lê a tabela do agente `piloto` e a decisão da app (só o texto do
GAMET, modo manual) e lista os pontos em que diferem. Verifica-se:
- que as diferenças saem no sentido certo (app mais permissiva / mais
  severa) e que a decisão da app é a do briefing (`analisar_gamet` manual);
- que uma tabela incompleta ou ilegível falha em voz alta (código 2) — os
  lapsos de contagem dos pilotos da W46 eram assim;
- as formas de escrever o ponto e a decisão que um piloto usa.

Fim do período (pedido do Duarte a 14-dez-2026, recomendação g.4 do W50): a
tabela do piloto tem uma coluna "Fim do período" e o script compara-a com o
que a app mostra às (fim − 1 min) — o «Resto do período» no ponto se for
menos severo, senão a principal. Verifica-se com um GAMET sintético cujas
decisões se calculam à mão pela geometria (janela que acaba antes da última
hora não conta; a que acaba a fim − 1 h conta), com o GAMET real 120900 (a
7.4.3 concorda com um piloto que dá NO-GO no NE no fim do período; o motor da
7.4.2 teria aparecido como "app MAIS PERMISSIVA") e no arquivo. **Mudança de
comportamento:** uma tabela sem a coluna sai com código 2 (resposta
incompleta, para a tarefa diária relançar o piloto); por isso as tabelas dos
testes anteriores passam a ter a coluna, e `test_sem_coluna_fim` verifica o 2.
"""
import conftest
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import comparar_piloto as cp  # noqa: E402
from test_v49 import G141500  # noqa: E402  (GAMET real 141500/142100)
from test_v743 import G120900, REF742, _na_area_ne  # noqa: E402  (GAMET real 120900/121500)

DADOS = conftest.DADOS_TESTES
NOME_G = "20261114T1449Z_141500-142100_0b0ae4c2af.txt"
AGORA = cp._agora_do_ficheiro(NOME_G)


@pytest.fixture(scope="module")
def app(eng):
    """Decisão da app por ponto, calculada à parte pelo briefing."""
    r = eng.analisar_gamet(G141500, "manual", agora=AGORA)
    return {n: eng.find_region_for_point(r["regioes"], la, lo)["decision"]
            for n, (la, lo) in eng.AERODROMES.items()}


def _fim_app(eng, texto, agora):
    """Decisão da app no fim do período, calculada aqui à parte: às (fim −
    1 min), o resto do período no ponto se for menos severo, senão a principal."""
    fim = eng.analisar_gamet(texto, "manual", agora=agora)["fim"]
    r = eng.analisar_gamet(texto, "manual", agora=fim - timedelta(minutes=1))
    out = {}
    for n, (la, lo) in eng.AERODROMES.items():
        d = eng.find_region_for_point(r["regioes"], la, lo)["decision"]
        rp = eng.resto_par(r, ponto=(la, lo))
        out[n] = rp[1] if rp and cp.GRAVIDADE[rp[1]] < cp.GRAVIDADE[d] else d
    return out


@pytest.fixture(scope="module")
def app_fim(eng):
    return _fim_app(eng, G141500, AGORA)


@pytest.fixture
def gamet(tmp_path):
    f = tmp_path / NOME_G
    f.write_text(G141500, encoding="utf-8")
    return f


def _tabela(decs, forma=lambda n: n, dec=lambda d: d, fim=None, col_fim="Fim do período"):
    """Tabela do piloto. `fim`: decisões no fim do período (por omissão as
    principais: no GAMET 141500 são iguais — `test_141500_fim_igual`);
    `col_fim=None`: sem a coluna."""
    fim = decs if fim is None else fim
    if col_fim is None:
        linhas = ["GAMET: 141500/142100", "", "| Aeródromo | Decisão | Motivo |", "|---|---|---|"]
        linhas += [f"| {forma(n)} | {dec(d)} | motivo de {n} |" for n, d in decs.items()]
    else:
        linhas = ["GAMET: 141500/142100", "",
                  f"| Aeródromo | Decisão | {col_fim} | Motivo |", "|---|---|---|---|"]
        linhas += [f"| {forma(n)} | {dec(d)} | {dec(fim[n])} | motivo de {n} |"
                   for n, d in decs.items()]
    return "\n".join(linhas) + "\n\nDúvidas: nenhuma\n"


def _correr(gamet, tmp_path, texto, capsys):
    p = tmp_path / "piloto.md"
    p.write_text(texto, encoding="utf-8")
    codigo = cp.main([str(gamet), str(p)])
    return codigo, capsys.readouterr().out


def _codigo(n):
    return n.rsplit("(", 1)[1].rstrip(")")


def test_app_e_o_briefing_manual(eng, app):
    d = cp.decisoes_app(eng, G141500, AGORA)
    assert {n: v[0] for n, v in d.items()} == app
    # GAMET real 141500 (6.0.1): 14 NO-GO, o resto MARGINAL (CB em toda a FIR)
    assert sum(v == "NO-GO" for v in app.values()) == 14
    assert set(app.values()) == {"NO-GO", "MARGINAL"}


def test_141500_fim_igual(app, app_fim):
    """No GAMET 141500 a decisão no fim do período é a principal (o CB colado
    ao BKN 002 conta todo o período; o 18/21 acaba no fim)."""
    assert app_fim == app


def test_concordam(gamet, tmp_path, capsys, app):
    c, out = _correr(gamet, tmp_path, _tabela(app), capsys)
    assert c == 0
    assert "**Concordam: 52/52**" in out
    assert "**Concordam no fim do período: 52/52**" in out
    assert "às 14/20:59Z" in out
    assert "MAIS PERMISSIVA do que o piloto: 0" in out
    assert "mais severa do que o piloto: 0" in out
    assert "problemas" not in out


def test_diferencas_nos_dois_sentidos(gamet, tmp_path, capsys, app):
    piloto = dict(app)
    marg = [n for n, d in app.items() if d == "MARGINAL"]
    nogo = [n for n, d in app.items() if d == "NO-GO"]
    piloto[marg[0]] = "NO-GO"   # a app é mais permissiva
    piloto[marg[1]] = "GO"      # a app é mais severa
    piloto[nogo[0]] = "MARGINAL"  # a app é mais severa
    c, out = _correr(gamet, tmp_path, _tabela(piloto, fim=app), capsys)
    assert c == 1
    assert "**Concordam: 49/52**" in out
    # (fim do período) a secção própria vem depois; aqui só a principal
    principal, fim = out.split("### Fim do período")
    assert "**Concordam no fim do período: 52/52**" in fim
    perm, sev = principal.split("### App mais severa")
    assert "MAIS PERMISSIVA do que o piloto: 1" in perm
    assert f"| {marg[0]} | MARGINAL | NO-GO | motivo de {marg[0]} |" in perm
    assert marg[1] not in perm and nogo[0] not in perm
    assert "do que o piloto: 2" in sev
    assert f"| {marg[1]} | MARGINAL | GO |" in sev
    assert f"| {nogo[0]} | NO-GO | MARGINAL |" in sev
    # os motivos da app vão para o comparador
    assert "CB ISOL" in perm


def test_funcao_comparar_independente(app):
    piloto = {n: ("GO", "") for n in app}
    perm, sev = cp.comparar({n: (d, []) for n, d in app.items()}, piloto)
    assert perm == [] and len(sev) == 52


@pytest.mark.parametrize("forma", [
    lambda n: n,                              # "Lisboa (LPPT)"
    _codigo,                                  # "LPPT"
    lambda n: f"**{_codigo(n)}**",            # negrito
    lambda n: f"`{_codigo(n)}` — {n.rsplit(' (', 1)[0]}",
    lambda n: n.rsplit(" (", 1)[0],           # só o nome
    lambda n: cp._sem_acentos(n.rsplit(" (", 1)[0]).upper(),  # sem acentos, maiúsculas
], ids=["nome-app", "codigo", "negrito", "codigo-e-nome", "so-nome", "sem-acentos"])
def test_formas_do_ponto(gamet, tmp_path, capsys, app, forma):
    c, out = _correr(gamet, tmp_path, _tabela(app, forma=forma), capsys)
    assert c == 0, out
    assert "**Concordam: 52/52**" in out


@pytest.mark.parametrize("dec,esperada", [
    ("**NO-GO**", "NO-GO"), ("NO GO", "NO-GO"), ("No-Go", "NO-GO"), ("NO–GO", "NO-GO"),
    ("NOGO", "NO-GO"), ("marginal", "MARGINAL"), ("MARGINAL (LCA)", "MARGINAL"),
    ("GO", "GO"), ("✅ GO", "GO"),
    ("GO / MARGINAL", None), ("MARGINAL→NO-GO", None), ("", None), ("?", None),
    ("GOOD", None),
])
def test_ler_decisao(dec, esperada):
    assert cp.ler_decisao(dec) == esperada


def test_duas_tabelas_e_texto_a_volta(gamet, tmp_path, capsys, app):
    icao = {n: d for n, d in app.items() if not _codigo(n)[2:].isdigit()}
    ul = {n: d for n, d in app.items() if _codigo(n)[2:].isdigit()}
    texto = ("Fenómenos:\n- SIG CLD | N OF N4000 | BKN 008\n\n" + _tabela(icao)
             + "\nPistas de ultraleves:\n\n" + _tabela(ul, forma=_codigo))
    c, out = _correr(gamet, tmp_path, texto, capsys)
    assert c == 0, out
    assert "**Concordam: 52/52**" in out


def test_pontos_em_falta(gamet, tmp_path, capsys, app):
    parcial = dict(list(app.items())[:-3])
    c, out = _correr(gamet, tmp_path, _tabela(parcial), capsys)
    assert c == 2
    assert "3 ponto(s) em falta" in out
    for n in list(app)[-3:]:
        assert n in out
    assert "**Concordam: 49/49**" in out
    assert "não a dês por boa" in out


def test_ponto_repetido_desconhecido_e_decisao_ilegivel(gamet, tmp_path, capsys, app):
    nomes = list(app)
    tab = _tabela(app).split("\n\nDúvidas")[0]
    tab += f"\n| {_codigo(nomes[0])} | {app[nomes[0]]} | outra vez |"
    outra = "GO" if app[nomes[1]] != "GO" else "NO-GO"
    tab += f"\n| {_codigo(nomes[1])} | {outra} | outra decisão |"
    tab += "\n| LPXX Inventado | GO | — |"
    tab = tab.replace(f"| {nomes[2]} | {app[nomes[2]]} |", f"| {nomes[2]} | GO / MARGINAL |")
    c, out = _correr(gamet, tmp_path, tab, capsys)
    assert c == 2
    assert f"{nomes[0]} repetido (já na linha" in out
    assert f"{nomes[1]} repetido com outra decisão ({app[nomes[1]]}" in out
    assert "ponto desconhecido → `LPXX Inventado`" in out
    assert f"decisão ilegível para {nomes[2]}" in out
    assert "1 ponto(s) em falta" in out  # o da decisão ilegível


def test_sem_tabela(gamet, tmp_path, capsys):
    c, out = _correr(gamet, tmp_path, "Todos GO.\n", capsys)
    assert c == 2
    assert "nenhuma tabela" in out


def test_stdin_e_varios_pares(gamet, tmp_path, capsys, app, monkeypatch):
    import io
    p_ok = tmp_path / "ok.md"
    p_ok.write_text(_tabela(app), encoding="utf-8")
    monkeypatch.setattr(sys, "stdin", io.StringIO(_tabela(dict(list(app.items())[:10]))))
    c = cp.main([str(gamet), str(p_ok), str(gamet), "-"])
    out = capsys.readouterr().out
    assert c == 2  # o pior dos pares
    assert "(2 GAMET(s))" in out
    assert out.count("**Concordam: 52/52**") == 1
    assert "× stdin" in out and "42 ponto(s) em falta" in out


def test_gamet_ilegivel_no_disco(tmp_path, capsys):
    c = cp.main([str(tmp_path / "nao_existe.txt"), str(tmp_path / "nem_este.md")])
    assert c == 2
    assert "❌ FileNotFoundError" in capsys.readouterr().out


@pytest.mark.skipif(not (DADOS / "gamets").exists(), reason="sem dados/")
def test_arquivo_tabela_da_app_concorda(eng, tmp_path, capsys):
    """Nos 10 GAMETs mais recentes do arquivo, a tabela feita com a decisão
    da app concorda nos 52 pontos, nas duas colunas (o script lê a app como o
    briefing)."""
    fich = sorted((DADOS / "gamets").rglob("*.txt"))[-10:]
    for g in fich:
        texto = g.read_text(encoding="utf-8").strip()
        agora = cp._agora_do_ficheiro(g)
        r = eng.analisar_gamet(texto, "manual", agora=agora)
        decs = {n: eng.find_region_for_point(r["regioes"], la, lo)["decision"]
                for n, (la, lo) in eng.AERODROMES.items()}
        p = tmp_path / "p.md"
        p.write_text(_tabela(decs, forma=_codigo, fim=_fim_app(eng, texto, agora)),
                     encoding="utf-8")
        assert cp.main([str(g), str(p)]) == 0, g.name
        out = capsys.readouterr().out
        assert "**Concordam: 52/52**" in out
        assert "**Concordam no fim do período: 52/52**" in out


# ------------------------------------------------------------ fim do período

def test_sem_coluna_fim(gamet, tmp_path, capsys, app):
    """Mudança de comportamento (14-dez-2026): sem a coluna «Fim do período»
    a principal continua a ser comparada, mas a resposta está incompleta →
    código 2, para a tarefa diária relançar o piloto."""
    c, out = _correr(gamet, tmp_path, _tabela(app, col_fim=None), capsys)
    assert c == 2
    assert "**Concordam: 52/52**" in out
    assert "Sem coluna «Fim do período»: não comparada" in out
    assert "Concordam no fim do período" not in out
    # sem a coluna e com uma diferença na principal: continua a listá-la
    piloto = dict(app)
    n0 = next(n for n, d in app.items() if d == "MARGINAL")
    piloto[n0] = "NO-GO"
    c, out = _correr(gamet, tmp_path, _tabela(piloto, col_fim=None), capsys)
    assert c == 2
    assert "MAIS PERMISSIVA do que o piloto: 1" in out


@pytest.mark.parametrize("col", ["Fim do período", "Fim", "Resto", "Resto do período",
                                 "Decisão no fim do período", "**Fim do periodo**",
                                 "Última hora"])
def test_nomes_da_coluna_fim(gamet, tmp_path, capsys, app, col):
    c, out = _correr(gamet, tmp_path, _tabela(app, col_fim=col), capsys)
    assert c == 0, out
    assert "**Concordam no fim do período: 52/52**" in out


def test_coluna_fim_antes_da_decisao(gamet, tmp_path, capsys, app):
    """A coluna principal é "Decisão", mesmo se o fim do período vem antes."""
    piloto_fim = {n: "GO" for n in app}
    linhas = ["| Aeródromo | Fim do período | Decisão | Motivo |", "|---|---|---|---|"]
    linhas += [f"| {n} | GO | {d} | m |" for n, d in app.items()]
    c, out = _correr(gamet, tmp_path, "\n".join(linhas) + "\n", capsys)
    assert c == 1
    assert "**Concordam: 52/52**" in out
    assert "**Concordam no fim do período: 0/52**" in out
    assert piloto_fim  # todos GO no fim: a app é mais severa em todos
    assert "#### App mais severa do que o piloto: 52" in out


def test_coluna_fim_ilegivel_ou_vazia(gamet, tmp_path, capsys, app):
    nomes = list(app)
    fim = dict(app)
    fim[nomes[0]] = "GO / MARGINAL"
    fim[nomes[1]] = ""
    c, out = _correr(gamet, tmp_path, _tabela(app, fim=fim), capsys)
    assert c == 2
    assert f"decisão do fim do período ilegível para {nomes[0]}" in out
    assert f"decisão do fim do período ilegível para {nomes[1]}" in out
    assert "**Concordam: 52/52**" in out           # a principal lê-se
    assert "**Concordam no fim do período: 50/50**" in out


def test_duas_tabelas_uma_sem_coluna_fim(gamet, tmp_path, capsys, app):
    icao = {n: d for n, d in app.items() if not _codigo(n)[2:].isdigit()}
    ul = {n: d for n, d in app.items() if _codigo(n)[2:].isdigit()}
    texto = _tabela(icao) + "\n" + _tabela(ul, forma=_codigo, col_fim=None)
    c, out = _correr(gamet, tmp_path, texto, capsys)
    assert c == 2
    assert "1 tabela(s) sem a coluna" in out
    assert f"{len(ul)} ponto(s) sem decisão no fim do período" in out


# GAMET sintético 120900/121500: quatro janelas, decisões calculáveis à mão.
#  - 09/12 N OF N4100 VIS 0800M FG     → acaba antes da última hora: NÃO conta no fim
#  - 09/13 S OF N3730 BKN 002          → acaba às 13Z (< 14Z): NÃO conta
#  - 12/14 BTN N3900 AND N4000 BKN 003 → acaba às 14Z = fim − 1 h: CONTA
#  - 11/15 BTN N3800 AND N3900 VIS 0900M FG → até ao fim: CONTA
G_SINT = conftest.build_gamet(
    "SECN I SFC VIS:09/12 N OF N4100 0800M FG 11/15 N OF N3800 AND S OF N3900 0900M FG "
    "SIG CLD:09/13 S OF N3730 BKN 002/010HFT AGL 12/14 N OF N3900 AND S OF N4000 "
    "BKN 003/010HFT AGL", validity="120900/121500")
NOME_SINT = "20261212T0845Z_120900-121500_sintetico.txt"


def _esperado_sint(la, lo):
    """(principal, fim do período), pela geometria e pelas regras — sem a app."""
    em = [la > 41.0, la < 37.5, 39.0 < la < 40.0, 38.0 < la < 39.0]
    conta_no_fim = [False, False, True, True]
    principal = "NO-GO" if any(em) else "GO"
    fim = "NO-GO" if any(e and c for e, c in zip(em, conta_no_fim)) else "GO"
    return principal, fim


def _perto_de_fronteira(la):
    return any(abs(la - x) < 0.02 for x in (41.0, 37.5, 39.0, 40.0, 38.0))


@pytest.fixture
def gamet_sint(tmp_path):
    f = tmp_path / NOME_SINT
    f.write_text(G_SINT, encoding="utf-8")
    return f


@pytest.fixture(scope="module")
def esperado_sint(eng):
    esp = {n: _esperado_sint(la, lo) for n, (la, lo) in eng.AERODROMES.items()
           if not _perto_de_fronteira(la)}
    # o GAMET separa as duas colunas em pontos dos dois lados
    assert {(p, f) for p, f in esp.values()} >= {("NO-GO", "NO-GO"), ("NO-GO", "GO"), ("GO", "GO")}
    return esp


def test_sintetico_app_como_calculado_a_mao(eng, esperado_sint):
    agora = cp._agora_do_ficheiro(NOME_SINT)
    app = cp.decisoes_app(eng, G_SINT, agora)
    quando, fim = cp.decisoes_app_fim(eng, G_SINT, agora)
    assert quando == datetime(2026, 12, 12, 14, 59, tzinfo=timezone.utc)
    for n, (p, f) in esperado_sint.items():
        assert (app[n][0], fim[n][0]) == (p, f), n
    assert fim == {n: (d, fim[n][1]) for n, d in _fim_app(eng, G_SINT, agora).items()}


def _tabela_sint(eng, esperado, mudar_fim=None):
    linhas = ["| Aeródromo | Decisão | Fim do período | Motivo |", "|---|---|---|---|"]
    agora = cp._agora_do_ficheiro(NOME_SINT)
    app = cp.decisoes_app(eng, G_SINT, agora)
    _, fim = cp.decisoes_app_fim(eng, G_SINT, agora)
    for n in eng.AERODROMES:
        p, f = esperado.get(n, (app[n][0], fim[n][0]))  # fronteira: o da app
        if mudar_fim:
            f = mudar_fim(n, f)
        linhas.append(f"| {n} | {p} | {f} | m |")
    return "\n".join(linhas) + "\n"


def test_sintetico_piloto_certo(eng, gamet_sint, tmp_path, capsys, esperado_sint):
    c, out = _correr(gamet_sint, tmp_path, _tabela_sint(eng, esperado_sint), capsys)
    assert c == 0, out
    assert "**Concordam: 52/52**" in out
    assert "**Concordam no fim do período: 52/52**" in out
    assert "às 12/14:59Z" in out


def test_sintetico_piloto_conta_janela_terminada(eng, gamet_sint, tmp_path, capsys,
                                                  esperado_sint):
    """O piloto conta no fim a VIS 09/12 (a N de N4100): a app dá GO, o piloto
    NO-GO → "app MAIS PERMISSIVA" na secção do fim do período, não na principal."""
    norte = {n for n, (la, _) in eng.AERODROMES.items() if la > 41.0 and n in esperado_sint}
    assert norte
    tab = _tabela_sint(eng, esperado_sint,
                       mudar_fim=lambda n, f: "NO-GO" if n in norte else f)
    c, out = _correr(gamet_sint, tmp_path, tab, capsys)
    assert c == 1
    principal, fim = out.split("### Fim do período")
    assert "**Concordam: 52/52**" in principal
    assert f"#### ⚠️ App MAIS PERMISSIVA do que o piloto: {len(norte)}" in fim
    assert "#### App mais severa do que o piloto: 0" in fim
    for n in norte:
        assert f"| {n} | GO | NO-GO |" in fim


def test_sintetico_piloto_ignora_janela_da_ultima_hora(eng, gamet_sint, tmp_path, capsys,
                                                        esperado_sint):
    """O piloto não conta no fim o 12/14 (acaba a fim − 1 h, por isso conta):
    a app NO-GO, o piloto GO → "app mais severa"."""
    faixa = {n for n, (la, _) in eng.AERODROMES.items() if 39.0 < la < 40.0
             and n in esperado_sint}
    assert faixa
    tab = _tabela_sint(eng, esperado_sint, mudar_fim=lambda n, f: "GO" if n in faixa else f)
    c, out = _correr(gamet_sint, tmp_path, tab, capsys)
    assert c == 1
    fim = out.split("### Fim do período")[1]
    assert "#### ⚠️ App MAIS PERMISSIVA do que o piloto: 0" in fim
    assert f"#### App mais severa do que o piloto: {len(faixa)}" in fim
    for n in faixa:
        assert f"| {n} | NO-GO | GO |" in fim


def test_fim_e_o_que_a_app_mostra(eng):
    """A decisão do fim é a que o briefing mostra às (fim − 1 min) na linha
    "O meu aeródromo": o resto (`html_resto`) quando aparece, senão a principal."""
    import re
    for texto, nome in ((G_SINT, NOME_SINT), (G120900, "20261212T0845Z_120900-121500.txt")):
        agora = cp._agora_do_ficheiro(nome)
        quando, fim = cp.decisoes_app_fim(eng, texto, agora)
        r = eng.analisar_gamet(texto, "manual", agora=quando)
        vistos = set()
        for n, p in eng.AERODROMES.items():
            reg = eng.find_region_for_point(r["regioes"], *p)
            h = eng.html_meu_aerodromo(n, 1, reg, eng.resto_par(r, ponto=p))
            m = re.search(r"Resto do período \(14–15Z\): <b>([^<]+)</b>", h)
            mostrado = m.group(1) if m else reg["decision"]
            assert fim[n][0] == mostrado, n
            vistos.add(bool(m))
        assert vistos == {True, False}   # há pontos dos dois tipos


# GAMET real 120900/121500 de 12-dez-2026 (o caso do pedido): a 7.4.2 dava no
# NE «Resto do período» MARGINAL (a base 100 ft LCA, sem janela, não era lida).
NOME_120900 = "20261212T0845Z_120900-121500_290d294d42.txt"


def _piloto_120900(eng):
    """Piloto que lê bem o 120900: NO-GO em todo o lado no pior caso; no fim
    do período (14Z–15Z), NO-GO só a N de N4030 e E de W00800 (a base 100 ft
    LCA e a VIS 500 m LCA, sem janela); o resto (09/12) já não conta → GO."""
    linhas = ["| Aeródromo | Decisão | Fim do período | Motivo |", "|---|---|---|---|"]
    for n, (la, lo) in eng.AERODROMES.items():
        linhas.append(f"| {n} | NO-GO | {'NO-GO' if _na_area_ne(la, lo) else 'GO'} | m |")
    return "\n".join(linhas) + "\n"


@pytest.fixture
def gamet_120900(tmp_path):
    f = tmp_path / NOME_120900
    f.write_text(G120900, encoding="utf-8")
    return f


def test_120900_app_actual_concorda(eng, gamet_120900, tmp_path, capsys):
    c, out = _correr(gamet_120900, tmp_path, _piloto_120900(eng), capsys)
    assert c == 0, out
    assert "**Concordam: 52/52**" in out
    assert "**Concordam no fim do período: 52/52**" in out


def test_120900_motor_7_4_2_seria_mais_permissivo(eng, gamet_120900, tmp_path, capsys):
    """Com o motor da 7.4.2 a comparação diária teria visto o erro: o pior
    caso concorda, mas no fim do período a app é MAIS PERMISSIVA no NE."""
    p = tmp_path / "piloto.md"
    p.write_text(_piloto_120900(eng), encoding="utf-8")
    c = cp.main([str(gamet_120900), str(p), "--app", str(REF742)])
    out = capsys.readouterr().out
    assert c == 1
    assert "App `7.4.2`" in out
    principal, fim = out.split("### Fim do período")
    assert "**Concordam: 52/52**" in principal
    ne = [n for n, (la, lo) in eng.AERODROMES.items() if _na_area_ne(la, lo)]
    assert {_codigo(n) for n in ne} >= {"LPBG", "LPVR"}
    assert f"#### ⚠️ App MAIS PERMISSIVA do que o piloto: {len(ne)}" in fim
    assert "#### App mais severa do que o piloto: 0" in fim
    for n in ne:
        assert f"| {n} | MARGINAL | NO-GO |" in fim
