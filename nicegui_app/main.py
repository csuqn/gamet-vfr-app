"""
LPPC GAMET — protótipo da interface em NiceGUI.

Corre em paralelo com a app Streamlit (app.py), que continua a ser a app
publicada. O motor é o MESMO (ver motor.py); aqui só muda a interface.

    pip install -r nicegui_app/requirements.txt
    python nicegui_app/main.py          # http://localhost:8080
"""
import json
import os
import re
from datetime import datetime, timezone

from nicegui import app, run, ui

from motor import M, APP

_SRC = APP.read_text(encoding="utf-8")
# O mesmo CSS e a mesma legenda da app Streamlit (uma só fonte)
_CSS = re.search(r'_CSS = """\n<style>\n(.*?)</style>\n"""', _SRC, re.S).group(1)
_LEGENDA = re.search(r'st\.markdown\("""\n(### 📐 Referência técnica.*?)"""\)', _SRC, re.S).group(1)

_EXTRA_CSS = """
body { background:#0E151C; color:#E6EDF3; }
.nicegui-content { max-width: 1100px; margin: 0 auto; padding: 12px 16px 48px; gap: 10px; }
.gv-alerta { border-radius:12px; padding:12px 14px; font-size:14px; line-height:1.5; border:1px solid; }
.gv-alerta code { white-space: pre-wrap; word-break: break-word; font-size:12px; }
.gv-erro  { background:#3A1414; border-color:#7A2A26; color:#FBD5D1; }
.gv-aviso { background:#3D3110; border-color:#7A6420; color:#F8E4B0; }
.gv-info  { background:#16314A; border-color:#2C5A82; color:#D3E8FA; }
.gv-sec { font-family:'IBM Plex Mono',monospace; font-size:12px; letter-spacing:.1em; color:#8FA3B5;
          font-weight:600; margin-top:8px; }
.q-tab { min-height: 44px; }
.q-tabs { border-bottom: 1px solid #22303C; }
.gv-txt { font-family:'IBM Plex Mono',monospace; font-size:12.5px; white-space:pre-wrap;
          word-break:break-word; background:#15202A; border:1px solid #22303C; border-radius:12px; padding:12px; }
.q-field__native, .q-field__input { color:#E6EDF3 !important; }
.leaflet-tooltip.gv-lbl { background: rgba(14,21,28,.85); color:#E6EDF3; border:0; box-shadow:none;
  font-family:'IBM Plex Mono',monospace; font-size:10px; padding:0 4px; border-radius:3px; }
.leaflet-tooltip.gv-lbl::before { display:none; }
.gv-cal { max-width: 360px; margin: 0 auto; background:#15202A; border-color:#22303C; }
.gv-cal .q-date__calendar-item--out { opacity: .35; }
"""


# Nomes do calendário (QDate) em português — o Quasar vem em inglês.
_QDATE_PT = {
    "days": "Domingo_Segunda_Terça_Quarta_Quinta_Sexta_Sábado".split("_"),
    "daysShort": "Dom_Seg_Ter_Qua_Qui_Sex_Sáb".split("_"),
    "months": ("Janeiro_Fevereiro_Março_Abril_Maio_Junho_Julho_Agosto_Setembro_"
               "Outubro_Novembro_Dezembro").split("_"),
    "monthsShort": "Jan_Fev_Mar_Abr_Mai_Jun_Jul_Ago_Set_Out_Nov_Dez".split("_"),
    "firstDayOfWeek": 1,
}


def _md(txt):
    """**negrito** e `código` → HTML (o resto escapado)."""
    t = M._e(txt)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"`(.+?)`", r"<code>\1</code>", t)
    return t.replace("\n", "<br>")


