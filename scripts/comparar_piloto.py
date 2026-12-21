"""
Compara, ponto a ponto, a decisão da app com a tabela do agente `piloto`
(relatório diário; recomendação g.4 do relatório W46).

O agente `comparador` deixa de contar diferenças: recebe a saída deste
script, com os pontos em que as duas leituras diferem, e só classifica cada
diferença (erro do parser optimista/pessimista, erro do piloto, ambíguo).
Assim nenhum lapso de contagem passa e o comparador recebe sempre a tabela
integral, lida por código, não um resumo.

A app é lida como o piloto a lê: só o texto do GAMET, sem SIGMET/AIRMET da
página do IPMA nem do arquivo — `analisar_gamet(texto, "manual")`, o mesmo
que um GAMET colado à mão no briefing (conta o `SIGMET APPLICABLE` do texto).
Comparam-se duas decisões por ponto:

- a **principal** (pior caso do período), coluna "Decisão" do piloto;
- a do **fim do período** (pedido do Duarte a 14-dez-2026, recomendação g.4
  do relatório W50), coluna "Fim do período" do piloto: o que a app mostra às
  (fim da validade − 1 min) — `analisar_gamet(texto, "manual", agora=fim −
  1 min)` e, no ponto, o «Resto do período» (`resto_par(r, ponto=…)`) quando
  é menos severo do que a principal (é só então que `html_resto` o mostra);
  sem resto (nenhuma janela terminou), a principal. A essa hora o resto
  ignora as janelas que acabaram até (fim − 1 h − 1 min), isto é, com as
  horas inteiras do GAMET, as que acabam antes de (fim − 1 h): a margem de
  1 h é `_RESTO_MARGEM`. Caso que levou a isto: GAMET real 120900/121500 de
  12-dez-2026, em que a 7.4.2 dava no NE "Resto do período" MARGINAL em vez
  de NO-GO e o pior caso concordava com o piloto.

A tabela do piloto (formato do `.claude/agents/piloto.md`) é a primeira
coluna com o ponto e uma coluna "Decisão"; pode vir partida em várias
tabelas com o mesmo cabeçalho. Cada ponto é reconhecido pelo indicativo
(`LPPT`, `LP48`), em qualquer forma (`Lisboa (LPPT)`, `**LPPT**`), ou pelo
nome exacto da app. **Falhar em voz alta**: um ponto em falta, repetido ou
desconhecido, ou uma decisão que não é exactamente uma de GO / GO COND. /
MARGINAL / NO-GO, é um problema da tabela — sai com código 2 e não se dá a comparação
por boa. O mesmo para a coluna "Fim do período" (aceita também "Fim", "Resto",
"Resto do período", "Decisão no fim do período", "Última hora"): decisão
ilegível ou em falta → código 2. Uma tabela **sem essa coluna** compara só a
decisão principal, diz "Sem coluna «Fim do período»: não comparada" e sai com
código 2 (resposta incompleta: a tarefa diária relança o piloto).

Uso:
    python scripts/comparar_piloto.py GAMET.txt PILOTO.md [GAMET2.txt PILOTO2.md …]
    python scripts/comparar_piloto.py GAMET.txt - < piloto.md

Saída: Markdown. Código de saída: 0 se as leituras concordam nos 52 pontos
nas duas colunas, 1 se há diferenças em qualquer uma, 2 se alguma tabela do
piloto tem problemas ou não tem a coluna "Fim do período" (ou um ficheiro
não se lê, ou a análise rebenta).
"""
import argparse
import re
import sys
import types
import unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "tests"))
import conftest  # noqa: E402  (reutiliza a extracção do motor dos testes)

GRAVIDADE = {"GO": 0, "GO COND.": 1, "MARGINAL": 2, "NO-GO": 3}   # GO COND. desde a 7.0
_CODIGO_RE = re.compile(r"\bLP(?:[A-Z]{2}|\d{2})\b")
# Cabeçalho da coluna do fim do período (já sem acentos, minúsculas)
_COL_FIM_RE = re.compile(r"^(?:decisao\s+(?:no|do|ao|para\s+o)\s+)?(?:fim|resto|ultima\s+hora)\b")
_DECISAO_RE = re.compile(r"NO[\s\-‐‑–—]*GO|MARGINAL|\bGO[\s\-]*COND(?:ICIONAL|\.)?|\bGO\b")


def carregar_motor(app=RAIZ / "app.py"):
    mod = types.ModuleType("motor_comparar_piloto")
    exec(compile(conftest._extract_engine(Path(app).read_text(encoding="utf-8")),
                 str(app), "exec"), mod.__dict__)
    return mod


def _sem_acentos(s):
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c)).casefold().strip()


def _celulas(linha):
    linha = linha.strip()
    if linha.startswith("|"):
        linha = linha[1:]
    if linha.endswith("|"):
        linha = linha[:-1]
    return [c.strip() for c in linha.split("|")]


def _limpa(c):
    return re.sub(r"[*_`]", "", c).strip()


def _e_separador(cels):
    return all(re.fullmatch(r":?-{2,}:?", c.replace(" ", "")) for c in cels if c) and any(cels)


def ler_decisao(celula):
    """'GO' / 'GO COND.' / 'MARGINAL' / 'NO-GO', ou None se a célula não tem exactamente
    uma decisão (vazia, outra palavra, ou duas — 'GO / MARGINAL')."""
    achadas = {("NO-GO" if t.startswith("NO") else "GO COND." if "COND" in t else t)
               for t in _DECISAO_RE.findall(_limpa(celula).upper())}
    return achadas.pop() if len(achadas) == 1 else None


def ler_tabela_piloto(texto, pontos):
    """
    Lê a(s) tabela(s) `| Aeródromo | Decisão | Fim do período | Motivo |` do piloto.

    `pontos`: os nomes dos pontos da app (`AERODROMES`). Devolve
    (decisões {nome: (decisão, motivo)}, problemas [str], fim) — `fim` é
    {nome: decisão no fim do período}, ou None se nenhuma tabela tem a coluna
    "Fim do período" (aí não é problema da tabela: `relatorio` trata-o).
    """
    por_codigo = {}
    por_nome = {}
    for nome in pontos:
        for cod in _CODIGO_RE.findall(nome):
            por_codigo[cod] = nome
        por_nome[_sem_acentos(nome)] = nome
        por_nome[_sem_acentos(re.sub(r"\s*\([^)]*\)\s*$", "", nome))] = nome

    decisoes, problemas, linhas_ponto, fim, fim_ilegivel = {}, [], {}, {}, set()
    col_dec = col_mot = col_fim = None
    tabelas = tabelas_fim = 0
    for n, linha in enumerate(texto.splitlines(), 1):
        if not linha.strip().startswith("|"):
            col_dec = None  # fim da tabela
            continue
        cels = _celulas(linha)
        cab = [_sem_acentos(_limpa(c)) for c in cels]
        if any(c.startswith("decis") for c in cab) and not _e_separador(cels):
            # cabeçalho: a 1.ª coluna é o ponto
            col_fim = next((i for i, c in enumerate(cab) if i and _COL_FIM_RE.match(c)), None)
            col_dec = next((i for i, c in enumerate(cab) if c.startswith("decis") and i != col_fim),
                           None)
            if col_dec is None:
                continue
            col_mot = next((i for i, c in enumerate(cab) if c.startswith("motiv")), None)
            tabelas += 1
            tabelas_fim += col_fim is not None
            continue
        if col_dec is None or _e_separador(cels):
            continue
        if len(cels) <= max(col_dec, col_fim or 0):
            problemas.append(f"linha {n}: tem menos colunas do que o cabeçalho → `{linha.strip()}`")
            continue
        ponto_txt = _limpa(cels[0])
        cods = {por_codigo[c] for c in _CODIGO_RE.findall(ponto_txt.upper()) if c in por_codigo}
        if len(cods) == 1:
            nome = cods.pop()
        elif len(cods) > 1:
            problemas.append(f"linha {n}: mais de um ponto na mesma linha → `{ponto_txt}`")
            continue
        elif _sem_acentos(ponto_txt) in por_nome:
            nome = por_nome[_sem_acentos(ponto_txt)]
        else:
            problemas.append(f"linha {n}: ponto desconhecido → `{ponto_txt}`")
            continue
        dec = ler_decisao(cels[col_dec])
        if dec is None:
            problemas.append(f"linha {n}: decisão ilegível para {nome} → `{cels[col_dec]}` "
                             "(tem de ser exactamente uma de GO / GO COND. / MARGINAL / NO-GO)")
            continue
        if nome in decisoes:
            if decisoes[nome][0] != dec:
                problemas.append(f"linha {n}: {nome} repetido com outra decisão "
                                 f"({decisoes[nome][0]} na linha {linhas_ponto[nome]}, {dec} aqui)")
            else:
                problemas.append(f"linha {n}: {nome} repetido (já na linha {linhas_ponto[nome]})")
            continue
        motivo = cels[col_mot].strip() if col_mot is not None and len(cels) > col_mot else ""
        decisoes[nome] = (dec, motivo)
        linhas_ponto[nome] = n
        if col_fim is not None:
            df = ler_decisao(cels[col_fim])
            if df is None:
                problemas.append(f"linha {n}: decisão do fim do período ilegível para {nome} → "
                                 f"`{cels[col_fim]}` (tem de ser exactamente uma de GO / "
                                 "GO COND. / MARGINAL / NO-GO)")
                fim_ilegivel.add(nome)
            else:
                fim[nome] = df
    if not tabelas:
        problemas.append("nenhuma tabela com uma coluna \"Decisão\"")
    em_falta = [p for p in pontos if p not in decisoes]
    if tabelas and em_falta:
        problemas.append(f"{len(em_falta)} ponto(s) em falta: " + ", ".join(em_falta))
    if not tabelas_fim:
        return decisoes, problemas, None
    if tabelas_fim < tabelas:
        problemas.append(f"{tabelas - tabelas_fim} tabela(s) sem a coluna \"Fim do período\"")
    sem_fim = [p for p in decisoes if p not in fim and p not in fim_ilegivel]
    if sem_fim:
        problemas.append(f"{len(sem_fim)} ponto(s) sem decisão no fim do período: "
                         + ", ".join(sem_fim))
    return decisoes, problemas, fim