# ---------------------------------------------------------------------
# Análise — a mesma função do motor que a app Streamlit usa
# (analisar_gamet, em app.py). Aqui só se desenha o resultado.
# ---------------------------------------------------------------------
def analisar(texto, fonte, boletins=None, boletins_at=None, boletins_fonte="",
             indice=None, entrada=None, boletins_arquivo=None, ipma_consultado=True,
             recolha=None):
    return M.analisar_gamet(texto, fonte, boletins, boletins_at, boletins_fonte,
                            indice, entrada, boletins_arquivo=boletins_arquivo,
                            ipma_consultado=ipma_consultado, recolha=recolha)


def _boletins_arquivo_recentes():
    """SIGMETs arquivados nas últimas 24 h (incl. expirados), para saber se um
    SIGMET referido no GAMET já terminou. Sem arquivo → None."""
    try:
        ok, idx = M.fetch_arquivo_indice()
        return M.boletins_arquivados(idx, datetime.now(timezone.utc)) if ok else None
    except Exception:  # noqa: BLE001
        return None


def obter_gamet_actual(ir_ao_ipma=False):
    """O último GAMET em vigor do arquivo, sem esperar pelo IPMA (7.6.5); se não
    houver, ou com ir_ao_ipma ("Recarregar do IPMA"), o IPMA e depois o arquivo."""
    def do_arquivo():
        """gamet_de_recurso + o sinal da recolha (7.8)"""
        idx = M.fetch_arquivo_indice()
        txt, info, arq = M.gamet_de_recurso(lambda: idx, M.fetch_arquivo)
        rec = (M.estado_recolha(M.fetch_sinais_recolha(), [e.get("ficheiro") for e in idx[1]["sigmets"]])
               if txt else None)
        return txt, info, arq, rec

    if M._ARQUIVO_PRIMEIRO and not ir_ao_ipma:
        txt, _, arq, rec = do_arquivo()
        if txt:
            return dict(texto=txt, fonte="arquivo_recurso", boletins=arq, boletins_at=None,
                        boletins_fonte="arquivo", erro=None, arquivo=arq,
                        ipma_consultado=False, recolha=rec)
    ok, res = M.fetch_gamet_ipma("", desistir_cedo=True)
    if ok:
        return dict(texto=res, fonte="ipma",
                    boletins=M.extract_bulletins_from_html(M._IPMA_LAST["raw"]),
                    boletins_at=M._IPMA_LAST["at"], boletins_fonte="página do IPMA", erro=None,
                    arquivo=_boletins_arquivo_recentes())
    pagina = M.extract_bulletins_from_html(M._IPMA_LAST["sem_gamet"])
    txt, info, arq, rec = do_arquivo()
    if txt:
        return dict(texto=txt, fonte="arquivo_recurso", boletins=arq + [b for b in pagina if b not in arq],
                    # None = página do IPMA não vista (7.6.4: "N/VERIF.")
                    boletins_at=datetime.now(timezone.utc) if pagina else None,
                    boletins_fonte="página do IPMA + arquivo" if pagina else "arquivo", erro=res,
                    arquivo=arq, recolha=rec)
    return dict(texto="", fonte=None, boletins=None, boletins_at=None, boletins_fonte="",
                erro=f"{res}\n\nArquivo: {info}.")


# ---------------------------------------------------------------------
# HTML do briefing (funções puras, testáveis sem servidor). Desde a 4.2 levam
# a linha "Resto do período" (M.resto_par) quando difere do pior caso.
# ---------------------------------------------------------------------
def html_veredicto(r):
    return M.html_veredicto(r["por_dec"], r["area"], M.resto_par(r))


def html_aerodromo(r, nome):
    la, lo = M.AERODROMES[nome]
    return M.html_aerodromo(nome, M.find_region_for_point(r["regioes"], la, lo),
                            M.resto_par(r, ponto=(la, lo)))


def html_cartoes(r):
    cartoes = "".join(
        M.html_regiao(g, 100 * g["polygon"].area / r["area"],
                      M.annotate_window_notes(g.get("notas"), r["ini"]),
                      M.resto_par(r, regiao=i))
        for i, g in enumerate(r["regioes"]))
    return f'<div class="gv-regioes">{cartoes}</div>'