def _agora_do_ficheiro(caminho):
    m = re.match(r"(\d{8}T\d{4})Z", Path(caminho).name)
    if m:
        return datetime.strptime(m.group(1), "%Y%m%dT%H%M").replace(tzinfo=timezone.utc)
    return None


def decisoes_app(eng, texto, agora=None):
    """{nome: (decisão, [motivos])} da app, só com o texto do GAMET."""
    r = eng.analisar_gamet(texto, "manual", agora=agora)
    out = {}
    for nome, (la, lo) in eng.AERODROMES.items():
        reg = eng.find_region_for_point(r["regioes"], la, lo) or {}
        out[nome] = (reg.get("decision"), list(reg.get("reasons", [])))
    return out


def decisoes_app_fim(eng, texto, agora=None):
    """
    Decisão da app no fim do período, por ponto: (instante, {nome: (decisão,
    [motivos])}), ou (None, None) se a validade não se lê.

    É o que a app mostra às (fim − 1 min): `analisar_gamet` a essa hora e, no
    ponto, o «Resto do período» (`resto_par(r, ponto=…)`) se for menos severo
    do que a principal — `html_resto` só o mostra nesse caso; sem resto
    (nenhuma janela terminou), a principal. Havendo resto, os motivos são os
    da região do resto que contém o ponto, também com a decisão igual. `agora` só serve para fixar o mês do GAMET.
    """
    r0 = eng.analisar_gamet(texto, "manual", agora=agora)
    if r0.get("fim") is None:
        return None, None
    quando = r0["fim"] - timedelta(minutes=1)
    r = eng.analisar_gamet(texto, "manual", agora=quando)
    if r.get("fim") != r0["fim"] or not r.get("activo"):
        raise RuntimeError(f"validade lida de outra forma às {quando:%d/%H:%MZ}")
    out = {}
    for nome, (la, lo) in eng.AERODROMES.items():
        reg = eng.find_region_for_point(r["regioes"], la, lo) or {}
        dec, mot = reg.get("decision"), list(reg.get("reasons", []))
        rp = eng.resto_par(r, ponto=(la, lo))
        # (7.6.1) Com a mesma decisão, os motivos também são os do resto: os do
        # pior caso podem ser de janelas que já não contam (GAMET 200900/201500)
        if rp and dec in GRAVIDADE and GRAVIDADE[rp[1]] <= GRAVIDADE[dec]:
            g = eng.find_region_for_point(r["resto"]["regioes"], la, lo) or {}
            dec, mot = rp[1], list(g.get("reasons", []))
        out[nome] = (dec, mot)
    return quando, out


def comparar(app, piloto):
    """Pontos em que diferem: (mais_permissiva, mais_severa) — da app em
    relação ao piloto —, cada um [(nome, dec_app, dec_piloto)]."""
    perm, sev = [], []
    for nome, (da, _) in app.items():
        if nome not in piloto or da is None:
            continue
        dp = piloto[nome][0]
        if da != dp:
            (perm if GRAVIDADE[da] < GRAVIDADE[dp] else sev).append((nome, da, dp))
    return perm, sev


def _md(s):
    return s.replace("|", "\\|").replace("\n", " ")


def _seccao(app, piloto, titulo, nivel="###"):
    """Linhas Markdown da contagem e das duas listas de diferenças; devolve
    (linhas, há diferenças)."""
    perm, sev = comparar(app, piloto)
    comparados = sum(1 for n in app if n in piloto and app[n][0] is not None)
    linhas = ["", f"**{titulo}: {comparados - len(perm) - len(sev)}/{comparados}** pontos "
                  f"comparados (de {len(app)})."]
    cab = ["| Ponto | App | Piloto | Motivo do piloto | Motivos da app |",
           "|---|---|---|---|---|"]

    def _tab(lst):
        return cab + [f"| {n} | {da} | {dp} | {_md(piloto[n][1])} | "
                      f"{_md('; '.join(app[n][1]) or '—')} |" for n, da, dp in lst]

    linhas += ["", f"{nivel} ⚠️ App MAIS PERMISSIVA do que o piloto: {len(perm)}", ""]
    if perm:
        linhas += ["Se a app estiver errada aqui, é um erro OPTIMISTA (crítico).", ""] + _tab(perm)
    linhas += ["", f"{nivel} App mais severa do que o piloto: {len(sev)}", ""]
    if sev:
        linhas += _tab(sev)
    return linhas, bool(perm or sev)


def relatorio(nome_gamet, nome_piloto, versao, app, piloto, problemas,
              app_fim=None, piloto_fim=None, quando_fim=None):
    """`app_fim`/`quando_fim`: de `decisoes_app_fim`; `piloto_fim`: o 3.º
    valor de `ler_tabela_piloto` (None = a tabela não tem a coluna)."""
    linhas = [f"## {nome_gamet} × {nome_piloto}", "",
              f"App `{versao}`, só o texto do GAMET (modo manual): decisão principal "
              "e decisão no fim do período."]
    sem_app = [n for n, (d, _) in app.items() if d is None]
    if problemas:
        linhas += ["", f"### ❌ Tabela do piloto com problemas: {len(problemas)}", ""]
        linhas += [f"- {p}" for p in problemas]
        linhas += ["", "A comparação abaixo cobre só os pontos lidos — **não a dês por boa** "
                       "sem corrigir a tabela."]
    if sem_app:
        linhas += ["", "### ❌ Pontos sem decisão na app: " + ", ".join(sem_app)]
    sec, dif = _seccao(app, piloto, "Concordam")
    linhas += sec
    incompleto = bool(problemas or sem_app)

    linhas += ["", "### Fim do período"]
    if piloto_fim is None:
        linhas += ["", "❌ **Sem coluna «Fim do período»: não comparada.** A resposta do piloto "
                       "está incompleta — não a dês por boa."]
        incompleto = True
    elif app_fim is None:
        linhas += ["", "❌ **Validade do GAMET ilegível: fim do período não comparado.**"]
        incompleto = True
    else:
        sem_fim = [n for n, (d, _) in app_fim.items() if d is None]
        linhas += ["", f"O que a app mostra às {quando_fim:%d/%H:%MZ} (fim da validade − 1 min): "
                       "o «Resto do período» no ponto quando é menos severo do que a principal; "
                       "senão a principal. As janelas que acabaram há mais de 1 h já não contam."]
        if sem_fim:
            linhas += ["", "#### ❌ Pontos sem decisão na app no fim do período: "
                           + ", ".join(sem_fim)]
            incompleto = True
        pil = {n: (d, piloto.get(n, ("", ""))[1]) for n, d in piloto_fim.items()}
        sec, dif_fim = _seccao(app_fim, pil, "Concordam no fim do período", nivel="####")
        linhas += sec
        dif = dif or dif_fim
    return "\n".join(linhas) + "\n", (2 if incompleto else (1 if dif else 0))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("pares", nargs="+", metavar="GAMET PILOTO",
                    help="pares ficheiro do GAMET / ficheiro com a resposta do piloto ('-' = stdin)")
    ap.add_argument("--app", default=str(RAIZ / "app.py"))
    ap.add_argument("--agora", default=None,
                    help="instante da análise (AAAA-MM-DDTHH:MMZ); por omissão o do nome "
                         "do ficheiro do GAMET, ou o actual")
    a = ap.parse_args(argv)
    if len(a.pares) % 2:
        ap.error("os ficheiros vêm aos pares: GAMET PILOTO")
    eng = carregar_motor(a.app)
    codigo = 0
    print(f"# Comparação ponto a ponto — app × piloto ({len(a.pares) // 2} GAMET(s))\n")
    for g, p in zip(a.pares[::2], a.pares[1::2]):
        try:
            texto = Path(g).read_text(encoding="utf-8").strip()
            resp = sys.stdin.read() if p == "-" else Path(p).read_text(encoding="utf-8")
            agora = (datetime.strptime(a.agora, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
                     if a.agora else _agora_do_ficheiro(g))
            app = decisoes_app(eng, texto, agora)
            quando_fim, app_fim = decisoes_app_fim(eng, texto, agora)
        except Exception as exc:  # noqa: BLE001
            print(f"## {Path(g).name} × {p}\n\n### ❌ {type(exc).__name__}: {exc}\n")
            codigo = 2
            continue
        piloto, problemas, piloto_fim = ler_tabela_piloto(resp, list(eng.AERODROMES))
        txt, c = relatorio(Path(g).name, "stdin" if p == "-" else Path(p).name,
                           eng.APP_VERSION, app, piloto, problemas,
                           app_fim, piloto_fim, quando_fim)
        print(txt)
        codigo = max(codigo, c)
    return codigo


if __name__ == "__main__":
    sys.exit(main())