# ---------------------------------------------------------------------
# Página
# ---------------------------------------------------------------------
@ui.page("/")
async def pagina():
    ui.add_head_html('<meta name="theme-color" content="#0E151C">'
                     f"<style>{_CSS}{_EXTRA_CSS}</style>")
    ui.dark_mode(True)
    ui.colors(primary="#7CC4FF", dark="#0E151C", dark_page="#0E151C")

    estado = {"aerodromo": app.storage.user.get("aerodromo") if _STORAGE else None}

    ui.html('<div class="gv-head"><svg width="24" height="24" viewBox="0 0 24 24" fill="none" '
            'stroke="#7CC4FF" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" '
            'aria-hidden="true"><path d="M2 16l20-6-20-6 4 6-4 6z"></path><path d="M6 10h8"></path></svg>'
            f'<div><b>LPPC GAMET</b><small>BRIEFING VFR · v{M.APP_VERSION}</small></div></div>'
            ).classes("w-full")

    briefing = ui.column().classes("w-full gap-3")
    with briefing:
        ui.spinner(size="lg", color="primary")
        ui.label("A carregar o GAMET…").classes("gv-k")

    def desenhar(r):
        briefing.clear()
        with briefing:
            ui.html(M.html_faixa(r["faixa_val"], r["faixa_exp"], *r["faixa_sig"])).classes("w-full")
            for tipo, txt in r["avisos"]:
                if tipo == "ok":
                    ui.html(f'<div class="gv-k" style="font-size:12px">{_md(txt)}</div>').classes("w-full")
                else:
                    ui.html(f'<div class="gv-alerta gv-{tipo}">{_md(txt)}</div>').classes("w-full")
            ui.html(html_veredicto(r)).classes("w-full")

            opcoes = sorted(M.AERODROMES.keys())
            res_ad = ui.html("").classes("w-full")

            def mostrar_ad(nome):
                estado["aerodromo"] = nome
                if _STORAGE:
                    app.storage.user["aerodromo"] = nome
                if nome:
                    res_ad.set_content(html_aerodromo(r, nome))
                else:
                    res_ad.set_content("")

            ui.select(opcoes, label="O meu aeródromo", with_input=True, clearable=True,
                      value=estado["aerodromo"] if estado["aerodromo"] in opcoes else None,
                      on_change=lambda e: mostrar_ad(e.value)).classes("w-full").props("dark outlined")
            res_ad.move(target_index=-1)
            mostrar_ad(estado["aerodromo"] if estado["aerodromo"] in opcoes else None)

            ui.label(f"BRIEFING POR REGIÕES · {len(r['regioes'])}").classes("gv-sec")
            ui.html(html_cartoes(r)).classes("w-full")

            with ui.tabs().classes("w-full").props("dense align=left active-color=primary indicator-color=primary no-caps") as tabs:
                t_mapa = ui.tab("Mapa")
                t_vento = ui.tab("Vento/Temp")
                t_s2 = ui.tab("Secção II")
                t_txt = ui.tab("Texto GAMET")
                t_leg = ui.tab("Legenda")
            with ui.tab_panels(tabs, value=t_mapa).classes("w-full").style("background:transparent"):
                with ui.tab_panel(t_mapa).classes("p-0"):
                    m = ui.leaflet(center=(39.6, -8.2), zoom=6).classes("w-full").style(
                        "height:460px;border-radius:14px;border:1px solid #22303C")
                    for g in r["regioes"]:
                        cor = M._DEC_BARRA.get(g["decision"], "#888")
                        geoms = g["polygon"].geoms if hasattr(g["polygon"], "geoms") else [g["polygon"]]
                        dica = f"{g['label']}: {g['decision']}" + (f" — {'; '.join(g['reasons'])}" if g["reasons"] else "")
                        for p in geoms:
                            if p.is_empty or getattr(p, "exterior", None) is None:
                                continue
                            camada = m.generic_layer(name="polygon", args=[
                                [[la, lo] for lo, la in p.exterior.coords],
                                {"color": cor, "fillColor": cor, "fillOpacity": 0.35, "weight": 2}])
                            camada.run_method("bindTooltip", dica)
                    # Aeródromos (círculo escuro) e pistas de ultraleves (círculo
                    # branco). Nome e designador ao passar o rato (no telemóvel,
                    # ao tocar no ponto). Criados de uma vez em JavaScript.
                    pontos = [[la, lo, nome, nome in M.ULTRALIGHT_STRIPS]
                              for nome, (la, lo) in M.AERODROMES.items()]
                    m.run_map_method("fitBounds", [[36.9, -9.9], [42.2, -6.1]])
                    ui.run_javascript(f"""
                        const pts = {json.dumps(pontos)};
                        const go = () => {{
                          const el = getElement({m.id});
                          if (!el || !el.map || !window.L) return setTimeout(go, 200);
                          const map = el.map;
                          for (const [la, lo, nome, ul] of pts) {{
                            L.circleMarker([la, lo], {{radius: ul ? 3 : 4, weight: 1.5, color: '#0E151C',
                              fillColor: ul ? '#FFFFFF' : '#0E151C', fillOpacity: 1}})
                             .bindTooltip(nome, {{direction: 'right', offset: [6, 0], className: 'gv-lbl'}})
                             .addTo(map);
                          }}
                        }};
                        go();""")
                with ui.tab_panel(t_vento).classes("p-0"):
                    if r["wind"]:
                        cols = [{"name": "n", "label": "Nível", "field": "n", "align": "left"}] + [
                            {"name": s["station"], "label": s["station"], "field": s["station"], "align": "left"}
                            for s in r["wind"]]
                        linhas = []
                        for lvl in M._WIND_LEVELS:
                            lin = {"n": lvl}
                            for s in r["wind"]:
                                e = s["levels"].get(lvl)
                                lin[s["station"]] = (f"{e['dir']:03d}°/{e['spd']:03d}kt "
                                                     f"{'+' if e['temp'] >= 0 else ''}{e['temp']}°C") if e else "—"
                            linhas.append(lin)
                        ui.table(columns=cols, rows=linhas).classes("w-full").props("dark flat dense")
                    else:
                        ui.label("Este GAMET não traz vento e temperatura por níveis.").classes("gv-k")
                with ui.tab_panel(t_s2).classes("p-0"):
                    q = f"{r['qnh']} hPa" if r["qnh"] else "—"
                    z = f"{r['fz']} ft AMSL" if r["fz"] else "—"
                    ui.html('<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px">'
                            f'<div class="gv-tile"><span class="gv-k">QNH MÍN.</span><br><span class="gv-v">{M._e(q)}</span></div>'
                            f'<div class="gv-tile"><span class="gv-k">ISO 0 °C MÍN. (FZLVL)</span><br><span class="gv-v">{M._e(z)}</span></div>'
                            '</div>').classes("w-full")
                with ui.tab_panel(t_txt).classes("p-0"):
                    ui.html(f'<div class="gv-txt">{M._e(r["texto"])}</div>').classes("w-full")
                with ui.tab_panel(t_leg).classes("p-0"):
                    ui.markdown(_LEGENDA)

            async def pdf():
                try:
                    dados = await run.cpu_bound(_gerar_pdf, r["regioes"], r["texto"], r["fz"], r["qnh"],
                                                r["validity_label"], None, r["blocos"], r["blocos_nao_lidos"],
                                                (r["ini"], r["fim"], datetime.now(timezone.utc)))
                    if not dados:
                        raise RuntimeError("o PDF veio vazio")
                except Exception as x:  # noqa: BLE001
                    ui.notify(f"Não foi possível gerar o PDF — {_descr_excepcao(x)}", type="negative",
                              multi_line=True)
                    return
                ui.download(dados, f"briefing_lppc_{datetime.now(timezone.utc):%Y%m%d_%H%MZ}.pdf")
            ui.button("Descarregar briefing (PDF)", icon="download", on_click=pdf).classes("w-full").props(
                "unelevated color=primary text-color=dark size=lg no-caps")
            ui.html('<p class="gv-nota">Ferramenta de apoio à decisão. Não substitui o briefing '
                    'oficial nem o juízo do piloto.</p>')

    def erro(msg):
        briefing.clear()
        with briefing:
            ui.html(f'<div class="gv-alerta gv-erro">{_md(msg)}</div>').classes("w-full")

    async def analisar_e_desenhar(*args):
        """Analisa noutro processo e desenha. Qualquer falha (na análise, no
        regresso do resultado por pickle ou no desenho) tira o briefing
        anterior e mostra o erro — nunca fica no ecrã o briefing de outro
        GAMET (4.6.1)."""
        briefing.clear()
        with briefing:
            ui.spinner(size="lg", color="primary")
            ui.label("A analisar o GAMET…").classes("gv-k")
        try:
            r = await run.cpu_bound(analisar, *args)
            if r is None:   # a NiceGUI devolve None se a app estiver a parar
                raise RuntimeError("a análise foi interrompida")
            desenhar(r)
        except Exception as x:  # noqa: BLE001
            erro(_msg_erro_analise(x))

    # ---- Controlos (fim da página) ----
    ui.label("GAMET E ARQUIVO").classes("gv-sec")
    with ui.expansion("Texto do GAMET (colar ou editar)", icon="edit_note").classes("w-full gv-card"):
        caixa = ui.textarea(placeholder="LPPC GAMET VALID …").classes("w-full").props("dark outlined autogrow")

        async def analisar_colado():
            if caixa.value.strip():
                await analisar_e_desenhar(caixa.value.strip(), "manual")
        ui.button("Analisar este texto", icon="search", on_click=analisar_colado).classes("w-full").props("outline no-caps")

    with ui.expansion("Arquivo de GAMETs", icon="inventory_2").classes("w-full gv-card"):
        ui.label("GAMETs recolhidos do IPMA desde 14/10/2026. Para rever situações "
                 "passadas — não para planear um voo.").classes("gv-k")
        zona_arq = ui.column().classes("w-full")

        async def abrir_arquivo():
            zona_arq.clear()
            ok, idx = await run.io_bound(M.fetch_arquivo_indice)
            with zona_arq:
                if not ok:
                    ui.label(f"Não foi possível ler o arquivo: {idx}").classes("gv-k")
                    return
                # 4.7: calendário (só os dias com GAMETs, marcados) e, depois,
                # os GAMETs do dia. Dia = dia UTC do início da validade.
                por_dia = M.arquivo_por_dia(idx)
                d0, d1 = M.arquivo_dias_extremos(por_dia)
                if d1 is None:
                    ui.label("O arquivo ainda está vazio.").classes("gv-k")
                    return
                n = sum(len(v) for v in por_dia.values())
                ui.label(f"{n} GAMETs em {len(por_dia)} dias "
                         f"({d0[8:10]}/{d0[5:7]}/{d0[:4]} a {d1[8:10]}/{d1[5:7]}/{d1[:4]}). "
                         "Dias UTC, pelo início da validade.").classes("gv-k")
                qdias = [d.replace("-", "/") for d in por_dia]   # o QDate usa AAAA/MM/DD
                cal = ui.date(value=d1).classes("w-full gv-cal").props(
                    "dark minimal flat bordered color=primary event-color=primary first-day-of-week=1 "
                    f"navigation-min-year-month={d0[:7].replace('-', '/')} "
                    f"navigation-max-year-month={d1[:7].replace('-', '/')}")
                cal.props["options"] = qdias
                cal.props["events"] = qdias
                cal.props["locale"] = _QDATE_PT
                zona_dia = ui.column().classes("w-full gap-2")
                estado_arq = {"lista": [], "sel": None}

                def mostrar_dia():
                    zona_dia.clear()
                    dia = cal.value
                    with zona_dia:
                        if not dia or dia not in por_dia:
                            ui.label("Escolhe um dia com GAMETs (marcados no calendário).").classes("gv-k")
                            estado_arq.update(lista=[], sel=None)
                            return
                        lista = por_dia[dia]
                        ui.label(f"{dia[8:10]}/{dia[5:7]}/{dia[:4]} · {len(lista)} GAMET(s)").classes("gv-sec")
                        opc = {i: x["rotulo"] for i, x in enumerate(lista)}
                        # O mais recente do dia escolhido por defeito
                        sel = ui.select(opc, value=len(lista) - 1, label="GAMET").classes("w-full").props(
                            "dark outlined")
                        estado_arq.update(lista=lista, sel=sel)
                        ui.button("Carregar e analisar", icon="search", on_click=carregar).classes(
                            "w-full").props("outline no-caps")

                async def carregar():
                    sel = estado_arq["sel"]
                    if sel is None or sel.value is None:
                        return
                    e = estado_arq["lista"][sel.value]["entrada"]
                    ok2, txt = await run.io_bound(M.fetch_arquivo, e["ficheiro"])
                    if not ok2:
                        ui.notify(f"Não foi possível ler o GAMET: {txt}", type="negative")
                        return
                    txt = re.sub(r"\s+", " ", txt).strip()
                    caixa.value = txt
                    await analisar_e_desenhar(txt, "arquivo_hist", None, None, "", idx, e)
                    ui.run_javascript("window.scrollTo({top:0,behavior:'smooth'})")

                cal.on_value_change(lambda _: mostrar_dia())
                mostrar_dia()
        ui.button("Abrir arquivo", icon="folder_open", on_click=abrir_arquivo).props("flat no-caps")

    async def carregar_actual(ir_ao_ipma=False):
        try:
            g = await run.io_bound(obter_gamet_actual, ir_ao_ipma)
        except Exception as x:  # noqa: BLE001
            erro("**Não foi possível obter o GAMET.** Cola o texto em baixo.\n\n"
                 f"{_descr_excepcao(x)}")
            return
        if not g["texto"]:
            erro("**Não foi possível obter o GAMET.** Cola o texto em baixo.\n\n" + g["erro"])
            return
        caixa.value = g["texto"]
        await analisar_e_desenhar(g["texto"], g["fonte"], g["boletins"],
                                  g["boletins_at"], g["boletins_fonte"], None, None,
                                  g.get("arquivo"), g.get("ipma_consultado", True), g.get("recolha"))

    ui.button("Recarregar do IPMA", icon="refresh",
              on_click=lambda: carregar_actual(True)).classes("w-full").props("flat no-caps")
    await ui.context.client.connected()
    await carregar_actual()


def _descr_excepcao(x):
    """Tipo e mensagem da excepção (a do subprocesso, se veio do cpu_bound)."""
    tipo = getattr(x, "original_type", None) or type(x).__name__
    msg = getattr(x, "original_message", None)
    msg = str(x) if msg is None else msg
    return f"{tipo}: {msg}" if msg else tipo


def _msg_erro_analise(x):
    return ("**Não foi possível analisar este GAMET** — " + _descr_excepcao(x) + "\n\n"
            "Não há briefing para este texto: consulta o GAMET e os SIGMET/AIRMET "
            "no briefing oficial.")


def _gerar_pdf(*a):
    return M.generate_pdf(*a)


_STORAGE = bool(os.environ.get("STORAGE_SECRET"))

if __name__ in {"__main__", "__mp_main__"}:
    ui.run(title="LPPC GAMET – VFR", port=int(os.environ.get("PORT", 8080)), dark=True,
           reload=False, show=False, favicon="✈️",
           storage_secret=os.environ.get("STORAGE_SECRET"))
