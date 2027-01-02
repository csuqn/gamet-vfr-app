import streamlit as st
import html
import math
import re
import io
import time
import requests
try:
    import folium
    _FOLIUM_OK = True
except ImportError:
    _FOLIUM_OK = False
try:
    from streamlit_folium import st_folium   # (5.1.3) mapa que devolve o clique
    _ST_FOLIUM_OK = True
except ImportError:
    _ST_FOLIUM_OK = False
import matplotlib.pyplot as plt
try:
    import pandas as pd
    _PANDAS_OK = True
except ImportError:
    _PANDAS_OK = False
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from shapely.geometry import box, Polygon, MultiPolygon, Point, LineString
from shapely.ops import unary_union, polygonize
from dataclasses import dataclass, field, replace as _dc_replace
from collections import defaultdict
from datetime import datetime, timezone, timedelta

# -------------------------------------------------
# CONFIG
# -------------------------------------------------

APP_VERSION = "7.9"

st.set_page_config(page_title="LPPC GAMET – VFR", page_icon="✈️", layout="wide")

# Aspecto (2.2): pensado primeiro para o telemóvel. Cores da decisão com
# brilhos diferentes (não só matiz) e sempre com o nome escrito ao lado.
_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500;600&display=swap');
html, body, .stApp, .stMarkdown, button, input, select, textarea, label {
  font-family: 'IBM Plex Sans', system-ui, sans-serif !important; }
code, pre, .gv-mono { font-family: 'IBM Plex Mono', ui-monospace, monospace !important; }
#MainMenu, footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding: 0.75rem 1rem 3rem; max-width: 1100px; }
h3 { font-size: 0.8rem !important; letter-spacing: 0.1em; text-transform: uppercase;
     color: #8FA3B5 !important; font-family: 'IBM Plex Mono', monospace !important;
     font-weight: 600 !important; padding: 0.6rem 0 0.2rem !important; }
.gv-head { display:flex; align-items:center; gap:10px; padding: 6px 0 12px;
  border-bottom: 1px solid #22303C; margin-bottom: 4px; }
.gv-head b { font-size: 17px; letter-spacing: .04em; display:block; color:#E6EDF3; }
.gv-head small { font-family:'IBM Plex Mono',monospace; font-size:11px; color:#8FA3B5; letter-spacing:.06em; }
.gv-faixa { display:grid; grid-template-columns: repeat(3, minmax(0,1fr));
  border:1px solid #22303C; border-radius:12px; overflow:hidden; margin: 4px 0 10px; }
.gv-faixa div { padding: 9px 12px; display:flex; flex-direction:column; gap:2px; }
.gv-faixa div + div { border-left:1px solid #22303C; }
.gv-k { font-family:'IBM Plex Mono',monospace; font-size:10px; letter-spacing:.08em; color:#8FA3B5; }
.gv-v { font-family:'IBM Plex Mono',monospace; font-size:14px; font-weight:600; color:#E6EDF3; }
.gv-card { border-radius:14px; background:#15202A; border:1px solid #22303C; overflow:hidden; }
.gv-veredicto { padding:16px; display:flex; flex-direction:column; gap:12px; margin: 6px 0 12px; border-radius:14px; }
.gv-veredicto .gv-big { font-size:30px; font-weight:700; letter-spacing:.02em; }
.gv-barra { display:flex; height:10px; border-radius:5px; overflow:hidden; background:#22303C; }
.gv-leg { display:flex; gap:14px; flex-wrap:wrap; font-family:'IBM Plex Mono',monospace; font-size:12px; color:#D8DEE4; }
.gv-chip { flex-shrink:0; padding:5px 10px; border-radius:8px; font-weight:700; font-size:13px;
  letter-spacing:.04em; border:1px solid; white-space:nowrap; }
.gv-GO       { background:#11301F; color:#6FD39A; border-color:#23683F; }
.gv-MARGINAL { background:#3D3110; color:#F5CF6B; border-color:#7A6420; }
.gv-GO-COND  { background:#10223F; color:#8DB6FF; border-color:#2B4F8F; }
.gv-NO-GO    { background:#3A1414; color:#FF8A80; border-color:#7A2A26; }
.gv-regioes { display:grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap:12px; }
.gv-rtop { display:flex; align-items:center; justify-content:space-between; gap:10px;
  padding:12px 14px; }
.gv-rnome { font-weight:600; font-size:15px; color:#E6EDF3; line-height:1.3; }
.gv-metr { display:grid; grid-template-columns: repeat(3, minmax(0,1fr)); border-top:1px solid #22303C; }
.gv-metr div { padding:9px 14px; display:flex; flex-direction:column; gap:2px; }
.gv-metr div + div { border-left:1px solid #22303C; }
.gv-det { padding:9px 14px 11px; border-top:1px solid #22303C; font-size:13px; color:#C9D3DC; line-height:1.5; }
.gv-det .gv-mono { font-size:12px; color:#B7C4D0; }
.gv-ad { display:flex; align-items:center; justify-content:space-between; gap:12px; padding: 2px 2px 8px; }
.gv-tile { border-radius:12px; background:#15202A; border:1px solid #22303C; padding:12px 14px; }
.gv-tile .gv-v { font-size:20px; }
.gv-resto { font-family:'IBM Plex Mono',monospace; font-size:12px; color:#B7C4D0; line-height:1.4; }
.gv-nota { font-size:12px; line-height:1.5; color:#8FA3B5; margin-top: 18px; }
/* 5.1 — mapa em destaque, zonas numeradas e quadro por fenómeno */
.gv-porque { font-size:14px; line-height:1.45; color:#F3E3E1; margin-top:-4px; }
.gv-meu { border-radius:12px; background:#15202A; border:1px solid #2B3B4A; padding:10px 14px; margin: 2px 0 8px; }
.gv-zona { border-radius:14px; background:#15202A; border:1px solid #22303C; padding:14px; margin: 8px 0 12px; }
.gv-znome { font-weight:600; font-size:18px; color:#E6EDF3; }
.gv-mot { list-style:none; margin:10px 0 0; padding:0; display:flex; flex-direction:column; gap:6px;
  font-size:14px; line-height:1.4; color:#E6EDF3; }
.gv-mot li { display:flex; gap:8px; align-items:baseline; }
.gv-mot .gv-alc { color:#B7C4D0; font-size:13px; }
.gv-mot .gv-precip { color:#B7C4D0; }
.gv-horas { width:100%; border-collapse:collapse; margin:8px 0 4px; font-size:13px; }
.gv-horas th { text-align:left; color:#8FA3B5; font-weight:500; padding:3px 6px; border-bottom:1px solid #2A3A4A; }
.gv-horas td { padding:4px 6px; color:#D5DEE7; border-bottom:1px solid #1F2C38; vertical-align:top; }
.gv-horas td:first-child, .gv-horas td:last-child { white-space:nowrap; }
.gv-horas tr.gv-agora td { color:#FFFFFF; font-weight:600; }
.gv-horas tr.gv-passou td { color:#7D8E9E; }
.gv-onde { color:#B7C4D0; font-size:13px; margin:4px 0; }
.gv-pior { color:#8FA3B5; font-size:12px; }
.gv-agorabox { margin:10px 0 2px; border:1px solid #2B3B4A; border-radius:10px; overflow:hidden; }
.gv-agorabox > div { display:flex; align-items:center; justify-content:space-between; gap:10px; padding:8px 12px; }
.gv-ag1 { font-size:16px; font-weight:600; color:#E6EDF3; background:#1A2733; }
.gv-ag2 { font-size:13px; color:#8FA3B5; border-top:1px solid #22303C; }
.gv-ag2 .gv-chip { opacity:.75; transform:scale(.9); }
.gv-grupo { margin-top:12px; }
.gv-zcab { display:flex; align-items:baseline; gap:10px; flex-wrap:wrap; }
.gv-zk { font-size:13px; color:#8FA3B5; }
.gv-zdec { display:flex; align-items:center; justify-content:space-between; gap:10px; margin:12px 0 2px; }
.gv-zdec-r { font-size:13px; color:#8FA3B5; letter-spacing:.04em; }
.gv-zdec-d { font-size:28px; font-weight:700; line-height:1.1; }
.gv-zdec-n { font-size:13px; color:#9CD2FF; text-align:right; }
.gv-tl { position:relative; margin:26px 0 4px; }
.gv-tl-b { display:flex; height:28px; border-radius:6px; overflow:hidden; }
.gv-tl-s { display:flex; align-items:center; justify-content:center; font-size:11px; font-weight:700; }
.gv-tl-s.gv-NO-GO { background:#5A2323; color:#FF8A80; }
.gv-tl-s.gv-MARGINAL { background:#5A4A16; color:#FFD166; }
.gv-tl-s.gv-GO-COND { background:#1E3A66; color:#9CC3FF; }
.gv-tl-s.gv-GO { background:#17432A; color:#6EE7A0; }
.gv-tl-s + .gv-tl-s { border-left:1px solid #0E1117; }
.gv-tl-p { opacity:.45; }
.gv-tl-m { position:absolute; top:-4px; bottom:-4px; width:2px; background:#FFFFFF; }
.gv-tl-ml { position:absolute; top:-20px; font-size:11px; color:#FFFFFF; transform:translateX(-50%); white-space:nowrap; }
.gv-tl-x { position:relative; height:16px; font-size:11px; color:#8FA3B5; margin:0 10px; }
.gv-tl-x span { position:absolute; transform:translateX(-50%); }
.gv-tl-n { font-size:12px; color:#8FA3B5; margin:4px 0 0; }
.gv-ztit { font-size:12px; font-weight:600; letter-spacing:.06em; color:#9CD2FF; margin:16px 0 6px; }
.gv-ztit-p { color:#7D8E9E; }
.gv-zpassou { opacity:.5; }
.gv-lin { display:flex; align-items:center; justify-content:space-between; gap:10px;
  padding:8px 10px; border-radius:8px; background:#1A2733; margin-bottom:6px; }
.gv-lin-f { font-size:12px; color:#8FA3B5; }
.gv-lin-v { font-size:16px; font-weight:600; color:#E6EDF3; }
.gv-lin-l { font-size:12px; color:#8FA3B5; }
.gv-lin .gv-chip { flex-shrink:0; }
.gv-zinfo { font-size:13px; color:#B7C4D0; margin:6px 2px; }
/* 7.6.2 — precipitação em destaque no painel da zona (só apresentação) */
.gv-zprec { border-radius:8px; background:#172A3A; border:1px solid #2E4A63; padding:8px 10px; margin:8px 0 6px; }
.gv-zprec-l { font-size:12px; font-weight:600; letter-spacing:.04em; color:#9CD2FF; }
.gv-zprec-v { font-size:16px; font-weight:600; color:#E6EDF3; margin-top:2px; }
.gv-zprec-n { font-size:14px; color:#F1E7C8; margin-top:4px; }
.gv-zprec-f { font-size:12px; color:#8FA3B5; margin-top:4px; }
.gv-gtit { font-size:12px; font-weight:600; letter-spacing:.04em; color:#9CD2FF; text-transform:uppercase; }
.gv-grupo .gv-mot { margin-top:6px; }
.gv-grupo.gv-passou .gv-gtit { color:#7D8E9E; }
.gv-grupo.gv-passou .gv-mot { color:#8FA3B5; }
.gv-pt { flex-shrink:0; width:8px; height:8px; border-radius:2px; display:inline-block; }
.gv-pts { margin-top:10px; font-size:13px; color:#C9D3DC; }
.gv-pts summary { cursor:pointer; color:#9CD2FF; min-height:32px; display:flex; align-items:center; }
.gv-pts p { margin:4px 0 0; line-height:1.6; }
.gv-quadro { border:1px solid #22303C; border-radius:14px; overflow-x:auto; }
.gv-qgrid { display:grid; min-width:100%; }
.gv-qh { padding:8px 6px; text-align:center; background:#121B24; border-bottom:1px solid #22303C; }
.gv-qh.gv-k { text-align:left; padding-left:10px; }
.gv-qz { font-family:'IBM Plex Mono',monospace; font-size:11px; font-weight:600; letter-spacing:.06em; }
.gv-qr { padding:8px 8px; font-size:12.5px; font-weight:600; color:#E6EDF3; border-bottom:1px solid #1C2833; }
.gv-qc { padding:8px 2px; font-family:'IBM Plex Mono',monospace; font-size:10.5px; text-align:center; overflow-wrap:break-word;
  border-bottom:1px solid #1C2833; display:flex; align-items:center; justify-content:center; line-height:1.25; }
.gv-qnada { color:#5D7183; }
.gv-qsel { background:#1E2C3A; }
.gv-qnota { font-size:12px; line-height:1.5; color:#8FA3B5; margin: 6px 0 12px; }
.gv-legmapa { display:inline-flex; flex-wrap:wrap; gap:6px 14px; margin:8px 0 10px;
  padding:7px 12px; border-radius:10px; background:#0E151C; border:1px solid #22303C;
  font-family:'IBM Plex Mono',monospace; font-size:12px; color:#E6EDF3; }
.gv-legmapa span { display:flex; align-items:center; gap:6px; }
.gv-legmapa i { display:inline-block; width:12px; height:12px; border-radius:3px; }
.gv-quadro-vazio { border:1px solid #22303C; border-radius:14px; padding:14px; color:#C9D3DC; margin-bottom:12px; }
div[data-testid="stDownloadButton"] button, div[data-testid="stButton"] button { min-height: 44px; }
</style>
"""
st.markdown(_CSS, unsafe_allow_html=True)
st.markdown(
    '<div class="gv-head">'
    '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#7CC4FF" '
    'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M2 16l20-6-20-6 4 6-4 6z"></path><path d="M6 10h8"></path></svg>'
    f'<div><b>LPPC GAMET</b><small>BRIEFING VFR · v{APP_VERSION}</small></div></div>',
    unsafe_allow_html=True)

# Ordem no ecrã: briefing primeiro, controlos (texto, arquivo, ligação ao
# IPMA) no fim. Os contentores são criados já nesta ordem e preenchidos
# depois — o Streamlit mostra-os pela ordem em que foram criados.
_c_brief = st.container()
_c_ctrl = st.container()

# -------------------------------------------------
# IPMA SELF-BRIEFING — fetch automático
# -------------------------------------------------

_IPMA_BASE = "https://brief-ng.ipma.pt"

# Candidatos de endpoint, por ordem de tentativa. O IPMA já mudou o caminho
# pelo menos uma vez (showsigmet.php deixou de existir → 404), pelo que a
# app tenta vários em vez de depender de um só. Podes acrescentar aqui o
# endpoint correcto se descobrires um novo.
_GAMET_ENDPOINTS = [
    # O IPMA migrou o Self-Briefing para uma single-page app
    # (brief-ng.ipma.pt/#showSIGMET). Os antigos .php na raiz deixaram de
    # existir; o conteúdo passou a ser servido a partir de /pages/actuals/.
    "/pages/actuals/sigmet.php",
    "/pages/actuals/gamet.php",
    "/api/sigmet",
    "/api/gamet",
    "/api/bulletins/sigmet",
    # Legado — mantidos por segurança caso o IPMA reverta
    "/showsigmet.php",
    "/showgamet.php",
]

# Parâmetros extra que a SPA envia. Não parecem ser obrigatórios, mas
# imitar o pedido real reduz o risco de o servidor recusar.
_GAMET_PARAMS = {
    "hash_link":  "#showSIGMET",
    "_page_hash": "showSIGMET",
}

# Horas UTC de emissão do GAMET (0300, 0900, 1500, 2100Z)
_GAMET_HOURS = [3, 9, 15, 21]

def next_gamet_time() -> datetime:
    """Calcula o próximo momento de emissão do GAMET em UTC."""
    now = datetime.now(timezone.utc)
    for h in _GAMET_HOURS:
        candidate = now.replace(hour=h, minute=5, second=0, microsecond=0)
        if candidate > now:
            return candidate
    # Nenhum hoje — próximo é amanhã às 03Z
    tomorrow = now + timedelta(days=1)
    return tomorrow.replace(hour=3, minute=5, second=0, microsecond=0)

def format_countdown(dt: datetime) -> str:
    """Formata tempo restante até dt em hh:mm:ss."""
    delta = dt - datetime.now(timezone.utc)
    total = max(0, int(delta.total_seconds()))
    h, rem = divmod(total, 3600)
    m, s   = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"

def extract_gamet_from_html(raw: str) -> str:
    """
    Isola o bloco 'LPPC GAMET ... =' de uma resposta do IPMA.

    Funciona com HTML (páginas antigas) e com JSON (API da nova
    single-page app), porque em ambos os casos o texto do GAMET aparece
    literalmente na resposta — basta remover marcação, escapes e ruído
    antes de o procurar.

    Devolve o texto do GAMET, ou "" se não encontrar.
    """
    text = raw
    # Escapes típicos de JSON
    text = text.replace("\\n", " ").replace("\\r", " ").replace('\\"', '"')
    text = text.replace("\\/", "/")
    # Marcação HTML e entidades
    text = re.sub(r"<[^>]+>", " ", text)
    text = text.replace("&nbsp;", " ").replace("&amp;", "&")
    text = re.sub(r"\s+", " ", text).strip()
    m = re.search(r"(LPPC\s+GAMET\s+(?:AMD\s+|COR\s+)?VALID\s+.+?=)", text, re.DOTALL)
    return m.group(1).strip() if m else ""

# Última página recebida com GAMET ("raw") e, quando a página respondeu mas
# ainda sem o GAMET novo, essa página ("sem_gamet") — traz os SIGMETs.
_IPMA_LAST = {"raw": "", "at": None, "sem_gamet": ""}

# Arquivo dos GAMETs/SIGMETs recolhidos de 15 em 15 min pelo GitHub Actions
# (ramo "dados"). Lido por raw.githubusercontent.com — sem passar pela API
# do GitHub, que tem limite de pedidos.
# (7.6.5, provisório) Abrir com o arquivo em vez de esperar pelo IPMA
_ARQUIVO_PRIMEIRO = True
_ARQUIVO_BASE = "https://raw.githubusercontent.com/csuqn/gamet-vfr-app/dados/"


def fetch_arquivo(caminho: str) -> tuple:
    """(ok, texto|erro) de um ficheiro do arquivo."""
    try:
        resp = requests.get(_ARQUIVO_BASE + caminho, timeout=8,
                            headers={"User-Agent": f"GAMET-Decoder/{APP_VERSION}"})
    except requests.RequestException as e:
        return False, f"erro de ligação ({type(e).__name__})"
    if resp.status_code != 200:
        return False, f"HTTP {resp.status_code}"
    return True, resp.text


def fetch_arquivo_indice() -> tuple:
    """(ok, índice|erro) — o índice é um JSON com listas 'gamets' e 'sigmets'."""
    import json
    ok, txt = fetch_arquivo("indice.json")
    if not ok:
        return False, txt
    try:
        dados = json.loads(txt)
    except ValueError:
        return False, "índice ilegível"
    if not isinstance(dados, dict) or not isinstance(dados.get("gamets"), list):
        return False, "índice com formato inesperado"
    dados.setdefault("sigmets", [])
    return True, dados


# (7.8, pedido do Duarte a 1-jan-2027) Sinal de vida da recolha: cada máquina que
# recolhe grava a hora em recolha/<origem>.json sempre que a página do IPMA
# responde (scripts/recolher_gamet.py). Um ficheiro por máquina, para as duas
# nunca entrarem em conflito no git.
_RECOLHA_ORIGENS = ("casa", "github")


def fetch_sinais_recolha() -> list:
    """Os sinais legíveis ([] se não houver nenhum ou se não se conseguir ler)."""
    import json
    out = []
    for origem in _RECOLHA_ORIGENS:
        ok, txt = fetch_arquivo(f"recolha/{origem}.json")
        if not ok:
            continue
        try:
            d = json.loads(txt)
        except ValueError:
            continue
        if isinstance(d, dict):
            out.append(d)
    return out


def estado_recolha(sinais, ficheiros, agora=None):
    """
    Resume os sinais: {"em": última vez que o IPMA respondeu a uma recolha,
    "boletins_em": última vez que a página trazia boletins LPPC e ficaram todos
    guardados, ou None}. None se não houver sinal legível.

    `ficheiros`: os SIGMET/AIRMET do índice que a app está a usar. Um sinal que
    refira um boletim que não está lá (índice mais antigo do que o sinal) não
    serve para dizer que não há SIGMETs, nem nenhum outro: a app sabe que lhe falta
    um. O mesmo se um sinal diz que viu um boletim que não ficou guardado ("falta")
    depois da hora do outro. Horas no futuro são ignoradas.
    """
    agora = agora or datetime.now(timezone.utc)

    def hora(v):
        try:
            h = datetime.strptime(v, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
        except (TypeError, ValueError):
            return None
        return h if h <= agora + timedelta(minutes=5) else None

    em, bol, faltas, desconhecido = [], [], [], False
    for s in sinais or []:
        h = hora(s.get("em"))
        if h is None:
            continue
        em.append(h)
        b, ultimo = hora(s.get("boletins_em")), s.get("ultimo_boletim", "")
        if s.get("falta"):
            faltas.append(h)
        elif ultimo is not None and ultimo not in (ficheiros or ()):
            desconhecido = True
        elif b:
            bol.append(b)
    bol = [] if desconhecido else [b for b in bol if all(b > f for f in faltas)]
    return {"em": max(em), "boletins_em": max(bol, default=None)} if em else None


_DIA_RE = re.compile(r"^\d{4}-\d{2}-\d{2}")


def arquivo_por_dia(indice):
    """
    GAMETs do arquivo agrupados por dia, para o calendário do painel
    "Arquivo de GAMETs" (4.7; Streamlit e NiceGUI). Pura (sem rede); fica
    nesta secção porque o painel do Streamlit corre antes de o motor estar
    definido. Testada com o fixture `net` (tests/test_v47.py).

    Devolve {"AAAA-MM-DD": [{"entrada": e, "rotulo": "09–15Z"}, …]}, com as
    entradas de cada dia por ordem cronológica (início da validade e, dentro
    do mesmo início, hora de recolha). O dia é o dia UTC do INÍCIO da
    validade (um GAMET 2100/0300 fica no dia das 21Z); sem início, o dia da
    recolha. Entradas sem nenhuma das duas datas não têm dia e ficam de fora.

    Rótulo = validade (+ AMD/COR); várias emissões do mesmo período (mesmo
    início, fim e tipo) numeram-se pela ordem de recolha ("(2.ª emissão)").
    Sem início legível: "validade ilegível (recolhido às HH:MMZ)".
    """
    from collections import defaultdict
    from datetime import date as _date
    entradas = []
    for e in (indice or {}).get("gamets", []):
        if not isinstance(e, dict) or not e.get("ficheiro"):
            continue
        dia = e.get("inicio") or e.get("recolhido") or ""
        if not isinstance(dia, str) or not _DIA_RE.match(dia):
            continue
        try:
            _date.fromisoformat(dia[:10])
        except ValueError:      # "2026-13-45": sem dia legível
            continue
        entradas.append((dia[:10], e))

    def _chave(e):
        return (e.get("inicio"), e.get("fim"), e.get("tipo", "GAMET"))

    total = defaultdict(int)
    for _, e in entradas:
        if e.get("inicio"):
            total[_chave(e)] += 1
    vistos = defaultdict(int)
    rotulos = {}
    for _, e in sorted(entradas, key=lambda t: t[1].get("recolhido") or ""):
        tipo = e.get("tipo", "GAMET")
        ini, fim = e.get("inicio") or "", e.get("fim") or ""
        if not ini:
            rec = e.get("recolhido") or ""
            rot = "validade ilegível" + (f" (recolhido às {rec[11:16]}Z)" if rec[11:16] else "")
        else:
            rot = f"{ini[11:13]}–{fim[11:13] or '??'}Z"
        if tipo != "GAMET":
            rot += f" {tipo}"
        if ini and total[_chave(e)] > 1:
            vistos[_chave(e)] += 1
            rot += f" ({vistos[_chave(e)]}.ª emissão)"
        rotulos[id(e)] = rot

    por_dia = defaultdict(list)
    for dia, e in sorted(entradas, key=lambda t: (t[1].get("inicio") or t[1].get("recolhido") or "",
                                                  t[1].get("recolhido") or "")):
        por_dia[dia].append({"entrada": e, "rotulo": rotulos[id(e)]})
    return dict(sorted(por_dia.items()))


def arquivo_dias_extremos(por_dia):
    """(primeiro, último) dia com GAMETs ("AAAA-MM-DD"), ou (None, None)."""
    dias = sorted(por_dia or {})
    return (dias[0], dias[-1]) if dias else (None, None)


def arquivo_dia_mais_proximo(por_dia, dia):
    """
    O dia com GAMETs mais próximo de `dia` ("AAAA-MM-DD" ou date) — o próprio,
    se tiver. Em empate, o mais recente. None se o arquivo estiver vazio.
    """
    from datetime import date as _date
    if not por_dia:
        return None
    alvo = _date.fromisoformat(dia if isinstance(dia, str) else dia.isoformat())
    return min(por_dia, key=lambda d: (abs((_date.fromisoformat(d) - alvo).days),
                                       -_date.fromisoformat(d).toordinal()))

# O "=" final NÃO é obrigatório: os primeiros SIGMET/AIRMET reais na página
# do IPMA (17-out-2026, SIGMET T01 e AIRMET 1) vinham sem ele, e até à 2.6 o
# "=" obrigatório fazia a app não os ver e dizer "sem SIGMET" (erro
# optimista). O boletim acaba no "=", no início do boletim seguinte ou no fim
# do bloco.
_BULLETIN_RE = re.compile(
    r"(LPPC\s+(?:SIGMET|AIRMET)\s+\S+\s+VALID\s+\d{6}/\d{6}.*?"
    r"(?:=|(?=\s*LPPC\s+(?:SIGMET|AIRMET|GAMET)\s)|\s*$))", re.DOTALL)


def extract_bulletins_from_html(raw: str) -> list:
    """
    SIGMET/AIRMET LPPC presentes na página do IPMA (um por bloco <pre>;
    se a página não tiver blocos, procura no texto todo).
    """
    def _limpar(t):
        t = t.replace("\\n", " ").replace("\\r", " ").replace('\\"', '"').replace("\\/", "/")
        t = re.sub(r"<[^>]+>", " ", t).replace("&nbsp;", " ").replace("&amp;", "&")
        return re.sub(r"\s+", " ", t).strip()
    blocos = re.findall(r"<pre[^>]*>(.*?)</pre>", raw or "", re.DOTALL | re.IGNORECASE) or [raw or ""]
    out = []
    for bl in blocos:
        for m in _BULLETIN_RE.finditer(_limpar(bl)):
            b = m.group(1).strip()
            if b not in out:
                out.append(b)
    return out


def fetch_gamet_ipma(custom_url: str = "", desistir_cedo: bool = False) -> tuple:
    """
    Carrega o GAMET do LPPC do Self-Briefing IPMA (endpoint público).

    Tenta vários endpoints conhecidos, porque o IPMA já alterou o caminho no
    passado. Se `custom_url` for indicado, é usado em exclusivo.
    `desistir_cedo` (7.6.5, as duas interfaces): os endereços são todos do mesmo
    servidor; se um não aceita a ligação a tempo, não se espera pelos outros (até
    70 s). A recolha continua a tentar todos.

    Devolve (sucesso: bool, texto_ou_erro: str).
    """
    urls = [custom_url] if custom_url else [_IPMA_BASE + p for p in _GAMET_ENDPOINTS]

    attempts = []       # diagnóstico por URL
    reached_ok = False  # algum endpoint respondeu 200?
    _IPMA_LAST["sem_gamet"] = ""

    for url in urls:
        # Se o URL já traz query string própria (ex.: colado do browser),
        # não impomos os nossos parâmetros — só acrescentamos o
        # cache-buster, que é inofensivo.
        if "?" in url:
            params = {"_": int(time.time() * 1000)}
        else:
            params = dict(_GAMET_PARAMS, _=int(time.time() * 1000))
        try:
            resp = requests.get(
                url,
                params=params,
                headers={
                    "User-Agent": f"Mozilla/5.0 (compatible; GAMET-Decoder/{APP_VERSION})",
                    # A SPA envia estes — alguns servidores recusam pedidos
                    # que não pareçam vir da própria página
                    "Referer": f"{_IPMA_BASE}/",
                    "X-Requested-With": "XMLHttpRequest",
                    "Accept": "text/html, */*; q=0.01",
                },
                timeout=10,
            )
        except requests.RequestException as e:
            attempts.append(f"{url} → erro de ligação ({type(e).__name__})")
            if desistir_cedo and isinstance(e, requests.ConnectTimeout):
                break
            continue

        if resp.status_code != 200:
            attempts.append(f"{url} → HTTP {resp.status_code}")
            continue

        reached_ok = True
        gamet = extract_gamet_from_html(resp.text)
        if gamet:
            # A mesma página traz os SIGMET/AIRMET em vigor — guardada para
            # extract_bulletins_from_html, sem um segundo pedido ao IPMA
            _IPMA_LAST["raw"] = resp.text
            _IPMA_LAST["at"] = datetime.now(timezone.utc)
            return True, gamet
        # Página certa sem GAMET (janela antes da emissão): guarda-se a
        # primeira que traga boletins LPPC, para não perder os SIGMETs
        if not _IPMA_LAST["sem_gamet"] and extract_bulletins_from_html(resp.text):
            _IPMA_LAST["sem_gamet"] = resp.text
        attempts.append(f"{url} → respondeu, mas sem GAMET do LPPC no conteúdo")

    detail = "\n".join(f"• {a}" for a in attempts)
    if reached_ok:
        return False, (
            "O IPMA respondeu, mas não foi encontrado nenhum GAMET do LPPC no "
            "conteúdo. O GAMET pode ainda não estar emitido, ou o formato da "
            "página mudou.\n\n" + detail
        )
    return False, (
        "Não foi possível obter o GAMET de nenhum endpoint conhecido do IPMA. "
        "O endereço do serviço pode ter mudado — usa o campo de texto abaixo "
        "para colar o GAMET manualmente, ou indica o novo URL nas opções "
        "avançadas.\n\n" + detail
    )


# -------------------------------------------------
# UI — carregamento automático
# -------------------------------------------------

def _carregar_do_ipma():
    """Fetch do IPMA e actualização da sessão. Devolve (ok, texto|erro)."""
    ok, result = fetch_gamet_ipma(st.session_state.get("ipma_custom_url", ""), desistir_cedo=True)
    st.session_state["_ipma_consultado"] = True
    agora_txt = datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%MZ")
    if ok:
        st.session_state["gamet_loaded"]    = result
        st.session_state["gamet_loaded_at"] = agora_txt
        st.session_state["gamet_fonte"]     = "ipma"
        # Analisa logo — no telemóvel não deve ser preciso carregar num botão
        st.session_state["_active_gamet_text"] = result.strip()
        st.session_state["ipma_boletins_fonte"] = "página do IPMA"
        st.session_state["ipma_boletins"]    = extract_bulletins_from_html(_IPMA_LAST["raw"])
        st.session_state["ipma_boletins_at"] = _IPMA_LAST["at"]
        st.session_state.pop("gamet_fetch_error", None)
        st.session_state.pop("_tentar_recurso", None)
    else:
        # Guardar o erro para o mostrar no expander — antes falhava em
        # silêncio e o utilizador só via a caixa de texto vazia
        st.session_state["gamet_fetch_error"] = result
        # Recurso ao arquivo (último GAMET ainda em vigor). Só pode correr
        # depois de o motor estar definido — ver o início de # EXECUÇÃO.
        st.session_state["_tentar_recurso"] = True
        # SIGMETs da página, se respondeu sem GAMET (janela antes da emissão)
        st.session_state["_pagina_sem_gamet"] = extract_bulletins_from_html(_IPMA_LAST["sem_gamet"])
        st.session_state["_pagina_sem_gamet_at"] = (
            datetime.now(timezone.utc) if _IPMA_LAST["sem_gamet"] else None)
    return ok, result


# Ao arrancar, se não há GAMET em sessão: primeiro o arquivo (7.6.5, pedido do
# Duarte a 25-dez-2026 — com o IPMA sem responder a app demorava mais de 1 min a
# abrir). O arquivo lê-se em # EXECUÇÃO; só se não tiver um GAMET em vigor é que
# se vai ao IPMA. "Recarregar do IPMA" vai sempre ao IPMA. Provisório: para
# voltar ao IPMA primeiro, _ARQUIVO_PRIMEIRO = False (na secção de rede).
if "gamet_loaded" not in st.session_state and "gamet_fetch_error" not in st.session_state:
    if _ARQUIVO_PRIMEIRO and not st.session_state.get("_ipma_consultado"):
        st.session_state["_tentar_recurso"] = True
    else:
        with st.spinner("A carregar GAMET do Self-Briefing IPMA..."):
            _carregar_do_ipma()

with _c_ctrl:
    st.subheader("GAMET e arquivo")
    with st.expander("📡 Ligação ao IPMA", expanded=bool(st.session_state.get("gamet_fetch_error"))
                     and st.session_state.get("gamet_fonte") != "arquivo_recurso"):
        col_btn, col_next = st.columns([1, 2])
        with col_btn:
            if st.button("🔄 Recarregar do IPMA"):
                with st.spinner("A ligar ao IPMA..."):
                    ok, result = _carregar_do_ipma()
                if ok:
                    st.success("✅ GAMET actualizado!")
        with col_next:
            nxt = next_gamet_time()
            st.info(f"⏭️ Próximo GAMET esperado: **{nxt.strftime('%H:%MZ')}** "
                    f"(em {format_countdown(nxt)})")

        if st.session_state.get("gamet_fetch_error"):
            if st.session_state.get("gamet_fonte") == "arquivo_recurso":
                st.info("O IPMA não tem GAMET publicado neste momento — está "
                        "carregado o último GAMET do arquivo ainda em vigor.\n\n"
                        + st.session_state["gamet_fetch_error"])
            else:
                st.error(st.session_state["gamet_fetch_error"])

        if "gamet_loaded_at" in st.session_state:
            st.caption(f"⏱️ Carregado às {st.session_state['gamet_loaded_at']}")

        # Permite apontar para um endpoint novo sem editar o código — útil
        # quando o IPMA muda o caminho do serviço
        custom = st.text_input(
            "🔧 URL alternativo do IPMA (opcional)",
            value=st.session_state.get("ipma_custom_url", ""),
            placeholder=f"{_IPMA_BASE}/novo_endpoint.php",
            help="Se o IPMA mudar o endereço do serviço, cola aqui o URL correcto. "
                 "Deixa vazio para tentar os endpoints conhecidos.",
        )
        if custom != st.session_state.get("ipma_custom_url", ""):
            st.session_state["ipma_custom_url"] = custom

        st.caption(
            "Se o carregamento automático falhar, podes sempre colar o texto do "
            "GAMET manualmente na caixa abaixo — a app funciona na mesma."
        )

    # ---- Arquivo de GAMETs ----
    # Os GAMETs e SIGMETs recolhidos de 15 em 15 min pelo GitHub Actions. Para
    # rever situações passadas — NÃO para planear um voo com um GAMET antigo.
    @st.cache_data(ttl=300, show_spinner=False)
    def _indice_arquivo():
        return fetch_arquivo_indice()

    @st.cache_data(ttl=300, show_spinner=False)
    def _sinais_recolha():
        return fetch_sinais_recolha()

    def _boletins_arquivo_recentes(agora):
        """SIGMETs arquivados nas últimas 24 h (incl. expirados) — servem para
        saber se um SIGMET referido no GAMET já terminou. Sem arquivo → None.
        (Chamada só depois de o motor estar definido.)"""
        try:
            ok, idx = _indice_arquivo()
        except Exception:  # noqa: BLE001
            return None
        return boletins_arquivados(idx, agora) if ok else None


    with st.expander("📚 Arquivo de GAMETs"):
        st.caption("GAMETs recolhidos automaticamente do IPMA desde 14/10/2026 "
                   "(com os SIGMETs emitidos). Serve para consultar e analisar "
                   "situações passadas — **não** para planear um voo.")
        if st.button("📂 Abrir arquivo") or st.session_state.get("_arquivo_aberto"):
            st.session_state["_arquivo_aberto"] = True
            _ok_idx, _idx = _indice_arquivo()
            if not _ok_idx:
                st.error(f"Não foi possível ler o arquivo: {_idx}")
            elif not _idx["gamets"]:
                st.info("O arquivo ainda está vazio.")
            else:
                # 4.7: calendário (dia UTC do início da validade) e, depois, os
                # GAMETs desse dia. A lógica está no motor (arquivo_por_dia).
                _por_dia = arquivo_por_dia(_idx)
                _d0, _d1 = arquivo_dias_extremos(_por_dia)
                _lista, _rot = [], {}
                if _d0 is None:
                    st.info("O arquivo não tem GAMETs com data legível.")
                else:
                    from datetime import date as _date
                    _min, _max = _date.fromisoformat(_d0), _date.fromisoformat(_d1)
                    _sel = st.session_state.get("_arquivo_dia")
                    if not (_sel and _min <= _sel <= _max):
                        # Primeira abertura (ou índice novo): o dia mais recente
                        st.session_state["_arquivo_dia"] = _max
                    st.caption(f"{sum(len(v) for v in _por_dia.values())} GAMETs em "
                               f"{len(_por_dia)} dias, de {_min:%d/%m/%Y} a {_max:%d/%m/%Y}.")
                    _dia_d = st.date_input("Dia (UTC, início da validade)", min_value=_min,
                                           max_value=_max, format="DD/MM/YYYY", key="_arquivo_dia")
                    _dia = _dia_d.isoformat() if _dia_d else None
                    if _dia and _dia not in _por_dia:
                        _prox = arquivo_dia_mais_proximo(_por_dia, _dia)
                        _p = _date.fromisoformat(_prox)
                        st.info(f"Não há GAMETs arquivados a {_dia_d:%d/%m/%Y}. "
                                f"O dia com GAMETs mais próximo é {_p:%d/%m/%Y} "
                                f"({len(_por_dia[_prox])} GAMET(s)).")
                        st.button(f"Ver {_p:%d/%m/%Y}",
                                  on_click=lambda d=_p: st.session_state.update(_arquivo_dia=d))
                    elif _dia:
                        # Mais recente primeiro, como até à 4.6
                        _lista = [x["entrada"] for x in reversed(_por_dia[_dia])]
                        _rot = {x["entrada"]["ficheiro"]: x["rotulo"] for x in _por_dia[_dia]}

                def _rotulo(e):
                    return _rot[e["ficheiro"]]
                if _lista:
                    _esc = st.selectbox("GAMET", range(len(_lista)), format_func=lambda i: _rotulo(_lista[i]))
                    if st.button("Carregar e analisar este GAMET"):
                        _ok_t, _txt = fetch_arquivo(_lista[_esc]["ficheiro"])
                        if not _ok_t:
                            st.error(f"Não foi possível ler o GAMET: {_txt}")
                        else:
                            _txt = re.sub(r"\s+", " ", _txt).strip()
                            st.session_state["gamet_loaded"] = _txt
                            st.session_state["gamet_loaded_at"] = f"arquivo ({_rotulo(_lista[_esc])})"
                            st.session_state["gamet_fonte"] = "arquivo_hist"
                            st.session_state["arquivo_entrada"] = _lista[_esc]
                            st.session_state["arquivo_indice"] = _idx
                            st.session_state["_active_gamet_text"] = _txt
                            st.rerun()

    # Preencher text_area com GAMET carregado (ou vazio para input manual)
    _default = st.session_state.get("gamet_loaded", "")

    gamet_text = st.text_area(
        "Texto do GAMET (LPPC) — carregado automaticamente ou cole aqui",
        value=_default,
        height=200,
    )

# -------------------------------------------------
# GEOGRAFIA — área do GAMET, costa e fronteira
# -------------------------------------------------
# Fonte dos limites: eAIP Portugal, ENR 2.1 (27-NOV-2025). O GAMET LPPC
# cobre a área continental abaixo do FL150, que corresponde aos sectores
# INFERIORES da FIR (ENR 2.1.3, SFC–FL245): NORTH LOWER (3.1), CENTRE
# LOWER (6.1) e SOUTH LOWER (8.1). Os sectores superiores incluem espaço
# aéreo delegado sobre Espanha e não servem para isto — até à 1.0 a app
# usava, por engano, dois vértices deles (415203N 0085037W e 403856N
# 0091500W) e um limite sudoeste simplificado.

def _dms(token):
    """'415308N0085015W' (ou com espaço) → (lon, lat) em graus decimais."""
    m = re.fullmatch(r"(\d{2})(\d{2})(\d{2})N\s*(\d{3})(\d{2})(\d{2})W", token.strip())
    if not m:
        raise ValueError(f"coordenada inválida: {token!r}")
    g = [int(v) for v in m.groups()]
    return (-(g[3] + g[4] / 60 + g[5] / 3600), g[0] + g[1] / 60 + g[2] / 3600)

def _dms_list(raw):
    return [_dms(t) for t in raw.split()]

# -------------------------------------------------
# LINHA DE COSTA
# -------------------------------------------------
# Costa continental portuguesa, do Guadiana (Vila Real de Santo António)
# ao Minho (Caminha), com 67 pontos e espaçamento médio de ~12 km.
# Fonte: NAV Portugal (dados fornecidos pelo utilizador).
_COASTLINE_RAW = (
    "370943N0072400W 371035N0072708W 370932N0073135W 370741N0073559W "
    "370431N0074045W 365750N0075207W 365741N0075334W 365804N0075516W "
    "370133N0080149W 370404N0080623W 370524N0081101W 370421N0081804W "
    "370550N0082148W 370508N0082555W 370629N0083142W 370712N0083707W "
    "370448N0084006W 370343N0084728W 370231N0085157W 365943N0085652W "
    "370119N0085944W 371148N0085508W 371906N0085238W 372654N0084813W "
    "373600N0084914W 374451N0084849W 375319N0084813W 375704N0085311W "
    "380925N0084724W 382111N0084736W 382924N0085433W 382439N0091156W "
    "382451N0091317W 383305N0091139W 383940N0091535W 384026N0091934W "
    "384128N0092449W 384138N0092752W 384239N0092921W 384630N0093003W "
    "385344N0092641W 390433N0092526W 391030N0092151W 391622N0092018W "
    "392109N0092344W 392134N0092440W 392215N0092403W 392313N0092038W "
    "392415N0091633W 393053N0090911W 393451N0090636W 394552N0090203W "
    "400044N0085452W 400834N0085233W 401054N0085432W 402639N0084838W "
    "403837N0084546W 405721N0083932W 410756N0084020W 411433N0084349W "
    "412217N0084613W 412453N0084734W 413019N0084730W 414033N0085040W "
    "414508N0085303W 415021N0085241W 415220N0085233W"
)

_COAST_POINTS = _dms_list(_COASTLINE_RAW)
COASTLINE = LineString(_COAST_POINTS)

# -------------------------------------------------
# FRONTEIRA TERRESTRE PORTUGAL–ESPANHA
# -------------------------------------------------
# O ENR 2.1 define o troço terrestre só como "along Portuguese/Spanish
# border", sem coordenadas intermédias. Construção:
#
# 1. Traçado base: Natural Earth 1:10m, "admin_0_boundary_lines_land"
#    (domínio público), simplificado a 0,002°. Vai de junto à foz do
#    Guadiana até V. N. de Cerveira — não inclui os estuários.
# 2. Âncoras oficiais: os pontos do ENR 2.1 onde um espaço aéreo começa
#    ou acaba "along Portuguese/Spanish border" estão, por definição, na
#    fronteira. A linha é forçada a passar exactamente por eles. Antes do
#    ajuste a Natural Earth desviava-se deles 0,04–3,3 km.
# 3. Extremos: foz do Minho (415308N 0085015W) e foz do Guadiana
#    (370730N 0072318W), também do ENR 2.1.
_BORDER_RAW = (
    "-7.4144,37.1928 -7.4342,37.2593 -7.4276,37.2745 -7.4374,37.3073 "
    "-7.4450,37.3868 -7.4623,37.4179 -7.4600,37.4291 -7.4689,37.4756 "
    "-7.4759,37.4943 -7.5063,37.5181 -7.5154,37.5293 -7.5237,37.5557 "
    "-7.5291,37.5567 -7.5297,37.5672 -7.5158,37.5809 -7.5125,37.5904 "
    "-7.5143,37.6014 -7.5049,37.6064 -7.4716,37.6369 -7.4576,37.7001 "
    "-7.4440,37.7302 -7.4263,37.7506 -7.3344,37.8119 -7.3069,37.8508 "
    "-7.2958,37.8849 -7.2739,37.9315 -7.2686,37.9492 -7.2727,37.9770 "
    "-7.2658,37.9830 -7.2340,37.9881 -7.2233,37.9938 -7.1853,37.9887 "
    "-7.1597,37.9968 -7.1419,38.0116 -7.1320,38.0324 -7.1233,38.0400 "
    "-7.1059,38.0387 -7.0494,38.0202 -7.0240,38.0226 -7.0158,38.0468 "
    "-7.0064,38.0593 -6.9976,38.0896 -6.9790,38.1199 -6.9475,38.1966 "
    "-6.9642,38.2061 -6.9921,38.2043 -7.0181,38.1980 -7.0264,38.1996 "
    "-7.0387,38.1862 -7.0631,38.1775 -7.1035,38.1736 -7.1269,38.1909 "
    "-7.1672,38.2721 -7.1963,38.2922 -7.2114,38.3175 -7.3171,38.4246 "
    "-7.3592,38.4464 -7.3352,38.4694 -7.3341,38.4810 -7.3456,38.4941 "
    "-7.3358,38.5059 -7.3177,38.5563 -7.2759,38.6038 -7.2704,38.6177 "
    "-7.2735,38.6254 -7.2860,38.6319 -7.2909,38.6382 -7.2930,38.6563 "
    "-7.2841,38.7132 -7.2704,38.7375 -7.2115,38.7754 -7.1964,38.7800 "
    "-7.1797,38.7909 -7.1662,38.8034 -7.1606,38.8129 -7.1510,38.8193 "
    "-7.1049,38.8272 -7.0887,38.8334 -7.0561,38.8551 -7.0573,38.8694 "
    "-7.0522,38.8850 -7.0660,38.9046 -7.0445,38.9186 -7.0221,38.9429 "
    "-6.9733,39.0140 -6.9749,39.0230 -6.9863,39.0301 -6.9794,39.0472 "
    "-6.9857,39.0668 -6.9997,39.0847 -7.0158,39.0968 -7.0388,39.1091 "
    "-7.0649,39.1148 -7.0913,39.1124 -7.1273,39.0975 -7.1572,39.1054 "
    "-7.1675,39.1135 -7.1689,39.1219 -7.1579,39.1414 -7.1558,39.1515 "
    "-7.1681,39.1706 -7.2193,39.1848 -7.2441,39.1956 -7.2581,39.2113 "
    "-7.2658,39.2314 -7.2643,39.2523 -7.2508,39.2706 -7.3005,39.3179 "
    "-7.3193,39.3295 -7.3267,39.3413 -7.3314,39.3626 -7.3319,39.3847 "
    "-7.3189,39.4133 -7.3136,39.4361 -7.3135,39.4574 -7.3209,39.4674 "
    "-7.3629,39.4761 -7.3842,39.4840 -7.3994,39.4937 -7.4089,39.5156 "
    "-7.4176,39.5242 -7.4513,39.5378 -7.4681,39.5502 -7.4979,39.5810 "
    "-7.5158,39.5938 -7.5573,39.6798 -7.3414,39.6718 -7.2928,39.6833 "
    "-7.2529,39.6823 -7.2358,39.6865 -7.2141,39.6762 -7.1829,39.6751 "
    "-7.0358,39.6893 -7.0211,39.6940 -7.0096,39.7155 -7.0133,39.7389 "
    "-6.9930,39.7742 -7.0003,39.8025 -6.9930,39.8161 -6.9852,39.8211 "
    "-6.9528,39.8329 -6.9277,39.8619 -6.9218,39.8972 -6.9252,39.9179 "
    "-6.9095,39.9320 -6.8998,39.9656 -6.9016,39.9765 -6.8969,39.9871 "
    "-6.8797,40.0092 -6.9199,40.0649 -6.9557,40.1029 -6.9772,40.1134 "
    "-7.0158,40.1191 -7.0277,40.1326 -7.0348,40.1667 -7.0431,40.1814 "
    "-7.0346,40.1931 -7.0248,40.2162 -7.0158,40.2255 -6.9547,40.2534 "
    "-6.8964,40.2555 -6.8781,40.2652 -6.8702,40.2955 -6.8120,40.3323 "
    "-6.7944,40.3564 -6.8281,40.3806 -6.8513,40.4095 -6.8571,40.4421 "
    "-6.8387,40.4772 -6.8153,40.5025 -6.8125,40.5146 -6.8181,40.5319 "
    "-6.8484,40.5648 -6.8505,40.5822 -6.8445,40.5978 -6.8213,40.6302 "
    "-6.8143,40.6472 -6.8162,40.6772 -6.8391,40.7575 -6.8391,40.7769 "
    "-6.8335,40.7978 -6.8381,40.8149 -6.8367,40.8402 -6.8203,40.8442 "
    "-6.8162,40.8568 -6.8212,40.8701 -6.8321,40.8759 -6.8470,40.8789 "
    "-6.8553,40.8872 -6.8852,40.9489 -6.8992,40.9668 -6.9404,41.0034 "
    "-6.9425,41.0160 -6.9318,41.0291 -6.9279,41.0479 -6.9068,41.0561 "
    "-6.8453,41.0519 -6.8180,41.0541 -6.8044,41.0644 -6.7648,41.1089 "
    "-6.7565,41.1271 -6.7590,41.1518 -6.7552,41.1588 -6.7422,41.1714 "
    "-6.7069,41.1943 -6.6938,41.2174 -6.6466,41.2676 -6.5635,41.2707 "
    "-6.4959,41.2949 -6.4631,41.3141 -6.4310,41.3390 -6.3996,41.3775 "
    "-6.3792,41.3775 -6.3755,41.3908 -6.3762,41.3969 -6.3792,41.3973 "
    "-6.3523,41.4093 -6.3211,41.4110 -6.3210,41.4196 -6.2829,41.4656 "
    "-6.2859,41.4869 -6.2795,41.4970 -6.2536,41.5175 -6.2059,41.5703 "
    "-6.2301,41.5949 -6.2722,41.6282 -6.3171,41.6501 -6.3659,41.6636 "
    "-6.4608,41.6766 -6.4744,41.6659 -6.5030,41.6531 -6.5134,41.6509 "
    "-6.5415,41.6589 -6.5553,41.6749 -6.5631,41.7130 -6.5774,41.7397 "
    "-6.5601,41.7669 -6.5357,41.8486 -6.5242,41.8674 -6.5679,41.8759 "
    "-6.5758,41.8829 -6.5676,41.9261 -6.5717,41.9426 -6.5851,41.9547 "
    "-6.6095,41.9623 -6.6228,41.9410 -6.6568,41.9331 -6.7280,41.9309 "
    "-6.7579,41.9376 -6.7944,41.9797 -6.8249,41.9838 -6.8312,41.9540 "
    "-6.8550,41.9429 -6.9171,41.9391 -6.9451,41.9434 -6.9695,41.9577 "
    "-6.9924,41.9664 -7.0158,41.9537 -7.0513,41.9420 -7.0827,41.9528 "
    "-7.1132,41.9724 -7.1454,41.9875 -7.1597,41.9857 -7.1773,41.9784 "
    "-7.1999,41.9637 -7.2021,41.9497 -7.1957,41.9174 -7.1979,41.9015 "
    "-7.2187,41.8790 -7.2515,41.8637 -7.3225,41.8454 -7.3919,41.8420 "
    "-7.4054,41.8352 -7.4427,41.8060 -7.4470,41.8218 -7.4566,41.8392 "
    "-7.4694,41.8525 -7.5158,41.8650 -7.5233,41.8602 -7.5263,41.8474 "
    "-7.5316,41.8402 -7.5467,41.8320 -7.5884,41.8242 -7.6061,41.8255 "
    "-7.6222,41.8323 -7.6228,41.8417 -7.6074,41.8732 -7.6612,41.8749 "
    "-7.7064,41.8963 -7.7220,41.8993 -7.7501,41.8884 -7.8122,41.8771 "
    "-7.8392,41.8784 -7.8497,41.8758 -7.8648,41.8579 -7.8966,41.8579 "
    "-7.9061,41.9139 -7.9258,41.9082 -7.9354,41.8800 -7.9448,41.8670 "
    "-7.9794,41.8686 -7.9936,41.8637 -8.0157,41.8419 -8.0486,41.8164 "
    "-8.0935,41.8067 -8.1796,41.8107 -8.1754,41.8366 -8.1770,41.8499 "
    "-8.1846,41.8577 -8.2204,41.8682 -8.2317,41.8860 -8.2302,41.9047 "
    "-8.2207,41.9227 -8.1821,41.9654 -8.1530,41.9868 -8.1080,42.0109 "
    "-8.0974,42.0235 -8.0951,42.0409 -8.1032,42.0558 -8.1184,42.0669 "
    "-8.1376,42.0729 -8.1584,42.0714 -8.1913,42.0621 -8.2040,42.0696 "
    "-8.2074,42.0858 -8.2043,42.1288 -8.2224,42.1536 -8.2523,42.1376 "
    "-8.2707,42.1320 -8.2954,42.1301 -8.3300,42.1084 -8.3467,42.1017 "
    "-8.5012,42.0831 -8.5200,42.0777 -8.5544,42.0601 -8.5728,42.0544 "
    "-8.6269,42.0510 -8.6439,42.0415 -8.6526,42.0314 -8.6708,41.9998 "
    "-8.6913,41.9896 -8.7170,41.9838 -8.7508,41.9690 "
)


_FOZ_MINHO    = _dms("415308N0085015W")   # NORTH LOWER 3.1
_FOZ_GUADIANA = _dms("370730N0072318W")   # SOUTH LOWER 8.1
_LIM_NORTE_CENTRO = _dms("402358N0064906W")   # sectores 3.1 / 6.1
_LIM_CENTRO_SUL   = _dms("375957N0071223W")   # sectores 6.1 / 8.1

# Outros pontos do ENR 2.1 que iniciam/terminam "along border"
_BORDER_ANCHORS = _dms_list(
    "414909N0080902W 414849N0080335W "    # NORTH UPPER
    "415145N0072708W "                    # PORTO TMA
    "412853N0061708W "                    # NORTH UPPER (Douro)
    "390700N0070100W 384917N0070505W "    # CENTRE UPPER
    "381812N0071047W "                    # CENTRE UPPER
    "375928N0071409W 371016N0072340W "    # SOUTH UPPER
    "372503N0072636W"                     # FARO TMA
) + [_LIM_NORTE_CENTRO, _LIM_CENTRO_SUL]

def _build_border():
    """Fronteira Minho → Guadiana, a passar exactamente pelas âncoras."""
    from shapely.ops import substring
    ne = [tuple(float(v) for v in par.split(",")) for par in _BORDER_RAW.split()]
    base = LineString([_FOZ_MINHO] + ne[::-1] + [_FOZ_GUADIANA])
    marcos = sorted([(0.0, _FOZ_MINHO), (base.length, _FOZ_GUADIANA)]
                    + [(base.project(Point(p)), p) for p in _BORDER_ANCHORS])
    coords = [_FOZ_MINHO]
    for (d0, _p0), (d1, p1) in zip(marcos, marcos[1:]):
        troco = list(substring(base, d0, d1).coords)
        coords.extend(troco[1:-1])     # interior do troço da Natural Earth
        coords.append(p1)              # e a âncora oficial, exacta
    linha = LineString(coords)
    # Falhar em voz alta: uma âncora mal ordenada criaria um zigue-zague
    assert linha.is_simple, "fronteira com auto-intersecção"
    return linha

BORDER_LINE = _build_border()

def _border_between(a, b):
    """Troço da fronteira entre dois pontos dela, de a para b."""
    from shapely.ops import substring
    d0, d1 = BORDER_LINE.project(Point(a)), BORDER_LINE.project(Point(b))
    pts = list(substring(BORDER_LINE, d0, d1).coords)
    return [a] + pts[1:-1] + [b]

# -------------------------------------------------
# SECTORES INFERIORES (ENR 2.1.3, SFC–FL245)
# -------------------------------------------------
SECTOR_NORTE = Polygon(   # NORTH LOWER SECTOR 3.1
    _border_between(_FOZ_MINHO, _LIM_NORTE_CENTRO)
    + _dms_list("392300N0080100W 385400N0100000W 392055N0094705W "
                "401159N0092633W 402256N0092205W 403856N0091505W "
                "404940N0091111W")
)
SECTOR_CENTRO = Polygon(  # CENTRE LOWER SECTOR 6.1
    _border_between(_LIM_NORTE_CENTRO, _LIM_CENTRO_SUL)
    + _dms_list("380000N0090000W 380000N0091200W 380000N0092800W "
                "380000N0100000W 385400N0100000W 392300N0080100W")
)
SECTOR_SUL = Polygon(     # SOUTH LOWER SECTOR 8.1
    _border_between(_LIM_CENTRO_SUL, _FOZ_GUADIANA)
    + _dms_list("364016N0072311W 355800N0072300W 355800N0104400W "
                "380000N0092800W 380000N0091200W 380000N0090000W")
)

ZONES = {
    "SECTOR NORTE": SECTOR_NORTE,
    "SECTOR CENTRO": SECTOR_CENTRO,
    "SECTOR SUL": SECTOR_SUL,
}
for _nome, _sec in ZONES.items():
    assert _sec.is_valid, f"{_nome} inválido"

_fir = unary_union(list(ZONES.values()))
# Garantia: a área é um polígono único e sem buracos.
assert _fir.geom_type == "Polygon" and not _fir.interiors, _fir.geom_type
FIR_POLYGON = _fir

# Terra = anel fechado pela costa (Guadiana → Minho) e pela fronteira
# (Minho → Guadiana). Os estuários do Minho e do Tejo contam como terra.
LAND_POLYGON = Polygon(_COAST_POINTS + list(BORDER_LINE.coords)).buffer(0).intersection(FIR_POLYGON)
SEA_POLYGON = FIR_POLYGON.difference(LAND_POLYGON)

# Faixa costeira (COT): banda de ~10 km para cada lado da linha, que é a
# convenção que adoptámos — a definição OACI não fixa uma largura.
_COT_KM = 10.0
# Até à 4.5.1 o buffer era em graus (_COT_KM / 111): em longitude dava só
# ~7,7 km a 40°N. Desde a 4.5.2 é em km reais: cada troço da costa é
# bufferizado com a longitude escalada pelo cos da latitude mais a norte do
# troço (+ o raio), com 110,9 km por grau de latitude (menos do que o real
# a 37–42°N) e o raio corrigido para o polígono inscrito do círculo — ≥ 10 km
# em todas as direcções. Une-se a faixa antiga: nunca menor do que até à 4.5.1.
_COT_KM_GRAU_LAT = 110.9
_COT_QUAD_SEGS = 32


def _faixa_costeira_km(linha, km):
    from shapely import affinity
    r = km / _COT_KM_GRAU_LAT / math.cos(math.pi / (4 * _COT_QUAD_SEGS))
    cs = list(linha.coords)
    faixas = [linha.buffer(km / 111.0)]               # a faixa da 4.5.1
    for a, b in zip(cs, cs[1:]):
        k = math.cos(math.radians(max(abs(a[1]), abs(b[1])) + r))
        seg = affinity.scale(LineString([a, b]), xfact=k, yfact=1, origin=(0, 0))
        faixas.append(affinity.scale(seg.buffer(r, quad_segs=_COT_QUAD_SEGS),
                                     xfact=1 / k, yfact=1, origin=(0, 0)))
    return unary_union(faixas)


COASTAL_POLYGON = _faixa_costeira_km(COASTLINE, _COT_KM).intersection(FIR_POLYGON)

SURFACE_POLYGONS = {
    "MAR": SEA_POLYGON,
    "LAN": LAND_POLYGON,
    "COT": COASTAL_POLYGON,
}

def surface_polygon(surface):
    """
    Devolve o polígono correspondente a um qualificador de superfície
    (MAR / LAN / COT, ou combinações como COT/MAR), ou None se não
    houver qualificador.
    """
    if not surface:
        return None
    partes = [SURFACE_POLYGONS[s] for s in surface.split("/") if s in SURFACE_POLYGONS]
    if not partes:
        return None
    return unary_union(partes) if len(partes) > 1 else partes[0]

FIR_MINX, FIR_MINY, FIR_MAXX, FIR_MAXY = FIR_POLYGON.bounds

# -------------------------------------------------
# RELEVO — MEF (Maximum Elevation Figure) por quadrícula de 1° × 30'
# -------------------------------------------------
# Usada na conversão AMSL→AGL das bases de nuvem: a base AGL é calculada
# contra a elevação MÁXIMA da quadrícula, ou seja, a pior que um piloto
# encontra nessa zona. (Até à v31 era uma interpolação de 11 pontos que
# subestimava a Estrela em ~3000 ft; na 1.0/1.1 uma grelha aproximada.)
#
# Fonte: MEF do SkyDemon (software de navegação que usa dados aeronáuticos
# oficiais), lidos em capturas de ecrã fornecidas pelo utilizador (out-2026).
# Incluem obstáculos e margem — mais adequados a isto do que a altitude pura
# do terreno.
# Conferência com cumes conhecidos: Torre 6539 ft → 6900; Larouco 5036 →
# 5400; Marão 4642 → 5000; Fóia 2959 → 3300; Montejunto 2185 → 2500.
#
# Quadrículas de 1° de longitude × 30' de latitude, como as do SkyDemon.
# Chave: (latitude sul, longitude oeste). Valores em pés.
_TILE_LAT = 0.5
_TILE_LON = 1.0
_MEF_MAR_NAO_LIDO = 600   # quadrículas só de mar sem MEF legível: o
                          # maior valor visto em quadrículas de mar
_TERRAIN_MAX_FT = {
    #            10–9°W            9–8°W             8–7°W             7–6°W
    (42.0, -10): 600,  (42.0, -9): 4700, (42.0, -8): 6200, (42.0, -7): 7500,
    (41.5, -10): 300,  (41.5, -9): 5400, (41.5, -8): 5400, (41.5, -7): 5800,
    (41.0, -10): 300,  (41.0, -9): 4400, (41.0, -8): 5000, (41.0, -7): 4200,
    (40.5, -10): 300,  (40.5, -9): 4700, (40.5, -8): 4900, (40.5, -7): 6000,
    (40.0, -10): 300,  (40.0, -9): 4400, (40.0, -8): 6900, (40.0, -7): 5700,
    (39.5, -10): 1000, (39.5, -9): 3400, (39.5, -8): 3900, (39.5, -7): 3000,
    (39.0, -10): 2500, (39.0, -9): 2100, (39.0, -8): 3700, (39.0, -7): 3600,
    (38.5, -10): 2100, (38.5, -9): 1800, (38.5, -8): 2500, (38.5, -7): 3300,
    (38.0, -10): 2000, (38.0, -9): 2000, (38.0, -8): 2400, (38.0, -7): 3900,
    (37.5, -10): 300,  (37.5, -9): 1600, (37.5, -8): 2400, (37.5, -7): 3400,
    (37.0, -10): 400,  (37.0, -9): 3300, (37.0, -8): 2300, (37.0, -7): 1200,
    (36.5, -10): 300,  (36.5, -9): 500,  (36.5, -8): 400,  (36.5, -7): 900,
    # Só mar, sem MEF legível nas capturas (sul e sudoeste da área)
    (37.5, -11): _MEF_MAR_NAO_LIDO, (37.0, -11): _MEF_MAR_NAO_LIDO,
    (36.5, -11): _MEF_MAR_NAO_LIDO,
    (36.0, -11): _MEF_MAR_NAO_LIDO, (36.0, -10): _MEF_MAR_NAO_LIDO,
    (36.0, -9): _MEF_MAR_NAO_LIDO,  (36.0, -8): _MEF_MAR_NAO_LIDO,
    (35.5, -11): _MEF_MAR_NAO_LIDO, (35.5, -10): _MEF_MAR_NAO_LIDO,
    (35.5, -9): _MEF_MAR_NAO_LIDO,  (35.5, -8): _MEF_MAR_NAO_LIDO,
}

def _tile_key(lon, lat):
    return (math.floor(lat / _TILE_LAT) * _TILE_LAT, math.floor(lon / _TILE_LON) * _TILE_LON)

def _tile_box(key):
    lat_s, lon_w = key
    return box(lon_w, lat_s, lon_w + _TILE_LON, lat_s + _TILE_LAT)

def _tiles_touching(geom):
    """Chaves das quadrículas cuja área intersecta `geom`."""
    x0, y0, x1, y1 = geom.bounds
    for la in range(math.floor(y0 / _TILE_LAT), math.ceil(y1 / _TILE_LAT)):
        for lo in range(math.floor(x0 / _TILE_LON), math.ceil(x1 / _TILE_LON)):
            k = (la * _TILE_LAT, lo * _TILE_LON)
            if _tile_box(k).intersection(geom).area > 1e-9:
                yield k

# Falhar em voz alta: TODAS as quadrículas que tocam a área têm de ter
# valor. Uma em falta daria 0 ft de terreno — base AMSL lida como AGL, o
# erro optimista que isto veio evitar.
_em_falta = [k for k in _tiles_touching(FIR_POLYGON) if k not in _TERRAIN_MAX_FT]
if _em_falta:
    raise RuntimeError(f"Quadrículas de relevo em falta: {_em_falta}")

def _terrain_max_ft(geom):
    """Elevação máxima (ft) das quadrículas que `geom` toca com área."""
    return max((_TERRAIN_MAX_FT[k] for k in _tiles_touching(geom)
                if k in _TERRAIN_MAX_FT), default=0)

def _terrain_elevation_ft(lon, lat):
    """MEF da quadrícula que contém o ponto (lon, lat)."""
    return _TERRAIN_MAX_FT.get(_tile_key(lon, lat), 0)

# Quadrículas que tocam a área — usadas para partir as zonas quando há
# bases AMSL, para a conversão ser feita quadrícula a quadrícula e não com
# o máximo de uma zona enorme (a Estrela não pode pôr o Algarve em NO-GO).
TERRAIN_TILES = [_tile_box(k) for k in _tiles_touching(FIR_POLYGON)]

# -------------------------------------------------
# CIDADES
# -------------------------------------------------

AERODROMES = {
    # Aeródromos civis nacionais de Portugal Continental (código ICAO) —
    # coordenadas oficiais do Manual VFR / eVFR (NAV Portugal), ponto de
    # referência do aeródromo (ARP), AD 2.2. Fonte fornecida directamente
    # pelo utilizador a partir da publicação em vigor.
    "Lisboa (LPPT)":                       (38.7742, -9.1342),
    "Porto (LPPR)":                        (41.2356, -8.6781),
    "Faro (LPFR)":                         (37.0144, -7.9658),
    "Beja (LPBJ)":                         (38.0789, -7.9325),
    "Cascais (LPCS)":                      (38.7256, -9.3553),
    "Évora (LPEV)":                        (38.5297, -7.8919),
    "Vila Real (LPVR)":                    (41.2756, -7.7200),
    "Ponte de Sor (LPSO)":                 (39.2117, -8.0578),
    "Bragança (LPBG)":                     (41.8567, -6.7075),
    "Braga (LPBR)":                        (41.5869, -8.4450),
    "Castelo Branco (LPCB)":               (39.8483, -7.4417),
    "Chaves (LPCH)":                       (41.7219, -7.4628),
    "Coimbra (LPCO)":                      (40.1561, -8.4692),
    "Ferreira do Alentejo (LPFA)":         (38.0392, -8.1042),
    "Figueira dos Cavaleiros (LPFC)":      (38.0775, -8.2358),
    "Espinho (LPIN)":                      (40.9725, -8.6450),
    "Leiria (LPJF)":                       (39.7822, -8.8197),
    "Lousã (LPLZ)":                        (40.1422, -8.2400),
    "Mirandela (LPMI)":                    (41.4703, -7.2278),
    "Amendoeira - Montemor-o-Novo (LPMN)": (38.7092, -8.2753),
    "Mogadouro (LPMU)":                    (41.3944, -6.6844),
    "Portimão (LPPM)":                     (37.1494, -8.5839),
    "Proença-a-Nova (LPPN)":               (39.7311, -7.8747),
    "Santa Cruz (LPSC)":                   (39.1236, -9.3800),
    "Seia (LPSE)":                         (40.4533, -7.6917),
    "Santarém (LPSR)":                     (39.2086, -8.6886),
    "Vilar de Luz/Maia (LPVL)":            (41.2792, -8.5172),
    "Viseu (LPVZ)":                        (40.7256, -7.8892),
}

# Pistas de ultraleves (código LPxx, Manual VFR / eVFR — NAV Portugal, AD 4).
# Coordenadas: ponto de referência (AD 4.2, item 1), convertidas de
# DDMMSSH/DDDMMSSH para decimal. Fonte: eVFR fornecido directamente pelo
# utilizador a partir da publicação oficial em vigor.
ULTRALIGHT_STRIPS = {
    "Alqueidão (LP48)":                   (39.0675, -8.8061),
    "Atouguia da Baleia (LP49)":          (39.3481, -9.3200),
    "Azambuja (LP50)":                    (39.0592, -8.8264),
    "Beja UL (LP51)":                     (38.0603, -7.8775),
    "Benavente (LP52)":                   (38.9133, -8.7858),
    "Cabeceiras de Basto (LP53)":         (41.5553, -7.9878),
    "Campinho (LP54)":                    (38.3592, -7.4658),
    "Cerval (LP55)":                      (41.9750, -8.6733),
    "Herdade da Lameira (LP57)":          (39.2778, -7.7725),
    "Herdade da Zambujeira (LP58)":       (37.6708, -8.1239),
    "Lagos (LP59)":                       (37.1219, -8.6789),
    "Palma (LP61)":                       (38.5147, -8.5761),
    "S. Miguel de Laúndos (LP62)":        (41.4486, -8.7086),
    "Tojeira (LP63)":                     (38.8833, -9.4275),
    "Valdonas (LP64)":                    (39.5908, -8.3714),
    "Cabeço da Vaca (LP66)":              (40.3444, -6.9800),
    "Herdade do Pontal - Pegões (LP68)":  (38.7114, -8.6100),
    "Casalinho Pombal (LP69)":            (39.8864, -8.6489),
    "Valadas - Ferreira do Zêzere (LP71)": (39.6819, -8.2531),
    "Lezírias (LP75)":                    (38.9025, -8.9369),
    "Casarão (LP76)":                     (40.5492, -8.4061),
    "Alentejo Air Park (LP78)":           (37.4656, -8.7372),
    "Faias (LP79)":                       (38.6878, -8.7450),
    "Pias Longas (LP80)":                 (39.5978, -8.5672),
}

# Todos os pontos de referência disponíveis para consulta rápida e mapa —
# aeródromos civis + pistas de ultraleves
AERODROMES = {**AERODROMES, **ULTRALIGHT_STRIPS}
# Compatibilidade — usado por label_region() e marcadores do mapa
CITIES = AERODROMES

# -------------------------------------------------
# DATA MODEL
# -------------------------------------------------

@dataclass
class MetBlock:
    phenomenon: str
    polygon: object
    value: object
    qualifier: str = ""   # LCA, EMBD, etc.
    layer: str = ""       # SFC/FL050, ABV FL070, etc.
    surface: str = ""     # MAR, LAN, COT — superfície afectada
    window: str = ""      # 11–15Z — janela temporal dentro do GAMET
    origem: str = ""      # "AIRMET 2" (4.0) — vazio = GAMET/SIGMET
    # (4.2) A linha do bloco tem outra janela HH/HH além de `window` (ex.:
    # "09/11 0800M FG 13/15 2000M BR": os dois valores ficam com 09–11Z).
    # Não se sabe a que horas vale o valor → conta sempre no resto do período.
    janela_ambigua: bool = False
    # (4.3) Texto da parte da linha que gerou o bloco (diagnóstico e testes)
    parte: str = ""
    # (4.8) A área vem de um "D OF LINE …" (a subentrada abre com a linha ou
    # herda a área dela). Usado pela garantia da nota da Secção II. Fora do
    # repr e da igualdade: os blocos comparam-se como até à 4.7.6.
    linha: bool = field(default=False, repr=False, compare=False)
    # (4.9) Grupo de CB/TCU colado a outra nuvem em SIG CLD, sem qualificador
    # próprio: o bloco (CB ou a base do grupo) passou para toda a FIR e todo o
    # período. Diagnóstico e testes; fora do repr e da igualdade.
    cb_solto: bool = field(default=False, repr=False, compare=False)
    # (5.1.2) Base de nuvem sem AGL/AMSL no texto (lida como AGL, regra da
    # 3.3). Só para o briefing dizer de onde vem a base; fora da igualdade.
    sem_ref: bool = field(default=False, repr=False, compare=False)
    # (5.1.5) Texto completo do SIGMET (só nos blocos "SIGMET"), para o briefing
    # dizer o que ele avisa. Fora da igualdade.
    texto: str = field(default="", repr=False, compare=False)
    # (7.1) Valor de uma parte "MT ABV nnnHFT AMSL …": a área foi recortada às
    # quadrículas de relevo com MEF ≥ este valor (ft). 0 = não. Para a nota de
    # alcance e o aviso; fora do repr e da igualdade.
    relevo: int = field(default=0, repr=False, compare=False)
    # (7.2, pedido do Duarte a 29-nov-2026) Precipitação escrita na linha de
    # SFC VIS que gerou o bloco ("RA", "+RA", "SHRA", "DZ", "GS"…), separada
    # por "/". Só para o briefing a mostrar; não entra na decisão. Fora do repr
    # e da igualdade.
    precip: str = field(default="", repr=False, compare=False)
    # (7.2, pedido do Duarte a 29-nov-2026) Fim do intervalo de bases escrito
    # ("BKN 002-008/010HFT" → 800 ft; sem intervalo = a própria base), na
    # mesma referência do valor. Só para o briefing mostrar "200–800 ft"; a
    # decisão continua a usar a base mais baixa. Fora do repr e da igualdade.
    base_max: int = field(default=0, repr=False, compare=False)
    # (7.5, pedido do Duarte a 14-dez-2026) Cópia de um bloco com janela,
    # recortada à área de um texto que a app não leu ("Campo não
    # interpretado"): só entra no resto do período e na linha do tempo, onde
    # conta sempre (`blocos_nao_lidos`). Diagnóstico; fora do repr e da igualdade.
    nao_lido: bool = field(default=False, repr=False, compare=False)

# (7.2, pedido do Duarte a 29-nov-2026) Precipitação em SFC VIS ("LCA 3000M
# RA", "BR/RA/DZ", "+SHRA"). Só informativa: o que decide continua a ser o
# valor da visibilidade (e FZRA/FZDZ/TS nos seus campos).
_PRECIP_TOKEN_RE = re.compile(r"^([+-]?)(SH|FZ|TS)?((?:RA|DZ|SN|GS|GR|PL|SG)+)$")


def precip_da_linha(texto):
    """Códigos de precipitação de uma linha de SFC VIS, pela ordem do texto,
    sem repetidos, separados por "/" ("" se não houver)."""
    out = []
    for tok in re.split(r"[\s/,]+", texto or ""):
        tok = tok.strip(".=;:()")
        if tok and _PRECIP_TOKEN_RE.match(tok) and tok not in out:
            out.append(tok)
    return "/".join(out)


# -------------------------------------------------
# NORMALIZE
# -------------------------------------------------

def normalize(text):
    text = text.upper()
    text = text.replace("–", "-").replace("\r\n", "\n").replace("\r", "\n")
    return text

def looks_unparseable(text):
    """
    Detecta texto que provavelmente não é um GAMET válido/completo — para
    distinguir "GAMET genuinamente calmo" (todos os campos NIL, mas
    presentes) de "texto incompleto ou mal colado" (parser não encontra
    nenhum campo reconhecível, e por omissão mostraria GO em toda a FIR,
    dando uma falsa sensação de segurança).

    Devolve True se nenhum marcador de secção nem nenhum campo meteorológico
    conhecido foi encontrado no texto.
    """
    t = normalize(text)
    has_section = bool(re.search(r"SECN\s+I\b", t))
    # NOTA: SIGMET APPLICABLE não conta como campo meteorológico. Um texto
    # com apenas "SECN I SIGMET APPLICABLE: NIL" não tem nenhum fenómeno
    # legível — se contasse, passaria como parseável e a app mostraria GO
    # em toda a FIR, que é exactamente o falso conforto que esta função
    # existe para evitar.
    field_pattern = re.compile(
        r"\bSFC\s+VIS\b|\bSIG\s+VIS\b|\bVIS\s*:|\bSIGWX\b|\bSIG\s+CLD\b|"
        r"\bCLD\s*:|\bTURB\b|\bICE\b|\bMT\s+OBSC\b|\bVA\s*:"
    )
    has_field = bool(field_pattern.search(t))
    return not (has_section and has_field)

# -------------------------------------------------
# VALIDADE
# -------------------------------------------------

def _build_utc_date(day, hour, minute, ref):
    """
    Constrói um datetime UTC para o dia/hora indicados, procurando o mês
    correcto à volta da data de referência.

    O GAMET só indica o DIA (não o mês), pelo que um GAMET emitido a 31 de
    Março e lido a 1 de Abril tem de ser resolvido para Março — usar
    ref.replace(day=31) levantaria ValueError, porque Abril não tem dia 31.

    Devolve o candidato mais próximo de `ref`, ou None se o dia não existir
    em nenhum dos meses considerados.
    """
    candidates = []
    for month_offset in (-1, 0, 1):
        month = ref.month + month_offset
        year  = ref.year
        if month < 1:
            month += 12
            year  -= 1
        elif month > 12:
            month -= 12
            year  += 1
        try:
            candidates.append(datetime(year, month, day, hour, minute,
                                        tzinfo=timezone.utc))
        except ValueError:
            continue  # dia não existe nesse mês (ex.: 31 de Abril)
    if not candidates:
        return None
    return min(candidates, key=lambda d: abs((d - ref).total_seconds()))


def parse_validity(text, now=None):
    """Extrai período de validade e verifica se está ativo (em `now`, por
    omissão o instante actual)."""
    text = normalize(text)
    m = re.search(r"VALID\s+(\d{2})(\d{2})(\d{2})/(\d{2})(\d{2})(\d{2})", text)
    if not m:
        return None, None, False
    day_s, hh_s, mm_s = int(m.group(1)), int(m.group(2)), int(m.group(3))
    day_e, hh_e, mm_e = int(m.group(4)), int(m.group(5)), int(m.group(6))
    now = now or datetime.now(timezone.utc)

    start = _build_utc_date(day_s, hh_s, mm_s, now)
    if start is None:
        return None, None, False

    # O fim é sempre depois do início e o GAMET dura poucas horas — procurar
    # o candidato para o dia final que fique logo a seguir ao início
    end = _build_utc_date(day_e, hh_e, mm_e, start)
    if end is None:
        return None, None, False
    if end <= start:
        # Cruza fronteira de mês/ano — avançar um mês e reconstruir
        month = start.month + 1
        year  = start.year
        if month > 12:
            month = 1
            year += 1
        try:
            end = datetime(year, month, day_e, hh_e, mm_e, tzinfo=timezone.utc)
        except ValueError:
            return None, None, False

    active = start <= now <= end
    return start, end, active

def extract_sigmet_applicable(text):
    """
    Extrai o conteúdo do campo SIGMET APPLICABLE, em vez de o descartar
    silenciosamente. Este campo indica se existe um SIGMET activo que se
    sobrepõe à área/período do GAMET — SIGMETs são emitidos para fenómenos
    que justificam alerta acima do que um GAMET rotineiro cobre (turbulência
    severa, gelo severo, cinzas vulcânicas, ondas de montanha severas, etc.),
    pelo que nunca devem ser ignorados silenciosamente.

    Isola primeiro a linha do SIGMET, e só depois corta conteúdo de campos
    que apareçam a seguir — preserva o texto completo do SIGMET (que pode
    legitimamente conter palavras como TURB ou ICE) sem capturar campos
    subsequentes.

    Devolve (has_active_sigmet: bool, raw_text: str).
    """
    t = normalize(text)
    t = re.sub(r"(SIGMET\s+APPLICABLE)", r"\n\1", t)
    for raw_line in t.splitlines():
        line = raw_line.strip()
        if not line.startswith("SIGMET"):
            continue
        content = re.sub(r"^SIGMET\s+APPLICABLE\s*:?\s*", "", line).strip()
        # Cortar em qualquer campo do GAMET que venha depois (o SIGMET é
        # sempre o último campo da Secção I — o que vier a seguir é outro
        # campo, não parte do texto do SIGMET)
        cut = re.split(
            r"\bSECN\s+II\b|\bSFC\s+VIS\b|\bSIG\s+VIS\b|\bSIG\s+CLD\b|"
            r"\bSIGWX\b|\bMT\s+OBSC\b|\bVIS\s*:|\bCLD\s*:",
            content, maxsplit=1
        )[0]
        content = cut.strip().rstrip("=").strip()
        cleaned = re.sub(r"\bAT\s+TIME\s+OF\s+ISSUE\b", "", content).strip()
        if cleaned in ("", "NIL"):
            return False, content
        return True, content
    return False, ""

# -------------------------------------------------
# GEO
# -------------------------------------------------

def _lon(deg, minn, hemi):
    """Converte graus+minutos numa longitude com sinal (W negativo, E positivo)."""
    val = int(deg) + int(minn or 0) / 60
    return -val if hemi == "W" else val

def _clean_poly(geom):
    """
    Garante que o resultado de uma intersecção geométrica é sempre um
    Polygon ou MultiPolygon limpo — nunca uma GeometryCollection.

    Intersecções entre polígonos cujas fronteiras quase coincidem podem
    produzir GeometryCollection com componentes degenerados (LineString,
    Point) além do Polygon esperado. Sem esta limpeza, geom.boundary
    devolve None para essas GeometryCollections, o que faz com que a
    fronteira desapareça silenciosamente do cálculo de zonas dinâmicas
    (compute_dynamic_regions) — um fenómeno inteiro pode ficar "invisível".
    """
    if geom.is_empty:
        return geom
    if geom.geom_type in ("Polygon", "MultiPolygon"):
        return geom
    if geom.geom_type == "GeometryCollection":
        polys = [g for g in geom.geoms if g.geom_type in ("Polygon", "MultiPolygon") and not g.is_empty]
        if not polys:
            return Polygon()  # polígono vazio — nenhuma área válida
        if len(polys) == 1:
            return polys[0]
        return unary_union(polys)
    # Outro tipo (LineString, Point, etc.) — sem área válida
    return Polygon()

# Separador dos dois limites de um BTN: "AND" ou hífen, com ou sem espaços.
_BTN_SEP = r"(?:\s+AND\s+|\s*-\s*)"

# Latitude e longitude dos qualificadores. Com minutos (GAMET e boletins):
# "N3800", "W00800". Só nos SIGMET/AIRMET (4.6, `graus=True`) os minutos podem
# faltar e valem 00' (Anexo 3; SIGMETs reais T02 010850/011250 "S OF N33" e
# T03 011250/011650 "S OF N34": até à 4.5.2 toda a área → NO-GO nos 52 pontos).
# A forma só com graus exige o número inteiro ("N33", "W008" seguidos de algo
# que não é algarismo nem letra); a 1.ª alternativa é a da 4.5.2, por isso as
# formas com minutos casam exactamente como antes. No GAMET (graus=False) um
# "S OF N38" continua sem área (toda a FIR + aviso), como na 4.5.2.
_LAT_Q = r"N(\d{2})(\d{2})"
_LON_Q = r"([WE])(\d{2,3})(\d{2})"
_LAT_Q_GRAUS = r"N(\d{2})(\d{2}|(?![\dA-Z]))"
_LON_Q_GRAUS = r"([WE])(\d{2,3})(\d{2}|(?<=[WE]\d{3})(?![\dA-Z]))"
_BTN_LAT_RE = re.compile(r"(?:\b([NSEW])\s+)?BTN\s+" + _LAT_Q + _BTN_SEP + _LAT_Q)
_BTN_LON_RE = re.compile(r"(?:\b([NSEW])\s+)?BTN\s+" + _LON_Q + _BTN_SEP + _LON_Q)
_BTN_LAT_RE_GRAUS = re.compile(r"(?:\b([NSEW])\s+)?BTN\s+" + _LAT_Q_GRAUS + _BTN_SEP + _LAT_Q_GRAUS)
_BTN_LON_RE_GRAUS = re.compile(r"(?:\b([NSEW])\s+)?BTN\s+" + _LON_Q_GRAUS + _BTN_SEP + _LON_Q_GRAUS)


def _btn_degenerado(line, graus=False):
    """
    BTN com os dois limites iguais ("BTN N3945 AND N3945", "S BTN N3945 -
    N3945", "BTN W00800 - W0800"; 4.5.2). A faixa tem largura zero: até à
    4.5.1 dava área vazia (SIGMET/AIRMET "fora da área", subentrada do GAMET
    descartada em silêncio). Não é área legível — como a linha degenerada do
    "D OF LINE" (4.5): toda a área / toda a FIR + aviso. `graus=True` (4.6,
    SIGMET/AIRMET): também só com graus ("BTN N39 AND N39", "BTN N39 - N3900").
    """
    lat_re = _BTN_LAT_RE_GRAUS if graus else _BTN_LAT_RE
    lon_re = _BTN_LON_RE_GRAUS if graus else _BTN_LON_RE
    for m in lat_re.finditer(line):
        _, d1, m1, d2, m2 = m.groups()
        if int(d1) * 60 + int(m1 or 0) == int(d2) * 60 + int(m2 or 0):
            return True
    for m in lon_re.finditer(line):
        _, h1, d1, m1, h2, d2, m2 = m.groups()
        a = (int(d1) * 60 + int(m1 or 0)) * (-1 if h1 == "W" else 1)
        b = (int(d2) * 60 + int(m2 or 0)) * (-1 if h2 == "W" else 1)
        if a == b:
            return True
    return False

# Qualificador diagonal ("NW OF W00800", "SE OF N3840", 3.4). A app não o
# interpreta: a linha inteira fica sem área legível (→ toda a FIR + aviso em
# parse_gamet; → toda a área em area_sigmet). Até à 3.3 os padrões cardinais
# não tinham fronteira de palavra e "NW OF W00800" era lido como
# "W OF W00800".
_DIAGONAL_RE = re.compile(r"\b[NSEW]{2,3}\s+OF\b")
# "LINE" em qualquer posição (4.8): se a linha não ficou com área legível
# (extract_polygon → None), é uma área ilegível — toda a FIR + aviso, como as
# diagonais —, e nunca a continuação da subentrada anterior.
_LINE_RE = re.compile(r"\bLINE\b")

# Cardinal simples solto imediatamente antes de BTN ("S BTN N3720 - N3800",
# GAMET real 182100/190300; 3.5, opção (b) do Duarte a 19-out-2026). Lê-se
# como a UNIÃO da faixa com o semiplano nessa direcção, a partir do limite
# mais extremo nessa direcção: "S BTN N3720 - N3800" → "S OF N3800" (contém
# a faixa). Cardinal e BTN de eixos diferentes ("E BTN N3720 - N3800") → a
# linha fica sem área legível (toda a FIR + aviso), como as diagonais. Até à
# 3.4 o cardinal era ignorado em silêncio (ficava só a faixa: NO-GO em LP58 e
# LP78, mas não em Faro, Portimão e Lagos).
_CARDINAL_BTN_RE = re.compile(r"\b[NSEW]\s+BTN\b")

# "D OF LINE p1 - p2 [- …]" no GAMET (4.8, pedido do Duarte a 10-nov-2026;
# GAMET real 091500/092100 de 9-nov-2026: "SFC VIS:N OF LINE N3800 W01000 -
# N4000 W00630 LCA 1200-5000M"). Até à 4.7.6 a subentrada ficava sem área
# (toda a FIR + aviso, regra da 3.4). É o semiplano do lado D da linha,
# prolongada pelos troços das pontas — a geometria dos SIGMET/AIRMET desde a
# 4.5 (_semiplano_linha) —, recortado à FIR e intersectado com os outros
# qualificadores da linha (sem margem). Só cardinais simples (as diagonais
# continuam ilegíveis, como "NW OF W00800") e coordenadas com minutos
# ("N3800 W01000"; só com graus continuam ilegíveis no GAMET, como "S OF
# N38"). Na dúvida, a linha fica sem área legível (toda a FIR + aviso): "LINE"
# que não é "D OF LINE" com 2+ pontos legíveis, ponto a seguir à linha que não
# foi lido, linha degenerada ou quase paralela à direcção (< 20°), ou
# intersecção vazia dentro da FIR.
_COORD_GAMET_TXT = r"N\d{4}\s*[WE]\d{5}"
_LINHA_GAMET_RE = re.compile(
    rf"\b([NSEW])\s+OF\s+LINE\s+((?:{_COORD_GAMET_TXT}\s*-\s*)+{_COORD_GAMET_TXT})(?![\dA-Z])")
# Texto de uma linha (também com graus ou diagonal), para a junção por AND e
# as quebras injectadas em parse_gamet.
_LINHA_TXT = (r"\b[NSEW]{1,3}\s+OF\s+LINE\s+(?:[NS]\d{2,4}\s*[EW]\d{3,5}\s*-\s*)+"
              r"[NS]\d{2,4}\s*[EW]\d{3,5}(?![\dA-Z])")


def _semiplanos_gamet(line, base=None):
    """
    Semiplanos dos "D OF LINE …" da linha (4.8), já recortados a `base` (a
    FIR por omissão). Devolve (lista de semiplanos, resto da linha sem as
    linhas lidas), ou (None, line) se há um "LINE" que não se lê com
    segurança — a linha fica então sem área legível.
    """
    if not re.search(r"\bLINE\b", line):
        return [], line
    # EXC / OR na mesma linha (revisor do PR #45): "ENTIRE FIR EXC N OF LINE …"
    # não é "a N da linha" — fica como na 4.7.6 (toda a FIR), com aviso.
    if re.search(r"\b(?:EXC|OR)\b", line):
        return None, line
    fir = FIR_POLYGON if base is None else base
    semis = []
    for m in _LINHA_GAMET_RE.finditer(line):
        # Mais um ponto a seguir que não foi lido ("… - N41 W006", "… N4100
        # W00600" sem hífen): a linha não está toda lida.
        if re.match(r"\s*(?:-|[NS]\d{2}|[EW]\d{3})", line[m.end():]):
            return None, line
        pts = [_coord(c) for c in _COORD_RE.findall(m.group(2))]
        if len(pts) != len(re.findall(_COORD_GAMET_TXT, m.group(2))):
            return None, line
        sp = _semiplano_linha(m.group(1), pts)
        if sp is None:
            return None, line
        semis.append(_clean_poly(fir.intersection(sp)))
    resto = _LINHA_GAMET_RE.sub(" ", line)
    if not semis or re.search(r"\bLINE\b", resto):
        return None, line
    return semis, resto


def extract_polygon(line, leituras=None, base=None, graus=False, linhas=True, uniao=True):
    """
    Área dos qualificadores geográficos da linha, recortada à FIR, ou None
    se não houver nenhum legível. `leituras` (lista, opcional) recebe a
    leitura de cada cardinal solto antes de BTN (ex.: "S OF N3800"), para o
    aviso. `base` (4.5.1, só SIGMET/AIRMET): recorta a esse polígono em vez
    da FIR — o semiplano do boletim, para a margem e o MOV partirem dele.
    `graus=True` (só SIGMET/AIRMET, 4.6) aceita também coordenadas só com
    graus ("S OF N33" = 33°00'). `linhas=False` (4.8, uso interno): sem os
    "D OF LINE …" do GAMET — a leitura da 4.7.6 (garantia da Secção II).
    `uniao=False` (7.5.1, uso interno): qualificadores sem área comum dão o
    polígono vazio, em vez da união.
    """
    lat_q = _LAT_Q_GRAUS if graus else _LAT_Q
    lon_q = _LON_Q_GRAUS if graus else _LON_Q
    if _DIAGONAL_RE.search(line) or _btn_degenerado(line, graus=graus):
        return None
    # "D OF LINE …" (4.8, só no GAMET): lidos à parte e intersectados no fim
    semis = []
    if not graus and linhas:
        semis, line = _semiplanos_gamet(line, base)
        if semis is None:
            return None
    fir = FIR_POLYGON if base is None else base
    x0, y0, x1, y1 = fir.bounds
    poly = fir
    geo_found = False
    partes = []  # cada qualificador isolado, recortado à FIR
    cardinais_lidos = 0
    lidas = []

    # BTN N\d\d\d\d AND N\d\d\d\d  (latitude). O IPMA também escreve
    # "BTN N4050 - N3840" (GAMET real 171500/172100): até à 3.0 o hífen não
    # era lido e a subentrada herdava a área da anterior.
    for m in (_BTN_LAT_RE_GRAUS if graus else _BTN_LAT_RE).finditer(line):
        geo_found = True
        card, d1, m1, d2, m2 = m.groups()
        lat1 = int(d1) + int(m1 or 0) / 60
        lat2 = int(d2) + int(m2 or 0) / 60
        lo, hi = min(lat1, lat2), max(lat1, lat2)
        if card in ("E", "W"):
            return None                     # eixo trocado → sem área legível
        if card == "S":
            lo = y0
            lidas.append("S OF N" + (f"{d1}{m1}" if lat1 >= lat2 else f"{d2}{m2}"))
        elif card == "N":
            hi = y1
            lidas.append("N OF N" + (f"{d1}{m1}" if lat1 <= lat2 else f"{d2}{m2}"))
        if card:
            cardinais_lidos += 1
        partes.append(_clean_poly(fir.intersection(box(x0, lo, x1, hi))))
        poly = _clean_poly(poly.intersection(partes[-1]))

    # BTN W/E\d\d\d\d AND W/E\d\d\d\d  (longitude)
    for m in (_BTN_LON_RE_GRAUS if graus else _BTN_LON_RE).finditer(line):
        geo_found = True
        card, h1, d1, m1, h2, d2, m2 = m.groups()
        lon1 = _lon(d1, m1, h1)
        lon2 = _lon(d2, m2, h2)
        lo, hi = min(lon1, lon2), max(lon1, lon2)
        if card in ("N", "S"):
            return None                     # eixo trocado → sem área legível
        if card == "E":
            hi = x1
            lidas.append("E OF " + (f"{h1}{d1}{m1}" if lon1 <= lon2 else f"{h2}{d2}{m2}"))
        elif card == "W":
            lo = x0
            lidas.append("W OF " + (f"{h1}{d1}{m1}" if lon1 >= lon2 else f"{h2}{d2}{m2}"))
        if card:
            cardinais_lidos += 1
        partes.append(_clean_poly(fir.intersection(box(lo, y0, hi, y1))))
        poly = _clean_poly(poly.intersection(partes[-1]))

    # Um cardinal solto antes de um BTN que não foi lido (limites ilegíveis):
    # a linha fica sem área legível, para não ficar só com o resto da linha.
    if len(_CARDINAL_BTN_RE.findall(line)) != cardinais_lidos:
        return None
    # Nunca menor do que a leitura da 3.4 (a mesma linha sem os cardinais):
    # com outro qualificador na linha, a intersecção vazia cai para a união
    # (abaixo), e a união da 3.4 podia ser maior do que a leitura nova.
    antiga = None
    if cardinais_lidos:
        antiga = extract_polygon(re.sub(r"\b[NSEW]\s+(BTN\b)", r"\1", line), base=base, graus=graus,
                                 linhas=linhas)

    # N OF N\d\d\d\d
    for m in re.findall(r"\bN\s+OF\s+" + lat_q, line):
        geo_found = True
        lat = int(m[0]) + int(m[1] or 0) / 60
        partes.append(_clean_poly(fir.intersection(box(x0, lat, x1, y1))))
        poly = _clean_poly(poly.intersection(partes[-1]))

    # S OF N\d\d\d\d
    for m in re.findall(r"\bS\s+OF\s+" + lat_q, line):
        geo_found = True
        lat = int(m[0]) + int(m[1] or 0) / 60
        partes.append(_clean_poly(fir.intersection(box(x0, y0, x1, lat))))
        poly = _clean_poly(poly.intersection(partes[-1]))

    # E OF W/E\d\d\d\d
    for m in re.findall(r"\bE\s+OF\s+" + lon_q, line):
        geo_found = True
        lon = _lon(m[1], m[2], m[0])
        partes.append(_clean_poly(fir.intersection(box(lon, y0, x1, y1))))
        poly = _clean_poly(poly.intersection(partes[-1]))

    # W OF W/E\d\d\d\d
    for m in re.findall(r"\bW\s+OF\s+" + lon_q, line):
        geo_found = True
        lon = _lon(m[1], m[2], m[0])
        partes.append(_clean_poly(fir.intersection(box(x0, y0, lon, y1))))
        poly = _clean_poly(poly.intersection(partes[-1]))

    if geo_found and poly.is_empty and not uniao:
        return poly
    if geo_found and poly.is_empty and len(partes) > 1:
        # Qualificadores incompatíveis na mesma linha (ex.: "N OF N4000 AND
        # S OF N3800") dão intersecção vazia, o que faria o fenómeno
        # desaparecer. Na dúvida, a leitura conservadora é a união.
        poly = _clean_poly(unary_union([p for p in partes if not p.is_empty]))
    if antiga is not None:
        poly = _clean_poly(unary_union([poly, antiga]))
    if semis:
        # (4.8) Os semiplanos das linhas, intersectados com o resto da área.
        # Intersecção vazia → sem área legível (toda a FIR + aviso), nunca
        # descartada nem trocada pela união.
        for sp in semis:
            poly = _clean_poly(poly.intersection(sp))
        if poly.is_empty:
            return None
        # O mesmo se a superfície da linha (MAR/LAN/COT) não tiver nada nessa
        # área: o fenómeno seria descartado em silêncio.
        sup = "/".join(s for s in ("COT", "LAN", "MAR") if re.search(rf"\b{s}\b", line))
        sp_l = surface_polygon(sup) if sup else None
        if sp_l is not None and _clean_poly(poly.intersection(sp_l)).is_empty:
            return None
        geo_found = True

    if geo_found and leituras is not None:
        leituras.extend(lidas)
    return poly if geo_found else None


# Coordenada com algarismos a mais num qualificador do GAMET (7.5.1, decisão do
# Duarte a 18-dez-2026; GAMET real 171500/172100 de 17-dez-2026: "SIG CLD:N OF
# N39300 LAN LCA BKN 002-004/012HFT AGL"). Os padrões acima lêem os primeiros
# algarismos (N3930) e ignoram o resto em silêncio; "S OF N33900" ficava N3390,
# fora da FIR, e o fenómeno desaparecia sem aviso (optimista). A leitura
# mantém-se, sempre com o aviso "Coordenada com algarismos a mais"; se a área
# ficar vazia ou os minutos não existirem, vale para toda a FIR (parse_gamet).
# Só "N/S OF Nddddd…" (normal: N3930) e "E/W OF Wdddddd…" (normais: W00800 e
# W0800). BTN, "D OF LINE" e os SIGMET/AIRMET não mudam.
# (7.6.1, pedido do Duarte a 21-dez-2026) Também as de comprimento normal com
# minutos que não existem ("S OF N3390", "W OF W00890"): até à 7.6 liam-se como
# 34°30' e, fora da FIR, o fenómeno desaparecia em silêncio. Contam em toda a
# FIR, com o aviso "Coordenada com minutos impossíveis".
_COORD_MAIS_RE = re.compile(
    r"\b(?:[NS]\s+OF\s+(N\d{5,}|N\d{2}[6-9]\d(?!\d))"
    r"|[EW]\s+OF\s+([WE]\d{6,}|[WE]\d{2,3}[6-9]\d(?!\d)))")
_COORD_MAIS_TOK_RE = re.compile(r"[NS]\d{5,}|[WE]\d{6,}")
# As formas que a junção por AND de parse_gamet não apanha (até 5 algarismos):
# o qualificador seguinte fica noutra linha ("N OF N393000 AND" + "E OF …").
_COORD_MAIS_FIM_RE = re.compile(r"(?:N\d{6,}|[WE]\d{6,})(?:\s+AND)?\s*$")


def _coords_a_mais(txt):
    """[(escrita, lida, minutos existem)] das coordenadas com algarismos a mais
    nos qualificadores N/S/E/W OF: ("N39300", "N3930", True); desde a 7.6.1
    também as normais com minutos impossíveis: ("N3390", "N3390", False)."""
    out = []
    for m in _COORD_MAIS_RE.finditer(txt):
        c = m.group(1) or m.group(2)
        lida = c[:5] if m.group(1) else c[:6]
        out.append((c, lida, int(lida[-2:]) < 60))
    return out


def _so_minutos(coords):
    """(7.6.1) True se nenhuma das coordenadas tem algarismos a mais (só
    minutos impossíveis numa coordenada de comprimento normal)."""
    return all(c == lida for c, lida, _ in coords)

# -------------------------------------------------
# WIND PARSER — v25
# -------------------------------------------------

# Níveis do GAMET na ordem de emissão
_WIND_LEVELS = ["1000FT AGL", "2000FT AGL", "5000FT AGL", "FL100", "FL150"]

def parse_wind(secn2: str) -> list:
    """
    Extrai tabela de vento/temperatura da Secção II.
    Devolve lista de dicts:
      [{"station": str, "lat": float, "lon": float,
        "levels": {"1000FT AGL": {"dir":..,"spd":..,"temp":..}, ...}}, ...]
    """
    if not secn2:
        return []

    # Injectar quebras de linha antes de tokens-chave
    # (necessário quando o texto vem numa única linha do fetch IPMA)
    secn2 = re.sub(r"(?<!\n)(WIND/T\s*:)", r"\n\1", secn2)
    secn2 = re.sub(r"(?<!\n)(FZLVL\s*:)", r"\n\1", secn2)
    secn2 = re.sub(r"(?<!\n)(MNM\s+QNH)", r"\n\1", secn2)
    # Injectar quebra antes de cada nível de vento
    secn2 = re.sub(r"(?<!\n)(\d{4}FT\s+AGL)", r"\n\1", secn2)
    secn2 = re.sub(r"(?<!\n)(FL\d{3})\s+(\d{3}/\d{3}KT)", r"\n\1 \2", secn2)
    # Injectar quebra onde nome de estação segue imediatamente valor AMSL do FZLVL
    # ex: "7800FT AMSL LISBOA EVORA FARO" → "7800FT AMSL\nLISBOA EVORA FARO"
    secn2 = re.sub(r"(AMSL)\s*([A-Z]{4,})", r"\1\n\2", secn2)
    # Injectar quebra onde nome de estação (com ou sem espaço) precede coordenada
    # ex: "VISEUN4145 W" → "VISEU\nN4145 W"  (sem espaço)
    # ex: "VISEU N4145 W" → "VISEU\nN4145 W"  (com espaço)
    secn2 = re.sub(r"([A-Z])\s*(N[34]\d{3}\s+W)", r"\1\n\2", secn2)

    # Isolar bloco WIND/T — vai até MNM QNH (captura ambos os grupos de estações)
    wm = re.search(r"WIND/T\s*:(.*?)(?:MNM\s+QNH|$)", secn2, re.DOTALL)
    if not wm:
        return []
    wind_block = wm.group(1)

    # Tokenizar linha a linha — cada grupo: nomes / coords / 5 linhas de vento
    stations = []
    lines = [l.strip() for l in wind_block.splitlines() if l.strip()]

    def _parse_coord_line(line):
        """Extrai pares (lat, lon) de uma linha de coordenadas."""
        coords = []
        for m in re.finditer(r"N(\d{2})(\d{2})\s+W(\d{2,3})(\d{2})", line):
            lat = int(m.group(1)) + int(m.group(2)) / 60
            lon = -(int(m.group(3)) + int(m.group(4)) / 60)
            coords.append((lat, lon))
        return coords

    def _parse_wind_entry(token):
        """Extrai dir/spd/temp de um token tipo '170/007KT PS11'."""
        m = re.match(r"(\d{3})/(\d{3})KT\s+(PS|MS)(\d+)", token)
        if m:
            sign = 1 if m.group(3) == "PS" else -1
            return {
                "dir":  int(m.group(1)),
                "spd":  int(m.group(2)),
                "temp": sign * int(m.group(4)),
            }
        return None

    def _is_station_name_line(line):
        """
        True se a linha contém só nomes de estações (sem dígitos).
        Aceita acentos e pontos (ex.: BRAGANÇA, S. MIGUEL) — o critério
        real é "não tem dígitos e é maioritariamente maiúsculas".
        """
        if re.search(r"\d", line):
            return False
        letters = [c for c in line if c.isalpha()]
        if not letters:
            return False
        return all(c.isupper() for c in letters)

    def _is_coord_line(line):
        return bool(re.search(r"N\d{4}\s+W\d{4,5}", line))

    def _is_level_line(line):
        return bool(re.match(r"(\d{4}FT\s+AGL|FL\d{3})", line))

    def _split_names(names_line, n_expected):
        """
        Divide a linha de nomes em exactamente n_expected estações.

        O número de estações é dado pelas COORDENADAS (inequívocas), não
        pela contagem de palavras — nomes como "VILA REAL" ou "S. MIGUEL
        DE LAUNDOS" têm espaços e partiriam o alinhamento se se usasse
        simplesmente .split(). Quando há mais palavras do que estações,
        as palavras excedentes são agrupadas da esquerda para a direita.
        """
        words = names_line.split()
        if n_expected <= 0:
            return []
        if len(words) == n_expected:
            return words
        if len(words) < n_expected:
            # Menos palavras do que coordenadas — devolver o que há
            return words
        # Mais palavras do que estações: agrupar o excedente no início,
        # mantendo as últimas estações com uma palavra cada
        extra = len(words) - n_expected
        grouped = [" ".join(words[:extra + 1])]
        grouped.extend(words[extra + 1:])
        return grouped

    def flush_group(names_line, coords, lvl_lines):
        """Cria entradas de estação a partir de um grupo recolhido."""
        names = _split_names(names_line, len(coords))
        n = min(len(names), len(coords))
        entries = []
        for k in range(n):
            entry = {
                "station": names[k],
                "lat": coords[k][0],
                "lon": coords[k][1],
                "levels": {},
            }
            for lvl_line in lvl_lines:
                # Extrair nível e os n tokens de vento
                lm = re.match(r"(\d{4}FT\s+AGL|FL\d{3})\s+(.*)", lvl_line)
                if not lm:
                    continue
                level_key = lm.group(1)
                rest = lm.group(2)
                # Cada estação tem: DDD/DDDKT PSxx ou MSxx
                tokens = re.findall(r"\d{3}/\d{3}KT\s+(?:PS|MS)\d+", rest)
                if k < len(tokens):
                    parsed = _parse_wind_entry(tokens[k])
                    if parsed:
                        entry["levels"][level_key] = parsed
            entries.append(entry)
        return entries

    # Parse linha a linha
    cur_names  = ""
    cur_coords = []
    cur_levels = []

    for line in lines:
        if _is_station_name_line(line):
            # Novo grupo — flush anterior se existir
            if cur_names and cur_coords and cur_levels:
                stations.extend(flush_group(cur_names, cur_coords, cur_levels))
            cur_names  = line
            cur_coords = []
            cur_levels = []
        elif _is_coord_line(line):
            cur_coords.extend(_parse_coord_line(line))
        elif _is_level_line(line):
            cur_levels.append(line)

    # Flush último grupo
    if cur_names and cur_coords and cur_levels:
        stations.extend(flush_group(cur_names, cur_coords, cur_levels))

    return stations



# -------------------------------------------------
# PARSER — v25
# -------------------------------------------------

# Palavras-chave que NÃO devem ser confundidas com visibilidade ou altitude
_FL_PATTERN = re.compile(r"FL\d{2,3}")          # FL050, FL100, FL150 …
_HPA_PATTERN = re.compile(r"\d+\s*HPA")         # 986HPA, 1005HPA …

_TS_DISPLAY = {
    "ISOL_EMBD": "ISOL/EMBD",
}

def _ts_label(val):
    return _TS_DISPLAY.get(val, val)

def _trend_icon(layer_str):
    """
    Devolve um ícone de tendência para uma string de camada que pode
    conter INTSF (intensificação) ou WKN (enfraquecimento) — ajuda a
    destacar visualmente fenómenos que estão a piorar, mesmo quando o
    valor de severidade reportado (MOD/SEV) ainda não reflecte isso.
    """
    if not layer_str:
        return ""
    if "INTSF" in layer_str:
        return " 📈"
    if "WKN" in layer_str:
        return " 📉"
    return ""

def _trend_text(layer_str):
    """Variante em texto simples de _trend_icon, para uso no PDF (matplotlib
    não renderiza emoji de forma fiável sem fontes específicas)."""
    if not layer_str:
        return ""
    if "INTSF" in layer_str:
        return " [A INTENSIFICAR]"
    if "WKN" in layer_str:
        return " [A ENFRAQUECER]"
    return ""


# -------------------------------------------------
# JANELA HORÁRIA — estado face à hora actual
# -------------------------------------------------
# A janela "HH/HH" de um campo NÃO altera a decisão (continua a valer para
# todo o período, por ser o conservador: a previsão pode atrasar-se ou
# antecipar-se). Mas o piloto deve saber se, à hora a que consulta, o
# fenómeno já passou ou ainda não começou. Desde a 4.2 há também uma decisão
# informativa do resto do período (resto_do_periodo, ANÁLISE COMPLETA).
_WINDOW_RE = re.compile(r"(\d{2})–(\d{2})Z")

def window_status(window, start_dt, now=None):
    """
    Devolve "activo agora", "já terminou", "ainda não começou" ou "" (sem
    dados). `start_dt` é o início da validade do GAMET, que fixa o dia a
    que as horas da janela se referem.
    """
    iv = janela_intervalo(window, start_dt)
    if iv is None:
        return ""
    now = now or datetime.now(timezone.utc)
    ini, fim = iv
    if now < ini:
        return "ainda não começou"
    if now >= fim:
        return "já terminou"
    return "activo agora"


def janela_intervalo(window, start_dt):
    """(início, fim) da janela "HH–HHZ", com o dia mais próximo do início da
    validade `start_dt`; None se não houver janela legível."""
    m = _WINDOW_RE.search(window or "")
    if not m or start_dt is None:
        return None
    h1, h2 = int(m.group(1)), int(m.group(2))
    if h1 > 24 or h2 > 24:
        return None
    # O GAMET só dá horas: o dia é o do candidato (véspera, mesmo dia,
    # dia seguinte) mais próximo do início da validade. Ex.: válido desde
    # as 21Z, "00/03" é na madrugada seguinte; válido desde as 12Z, "10/12"
    # é na manhã do próprio dia (e já terminou).
    meia_noite = start_dt.replace(hour=0, minute=0, second=0, microsecond=0)
    candidatos = [meia_noite + timedelta(days=k, hours=h1) for k in (-1, 0, 1)]
    ini = min(candidatos, key=lambda c: abs((c - start_dt).total_seconds()))
    fim = ini.replace(hour=0) + timedelta(hours=h2) if h2 != 24 else \
          ini.replace(hour=0) + timedelta(days=1)
    if fim <= ini:                          # cruza a meia-noite
        fim += timedelta(days=1)
    return ini, fim

def annotate_window_notes(notas, start_dt, now=None):
    """Acrescenta o estado actual às notas de janela horária.

    (7.2.2, pedido do Duarte a 29-nov-2026) "já terminou às 12Z" (com a
    hora; "activo agora" e "ainda não começou" ficam). Enquanto a margem do
    resto do período (`_RESTO_MARGEM`, 1 h) não passou, diz também que o
    "Resto do período" só a deixa de contar a partir dessa hora — nunca diz
    que já não conta (um bloco de janela ambígua conta sempre)."""
    saida = []
    now = now or datetime.now(timezone.utc)
    for n in notas or []:
        estado = window_status(n, start_dt, now) if "apenas" in n and _WINDOW_RE.search(n) else ""
        iv = janela_intervalo(n, start_dt) if estado else None
        if iv:
            _, fim = iv
            if estado == "já terminou":
                estado = f"já terminou às {fim:%H}Z"
                margem = fim + _RESTO_MARGEM
                if now < margem:
                    estado += (f"; o «Resto do período» só a deixa de contar a partir das "
                               f"{margem:%H}Z")
        saida.append(f"{n} — {estado}" if estado else n)
    return saida


_NOTA_PIOR_CASO = ("A cor da zona é o pior caso de todo o período do GAMET: o que já "
                   "terminou continua a contar nela. Para o que falta, vê o «Resto do "
                   "período», quando aparece.")


def nota_pior_caso(notas):
    """(7.2.2) Frase para juntar uma vez ao alcance quando alguma janela já
    terminou ("" se nenhuma)."""
    return _NOTA_PIOR_CASO if any("já terminou" in x for x in notas or ()) else ""

# Fenómenos de SIGWX (além da trovoada) que forçam NO-GO, com a descrição
# usada nos motivos. GR isolado = granizo sem trovoada (TSGR conta como TS).
_SIGWX_SEVEROS = {
    "SQL":  "linha de borrasca",
    "FZRA": "chuva que gela",
    "FZDZ": "chuvisco que gela",
    "DS":   "tempestade de poeira",
    "SS":   "tempestade de areia",
    "FC":   "nuvem funil",
    "TC":   "ciclone tropical",
    "GR":   "granizo",
}

# Base de nuvem em SIG CLD — ver comentário no estado "CLD" de parse_gamet.
_CLD_BASE_RE = re.compile(
    # Um número COLADO a '-' ou '/' é topo ou fim de intervalo, nunca base
    # (a regra da 3.10). Desde a 4.0 está no lookbehind e não num "continue"
    # depois do match: com intervalos com espaços, um match que começasse num
    # número colado ("-030 - 045HFT") levava consigo a base que vem a seguir.
    # (7.4.3) A quantidade pode vir colada à base ("BKN001-BKN003/008HFT AGL",
    # GAMET real 120900/121500 de 12-dez-2026, gralha do IPMA de "BKN
    # 001-003/008HFT"): até à 7.4.2 a base desaparecia em silêncio. A
    # quantidade só conta se não estiver ela própria colada a letra,
    # algarismo, '-' ou '/' ("-BKN003" continua a não começar uma base).
    r"(?:(?<![\dA-Z/\-])|(?<=(?<![\dA-Z/\-])(?:FEW|SCT|BKN|OVC)))"
    r"(?P<base>SFC|\d{3,5})"
    # Fim do intervalo de bases, colado ou com espaços ("002 - 004", 4.0).
    # Nas formas coladas a base é o primeiro número, como até à 3.10 (o topo
    # nunca é base, mesmo se for menor: "020/002HFT" → 2000). Nas formas com
    # espaços ou ABV, que a 3.10 não lia de seguida, ela lia o número a
    # seguir ao separador como base — entra no mínimo (ver o estado "CLD"),
    # para nunca ficar mais alta do que a leitura da 3.10.
    # (7.4.3) A quantidade pode vir repetida antes do fim ("-BKN003",
    # "- BKN 003"). Com ela o fim entra sempre no mínimo: a 7.4.2 lia como
    # base o número depois de "BKN " ("FEW008-SCT 006/012HFT" → 600), e a
    # base nunca fica mais alta do que essa leitura.
    r"(?:(?P<sfim>\s*-\s*)(?:(?P<qfim>FEW|SCT|BKN|OVC)\s*)?(?P<fim>\d{3,5}))?"
    # Topo, simples ou em intervalo (3.8): "050-090/100-130HTF AMSL" (GAMET
    # real 201500/202100, Secção II). Com um só número no topo a expressão
    # não casava a partir da base e a base desaparecia em silêncio. O topo
    # é ignorado.
    # Topo com "ABV" e espaços à volta da barra (4.0, revisor do PR #26):
    # "002/ABV 030HFT", "002/ABV030HFT", "002 / 030HFT". Até à 4.0 a base
    # não casava e o TOPO era lido como base (3000 ft → GO em silêncio).
    r"(?:(?P<stopo>\s*/\s*(?:ABV\s*)?)"
    r"(?:(?P<topo>\d{3,5})(?:(?P<stf>\s*-\s*)(?P<topofim>\d{3,5}))?|XXX)"
    # Segundo topo depois de outra barra (4.7.2): "060-090/100/130HFT AMSL"
    # (GAMET real 060300/060900, Secção II; gralha do IPMA de "100-130").
    # Sem isto nada casava a partir da base e ela desaparecia em silêncio
    # ("002-008/010/015HFT" em SIG CLD → GO). Colado é topo (ignorado); com
    # espaços ou ABV entra no mínimo, como os outros separadores da 4.0.
    r"(?:(?P<st2>\s*/\s*(?:ABV\s*)?)(?P<topo2>\d{3,5}))?)?"
    # "HTF" (3.7) é gralha do IPMA para "HFT" (GAMET real 201500/202100:
    # "LCA BKN 008/010HTF AGL"). Sem ela a base desaparecia em silêncio.
    r"\s*(?P<unit>HFT|HTF|FT)\b"
    # Referência opcional (3.3): o IPMA escreveu "LCA BKN 002-008/010HFT"
    # sem AGL nem AMSL (GAMETs reais 172100 e 180300). Exigi-la fazia a base
    # de 200 ft desaparecer em silêncio (MARGINAL em vez de NO-GO). Sem
    # referência a base é lida como AGL — ver o estado "CLD".
    r"(?:\s+(?P<ref>AGL|AMSL)\b)?"
)

# Início de subentrada com ar de qualificador geográfico (3.4), lido ou não
# por extract_polygon: "N OF", "NW OF", "N PART", "BTN", "WI", "ALONG",
# "ENTIRE FIR" ou uma coordenada. MAR/LAN/COT sozinhos não são área.
# "ENTIRE FIR" é toda a FIR, lida — não gera aviso.
_AREA_INI_RE = re.compile(
    r"(?:\d{2}/\d{2}\s+)?"
    r"(?:(?:[NS][EW]?|[EW])\s+(?:OF|PART)\b|(?:[NSEW]\s+)?BTN\b|WI\b|ALONG\b|ENTIRE\s+FIR\b"
    r"|[NS]\d{4}\b|[WE]\d{5}\b)")
_ENTIRE_FIR_RE = re.compile(r"(?:\d{2}/\d{2}\s+)?ENTIRE\s+FIR\b")


def subentradas_sem_area(text):
    """
    Subentradas cuja área geográfica não foi reconhecida e que, por isso,
    foram aplicadas a toda a FIR (3.4). Lista de textos ("CAMPO: conteúdo"),
    para o aviso do briefing e para o relatório do arquivo.
    """
    sem_area = []
    parse_gamet(text, sem_area)
    return sem_area


def leituras_relevo(text):
    """
    (7.1) Leituras de "MT ABV nnnHFT AMSL …" na Secção I: lista de
    (tipo, campo, texto, limiar) — tipo "ok" (o que vem depois só nas
    quadrículas de relevo ≥ limiar), "duvida" (SFC VIS que não se lê com
    segurança: fica como na 7.0) ou "outro" (outro campo: fica como na 7.0).
    Desde a 7.6 "ok" inclui as linhas da SFC VIS e do SIG CLD com o "MT ABV"
    logo a seguir à área (`_mt_inicio`): o texto é a linha inteira.
    """
    relevo = []
    parse_gamet(text, relevo=relevo)
    return relevo


def subentradas_alargadas(text):
    """
    Subentradas com um cardinal solto antes de BTN ("S BTN N3720 - N3800"),
    cuja área foi alargada ao semiplano (3.5). Lista de pares
    ("CAMPO: conteúdo", leitura), ex.: (…, "S OF N3800").
    """
    alargadas = []
    parse_gamet(text, alargadas=alargadas)
    return alargadas


def coordenadas_a_mais(text):
    """
    (7.5.1) Subentradas da Secção I com uma coordenada com algarismos a mais
    ("N OF N39300"). Lista de dicts: "texto" ("CAMPO: conteúdo"), "coords"
    [(escrita, lida, minutos existem)] — também as normais com minutos
    impossíveis, "S OF N3390" (7.6.1) —, "toda" ("" ou o motivo por que os
    valores contam em toda a FIR: "minutos", "vazia", "ilegivel"), "nb" e
    "nb_fir" (nº de valores lidos com essa área, e os que contam em toda a FIR),
    "nb_cb" (dos lidos, os do CB/TCU que a regra da 4.9 põe em toda a FIR),
    "sups" (superfícies dos de "nb_fir"), "solta" (a coordenada ficou separada do resto
    da área, que é a que conta).
    """
    coords = []
    parse_gamet(text, coords_mais=coords)
    return coords


def campos_nao_interpretados(text):
    """
    Subentradas da Secção I com conteúdo (não NIL) que não geraram nenhum
    fenómeno (3.9, pedido do Duarte a 21-out-2026). Lista de textos
    ("CAMPO: conteúdo"), para o aviso do briefing e para o relatório do
    arquivo. Uma subentrada é a linha que abre o campo ou um qualificador
    geográfico, mais as linhas sem qualificador que se lhe seguem. Não conta
    a subentrada cuja área cai fora da FIR ou da superfície (MAR/LAN/COT):
    essa foi lida e descartada de propósito.
    """
    sem_fenomeno = []
    parse_gamet(text, sem_fenomeno=sem_fenomeno)
    return sem_fenomeno


def linhas_sem_intensidade(text):
    """(7.8) Linhas de TURB/ICE/MTW da Secção I sem intensidade escrita, lidas
    como severas."""
    out = []
    parse_gamet(text, sem_intensidade=out)
    return out


# (6.1) Nomes de campo da Secção I que a máquina de estados conhece (os de
# _CAMPO_INI_RE). Um "NOME:" que não acabe num destes não abre campo: o texto
# fica colado ao campo anterior (como continuação, e pode recortá-lo) ou, logo
# depois de SECN I, é ignorado — foi assim que "SFC WIND:" passou em silêncio
# até à 4.7.5 (relatório W45, g.2).
_CAMPO_CONHECIDO_FIM_RE = re.compile(
    r"(?:^|\s)(?:SFC\s+VIS|SIG\s+VIS|VIS|SIG\s+CLD|CLD|SIGWX|TURB|ICE|MT\s+OBSC"
    r"|SFC\s+(?:WSPD|WIND)|MTW|VA)$")
# O nome é a palavra (só letras, 2 ou mais) imediatamente antes de ":", com a
# anterior só se for SFC, SIG ou MT (as 1.as palavras dos nomes de duas): sem
# isto o aviso mostrava a última palavra do campo anterior ("BR WINDS:").
_NOME_CAMPO_RE = re.compile(r"\b((?:(?:SFC|SIG|MT)[ \t]+)?[A-Z]{2,})[ \t]*:")


def campos_desconhecidos(text):
    """
    (6.1, relatório W45 g.2; pedido do Duarte a 20-nov-2026) Campos da
    Secção I com um nome que a app não conhece ("SFC WINDS: …"). Lista de
    textos "NOME: conteúdo" (o conteúdo até ao "NOME:" seguinte, no máximo
    120 caracteres), para o aviso "Campo desconhecido" do briefing e para o
    scripts/analisar.py. A Secção I vai de "SECN I" até "SIGMET APPLICABLE" ou
    "SECN II". Só avisa: a leitura e a decisão não mudam.
    """
    norm = re.sub(r"\s+", " ", normalize(text))
    m = re.search(r"\bSECN\s+I\b", norm)
    if not m:
        return []
    secn1 = re.split(r"\bSIGMET\s+APPLICABLE\b|\bSECN\s+II\b", norm[m.end():])[0]
    nomes = list(_NOME_CAMPO_RE.finditer(secn1))
    out = []
    for i, n in enumerate(nomes):
        nome = n.group(1)
        if _CAMPO_CONHECIDO_FIM_RE.search(nome):
            continue
        fim = nomes[i + 1].start() if i + 1 < len(nomes) else len(secn1)
        conteudo = secn1[n.end():fim].strip().rstrip("=").strip()
        if len(conteudo) > 120:
            conteudo = conteudo[:117].rstrip() + "…"
        out.append(f"{nome}: {conteudo}".strip())
    return out


# (7.7, pedido do Duarte a 27-dez-2026) Vocabulário da Secção I, para o aviso
# "Possível gralha no boletim do IPMA": tudo o que a app lê ou o que o Anexo 3
# prevê. Uma palavra que a app passe a ler tem de entrar aqui.
_VOCAB_SECN1 = frozenset("""
SECN I SFC VIS SIG CLD SIGWX TURB ICE MT OBSC VA NIL AND OR EXC OF N S E W
NE NW SE SW BTN WI LINE ENTIRE FIR PART ALONG TS TSGS
LCA ISOL OCNL FRQ EMBD GEN MOD SEV HVY ABV BLW TOP TOPS MAR LAN COT
FEW SCT BKN OVC CB TCU AS AC NS ST SC CU CI CC CS FG BR RA DZ SN SG PL HZ FU DU SA
SHRA SHSN SHGS SHGR TSRA TSSN TSGR GR GS FZRA FZDZ FZFG BCFG MIFG PRFG VCFG
BLSN DRSN BLDU BLSA DS SS
INTSF WKN NC STNR MOV KT MPS KMH AGL AMSL HFT FT M KM NM FL IN INC OBS FCST
WSPD WIND MTW SQL FC TC HAZARDOUS WX SIGMET APPLICABLE AT TIME ISSUE
""".split())
_PADROES_SECN1_RE = re.compile("|".join(f"(?:{p})" for p in (
    r"FL\d{3}(?:/(?:FL)?\d{3})?", r"\d{3}/\d{3}",
    r"SFC/(?:XXX|(?:FL)?\d{3}(?:HFT|HTF)?|\d{3,5}(?:HFT|HTF|FT))",
    r"\d{3,4}(?:-\d{3,4})?M", r"\d{1,2}(?:[.,]\d+)?KM", r"\d{4},\d{1,2}KM", r"\d{1,3}NM",
    # Bases, também com a quantidade colada ou repetida (7.4.3)
    r"(?:FEW|SCT|BKN|OVC)?\d{3,5}(?:-(?:FEW|SCT|BKN|OVC)?\d{3,5})?"
    r"(?:/(?:\d{3,5}(?:-\d{3,5})?|XXX))?(?:HFT|HTF|FT)",
    r"-?(?:FEW|SCT|BKN|OVC)\d{3,5}(?:/(?:\d{3,5}|XXX))?(?:HFT|HTF|FT)?",
    r"(?:\d{3}/)?\d{2,3}(?:-\d{2,3})?(?:G\d{2,3})?(?:KT|MPS|KMH)")))
_UNIDADES_SECN1 = frozenset("M KM NM KT MPS KMH FT HFT".split())
_MAX_GRALHAS = 5    # palavras mostradas no aviso


def _palavra_conhecida(tok):
    """True se a palavra da Secção I tem uma forma prevista."""
    if tok in _VOCAB_SECN1 or _PADROES_SECN1_RE.fullmatch(tok):
        return True
    m = re.fullmatch(r"(\d{2})/(\d{2})", tok)                 # janela HH/HH
    if m:
        return int(m[1]) <= 24 and int(m[2]) <= 24
    # Coordenadas: minutos possíveis e à volta da FIR ("N2300", "N8300" não são)
    m = re.fullmatch(r"N(\d{2})(\d{2})", tok)
    if m:
        return 35 <= int(m[1]) <= 43 and int(m[2]) < 60
    m = re.fullmatch(r"W0?(\d{2})(\d{2})", tok)
    if m:
        return 5 <= int(m[1]) <= 17 and int(m[2]) < 60
    # Combinações: cada parte tem de ser conhecida (FG/BR, MOD/SEV, +RA/DZ)
    partes = tok.split("/")
    return all(p.lstrip("+") in _VOCAB_SECN1 for p in partes)


def palavras_desconhecidas(text):
    """
    (7.7, pedido do Duarte a 27-dez-2026) Palavras da Secção I que a app não
    conhece ("SCF/FL060", "N4100T", "AGLL"), pela ordem do texto e sem
    repetições, para o aviso "Possível gralha no boletim do IPMA" e para o
    scripts/analisar.py. Um número sem unidade ("0800-5000", "5000") também
    conta. Ficam de fora as que já têm aviso próprio (coordenadas com algarismos
    a mais ou minutos impossíveis, nome de um "Campo desconhecido"). Só avisa: a
    leitura e a decisão não mudam. Não apanha uma gralha com ar de texto certo
    (N3805 por N3800).
    """
    norm = re.sub(r"\s+", " ", normalize(text))
    m = re.search(r"\bSECN\s+I\b", norm)
    if not m:
        return []
    secn1 = re.split(r"\bSIGMET\s+APPLICABLE\b|\bSECN\s+II\b", norm[m.end():])[0]
    com_aviso = {e for c in coordenadas_a_mais(text) for e, _, _ in c["coords"]}
    for c in campos_desconhecidos(text):
        com_aviso.update(c.split(":", 1)[0].split())
    # A vírgula entre algarismos é decimal ("1,5KM"); as outras separam
    toks = [t.strip("=.;()") for t in re.split(r"[\s:]+|,(?!\d)|(?<!\d),", secn1)]
    toks = [t for t in toks if re.search(r"[^\W_]", t)]       # só pontuação não conta
    out = []
    for i, t in enumerate(toks):
        com_unidade = (re.fullmatch(r"\d+(?:-\d+)?", t) and i + 1 < len(toks)
                       and toks[i + 1] in _UNIDADES_SECN1)
        if not (com_unidade or t in com_aviso or t in out or _palavra_conhecida(t)):
            out.append(t)
    return out


def avisos_gralhas(text):
    """(7.7) Um só aviso com as palavras que a app não conhece na Secção I."""
    ps = palavras_desconhecidas(text)
    if not ps:
        return []
    lista = ", ".join(f"`{p.replace('`', '')[:40]}`" for p in ps[:_MAX_GRALHAS])
    if len(ps) > _MAX_GRALHAS:
        lista += f" e mais {len(ps) - _MAX_GRALHAS}"
    return [("aviso", f"⚠️ **Possível gralha no boletim do IPMA** — {lista}. A app pode não "
                      "ter lido bem esta parte. Confirma no texto original.")]


# Conteúdo que não pede fenómeno: vazio, só pontuação, só a janela ou NIL.
_SEM_CONTEUDO_RE = re.compile(r"[\W_]*(?:\d{2}/\d{2}[\W_]*)?(?:NIL[\W_]*)?")

# Janela seguida de superfície (4.1): "11/15 MAR AND COT …" abre uma subentrada
# nova (GAMET real 270900/271500). Até à 4.0 ficava na linha da subentrada
# anterior: a linha inteira era recortada por MAR∪COT e a janela perdia-se.
_SUP_SEQ = r"(?:MAR|LAN|COT)\b(?:\s+(?:AND\s+)?(?:MAR|LAN|COT)\b)*+"
_JANELA_SUP_RE = re.compile(r"(\d{2})/(\d{2})\s+" + _SUP_SEQ)
_JANELA_SUP_MEIO_RE = re.compile(r"(?<=\w)\s+(?=(\d{2})/(\d{2})\s+" + _SUP_SEQ + r")")
_CAMPO_INI_RE = re.compile(
    r"(?:SFC\s+VIS|SIG\s+VIS|VIS|SIG\s+CLD|CLD|SIGWX|TURB|ICE|MT\s+OBSC|SFC\s+(?:WSPD|WIND)|MTW|VA)\s*:?\s*")
# Depois da superfície vem um qualificador geográfico ou outra janela: não se
# parte (fica como na 4.0).
_DEPOIS_SUP_QUAL_RE = re.compile(
    r"\s*(?:(?:AND\s*)?$|\d{2}/\d{2}\b|(?:[NS][EW]?|[EW])\s+(?:OF|PART)\b|(?:[NSEW]\s+)?BTN\b|WI\b"
    r"|ALONG\b|ENTIRE\b|[NS]\d{4}\b|[WE]\d{5}\b)")


def _partir_janela_superficie(linha):
    """
    Parte a linha antes de cada "HH/HH MAR|LAN|COT [[AND] …]" que não a abre
    (4.1). Não parte se o que vem antes é só o nome do campo, nem se depois da
    superfície vem um qualificador geográfico, outra janela ou o fim da linha.
    Devolve a lista de partes (uma só se não partiu). Desde a 4.3 só serve a
    leitura da 4.2 (`_spans_41`), que é a garantia da leitura nova.
    """
    return [linha[a:b].strip() for a, b in _spans_41(linha)]


def _spans_41(linha):
    """Posições (início, fim) das partes de `_partir_janela_superficie`."""
    cortes = []
    for m in _JANELA_SUP_MEIO_RE.finditer(linha):
        h1, h2 = int(m.group(1)), int(m.group(2))
        if h1 > 23 or h2 > 23:
            continue
        if _CAMPO_INI_RE.fullmatch(linha[:m.start()]):
            continue
        fim_sup = _JANELA_SUP_RE.match(linha, m.end()).end()
        if _DEPOIS_SUP_QUAL_RE.match(linha, fim_sup):
            continue
        cortes.append((m.start(), m.end()))
    if not cortes:
        return [(0, len(linha))]
    spans, ini = [], 0
    for a, b in cortes:
        spans.append((ini, a))
        ini = b
    spans.append((ini, len(linha)))
    return [(a, b) for a, b in spans if linha[a:b].strip()]


# Janela a meio da linha (4.3, pedido do Duarte a 28-out-2026): uma janela
# "HH/HH" válida depois de conteúdo do campo abre SEMPRE uma subentrada nova,
# com a sua janela. Até à 4.2 só "HH/HH MAR|LAN|COT" seguido de valores o fazia:
# em "09/11 N OF N4000 BKN 002/006HFT AGL 11/15 MAR" a 1.ª subentrada era
# recortada pela superfície da seguinte (a base de 200 ft deixava de contar em
# terra) e em "09/11 0800M FG 13/15 2000M BR" os dois valores ficavam 09–11Z.
# Só conta "HH/HH" com 00 ≤ HH ≤ 24, entre espaços (ou no fim) e sem unidade a
# seguir: "002/006HFT", "06/ 090HFT", "260/009KT", "SFC/FL050" ou "20/24 KT"
# não são janelas.
_JANELA_MEIO_RE = re.compile(r"(?<=\s)(\d{2})/(\d{2})(?=\s|$)")
_NAO_JANELA_RE = re.compile(r"\s*(?:HFT|HTF|FT|KT|KMH|MPS|KM|M|HPA|AGL|AMSL|NM|FL)\b")
_CAMPO_LINHA_RE = re.compile(
    r"(?:SFC\s+VIS|SIG\s+VIS|VIS|SIG\s+CLD|CLD|SIGWX|TURB|ICE|MT\s+OBSC|SFC\s+(?:WSPD|WIND)|MTW|VA)\b\s*:?")
# Palavras que não são conteúdo do campo: área, superfície, LCA, janela. Uma
# janela que só tem isto antes ("N OF N4000 11/15 BKN …", "LCA 09/11 …") é a
# da própria subentrada e não a parte.
_SO_AREA_TOK_RE = re.compile(
    r"AND|OF|PART|BTN|WI|ALONG|ENTIRE|FIR|LINE|MAR|LAN|COT|LCA|[NS][EW]?|[EW]|-+"
    r"|[NS]\d{2,4}|[WE]\d{3,5}|(?:[NSWE]\d{2,5}-)+[NSWE]\d{2,5}|\d{2}/\d{2}|\d{1,3}NM")


def _cortes_janela(linha):
    """
    Janelas a meio da linha que abrem uma subentrada nova (4.3): lista de
    (posição, h1, h2). Não parte se antes (desde o início da linha ou o corte
    anterior) só há o nome do campo, área, superfície, LCA ou janelas, nem se
    a janela está no fim da linha.
    """
    cortes, ini = [], 0
    for m in _JANELA_MEIO_RE.finditer(linha):
        h1, h2 = int(m.group(1)), int(m.group(2))
        if h1 > 24 or h2 > 24:
            continue
        depois = linha[m.end():]
        if not depois.strip() or _NAO_JANELA_RE.match(depois):
            continue
        antes = linha[ini:m.start()]
        if ini == 0:
            mc = _CAMPO_LINHA_RE.match(antes)
            if mc:
                antes = antes[mc.end():]
        if all(_SO_AREA_TOK_RE.fullmatch(t) for t in re.findall(r"[^\s:,;.=]+", antes)):
            continue
        cortes.append((m.start(), h1, h2))
        ini = m.start()
    return cortes


# Superfície a meio da linha (4.7.6): "LCA BKN 006-008/012HFT AGL MAR AND COT
# ISOL/EMBD TCU/CB …" (GAMET real 081500/082100 de 8-nov-2026). Até à 4.7.5 só
# uma janela abria parte nova; a superfície recortava a linha inteira e o LCA
# BKN 006 ficava só no mar e na costa (com uma base < 500 ft o interior ficava
# GO). Uma superfície depois de conteúdo do campo e seguida de mais conteúdo
# abre parte nova: o que vem antes fica com a área da subentrada, o que vem
# depois com a superfície. Cada parte é unida com a área que a 4.7.5 lhe dava
# (garantia em parse_gamet, como a da 4.3).
_SUP_MEIO_RE = re.compile(r"(?<![\w/\-])" + _SUP_SEQ)
# Algo com ar de área depois da superfície (mesmo mais à frente na parte): não
# se parte, fica como na 4.7.5 — a parte nova nunca abre uma subentrada.
_AREA_ALGURES_RE = re.compile(
    r"\b(?:[NS][EW]?|[EW])\s+(?:OF|PART)\b|\b(?:BTN|WI|ALONG|ENTIRE|LINE)\b"
    r"|\b[NS]\d{2,4}\b|\b[WE]\d{3,5}\b|\b\d{1,3}\s*NM\b")


# Grupo de CB/TCU em SIG CLD (4.9): "ISOL TCU/CB", "ISOL/EMBD CB/TCU", "OCNL CB",
# "CB". O grupo começa no 1.º qualificador (ISOL/OCNL/FRQ/EMBD) colado ao CB.
_CB_GRUPO_RE = re.compile(
    r"(?<![\w/])(?:(?:ISOL|OCNL|FRQ|EMBD)(?:\s*/\s*(?:ISOL|OCNL|FRQ|EMBD))*\s+)?"
    r"(?:TCU\s*/\s*CB|CB(?:\s*/\s*TCU)?)\b")
# Termos que, sozinhos antes do grupo, NÃO são um qualificador próprio dele
# (LCA, janela, ligação): o CB fica com a área herdada da subentrada.
_NAO_QUAL_PROPRIO_RE = re.compile(r"LCA|AND|-+|\d{2}/\d{2}")


def _cortes_superficie(linha, cortes_janela=()):
    """
    Posições das superfícies a meio da linha que abrem uma parte nova (4.7.6),
    dentro de cada parte de `_cortes_janela` (posições `cortes_janela`). Não
    parte se antes (desde o início da parte ou o corte anterior) só há o nome
    do campo, área, superfície, LCA ou janelas, nem se depois da superfície vem
    o fim da linha, outra janela ou um qualificador geográfico, nem se há algo
    com ar de área (`_AREA_ALGURES_RE`) no resto da parte.
    """
    lim = [0] + sorted(cortes_janela) + [len(linha)]
    cortes = []
    for a, b in zip(lim, lim[1:]):
        ini = a
        for m in _SUP_MEIO_RE.finditer(linha, a, b):
            antes = linha[ini:m.start()]
            if ini == 0:
                mc = _CAMPO_LINHA_RE.match(antes)
                if mc:
                    antes = antes[mc.end():]
            # Conteúdo do campo: um termo que não é área (só pontuação não conta:
            # "BTN N4050 ~ N3840 MAR …" é uma área ilegível, não um valor)
            if all(_SO_AREA_TOK_RE.fullmatch(t) or not re.search(r"[A-Z0-9]", t)
                   for t in re.findall(r"[^\s:,;.=]+", antes)):
                continue
            resto = linha[m.end():b]
            if (_SEM_CONTEUDO_RE.fullmatch(resto) or _DEPOIS_SUP_QUAL_RE.match(resto)
                    or _AREA_ALGURES_RE.search(resto) or _DIAGONAL_RE.search(resto)):
                continue
            cortes.append(m.start())
            ini = m.start()
    return cortes


# "MT ABV nnnHFT AMSL" a meio da linha (7.1, decisão do Duarte a 25-nov-2026;
# GAMETs reais 241500, 242100, 250300 e 250900 de 24/25-nov-2026: "SFC VIS:LAN
# LCA 3000-5000M BR/RA/DZ MT ABV 035HFT AMSL 0200-5000M SN"). Até à 7.0 os dois
# valores ficavam na área da subentrada, ambos com o LCA (VIS 200 m LCA →
# MARGINAL em toda a terra) e a montanha perdia-se. Agora o "MT ABV …" abre uma
# parte nova, numa linha à parte: o que vem antes fica como estava; o que vem
# depois fica com a área da subentrada ∩ a superfície da linha ∩ as quadrículas
# de relevo (MEF) ≥ o limiar, sem o LCA (só se estiver escrito depois) e com a
# janela da parte. Na dúvida fica como na 7.0, com aviso.
_MT_ABV_RE = re.compile(r"(?<![\w/])MT\s+ABV\b")
_MT_ABV_OK_RE = re.compile(r"MT\s+ABV\s+(?:(\d{3})HFT|(\d{4,5})FT)\s+AMSL\b")
_SUP_SOLTA_RE = re.compile(r"(?<![\w/\-])(?:MAR|LAN|COT)\b")
# (7.1, revisor do PR #70) Só a SFC VIS (o caso real e o que o Duarte decidiu).
# O que vem depois do "MT ABV" tem de ser só valores de VIS, tempo presente, LCA
# e pontuação (lista branca), com pelo menos um valor de VIS lido; senão fica
# como na 7.0 ("OBSC", "IN CLD", "BKN 002HFT"…).
_MT_VIS_VALOR_RE = re.compile(
    r"(?<![\w/.\-])(?:(?:BLW|ABV)\s+(\d{3,4})M|(\d{3,4})-(\d{3,4})M|(\d{3,4})M"
    r"|(?:\d{1,2},\d+|\d+(?:\.\d+)?)\s*KM|(\d{4})(?:-(\d{4}))?)(?![\w/\-])")
_MT_VIS_WX = {"SN", "FG", "BR", "RA", "DZ", "HZ", "FU", "DU", "SA", "SG", "GS", "PL", "IC",
              "SHSN", "SHRA", "SHGS", "SHRASN", "SHSNRA", "RASN", "SNRA", "DZRA", "RADZ",
              "BCFG", "MIFG", "PRFG", "FZFG", "BLSN", "DRSN", "FZRA", "FZDZ"}


def _mt_vis_lista_branca(resto):
    """(7.1) True se `resto` (o que vem depois do "MT ABV …") tem pelo menos um
    valor de VIS legível (100–9999 m, ou KM) e nada além de valores de VIS,
    tempo presente (combinações com "/"), LCA e pontuação."""
    lido = False
    for m in _MT_VIS_VALOR_RE.finditer(resto):
        nums = [int(g) for g in m.groups() if g]
        if not nums or any(100 <= n <= 9999 for n in nums):
            lido = True
    sobra = _MT_VIS_VALOR_RE.sub(" ", resto)
    for t in re.findall(r"[^\s,;.=]+", sobra):
        if t == "LCA" or all(w.lstrip("+-") in _MT_VIS_WX for w in t.split("/")):
            continue
        return False
    return lido


def _corte_mt(linha, campo="VIS"):
    """
    (7.1) Onde partir a linha num "MT ABV nnnHFT AMSL" (ou "nnnnFT AMSL") que
    vem depois de conteúdo do campo e é seguido de valores: (posição, limiar em
    pés). None se a linha não tem "MT ABV"; "duvida" se tem e não se lê com
    segurança — limiar ilegível ou sem AMSL, nada a seguir, mais de um "MT ABV"
    na linha, no início do campo/subentrada/parte (só área, superfície, LCA ou
    janela antes, como uma área ilegível), ou com janela, superfície ou algo
    com ar de área depois, ou nada que a lista branca da SFC VIS aceite
    (`_mt_vis_lista_branca`) — a linha fica como na 7.0, com aviso. "outro" se
    o campo (`campo`, o estado da máquina) não é a VIS: fica como na 7.0, com
    aviso "MT ABV não interpretado".
    """
    ms = list(_MT_ABV_RE.finditer(linha))
    if not ms:
        return None
    if campo != "VIS":
        return "outro"
    if len(ms) > 1:
        return "duvida"
    m = ms[0]
    mo = _MT_ABV_OK_RE.match(linha, m.start())
    if not mo:
        return "duvida"
    limiar = int(mo.group(1)) * 100 if mo.group(1) else int(mo.group(2))
    resto = linha[mo.end():]
    if (_SEM_CONTEUDO_RE.fullmatch(resto) or _SUP_SOLTA_RE.search(resto)
            or _AREA_ALGURES_RE.search(resto) or _DIAGONAL_RE.search(resto)
            or any(not _NAO_JANELA_RE.match(resto, j.end())
                   for j in re.finditer(r"(?<!\S)\d{2}/\d{2}(?=\s|$)", resto))
            or not _mt_vis_lista_branca(resto)):
        return "duvida"
    # O "MT ABV" tem de vir depois de conteúdo do campo, dentro da sua parte
    # (desde o início da linha, ou a última janela/superfície que a parte)
    pos_j = [c[0] for c in _cortes_janela(linha)]
    lim = [0] + [x for x in pos_j + _cortes_superficie(linha, pos_j) if x < m.start()]
    ini = max(lim)
    antes = linha[ini:m.start()]
    if ini == 0:
        mc = _CAMPO_LINHA_RE.match(antes)
        if mc:
            antes = antes[mc.end():]
    if all(_SO_AREA_TOK_RE.fullmatch(t) or not re.search(r"[A-Z0-9]", t)
           for t in re.findall(r"[^\s:,;.=]+", antes)):
        return "duvida"
    return m.start(), limiar


def _relevo_acima(limiar):
    """(7.1) Quadrículas de relevo inteiras com MEF ≥ `limiar` (ft), dentro da
    área do GAMET (sem ajuste à margem do MEF). Vazio se nenhuma."""
    caixas = [_tile_box(k) for k, v in _TERRAIN_MAX_FT.items() if v >= limiar]
    if not caixas:
        return Polygon()
    return _clean_poly(unary_union(caixas).intersection(FIR_POLYGON))


# "MT ABV nnnHFT AMSL" logo a seguir à área (7.6, decisão do Duarte a
# 21-dez-2026; GAMETs reais 190900, 191500, 192100, 200300 e 200900 de
# 19/20-dez-2026: "SFC VIS:… N OF N3900 MT ABV 050HFT AMSL LCA 0400-1000M SN/FG",
# "SIG CLD:… N OF N3900 MT ABV 050HFT AMSL LCA BKN 002-008/010HFT AGL"). Até à
# 7.5.1 os valores valiam em toda a área (com aviso) e no SIG CLD o nível do
# "MT ABV" era lido como base. Agora, na SFC VIS e no SIG CLD, a linha inteira
# conta só na área ∩ superfície ∩ quadrículas com MEF ≥ limiar. A linha não é
# partida: as linhas sem área que a seguem continuam com a área da subentrada.
# Só esta forma: [campo] [HH/HH] área e/ou superfície + MT ABV + lista branca.
_MT_LAT = r"N\d{2}[0-5]\d"
_MT_LON = r"[WE]\d{2,3}[0-5]\d"
_MT_QUAL = (rf"(?:[NS]\s+OF\s+{_MT_LAT}|[EW]\s+OF\s+{_MT_LON}"
            rf"|BTN\s+{_MT_LAT}{_BTN_SEP}{_MT_LAT}|BTN\s+{_MT_LON}{_BTN_SEP}{_MT_LON}"
            rf"|[NSEW]\s+OF\s+LINE\s+(?:{_MT_LAT}\s*{_MT_LON}\s*-\s*)+{_MT_LAT}\s*{_MT_LON})(?![\w])")
_MT_ANTES_RE = re.compile(
    r"(?:(?P<h1>\d{2})/(?P<h2>\d{2})\s+)?"
    rf"(?P<area>{_MT_QUAL}(?:\s+(?:AND\s+)?{_MT_QUAL})*)?"
    rf"(?:(?:(?<=\w)\s+(?:AND\s+)?)?(?P<sup>{_SUP_SEQ}))?\s*")
# O que vem depois, em SIG CLD: bases com a quantidade escrita, LCA e pontuação
_MT_CLD_SEP_RE = re.compile(r"(?:[\s,;.=]|\bLCA\b)*")
_MT_CLD_QTD_RE = re.compile(
    r"(?:[\s,;.=]|\bLCA\b)*(?P<q>(?:FEW|SCT|BKN|OVC)(?:\s*/\s*(?:FEW|SCT|BKN|OVC))*)\s*")
# Fim da linha anterior que pode pertencer à área desta (na dúvida, não se lê)
_MT_ANT_FIM_RE = re.compile(r"(?:\b(?:AND|OR|EXC\w*)|\d{2}/\d{2}\s+" + _SUP_SEQ + r")\W*$")


def _mt_cld_lista_branca(resto):
    """(7.6) True se `resto` (depois do "MT ABV …" em SIG CLD) é só uma ou mais
    bases de nuvem lidas por `_CLD_BASE_RE` com a quantidade escrita, em AGL ou
    sem referência, LCA e pontuação, com pelo menos uma BKN/OVC."""
    pos, forte = 0, False
    for m in _CLD_BASE_RE.finditer(resto):
        q = _MT_CLD_QTD_RE.fullmatch(resto, pos, m.start())
        if not q or m.group("ref") == "AMSL":
            return False
        forte = forte or bool(re.search(r"BKN|OVC", q.group("q")))
        pos = m.end()
    return forte and bool(_MT_CLD_SEP_RE.fullmatch(resto, pos))


def _mt_inicio(linha, campo, anterior=None, linhas=True):
    """
    (7.6) Limiar (pés) de um "MT ABV nnnHFT AMSL" logo a seguir à área (ver
    acima) ou None se a linha não tem exactamente essa forma — fica então como
    na 7.5.1. `campo`: "VIS" ou "CLD"; `anterior`: a linha anterior do texto;
    `linhas`: ver `extract_polygon`. Também None se o limiar é ilegível, se a
    área não tem nada em comum com a superfície ou com o relevo, ou se a linha
    anterior pode trazer parte da área desta.
    """
    ms = list(_MT_ABV_RE.finditer(linha))
    if campo not in ("VIS", "CLD") or len(ms) != 1:
        return None
    mo = _MT_ABV_OK_RE.match(linha, ms[0].start())
    if not mo:
        return None
    limiar = int(mo.group(1)) * 100 if mo.group(1) else int(mo.group(2))
    mc = _CAMPO_LINHA_RE.match(linha)
    antes = linha[mc.end() if mc else 0:mo.start()].lstrip()
    ma = _MT_ANTES_RE.fullmatch(antes)
    if not ma or not (ma.group("area") or ma.group("sup")):
        return None
    if ma.group("h1") and (int(ma.group("h1")) > 24 or int(ma.group("h2")) > 24):
        return None
    if not mc:
        # Só a superfície, sem janela, não abre subentrada: herdaria a área
        if not (ma.group("area") or ma.group("h1")):
            return None
        ant = anterior or ""
        mca = _CAMPO_LINHA_RE.match(ant)
        toks = [t for t in re.findall(r"[^\s:,;.=]+", ant[mca.end() if mca else 0:])
                if re.search(r"[A-Z0-9]", t)]
        if (_MT_ANT_FIM_RE.search(ant) or _COORD_MAIS_FIM_RE.search(ant)
                or (toks and all(_SO_AREA_TOK_RE.fullmatch(t) or _COORD_MAIS_TOK_RE.fullmatch(t)
                                 for t in toks))):
            return None
    resto = linha[mo.end():]
    if campo == "CLD":
        if not _mt_cld_lista_branca(resto):
            return None
    else:
        # Nenhum valor fora do intervalo lido (100–9999 m): perdia-se
        for m in _MT_VIS_VALOR_RE.finditer(resto):
            nums = [int(g) for g in m.groups() if g]
            if nums and min(nums) < (101 if m.group(0).startswith("BLW") else 100):
                return None
        if not _mt_vis_lista_branca(resto):
            return None
    area = FIR_POLYGON
    if ma.group("area"):
        area = extract_polygon(ma.group("area"), linhas=linhas, uniao=False)
        if area is None or area.is_empty:
            return None
    if ma.group("sup"):
        sup = "/".join(x for x in ("COT", "LAN", "MAR") if re.search(rf"\b{x}\b", ma.group("sup")))
        area = _clean_poly(area.intersection(surface_polygon(sup)))
    # (uma lasca numérica na fronteira de uma quadrícula conta como vazio)
    if area.is_empty or _clean_poly(area.intersection(_relevo_acima(limiar))).area < 1e-6:
        return None
    return limiar


def _domina(n, v):
    """O bloco `n` (4.3) é pelo menos tão severo como o `v` (4.2): mesmo
    fenómeno, valor igual ou pior, LCA só se `v` também o era, área que
    contém a de `v`."""
    if n.phenomenon != v.phenomenon or not n.polygon.buffer(1e-9).contains(v.polygon):
        return False
    if v.phenomenon == "VIS" and n.qualifier == "LCA" and v.qualifier != "LCA":
        return False
    f = v.phenomenon
    if f in ("VIS", "BASE_AGL", "BASE_AMSL"):
        return n.value <= v.value
    if f == "WSPD":
        return n.value >= v.value
    if f in ("TS", "CB"):
        d = 1 if f == "TS" else 2
        return TS_RISK.get(n.value, d) >= TS_RISK.get(v.value, d)
    if f in ("TURB", "ICE", "MTW"):
        # (7.0, agente parser) Um SEV com camada condicional (≥ FL100) não
        # cobre um SEV antigo sem essa camada (ou mais baixa): o antigo dava
        # NO-GO e tem de entrar como era.
        if v.value == "SEV" and n.value == "SEV":
            ci_n, ci_v = inferior_camada(n.layer), inferior_camada(v.layer)
            if ci_n is not None and ci_n >= _COND_MIN_FL and (ci_v is None or ci_v < ci_n):
                return False
        return n.value == v.value or n.value == "SEV"
    if f == "WX":
        return set(v.value.split("/")) <= set(n.value.split("/"))
    return n.value == v.value


def parse_gamet(text, sem_area=None, alargadas=None, sem_fenomeno=None, _modo42=False,
                _areas42=None, _modo475=False, _modo476=False, _cb_solto=True,
                relevo=None, _mt=True, nao_lidos=None, coords_mais=None, _coord=True,
                sem_intensidade=None, _sem_int=True):
    # sem_intensidade (7.8): lista que recebe as linhas de TURB/ICE/MTW sem
    # intensidade escrita, lidas como SEV. _sem_int=False: sem a regra, no AIRMET
    # sintético (fica MARGINAL + aviso, como na 4.0). As leituras das versões
    # anteriores também não a aplicam.
    # coords_mais (7.5.1): lista que recebe as subentradas com uma coordenada com
    # algarismos a mais (ver `coordenadas_a_mais`). _coord=False: sem a regra, só
    # no AIRMET sintético, que fica como na 7.5. As leituras das versões
    # anteriores aplicam a regra: a garantia vale também para as áreas novas.
    # nao_lidos (7.5): lista que recebe, para cada texto de `sem_fenomeno` (na
    # mesma ordem), (texto, área): a área lida da subentrada ∩ a superfície
    # escrita; sem área própria legível (linha de abertura do campo sem
    # qualificador, área ilegível, parte ou continuação que herda a área) toda
    # a FIR ∩ a superfície escrita. Na dúvida, maior. Ver `blocos_nao_lidos`.
    # relevo (7.1): lista que recebe as leituras de "MT ABV nnnHFT AMSL" —
    # ("ok", campo, texto, limiar) ou ("duvida"|"outro", campo, texto, None).
    # _mt (7.1): False na Secção II e no AIRMET sintético, que ficam como na 7.0.
    # As leituras das versões anteriores (_modo42/_modo475/_modo476) partem as
    # linhas da mesma forma (os números das linhas da garantia têm de bater
    # certo) e dão à parte do "MT ABV" a mesma área: a garantia não a anula.
    # _modo42 / _areas42 (4.3, uso interno): leitura da 4.2 (só a partição da
    # 4.1), que regista a área de cada parte em _areas42 — a garantia de que
    # a leitura nova nunca é mais permissiva (ver "Janela a meio da linha").
    # _modo475 (4.7.6, uso interno): leitura da 4.7.5 (sem os cortes por
    # superfície a meio da linha), que é então a garantia em vez da da 4.2.
    # _modo476 (4.8, uso interno): leitura da 4.7.6 (sem "D OF LINE …": sem a
    # quebra, a junção e a área das linhas), para a garantia da Secção II.
    # _cb_solto (4.9): CB/TCU colado a outra nuvem em SIG CLD → toda a FIR e
    # todo o período. False na Secção II (nuvens_baixas_secn2), que não muda,
    # e nas leituras das versões anteriores (_modo42/_modo475/_modo476: a
    # garantia e os testes usam-nas como a leitura de antes).
    _cb_solto = _cb_solto and not (_modo42 or _modo475 or _modo476)
    _sem_int = _sem_int and not (_modo42 or _modo475 or _modo476)
    # Função que procura "LINE" (nada na leitura da 4.7.6)
    _lr = (lambda x: None) if _modo476 else _LINE_RE.search

    text = normalize(text)
    _cond_ok = campos_cond_ok(text)          # (7.0)

    # ---- Separar Secções I e II ----
    secn_split = re.split(r"SECN\s+II", text, maxsplit=1)
    secn1 = secn_split[0]
    # Secção II guardada para extração futura (vento, FZLVL, QNH)
    secn2 = secn_split[1] if len(secn_split) > 1 else ""

    # ---- Injetar quebras antes de campos conhecidos ----
    secn1 = re.sub(r"(SECN\s+I\b)", r"\n\1\n", secn1)
    secn1 = re.sub(r"(\bSFC\s+VIS\b|\bSIG\s+VIS\b|\bVIS\s*:)", r"\n\1", secn1)
    secn1 = re.sub(r"(\bSIG\s+CLD\b|\bCLD\s*:)", r"\n\1", secn1)
    secn1 = re.sub(r"(\bSIGWX\b\s*:?)", r"\n\1", secn1)
    secn1 = re.sub(r"(\bTURB\b\s*:?)", r"\n\1", secn1)
    secn1 = re.sub(r"(\bICE\b\s*:?)", r"\n\1", secn1)
    secn1 = re.sub(r"(\bMT\s+OBSC\b)", r"\n\1", secn1)
    # Campos do modelo OACI (Anexo 3) que até à 1.3 eram ignorados:
    # vento generalizado à superfície e onda de montanha. "MTW" só abre
    # campo com dois pontos — "SEV MTW" dentro de TURB não é um campo.
    # "SFC WIND" é o nome do Anexo 3 (GAMETs reais 081500 e 082100 de
    # 8-nov-2026): o mesmo campo que "SFC WSPD" (4.7.5). Até à 4.7.4 era
    # ignorado em silêncio, ou colado ao campo anterior.
    secn1 = re.sub(r"(\bSFC\s+(?:WSPD|WIND)\b\s*:?)", r"\n\1", secn1)
    secn1 = re.sub(r"(\bMTW\s*:)", r"\n\1", secn1)
    secn1 = re.sub(r"(\bVA\b\s*:?)", r"\n\1", secn1)
    secn1 = re.sub(r"(SIGMET\s+APPLICABLE)", r"\n\1", secn1)

    # Injetar quebras antes de qualificadores geográficos secundários na mesma linha
    # ex: "...010HFT AGL S OF N3845 ISOL..." → "...010HFT AGL\nS OF N3845 ISOL..."
    # Aplica-se a N OF, S OF, E OF, W OF, BTN quando precedidos de conteúdo meteorológico
    # Qualificadores ligados por AND ("N OF N3840 AND W OF W00815") definem
    # UMA área e não podem ser partidos em linhas diferentes — senão o
    # segundo substitui o primeiro (GAMET real de 14-out-2026: o nevoeiro
    # do N de N3840 passava a cobrir todo o W de W00815, Algarve incluído).
    # O AND fica temporariamente como "&&" para as regras abaixo não o
    # verem como conteúdo meteorológico.
    # Qualificadores seguidos SEM o AND ("BTN N3840 AND N4100 E OF W00800",
    # GAMET real de 16-out-2026) também são uma só área: até à 2.2 o segundo
    # ia para outra linha e o BTN perdia-se (a faixa passava a ir de costa a
    # costa). Por isso o AND entre eles é opcional.
    # As diagonais ("SW OF W00800", 3.4) também entram na junção: sem isso a
    # quebra antes do cardinal seguinte ("… SW OF W00800 AND N OF N3840 …")
    # deixava o fenómeno só com a área do cardinal (mais permissivo). Juntas,
    # a linha tem uma diagonal → toda a FIR + aviso.
    # "D OF LINE …" (4.8) entra na junção como os outros qualificadores, com
    # a linha toda (os pontos "- N4000 W00630" são dela).
    if _modo476:
        secn1 = re.sub(
            r"((?:\b[NSEW]{1,3}\s+OF\s+[NWE]\d{4,5}|BTN\s+[NWE]\d{4,5}" + _BTN_SEP + r"[NWE]\d{4,5}))"
            r"\s+(?:AND\s+)?(?=(?:\b[NSEW]{1,3}\s+OF\s+[NWE]\d{4,5}|BTN\s+[NWE]\d{4,5}))",
            r"\1 && ", secn1)
    else:
        secn1 = re.sub(
            r"((?:" + _LINHA_TXT + r"|\b[NSEW]{1,3}\s+OF\s+[NWE]\d{4,5}|BTN\s+[NWE]\d{4,5}" + _BTN_SEP
            + r"[NWE]\d{4,5}))"
            r"\s+(?:AND\s+)?(?=(?:\b[NSEW]{1,3}\s+OF\s+(?:[NWE]\d{4,5}|LINE\b)|BTN\s+[NWE]\d{4,5}))",
            r"\1 && ", secn1)
    secn1 = re.sub(r"(\w)\s+(N\s+OF\s+N\d{4})", r"\1\n\2", secn1)
    secn1 = re.sub(r"(\w)\s+(S\s+OF\s+N\d{4})", r"\1\n\2", secn1)
    secn1 = re.sub(r"(\w)\s+(E\s+OF\s+[WE]\d{4,5})", r"\1\n\2", secn1)
    secn1 = re.sub(r"(\w)\s+(W\s+OF\s+[WE]\d{4,5})", r"\1\n\2", secn1)
    # "N OF LINE …" (4.8) abre subentrada como "N OF N…" (só cardinais
    # simples, como acima). Depois de EXC ou OR não ("ENTIRE FIR EXC N OF
    # LINE …": a linha fica inteira, sem área legível, como na 4.7.6).
    if not _modo476:
        secn1 = re.sub(r"(\w)(?<!\bEXC)(?<!\bOR)\s+([NSEW]\s+OF\s+LINE\b)", r"\1\n\2", secn1)
    # Um cardinal solto antes do BTN ("S BTN N3720 - N3800", 3.5) fica com
    # ele na mesma linha — até à 3.4 a quebra separava-os, e o "S" (e a
    # janela "23/03" antes dele) perdia-se. A quebra vai para antes do
    # cardinal; um cardinal que já abre a linha ou o campo ("CLD:S BTN …")
    # não é separado do BTN. O cardinal solto NUNCA se junta por AND a um
    # qualificador anterior (a junção acima não o aceita): a 3.4 partia a
    # linha antes do BTN e a área tem de conter sempre a da 3.4.
    secn1 = re.sub(r"(\w)\s+([NSEW]\s+BTN\s+N\d{4})", r"\1\n\2", secn1)

    def _quebra_btn(m):
        if (m.group(1) in "NSEW"
                and re.search(r"(?:^|[\n:])\s*$", m.string[:m.start(1)])):
            return m.group(0)               # "CLD:S BTN …": fica junto
        return f"{m.group(1)}\n{m.group(2)}"
    secn1 = re.sub(r"(\w)\s+(BTN\s+N\d{4})", _quebra_btn, secn1)
    secn1 = secn1.replace(" && ", " AND ")

    lines = [l.strip() for l in secn1.splitlines() if l.strip()]

    # A janela "HH/HH" de uma subentrada vem ANTES do seu qualificador
    # ("... AGL 12/15 N OF N4000 ..."), por isso a quebra injectada acima
    # deixava-a no fim da linha anterior e a subentrada herdava a janela da
    # anterior (GAMET real 160900/161500: CB das 12–15Z mostrado como
    # "apenas 09–11Z"). Passa para o início da linha a que pertence.
    # (4.8) Também "N OF LINE …".
    _qual_ini = re.compile(
        r"(?:[NSEW]\s+OF\s+(?:[NWE]\d{4,5}" + ("" if _modo476 else r"|LINE\b")
        + r")|(?:[NSEW]\s+)?BTN\s+[NWE]\d{4,5})")
    for i in range(len(lines) - 1):
        mj = re.search(r"(?<=[\s:])(\d{2}/\d{2})$", lines[i])
        if mj and _qual_ini.match(lines[i + 1]):
            lines[i] = lines[i][:mj.start()].rstrip()
            lines[i + 1] = f"{mj.group(1)} {lines[i + 1]}"

    # (7.1) "MT ABV nnnHFT AMSL" a meio da linha: a parte a seguir passa para
    # uma linha à parte (continuação da subentrada: herda a área e a janela),
    # com o limiar em mt_linhas. Na dúvida a linha fica inteira (como na 7.0)
    # e vai para mt_duvida (aviso).
    # (7.1, revisor do PR #70) Só na SFC VIS: noutro campo a linha fica como
    # na 7.0, com aviso (mt_duvida guarda o tipo: "duvida" ou "outro").
    # (7.6) "MT ABV …" logo a seguir à área (`_mt_inicio`; SFC VIS e SIG CLD):
    # a linha não é partida, o limiar fica em mt_inicio. As leituras das versões
    # anteriores fazem o mesmo, para a garantia não anular a área.
    mt_linhas, mt_duvida, mt_inicio = {}, {}, {}
    if _mt:
        novas, campo_l, l_ant = [], None, None
        for l in lines:
            if re.match(r"SFC\s+VIS|SIG\s+VIS|VIS\s*:", l):
                campo_l = "VIS"
            elif re.match(r"SIG\s+CLD|CLD\s*:", l):
                campo_l = "CLD"
            elif re.match(r"SIG\s+CLD|CLD\s*:|SIGWX|TURB|ICE|MT\s+OBSC|SFC\s+(?:WSPD|WIND)\b"
                          r"|MTW\s*:|VA\b|SECN\s+I\b|SIGMET", l):
                campo_l = re.match(r"\S+", l).group(0)
            c = _corte_mt(l, campo_l)
            lim_ini = (_mt_inicio(l, campo_l, l_ant, linhas=not _modo476)
                       if c in ("duvida", "outro") else None)
            l_ant = l
            if lim_ini is not None:
                mt_inicio[len(novas)] = lim_ini
            elif c in ("duvida", "outro"):
                mt_duvida[len(novas)] = c
            elif c is not None and l[:c[0]].strip():
                novas.append(l[:c[0]].rstrip())
                mt_linhas[len(novas)] = c[1]
                l = l[c[0]:]
            novas.append(l)
        lines = novas

    # Leitura da 4.2: "HH/HH MAR|LAN|COT" no meio da linha abre uma subentrada
    # nova (4.1). Cada parte leva a linha inteira (a leitura da 4.0), para que
    # a sua área nunca fique menor do que a que a 4.0 dava à linha toda.
    # Cada item: (texto, linha inteira se partida, nº da parte, nº da linha,
    # posição na linha, janela do corte, prefixo trazido da linha anterior).
    itens42 = []
    for i, l in enumerate(lines):
        spans = _spans_41(l)
        comb = None if len(spans) == 1 else l
        itens42.extend((l[a:b].strip(), comb, k, i, (a, b), None, "", None)
                       for k, (a, b) in enumerate(spans))

    # Leitura da 4.3: qualquer janela "HH/HH" a meio da linha abre uma
    # subentrada nova (_cortes_janela). Um "HH/HH MAR|LAN|COT" que fica sozinho
    # no fim da linha passa para o início da seguinte, se ela abrir com um
    # qualificador ("… AGL 11/15 MAR" + "W OF W00800 BKN …"), como a janela
    # sozinha acima.
    blocos42, areas42 = [], {}
    # (4.3, decisão do Duarte a 28-out-2026) Linhas que cederam um "HH/HH SUP"
    # à seguinte: os blocos delas ficam janela_ambigua (leitura conservadora).
    linhas_cedidas = set()
    # (4.7.6) Há superfícies a meio da linha que abrem uma parte nova
    ha_cortes_sup = False
    if _modo42:
        itens = itens42
    else:
        itens = []
        for i, l in enumerate(lines):
            cortes = _cortes_janela(l)
            pos_j = [c[0] for c in cortes]
            # (4.7.6) Superfície a meio da linha: parte nova sem janela própria.
            # Cada item guarda ainda o texto da parte da 4.7.5 (entre janelas),
            # para a verificação de "outra janela na mesma linha".
            pos_s = [] if _modo475 else _cortes_superficie(l, pos_j)
            ha_cortes_sup = ha_cortes_sup or bool(pos_s)
            janela_de = dict(zip(pos_j, (c[1:] for c in cortes)))
            lim = [0] + sorted(pos_j + pos_s) + [len(l)]
            lim_j = [0] + pos_j + [len(l)]
            for k in range(len(lim) - 1):
                a, b = lim[k], lim[k + 1]
                if l[a:b].strip():
                    pj = None
                    if pos_s:
                        aj = max(x for x in lim_j[:-1] if x <= a)
                        pj = l[aj:min(x for x in lim_j[1:] if x > aj)].strip()
                    itens.append([l[a:b].strip(), None, k, i, (a, b),
                                  janela_de.get(a) if k else None, "", pj])
        for j in range(len(itens) - 1):
            it, nx = itens[j], itens[j + 1]
            if (it[2] >= 1 and _JANELA_SUP_RE.fullmatch(it[0]) and nx[2] == 0
                    and nx[3] == it[3] + 1 and _qual_ini.match(nx[0])):
                nx[0], nx[5], nx[6] = f"{it[0]} {nx[0]}", it[5], it[0]
                if nx[7] is not None:
                    nx[7] = f"{it[0]} {nx[7]}"
                it[0] = ""
                linhas_cedidas.add(it[3])
        itens = [tuple(it) for it in itens if it[0]]
        if ha_cortes_sup:
            # (4.7.6) A garantia é a leitura da 4.7.5 (que contém a da 4.2):
            # cada parte é unida com a área das partes da 4.7.5 de onde vêm os
            # seus valores, e um bloco da 4.7.5 sem bloco novo que o domine
            # entra tal como a 4.7.5 o lia.
            blocos42 = parse_gamet(text, _modo475=True, _areas42=areas42,
                                   _modo476=_modo476, _cb_solto=False, _mt=_mt)[0]
        elif [(it[3], it[4], it[6]) for it in itens] != [(it[3], it[4], "") for it in itens42] \
                or any(it[1] for it in itens42):
            # Há linhas lidas de outra forma: a leitura da 4.2, para a garantia
            blocos42 = parse_gamet(text, _modo42=True, _areas42=areas42,
                                   _modo476=_modo476, _cb_solto=False, _mt=_mt)[0]
        else:
            itens = itens42         # igual à 4.2, sem custo

    state = "IDLE"
    blocks = []
    current_polygon = FIR_POLYGON
    current_window  = ""
    current_linha   = False        # (4.8) ver MetBlock.linha
    current_ambigua = False        # (4.2) ver MetBlock.janela_ambigua
    campo_txt       = ""

    # Subentrada em curso, para o aviso de campo não interpretado (3.9):
    # campo, textos das linhas, nº de blocos ao abrir, área descartada.
    sub = None

    def _area_42(i, span):
        """Área, superfície e nº de blocos que a 4.2 dava às partes da linha
        `i` que se sobrepõem a `span`; área None se nenhuma tinha área (4.3)."""
        def _nu(a, b):
            t = lines[i][a:b]
            return a + len(t) - len(t.lstrip()), b - len(t) + len(t.rstrip())
        a0, b0 = _nu(*span)
        polys, sups, n = [], set(), 0
        for (i2, a, b), (p, s, nb) in areas42.items():
            a2, b2 = _nu(a, b)
            # Só as partes com blocos: as outras não têm nada a garantir
            if i2 == i and nb and max(a0, a2) < min(b0, b2):
                polys.append(p)
                sups.add(s)
                n += nb
        if not polys:
            return None, "", 0
        sup = "" if "" in sups else "/".join(
            x for x in ("COT", "LAN", "MAR") if any(x in s.split("/") for s in sups))
        return (polys[0] if len(polys) == 1 else _clean_poly(unary_union(polys))), sup, n

    def _area_sub(s):
        """(7.5) Área do texto da subentrada `s` (ver `nao_lidos`)."""
        if not s["polys"]:
            return FIR_POLYGON
        polys = [p for p, _ in s["polys"]] if s["propria"] else []
        for _, sup in s["polys"]:
            sp = surface_polygon(sup) if sup else None
            if not s["propria"]:
                polys.append(FIR_POLYGON if sp is None else _clean_poly(FIR_POLYGON.intersection(sp)))
        if not s["propria"]:
            polys += [p for p, _ in s["polys"]]
        polys = [p for p in polys if p is not None and not p.is_empty]
        return _clean_poly(unary_union(polys)) if polys else FIR_POLYGON

    def _fechar_sub():
        if (sub is not None and sem_fenomeno is not None and not sub["descartada"]
                and (len(blocks) == sub["n0"]
                     # (7.8) só valores sem intensidade escrita e uma parte por ler
                     or (sub.get("por_ler") and sub.get("sem_int") and all(
                         b.layer.endswith(_INT_NAO_ESCRITA) for b in blocks[sub["n0"]:])))):
            txt = " ".join(t for t in sub["linhas"] if t)
            if not _SEM_CONTEUDO_RE.fullmatch(txt):
                avisos_pend.append((f"{sub['campo']}: {txt}", sub.get("item"),
                                    _area_sub(sub) if nao_lidos is not None else None))

    def _ler_area(linha, lidas=None):
        """(7.5.1) (área da linha, coordenadas com algarismos a mais, motivo de
        valer toda a FIR ou "", a 7.5 dava área vazia). Sem coordenadas a mais
        é `extract_polygon`."""
        p = extract_polygon(linha, lidas, linhas=not _modo476)
        cs = _coords_a_mais(linha) if _coord else []
        if not cs:
            return p, [], "", False
        if p is None:
            return None, cs, "ilegivel", False      # toda a FIR + aviso (3.4)
        if not all(ok for _, _, ok in cs):
            return FIR_POLYGON, cs, "minutos", p.is_empty
        estrita = extract_polygon(linha, linhas=not _modo476, uniao=False)
        if estrita is None or estrita.is_empty:
            return FIR_POLYGON, cs, "vazia", p.is_empty
        return p, cs, "", False

    def _area_40(comb, conteudo_c, antes):
        """Área que a 4.0 dava à linha inteira (antes da partição por
        "HH/HH MAR|LAN|COT"), e a sua superfície; None se vazia."""
        p, cs_c, *_ = _ler_area(comb)
        if p is None:
            p = (FIR_POLYGON if (_AREA_INI_RE.match(conteudo_c) or _DIAGONAL_RE.search(conteudo_c)
                                 or _lr(conteudo_c)
                                 or _CARDINAL_BTN_RE.search(conteudo_c)
                                 or _btn_degenerado(conteudo_c)) else antes)
        if p is None or p.is_empty:
            return None, ""
        sup_c = "/".join(s for s in ("COT", "LAN", "MAR") if re.search(rf"\b{s}\b", conteudo_c))
        sp_c = surface_polygon(sup_c)
        if sp_c is not None:
            p = _clean_poly(p.intersection(sp_c))
            if p.is_empty and cs_c:
                p = _clean_poly(FIR_POLYGON.intersection(sp_c))     # (7.5.1)
            if p.is_empty:
                return None, ""
        return p, sup_c

    area_40, sup_40 = None, ""
    # (7.5.1) Coordenada com algarismos a mais de que vem a área em curso (dict
    # de `coordenadas_a_mais`) e a que ficou sozinha na linha anterior:
    # (nº da linha, dict, área, a 7.5 dava área vazia).
    coord_atual, coord_pend = None, None
    sup_ant = (None, "")            # (4.3) (nº da linha, superfície) da parte anterior
    qual_ant = (None, "")           # (7.1) (nº da linha, LCA) da parte anterior
    mt_avisadas = set()             # (7.1) linhas com "MT ABV" em dúvida já avisadas

    # (4.3) Partes de cada linha: nº de blocos, descartada, texto. Uma linha
    # partida com uma parte sem fenómeno ("09/11 0800M FG 11/15 BR") não é
    # lida por inteiro: os blocos dela ficam janela_ambigua (contam sempre no
    # resto do período) e a parte avisa "Campo não interpretado" — excepto a
    # parte antes do 1.º corte quando uma parte seguinte tem fenómenos
    # ("EMBD 10/12 ISOL TS": o EMBD qualifica o que vem a seguir).
    avisos_pend = []
    partes_por_linha = defaultdict(list)
    item_atual = None

    def _fim_item():
        if item_atual is None:
            return
        item_atual["nb"] = len(blocks) - item_atual["n0"]
        for b in blocks[item_atual["n0"]:]:
            b.parte = item_atual["txt"]
            b.linha = item_atual.get("linha", False)
            if item_atual.get("relevo") and not b.cb_solto:
                b.relevo = item_atual["relevo"]
        # (7.5.1) Valores lidos na área de uma coordenada com algarismos a mais
        if item_atual.get("coord") and item_atual["nb"]:
            c = item_atual["coord"]
            c["nb"] += item_atual["nb"]
            c["nb_cb"] += sum(b.cb_solto for b in blocks[item_atual["n0"]:])
            if item_atual["coord_toda"]:
                c["nb_fir"] += item_atual["nb"]
                c["sups"].add(item_atual["sup"])
        # (7.1) Parte "MT ABV …" sem nenhum valor lido: nunca em silêncio
        if (item_atual.get("relevo") and not item_atual["nb"] and not item_atual["desc"]
                and sem_fenomeno is not None):
            # (7.5) Parte que herda a área da subentrada: toda a FIR
            avisos_pend.append((item_atual["mt_txt"], None, FIR_POLYGON))

    def _fim_linha(i):
        nonlocal current_ambigua
        partes = partes_por_linha.get(i, [])
        if _modo42 or not partes:
            return
        if i in linhas_cedidas:
            # "… AGL 11/15 MAR" + "W OF W00800 …": o "11/15 MAR" passou para a
            # linha seguinte, mas pode ser a continuação desta — o BKN 002 das
            # 09–11Z conta sempre no resto do período (decisão do Duarte).
            for b in blocks[partes[0]["n0"]:]:
                b.janela_ambigua = True
            current_ambigua = True
            return
        if len(partes) < 2:
            return
        if any(p["nb"] == 0 and not p["desc"] and not _SEM_CONTEUDO_RE.fullmatch(p["txt"])
               for p in partes):
            for b in blocks[partes[0]["n0"]:]:
                b.janela_ambigua = True
            current_ambigua = True

    for raw_line, combinada, k_parte, n_linha, span, janela_corte, prefixo, parte475 in itens:

        _fim_item()
        if item_atual is not None and item_atual["i"] != n_linha:
            _fim_linha(item_atual["i"])
        item_atual = {"i": n_linha, "k": k_parte, "n0": len(blocks), "desc": False,
                      "txt": raw_line.strip(), "nb": 0}
        partes_por_linha[n_linha].append(item_atual)

        line = raw_line.strip()
        if not line:
            continue

        # Ignorar linha SIGMET APPLICABLE
        if line.startswith("SIGMET"):
            # SIGMET APPLICABLE é sempre o último campo da Secção I
            # Tudo o que vier depois é inválido — parar o parsing aqui
            break

        # ---- Detetar mudança de estado ----
        new_state = None
        if re.match(r"SFC\s+VIS|SIG\s+VIS|VIS\s*:", line):
            new_state = "VIS"
        elif re.match(r"SIG\s+CLD|CLD\s*:", line):
            new_state = "CLD"
        elif re.match(r"SIGWX", line):
            new_state = "SIGWX"
        elif re.match(r"TURB", line):
            new_state = "TURB"
        elif re.match(r"ICE", line):
            new_state = "ICE"
        elif re.match(r"MT\s+OBSC", line):
            new_state = "MT_OBSC"
        elif re.match(r"SFC\s+(?:WSPD|WIND)\b", line):
            new_state = "WSPD"
        elif re.match(r"MTW\s*:", line):
            new_state = "MTW"
        elif re.match(r"VA\b", line):
            new_state = "VA"
        elif re.match(r"SECN\s+I\b", line):
            _fechar_sub()
            sub = None
            state = "IDLE"
            current_polygon = FIR_POLYGON
            continue

        if new_state:
            state = new_state
            current_polygon = FIR_POLYGON  # reset geo ao mudar de campo
            current_linha = False
            current_window = ""            # reset janela temporal
            current_ambigua = False
            coord_atual = None
            # Remover a keyword da linha para processar só o conteúdo
            content = re.sub(
                r"^(SFC\s+VIS\s*:?|SIG\s+VIS\s*:?|VIS\s*:|SIG\s+CLD\s*:?|CLD\s*:|SIGWX\s*:?|TURB\s*:?|ICE\s*:?|MT\s+OBSC\s*:?|SFC\s+(?:WSPD|WIND)\s*:?|MTW\s*:|VA\s*:?)\s*",
                "", line
            ).strip()
            # Nome do campo, para o aviso de área não reconhecida (3.4)
            campo_txt = line[:len(line) - len(content)].strip().rstrip(":").strip()
        else:
            content = line
        # (4.7.6) Texto da parte da 4.7.5 (sem o nome do campo), para os avisos
        # de área: iguais aos da 4.7.5 numa linha cortada por uma superfície.
        content475 = content
        if parte475 is not None:
            content475 = parte475[len(campo_txt):].lstrip().lstrip(":").strip() \
                if new_state and parte475.startswith(campo_txt) else parte475

        if state == "IDLE":
            continue

        # (7.1) Parte "MT ABV nnnHFT AMSL …" (linha à parte) e linhas em dúvida
        mt_lim = mt_linhas.get(n_linha) if k_parte == 0 else None
        if (n_linha in mt_duvida and n_linha not in mt_avisadas and relevo is not None
                and _MT_ABV_RE.search(content)):
            mt_avisadas.add(n_linha)
            relevo.append((mt_duvida[n_linha], campo_txt, content475, None))

        # Linha partida por "HH/HH MAR|LAN|COT" (4.1): a área da 4.0 para a
        # linha inteira, calculada antes de a 1.ª parte mexer na área.
        # Na leitura da 4.3 a garantia é a área que a 4.2 dava às partes da
        # linha de onde vêm os valores (o prefixo trazido não conta).
        n42 = 0
        if not _modo42:
            area_40, sup_40, n42 = _area_42(n_linha, span) if blocos42 else (None, "", 0)
        elif combinada is None:
            area_40, sup_40 = None, ""
        elif k_parte == 0:
            conteudo_c = combinada[len(line) - len(content):].strip() if new_state else combinada
            area_40, sup_40 = _area_40(combinada, conteudo_c, current_polygon)

        # ---- Contexto geográfico ----
        # Um qualificador geográfico que caia fora dos limites da FIR
        # (ex.: "N OF N4200", quando a FIR termina em N41°54') produz um
        # polígono vazio. Nesse caso o fenómeno não se aplica a lado
        # nenhum — mas manter o polígono anterior faria com que passasse
        # a cobrir a FIR inteira, transformando área nula em cobertura
        # total. Marca-se a área como vazia e o bloco é descartado.
        lidas = []
        new_poly, cs_linha, cs_toda, cs_vazia = _ler_area(line, lidas)
        coord_linha = None
        if cs_linha:
            # (7.5.1) O texto do aviso é a linha toda (a parte, se não for a 1.ª)
            txt_c = content475
            if k_parte == 0:
                txt_c = lines[n_linha]
                if new_state:
                    txt_c = txt_c[len(campo_txt):].lstrip().lstrip(":").strip()
            coord_linha = {"texto": f"{campo_txt}: {txt_c}", "coords": cs_linha,
                           "toda": cs_toda, "nb": 0, "nb_fir": 0, "nb_cb": 0,
                           "sups": set(), "solta": False}
        if coord_pend and not (coord_pend[0] == n_linha - 1 and k_parte == 0 and not new_state
                               and (new_poly is not None or cs_toda)):
            coord_pend = None
        if coord_pend:
            # "S OF N339000 AND" + "E OF W00800 BKN …": a junção por AND só
            # conhece até 5 algarismos e o resto da área ficou nesta linha. Como
            # na 7.5 conta só a área desta linha (maior do que a intersecção),
            # excepto se a da coordenada não existir ou não houver área comum.
            _, ant, area_ant, vazia_ant = coord_pend
            if vazia_ant and sub is not None:
                sub["descartada"] = True        # como na 7.5: sem outro aviso
            if coord_linha:
                ant["coords"] = ant["coords"] + coord_linha["coords"]
                ant["toda"] = ant["toda"] or coord_linha["toda"]
            ant["texto"] = f"{ant['texto']} {content475}"
            ant["solta"] = True
            coord_linha = ant
            if new_poly is not None:
                comum = _clean_poly(new_poly.intersection(area_ant))
                if comum.is_empty:
                    ant["toda"] = ant["toda"] or "vazia"
                if ant["toda"]:
                    new_poly = comum = FIR_POLYGON
        elif coord_linha and coords_mais is not None:
            coords_mais.append(coord_linha)
        area_pend = comum if coord_pend and new_poly is not None else new_poly
        coord_pend = None
        if (cs_linha and area_pend is not None and _COORD_MAIS_FIM_RE.search(content)
                and all(_SO_AREA_TOK_RE.fullmatch(t) or _COORD_MAIS_TOK_RE.fullmatch(t)
                        for t in re.findall(r"[^\s:,;.=]+", content))):
            coord_pend = (n_linha, coord_linha, area_pend, cs_vazia)
        if new_poly is not None:
            current_polygon = new_poly
            coord_atual = coord_linha
            # (4.8) Área de um "D OF LINE …" (lido: senão new_poly seria None)
            current_linha = bool(_lr(line))
            # Cardinal solto antes de BTN (3.5): área alargada, com aviso
            if alargadas is not None:
                for leitura in lidas:
                    alargadas.append((f"{campo_txt}: {content475}", leitura))
        elif (_AREA_INI_RE.match(content) or _DIAGONAL_RE.search(content)
              or _lr(content)
              or _CARDINAL_BTN_RE.search(content) or _btn_degenerado(content)):
            # Subentrada com ar de qualificador geográfico, mas sem área
            # legível (3.4, pedido do Duarte): vale para toda a FIR e fica
            # registada para o aviso. Até à 3.3 herdava em silêncio a área
            # da subentrada anterior (GAMET real 171500 antes da 3.1: a base
            # da costa W ia para uma tira junto ao Guadiana). Linhas sem
            # qualificador nenhum continuam a usar a área da subentrada;
            # "ENTIRE FIR" é toda a FIR lida e não gera aviso. Um BTN com os
            # dois limites iguais (4.5.2), em qualquer posição, também.
            current_polygon = FIR_POLYGON
            current_linha = False
            coord_atual = coord_linha
            # (4.8) "ENTIRE FIR EXC N OF LINE …": com LINE avisa sempre
            if sem_area is not None and (not _ENTIRE_FIR_RE.match(content) or _lr(content)):
                sem_area.append(f"{campo_txt}: {content475}")
        elif not new_state and _JANELA_SUP_RE.match(content):
            # "11/15 MAR AND COT …" (4.1): subentrada nova, só com a
            # superfície, em TODA a FIR — leitura conservadora, que contém a
            # alternativa "área da subentrada anterior ∩ superfície".
            current_polygon = FIR_POLYGON
            current_linha = False
            coord_atual = None
        # (4.3) Parte de uma linha cortada por uma janela só com valores
        # ("09/11 MAR 0800M FG 13/15 2000M BR"): fica na área da subentrada que
        # a linha já tinha, com a superfície da parte anterior.
        item_atual["linha"] = current_linha
        so_valores = (janela_corte is not None and not prefixo and new_poly is None
                      and not (_AREA_INI_RE.match(content) or _DIAGONAL_RE.search(content)
                               or _lr(content)
                               or _CARDINAL_BTN_RE.search(content) or _btn_degenerado(content)
                               or _JANELA_SUP_RE.match(content)))

        # Subentrada nova (3.9): a linha abre o campo ou traz qualificador
        # geográfico; senão continua a subentrada anterior. Desde a 4.3 também
        # cada parte cortada por uma janela a meio da linha.
        if new_state or sub is None or new_poly is not None or janela_corte is not None or (
                _AREA_INI_RE.match(content) or _DIAGONAL_RE.search(content)
                or _lr(content)
                or _CARDINAL_BTN_RE.search(content) or _btn_degenerado(content)
                or _JANELA_SUP_RE.match(content)):
            # (4.3, decisão do Duarte a 28-out-2026; revisor) Parte que abre
            # com "HH/HH SUP" + qualificador geográfico ("11/15 MAR WI …",
            # "11/15 MAR N PART …", "11/15 MAR W OF …" cedido à linha
            # seguinte): o "HH/HH SUP" pode ser a continuação da subentrada
            # anterior — os blocos dela (toda a subentrada) contam sempre no
            # resto do período.
            msq = _JANELA_SUP_RE.match(content) if janela_corte is not None else None
            if (msq and sub is not None and _AREA_INI_RE.match(
                    re.sub(r"^\s*(?:AND\s+)?", "", content[msq.end():]))):
                for b in blocks[sub["n0"]:]:
                    b.janela_ambigua = True
            _fechar_sub()
            # (7.5) "propria": a subentrada abre com uma área lida no texto
            # (não a de toda a FIR por defeito, nem uma herdada)
            sub = {"campo": campo_txt, "linhas": [], "n0": len(blocks),
                   "descartada": False, "item": item_atual,
                   "propria": new_poly is not None, "polys": []}
        # (4.9) Conteúdo do campo nas linhas anteriores da subentrada (algo
        # que não é área, superfície, LCA, janela nem pontuação)
        conteudo_antes = any(
            not (_SO_AREA_TOK_RE.fullmatch(t) or not re.search(r"[A-Z0-9]", t))
            for x in sub["linhas"] for t in re.findall(r"[^\s:,;.=]+", x))
        sub["linhas"].append(content)

        poly = current_polygon
        if poly is not None and poly.is_empty and area_40 is None:
            sub["descartada"] = True
            item_atual["desc"] = True
            continue  # fenómeno sem área aplicável dentro da FIR

        # ---- Qualificador local ----
        qualifier = ""
        if re.search(r"\bLCA\b", content):
            qualifier = "LCA"

        # ---- Qualificador de superfície (MAR / LAN / COT) ----
        # Indicam que o fenómeno só afecta o mar, só terra, ou a faixa
        # costeira. Com a linha de costa definida (COASTLINE), a área é
        # recortada de facto — a anotação serve para o piloto perceber
        # porque é que a zona tem a forma que tem.
        # Ordem canónica (COT, LAN, MAR) para que "COT AND MAR" e
        # "MAR AND COT" dêem a mesma chave de tradução
        superficies = [s for s in ("COT", "LAN", "MAR")
                       if re.search(rf"\b{s}\b", content)]
        surface = "/".join(superficies)
        if so_valores and not surface and sup_ant[0] == n_linha:
            surface = sup_ant[1]
        if mt_lim is not None:
            # (7.1) A superfície e o LCA da parte de onde a linha foi cortada
            # (o LCA só serve se a parte ficar como na 7.0, ver abaixo)
            surface = sup_ant[1] if sup_ant[0] == n_linha - 1 else ""
            mt_q = qual_ant[1] if qual_ant[0] == n_linha - 1 else ""
        sup_ant = (n_linha, surface)
        qual_ant = (n_linha, qualifier)

        # Recortar a área pelo qualificador de superfície. Antes isto era
        # apenas anotado no briefing, por falta de linha de costa; com a
        # costa definida, a geometria passa a ser exacta — um "TURB MAR"
        # deixa de pintar o interior do país.
        if surface:
            sp = surface_polygon(surface)
            if sp is not None:
                poly = _clean_poly(poly.intersection(sp))
                if poly.is_empty and coord_atual is not None:
                    # (7.5.1) Coordenada com algarismos a mais e nada da
                    # superfície escrita nessa área: toda a FIR ∩ superfície
                    coord_atual["toda"] = coord_atual["toda"] or "vazia"
                    current_polygon = FIR_POLYGON
                    poly = _clean_poly(FIR_POLYGON.intersection(sp))
                    if poly.is_empty:
                        poly, surface = FIR_POLYGON, ""
        coord_toda = coord_atual is not None and bool(coord_atual["toda"])
        item_atual.update(coord=coord_atual, coord_toda=coord_toda, sup=surface)

        # (7.1) "MT ABV nnnHFT AMSL …": a área da subentrada ∩ superfície ∩ as
        # quadrículas de relevo ≥ limiar; o LCA só se vier escrito depois (o da
        # linha qualifica o 1.º valor: leitura conservadora). O nível do MT ABV
        # não é valor (no SIG CLD a 7.0 lia-o como base AMSL). Intersecção vazia
        # → como na 7.0 (a área, o LCA da linha e o texto todo), com aviso.
        if mt_lim is not None and coord_toda:
            # (7.5.1) Área desconhecida: o valor do "MT ABV" conta em toda ela,
            # sem o recorte do relevo e sem o LCA da linha (o recorte ou o LCA
            # podiam ser mais permissivos do que a leitura da 7.5)
            if relevo is not None:
                relevo.append(("duvida", campo_txt, content, None))
            mt_lim = None
        if mt_lim is not None and not poly.is_empty:
            p_mt = _clean_poly(poly.intersection(_relevo_acima(mt_lim)))
            if p_mt.is_empty:
                qualifier = "LCA" if (mt_q == "LCA" or qualifier == "LCA") else ""
                if qualifier:
                    # Na 7.0 o LCA de qualquer ponto da parte valia para ela toda
                    po = partes_por_linha.get(n_linha - 1)
                    if po:
                        for b in blocks[po[-1]["n0"]:po[-1]["n0"] + po[-1]["nb"]]:
                            b.qualifier = "LCA"
                if relevo is not None:
                    relevo.append(("duvida", campo_txt, content, None))
                mt_lim = None
            else:
                poly = p_mt
                content = content[_MT_ABV_OK_RE.match(content).end():].strip()
                qualifier = "LCA" if re.search(r"\bLCA\b", content) else ""
                item_atual["relevo"] = mt_lim
                item_atual["mt_txt"] = f"{campo_txt}: {line}"
                if relevo is not None:
                    relevo.append(("ok", campo_txt, line, mt_lim))

        # (7.6) "N OF N3900 MT ABV 050HFT AMSL LCA …": a linha inteira só nas
        # quadrículas de relevo ≥ limiar (`_mt_inicio` já verificou a área). O
        # nível não é valor (no SIG CLD era lido como base AMSL). A área da
        # subentrada (current_polygon) não muda.
        if n_linha in mt_inicio:
            lim_ini = mt_inicio[n_linha]
            poly = _clean_poly(poly.intersection(_relevo_acima(lim_ini)))
            content = _MT_ABV_OK_RE.sub(" ", content, count=1)
            item_atual["relevo"] = lim_ini
            item_atual["mt_txt"] = f"{campo_txt}: {content475}"
            if relevo is not None:
                relevo.append(("ok", campo_txt, line, lim_ini))

        # Parte de uma linha partida por "HH/HH MAR|LAN|COT" (4.1): nunca com
        # menos área do que a 4.0 dava à linha inteira (ex.: "09/11 MAR …
        # 11/15 LAN …" — a 4.0 punha as duas em MAR∪LAN).
        if area_40 is not None and not poly.buffer(1e-9).contains(area_40):
            poly = _clean_poly(unary_union([poly, area_40])) if not poly.is_empty else area_40
            surface = sup_40
        if poly.is_empty:
            # O fenómeno não tem área aplicável dentro da FIR
            sub["descartada"] = True
            item_atual["desc"] = True
            continue
        if nao_lidos is not None:
            # (7.5) Área da linha e a superfície escrita nela, para o caso de a
            # subentrada não gerar nenhum fenómeno
            sub["polys"].append((poly, "/".join(
                x for x in ("COT", "LAN", "MAR") if re.search(rf"\b{x}\b", content))))
        if _areas42 is not None:
            _areas42[(n_linha,) + tuple(span)] = [poly, surface, len(blocks)]

        # ---- Janela temporal (HH/HH) ----
        # Um fenómeno pode aplicar-se só a parte do período do GAMET
        # (ex.: "TURB:11/15 ..." num GAMET válido 0900/1500).
        wm = re.search(r"(?:^|\s)(\d{2})/(\d{2})(?=\s|$)", content[:24])
        if not _modo42:
            # (4.3) O mesmo critério de _cortes_janela: a janela da parte é a
            # 1.ª "HH/HH" válida (até 24, sem unidade a seguir) que só tem
            # área, superfície, LCA ou janelas antes — também depois de uma
            # área comprida ("N OF N4000 AND W OF W00800 11/15 MAR BKN …").
            # Outra qualquer ("SEV 05/10 FL", "0800M FG 13/15") não é janela
            # e deixa o bloco janela_ambigua (ver abaixo).
            wm = None
            for m1 in re.finditer(r"(?:^|\s)(\d{2})/(\d{2})(?=\s|$)", content):
                if not all(_SO_AREA_TOK_RE.fullmatch(t)
                           for t in re.findall(r"[^\s:,;.=]+", content[:m1.start()])):
                    break
                if (int(m1.group(1)) <= 24 and int(m1.group(2)) <= 24
                        and not _NAO_JANELA_RE.match(content, m1.end())):
                    wm = m1
                break
        if janela_corte is not None:
            # (4.3) Parte que começa pela janela que a cortou (até 24)
            current_window = f"{janela_corte[0]:02d}–{janela_corte[1]:02d}Z"
            current_ambigua = False
        elif wm:
            h1, h2 = int(wm.group(1)), int(wm.group(2))
            if h1 <= 23 and h2 <= 23 or not _modo42:
                current_window = f"{h1:02d}–{h2:02d}Z"
                current_ambigua = False
        elif _qual_ini.match(content):
            # Subentrada nova sem janela própria vale para todo o período —
            # não herda a da anterior (senão um NO-GO em vigor podia
            # aparecer como "ainda não começou").
            current_window = ""
            current_ambigua = False
        window = current_window
        # (4.2) Outra janela na mesma linha, que não a do bloco: a hora a que
        # cada valor se aplica fica ambígua (só conta para o resto do período;
        # a decisão principal não usa janelas).
        # (4.7.6) Numa parte cortada por uma superfície, o texto da parte da
        # 4.7.5 (entre janelas): o que vem antes da superfície não deixa de
        # ser ambíguo por a outra janela ter ficado na parte seguinte.
        if any(f"{int(x):02d}–{int(y):02d}Z" != window
               for x, y in re.findall(r"(?:^|\s)(\d{2})/(\d{2})(?=\s|$)",
                                      content if parte475 is None else parte475)):
            current_ambigua = True
        ambigua = current_ambigua

        # (7.8) TURB/ICE/MTW só com o nível: intensidade não escrita → severa.
        # Numa subentrada que já trouxe um valor escrito só se a parte tiver
        # superfície própria ("MAR MOD SFC/FL050 LAN SFC/FL100") e esse valor já
        # tiver nível: em "… MOD" + "SFC/FL050" a intensidade está escrita.
        cam_sem_int = ""
        if _sem_int and state in ("TURB", "ICE", "MTW"):
            escritos = [b for b in blocks[sub["n0"]:] if not b.layer.endswith(_INT_NAO_ESCRITA)]
            if not escritos or (superficies and all(b.layer for b in escritos)):
                cam_sem_int = _camada_sem_intensidade(content)
            if cam_sem_int:
                sub["sem_int"] = item_atual["sem_int"] = True
                if sem_intensidade is not None:
                    sem_intensidade.append(f"{campo_txt}: {content}")
            elif not (re.search(r"MOD|SEV|HVY", content) or _so_area(content)):
                sub["por_ler"] = True       # não cala o aviso da subentrada

        # ---- PARSE por estado ----

        if state == "VIS":
            vis_content = _FL_PATTERN.sub("", content)
            vis_content = _HPA_PATTERN.sub("", vis_content)
            _n_vis0 = len(blocks)

            # Recolher TODOS os valores presentes na linha. Antes usava-se
            # if/elif entre BLW/ABV e os restantes padrões, o que fazia com
            # que "LCA 2000-5000M RA ABV 8000M" reportasse só 8001m e
            # descartasse os 2000m — um erro no sentido optimista (perigoso).
            # A decisão usa depois o mínimo, que é a leitura conservadora.
            consumed_spans = []

            # BLW X → X-1 (conservador)
            for m in re.finditer(r"\bBLW\s+(\d{3,4})M\b", vis_content):
                val = int(m.group(1)) - 1
                consumed_spans.append(m.span())
                if 100 <= val <= 9999:
                    blocks.append(MetBlock("VIS", poly, val, qualifier, surface=surface, window=window, janela_ambigua=ambigua))

            # ABV X → X+1
            for m in re.finditer(r"\bABV\s+(\d{3,4})M\b", vis_content):
                val = int(m.group(1)) + 1
                consumed_spans.append(m.span())
                if 100 <= val <= 9999:
                    blocks.append(MetBlock("VIS", poly, val, qualifier, surface=surface, window=window, janela_ambigua=ambigua))

            def _already_consumed(pos):
                return any(s <= pos < e for s, e in consumed_spans)

            # Captura KM. A vírgula decimal ("1,5KM", 3.10) vale como ponto —
            # até à 3.9 só se apanhava o "5KM" (5000 m em vez de 1500 m, erro
            # optimista). Só com 1–2 algarismos antes da vírgula e colada a
            # eles: "0800M BR, 5KM", "1200M,5KM" ou "2500,5KM" continuam a ser
            # dois valores.
            for m in re.finditer(r"(?:(?<![\d.,])(\d{1,2}),(\d+)|\b(\d+(?:\.\d+)?))\s*KM\b",
                                 vis_content):
                if _already_consumed(m.start()):
                    continue
                km = f"{m.group(1)}.{m.group(2)}" if m.group(1) else m.group(3)
                val = int(float(km) * 1000)
                blocks.append(MetBlock("VIS", poly, val, qualifier, surface=surface, window=window, janela_ambigua=ambigua))

            # Intervalo: 2000-5000M → mínimo
            for m in re.finditer(r"\b(\d{3,4})-(\d{3,4})M\b", vis_content):
                if _already_consumed(m.start()):
                    continue
                val = min(int(m.group(1)), int(m.group(2)))
                consumed_spans.append(m.span())
                if 100 <= val <= 9999:
                    blocks.append(MetBlock("VIS", poly, val, qualifier, surface=surface, window=window, janela_ambigua=ambigua))

            # Valor simples
            for m in re.finditer(r"(?<!\d)(\d{3,4})M\b", vis_content):
                pos = m.start()
                if _already_consumed(pos):
                    continue
                if vis_content[max(0, pos - 5):pos].rstrip().endswith("-"):
                    continue
                val = int(m.group(1))
                if 100 <= val <= 9999:
                    blocks.append(MetBlock("VIS", poly, val, qualifier, surface=surface, window=window, janela_ambigua=ambigua))

            # Valor sem unidade, com 4 algarismos como no modelo OACI
            # ("LCA 5000 RA", GAMETs reais 160900 e 161500). Até à 2.4 era
            # ignorado em silêncio: com 5000 não muda nada, mas um
            # "LCA 1200 BR" desapareceria (erro optimista).
            for m in re.finditer(r"(?<![\w/.\-])(\d{4})(?:-(\d{4}))?(?![\w/\-])", vis_content):
                if _already_consumed(m.start()):
                    continue
                val = min(int(g) for g in m.groups() if g)
                if 100 <= val <= 9999:
                    blocks.append(MetBlock("VIS", poly, val, qualifier, surface=surface, window=window, janela_ambigua=ambigua))

            # (7.2) Precipitação da linha, só para o briefing (não decide).
            _prec = precip_da_linha(vis_content)
            if _prec:
                for _b in blocks[_n_vis0:]:
                    if _b.phenomenon == "VIS":
                        _b.precip = _prec

        elif state == "CLD":
            # Uma única expressão para todas as formas de base de nuvem:
            #   "002HFT AGL"          base única
            #   "002/010HFT AGL"      base/topo (forma-modelo OACI)
            #   "002-004/010HFT AGL"  intervalo de bases/topo
            #   "050-090/100-130HFT"  topo em intervalo (3.8)
            #   "060-090/100/130HFT"  topo com duas barras (gralha, 4.7.2)
            #   "004/XXXHFT AGL"      topo desconhecido
            #   "SFC/010HFT AGL"      base à superfície → 0 ft
            #   "800/1100FT AGL"      valores em pés (sem o H de centenas)
            # e o mesmo com AMSL. A base é sempre o PRIMEIRO número — o
            # menor do intervalo, por ser o conservador. Antes da v32 a
            # forma base/topo sem intervalo não era reconhecida e nuvens a
            # 200 ft passavam como GO.
            # (4.9, decisão do Duarte a 15-nov-2026) CB/TCU colado a outra
            # nuvem. O Anexo 3 (Tabela A5-3, Nota 3) pede a localização dos
            # CB/TCU além das áreas de nuvem BKN/OVC, e o IPMA cola o CB à
            # última linha de nuvem baixa ("18/21 N OF N3945 AND E OF W00830
            # LCA BKN 002-008/010HFT AGL ISOL TCU/CB 018-030/XXXHFT AGL", GAMET
            # real 141500/142100): até à 4.8.1 o CB herdava a área e a janela
            # do BKN 002. Um grupo de CB/TCU sem qualificador próprio
            # imediatamente antes (área ou superfície; LCA e janela não
            # contam), depois de outro conteúdo de nuvem na mesma subentrada,
            # numa área que não é toda a FIR, vale em toda a FIR e em todo o
            # período (janela_ambigua: conta sempre no resto do período). A
            # base do próprio grupo vai com ele (leitura conservadora). Os
            # outros blocos da subentrada não mudam; toda a FIR contém a área
            # antiga, por isso nunca é mais permissivo.
            cb_ini = None
            cb_janela = False   # (6.0.1) o CB abre a sua parte com janela própria
            mcb = _CB_GRUPO_RE.search(content) if _cb_solto else None
            # (7.5.1) Também com toda a FIR por causa de uma coordenada com
            # algarismos a mais: a área escrita existe, só não se sabe qual.
            if mcb and (coord_toda or not poly.buffer(1e-9).contains(FIR_POLYGON)):
                toks = [t for t in re.findall(r"[^\s:,;.=]+", content[:mcb.start()])
                        if re.search(r"[A-Z0-9]", t)]
                if any(not _SO_AREA_TOK_RE.fullmatch(t) for t in toks):
                    cb_ini = mcb.start()            # outra nuvem antes, na parte
                elif (all(_NAO_QUAL_PROPRIO_RE.fullmatch(t) for t in toks)
                      and (so_valores or conteudo_antes)):
                    cb_ini = mcb.start()            # área herdada de outra nuvem
                    # (6.0.1, decisão h.2 do Duarte a 20-nov-2026) Se a parte
                    # abre com a janela do próprio CB ("15/18 ISOL TCU/CB", GAMET
                    # real 151500/152100), a janela é dele e conta: toda a FIR
                    # (a área não foi dada), mas só nessa janela. Sem janela
                    # própria fica todo o período, como na 4.9.
                    cb_janela = (window is not None and not ambigua and
                                 any(re.fullmatch(r"\d{2}/\d{2}", t) for t in toks))

            def _bloco_cld(fen, val, pos):
                if cb_ini is not None and pos >= cb_ini:
                    q = "LCA" if re.search(r"\bLCA\b", content[cb_ini:]) else ""
                    b = (MetBlock(fen, FIR_POLYGON, val, q, window=window)
                         if cb_janela else
                         MetBlock(fen, FIR_POLYGON, val, q, janela_ambigua=True))
                    b.cb_solto = True
                    return b
                return MetBlock(fen, poly, val, qualifier, surface=surface, window=window,
                                janela_ambigua=ambigua)

            for m in _CLD_BASE_RE.finditer(content):
                # Um número colado a '-' ou '/' nunca começa um match (ver o
                # lookbehind de _CLD_BASE_RE; "TCU/CB 020HFT" mantém-se: o '/'
                # é do TCU/CB e está separado do número por um espaço). Com
                # espaços ("- 002HFT", "/ 030HFT") o número conta, como na
                # 3.10. O topo a seguir a uma base ("002 / 030HFT",
                # "002/ABV 030HFT", 4.0) é consumido pela expressão.
                base_txt, unidade, ref = m.group("base"), m.group("unit"), m.group("ref")
                # Números lidos depois de um separador com espaços ou ABV
                # (que a 3.10 lia como base) entram no mínimo; os colados não.
                nums = [int(base_txt)] if base_txt != "SFC" else []
                for sep, num in (("sfim", "fim"), ("stopo", "topo"), ("stf", "topofim"),
                                 ("st2", "topo2")):
                    if m.group(num) and (m.group(sep) not in ("-", "/")
                                         or (num == "fim" and m.group("qfim"))):
                        nums.append(int(m.group(num)))
                if base_txt == "SFC":
                    base_ft = 0
                elif unidade in ("HFT", "HTF"):   # HTF: gralha de HFT (3.7)
                    base_ft = min(nums) * 100
                else:
                    base_ft = min(nums)
                # Sem AGL/AMSL (3.3) → AGL (decisão do Duarte, 18-out-2026):
                # em SIG CLD o IPMA dá as bases em AGL, e a falta da
                # referência é quase certamente uma gralha. Só "AMSL"
                # explícito é convertido contra o relevo.
                fen = "BASE_AMSL" if ref == "AMSL" else "BASE_AGL"
                _blk = _bloco_cld(fen, base_ft, m.start())
                _blk.sem_ref = ref is None
                # (7.2) Fim do intervalo de bases, só para o briefing
                if base_txt != "SFC" and m.group("fim"):
                    _fim = max(int(base_txt), int(m.group("fim")))
                    _blk.base_max = _fim * 100 if unidade in ("HFT", "HTF") else _fim
                else:
                    _blk.base_max = base_ft
                blocks.append(_blk)

            # Cumulonimbos na linha de nuvens (2.0). Até à 1.6 "TCU/CB" em
            # SIG CLD era lido só como tipo de nuvem: se o IPMA não pusesse
            # também TS em SIGWX, a zona saía GO sem qualquer menção ao CB
            # (GAMET real 160300/160900: "N OF N4000 AND E OF W00800
            # ISOL/EMBD TCU/CB 030-040/XXXHFT AGL" → GO em Trás-os-Montes).
            # Regra aprovada: CB isolado → MARGINAL; embebido, ocasional ou
            # frequente → NO-GO. Sem qualificador → NO-GO (conservador).
            # TCU sozinho continua a ser só o tipo de nuvem.
            if re.search(r"\bCB\b", content):
                if re.search(r"\bFRQ\b", content):
                    cb_q = "FRQ"
                elif re.search(r"\bOCNL\b", content):
                    cb_q = "OCNL"
                elif re.search(r"\bISOL\b", content):
                    cb_q = "ISOL_EMBD" if re.search(r"\bEMBD\b", content) else "ISOL"
                elif re.search(r"\bEMBD\b", content):
                    cb_q = "EMBD"
                else:
                    cb_q = "GEN"
                blocks.append(_bloco_cld("CB", cb_q, mcb.start() if mcb else 0))

        elif state == "SIGWX":
            # FIX: EMBD tratado separadamente e eleva risco
            embd = bool(re.search(r"\bEMBD\b", content))
            ts_qualifier = ""

            if "FRQ" in content:
                ts_qualifier = "FRQ"
            elif "OCNL" in content:
                ts_qualifier = "OCNL"
            elif "ISOL" in content:
                ts_qualifier = "ISOL"

            if "TS" in content or "CB" in content:
                # EMBD eleva: ISOL/EMBD → tratado como OCNL para decisão
                if embd and ts_qualifier == "ISOL":
                    ts_qualifier = "ISOL_EMBD"
                elif embd and not ts_qualifier:
                    ts_qualifier = "EMBD"
                elif not ts_qualifier:
                    ts_qualifier = "GEN"
                blocks.append(MetBlock("TS", poly, ts_qualifier, qualifier, surface=surface, window=window, janela_ambigua=ambigua))

            # Outros fenómenos de SIGWX, todos NO-GO para VFR. Até à 1.3 só
            # a trovoada era lida e "SIGWX: SEV SQL" passava como GO.
            severos = [c for c in _SIGWX_SEVEROS if re.search(rf"\b{c}\b", content)]
            if severos:
                blocks.append(MetBlock("WX", poly, "/".join(severos), qualifier,
                                       surface=surface, window=window, janela_ambigua=ambigua))

        elif state == "WSPD":
            # Vento médio generalizado à superfície (o GAMET só o inclui
            # acima de 30 kt). Fica o valor mais alto, por ser o conservador.
            kts = []
            for m in re.finditer(r"(\d{2,3})(?:-(\d{2,3}))?\s*(KT|MPS)\b", content):
                vals = [int(v) for v in m.groups()[:2] if v]
                fator = 1.944 if m.group(3) == "MPS" else 1.0
                kts.append(round(max(vals) * fator))
            if kts:
                blocks.append(MetBlock("WSPD", poly, max(kts), qualifier,
                                       surface=surface, window=window, janela_ambigua=ambigua))

        elif state == "MTW":
            layer_m = re.search(r"(SFC/FL\d+|FL\d+/FL\d+|ABV\s+FL\d+|BLW\s+FL\d+)", content)
            if layer_m and _varios_niveis(content):
                layer_m = re.match(r"(.*)", _varios_niveis(content))
            if "HVY" in content or "SEV" in content:
                severity = "SEV"
            elif "MOD" in content:
                severity = "MOD"
            else:
                severity = "SEV" if cam_sem_int else None
            if severity:
                blocks.append(MetBlock("MTW", poly, severity, qualifier,
                                       cam_sem_int or
                                       _camada_cond_gate(layer_m.group(1) if layer_m else "",
                                                         severity, _cond_ok.get("MTW")),
                                       surface=surface, window=window, janela_ambigua=ambigua))

        elif state == "TURB":
            layer = ""
            layer_m = re.search(r"(SFC/FL\d+|FL\d+/FL\d+|SFC/\d+FT|ABV\s+FL\d+|BLW\s+FL\d+)", content)
            if layer_m:
                layer = _varios_niveis(content) or layer_m.group(1)
            # HVY eleva para SEV
            if "HVY" in content or "SEV" in content:
                severity = "SEV"
            elif "MOD" in content:
                severity = "MOD"
            else:
                severity = "SEV" if cam_sem_int else None
            # Movimento
            mov = ""
            if "STNR" in content:
                mov = "STNR"
            elif re.search(r"MOV\s+[A-Z]{1,3}\s+\d+KT", content):
                mov_m = re.search(r"MOV\s+([A-Z]{1,3}\s+\d+KT)", content)
                if mov_m:
                    mov = f"MOV {mov_m.group(1)}"
            # Tendência
            trend = ""
            if "INTSF" in content:
                trend = "INTSF"
            elif "WKN" in content:
                trend = "WKN"
            if severity:
                extra = " ".join(filter(None, [mov, trend]))
                blocks.append(MetBlock("TURB", poly, severity, qualifier,
                                       cam_sem_int or _camada_cond_gate(layer + (f" {extra}" if extra else ""),
                                                         severity, _cond_ok.get("TURB")), surface=surface, window=window, janela_ambigua=ambigua))

        elif state == "ICE":
            layer = ""
            layer_m = re.search(r"(ABV\s+FL\d+|FL\d+/FL\d+|SFC/FL\d+|BLW\s+FL\d+)", content)
            if layer_m:
                layer = _varios_niveis(content) or layer_m.group(1)
            # HVY eleva SEV
            if "HVY" in content or "SEV" in content:
                severity = "SEV"
            elif "MOD" in content:
                severity = "MOD"
            else:
                severity = "SEV" if cam_sem_int else None
            # Tendência
            trend = ""
            if "INTSF" in content:
                trend = "INTSF"
            elif "WKN" in content:
                trend = "WKN"
            if severity:
                blocks.append(MetBlock("ICE", poly, severity, qualifier,
                                       cam_sem_int or _camada_cond_gate(layer + (f" {trend}" if trend else ""),
                                                         severity, _cond_ok.get("ICE")),
                                       surface=surface, window=window, janela_ambigua=ambigua))

        elif state in ("MT_OBSC", "VA"):
            # Montanhas obscurecidas / cinzas vulcânicas — sempre NO-GO.
            # Um bloco por subentrada (3.10), com a área e a janela dela; as
            # linhas sem qualificador que continuam a subentrada não geram
            # outro. Até à 3.9 só a linha que abre o campo gerava bloco: em
            # "MT OBSC:N OF N4100 LAN S OF N3800 LAN" a parte a S de N3800
            # ficava fora da decisão (erro optimista). A linha que abre o
            # campo continua a gerar sempre o seu bloco (vazia → toda a FIR).
            if len(blocks) == sub["n0"]:
                valor = "MT OBSC" if state == "MT_OBSC" else "VA"
                blocks.append(MetBlock(state, poly, valor, qualifier, surface=surface, window=window, janela_ambigua=ambigua))

    _fechar_sub()
    _fim_item()
    if item_atual is not None:
        _fim_linha(item_atual["i"])
    for txt, it, area_t in avisos_pend:
        if (not _modo42 and it is not None and it["k"] == 0
                # (7.8) uma parte seguinte sem intensidade escrita não cala o aviso
                and any(p["nb"] and not p.get("sem_int")
                        for p in partes_por_linha[it["i"]][1:])):
            continue    # "EMBD 10/12 ISOL TS": qualifica a parte seguinte
        sem_fenomeno.append(txt)
        if nao_lidos is not None:
            nao_lidos.append((txt, area_t if area_t is not None else FIR_POLYGON))
    if _areas42 is not None:            # nº de blocos de cada parte (4.3)
        chaves = list(_areas42)
        for j, ch in enumerate(chaves):
            fim_j = _areas42[chaves[j + 1]][2] if j + 1 < len(chaves) else len(blocks)
            _areas42[ch][2] = fim_j - _areas42[ch][2]

    # (4.3) Garantia: cada bloco da leitura da 4.2 tem um bloco novo tão severo,
    # com área que o contém (a união com _area_42 trata quase todos). Um que
    # não tenha (ex.: "ISOL TS 13/15 EMBD …", em que o EMBD da linha inteira
    # mudava o TS) entra tal como a 4.2 o lia, e conta sempre no resto do
    # período (janela_ambigua).
    for v in blocos42:
        if not any(_domina(n, v) for n in blocks):
            v.janela_ambigua = True
            blocks.append(v)

    # ---- Extração Secção II: FZLVL, QNH e vento ----
    fzlvl_values = [int(m) for m in re.findall(r"(\d{4,5})FT\s+AMSL", secn2)]
    fzlvl_min = min(fzlvl_values) if fzlvl_values else None

    qnh_m = re.search(r"MNM\s+QNH\s*:?\s*(\d{3,4})\s*HPA", secn2)
    qnh_min = int(qnh_m.group(1)) if qnh_m else None

    wind_data = parse_wind(secn2)

    return blocks, fzlvl_min, qnh_min, wind_data

# -------------------------------------------------
# ZONAS DINÂMICAS
# -------------------------------------------------
# A app evoluiu de "3 sectores fixos" para geometria dinâmica pura: a
# decisão é calculada directamente sobre a forma real de cada fenómeno do
# GAMET, não sobre regiões pré-definidas. ZONES / SECTOR_* mantêm-se apenas
# como definição da fronteira geográfica da FIR (FIR_POLYGON).

_SURFACE_LABEL = {
    "MAR": "o mar",
    "LAN": "terra",
    "COT": "a faixa costeira",
    "COT/MAR": "a costa e o mar",
    "LAN/MAR": "terra e mar",
    "COT/LAN": "a costa e terra",
    "COT/LAN/MAR": "costa, terra e mar",
}

_PHENOM_LABEL = {
    "VIS": "VIS", "BASE_AGL": "BASE", "BASE_AMSL": "BASE",
    "TS": "TS", "TURB": "TURB", "ICE": "ICE",
    "MT_OBSC": "MT OBSC", "VA": "VA",
    "WSPD": "SFC WSPD", "MTW": "MTW", "WX": "SIGWX", "CB": "CB",
    "SIGMET": "SIGMET", "SIGMET_ALTO": "SIGMET", "SIGMET_COND": "SIGMET", "AIRMET": "AIRMET",
}


def label_region(poly, max_names=3):
    """
    Devolve um rótulo legível para uma região dinâmica, baseado nos
    aeródromos e pistas que caem dentro dela.

    Escolhe os pontos mais próximos do centro da região — e não os
    primeiros por ordem alfabética — para que o rótulo descreva de facto
    onde a região fica. Numa região que cobre o norte do país, "Braga,
    Porto, Vila Real" é informativo; "Alqueidão, Atouguia, Azambuja"
    (alfabético) não diz nada sobre a localização.

    Se nenhum ponto cair dentro, usa uma descrição geográfica aproximada.
    """
    contidos = []
    for name, (lat, lon) in CITIES.items():
        try:
            if poly.contains(Point(lon, lat)):
                contidos.append((name, lat, lon))
        except Exception:
            continue

    if contidos:
        centro = poly.representative_point()
        # Ordenar por distância ao centro da região
        contidos.sort(key=lambda t: (t[2] - centro.x) ** 2 + (t[1] - centro.y) ** 2)
        nomes = [t[0] for t in contidos[:max_names]]
        nomes.sort()  # apresentar por ordem alfabética, já filtrados
        if len(contidos) > max_names:
            return f"{', '.join(nomes)} +{len(contidos) - max_names}"
        return ", ".join(nomes)

    # Fallback: descrição geográfica aproximada
    centroid = poly.representative_point()
    lat, lon = centroid.y, centroid.x
    fir_cx = (FIR_MINX + FIR_MAXX) / 2
    fir_cy = (FIR_MINY + FIR_MAXY) / 2
    ns = "Norte" if lat > fir_cy else "Sul"
    ew = "Interior" if lon > fir_cx else "Litoral"
    return f"Zona {ns}/{ew}"


# Motivo de base, com ou sem a origem do AIRMET à frente (4.0)
_ORIGEM_MOTIVO = r"(?:AIRMET \S+ — )?"
_BASE_REASON_RE = re.compile(rf"^({_ORIGEM_MOTIVO})BASE \d+ft")

def _dedupe_base_reasons(reasons):
    """
    Numa região que junta células com bases diferentes, manter só o motivo
    com a base mais baixa por limiar ("< 500ft", "< 1000ft") — por origem
    (GAMET ou cada AIRMET).
    """
    outros, por_limiar = [], {}
    for r in reasons:
        m = re.match(rf"^({_ORIGEM_MOTIVO})BASE (\d+)ft (.*)$", r)
        if not m:
            outros.append(r)
            continue
        val, limiar = int(m.group(2)), (m.group(1), m.group(3))
        if limiar not in por_limiar or val < por_limiar[limiar][0]:
            por_limiar[limiar] = (val, r)
    return sorted(outros + [r for _, r in por_limiar.values()])


def _motivos_por_origem(dec_result, por_origem):
    """
    (4.0) Decisão de uma célula com blocos de AIRMET: a decisão e os valores
    são os de decision() sobre TODOS os eventos (os limiares não mudam); os
    motivos são os do GAMET/SIGMET mais os de cada AIRMET, com a origem à
    frente ("AIRMET 2 — VIS 200m < 1500m"). Devolve (resultado, origens que
    não deram motivo — informativas).
    """
    ordem = {"GO": 0, GO_COND: 1, "MARGINAL": 2, "NO-GO": 3}
    nivel = dec_result[0]
    reasons = list(decision(por_origem.get("", []))[-1])
    informativas = []
    for origem in sorted(k for k in por_origem if k):
        sub = decision(por_origem[origem])
        if ordem[sub[0]] > ordem[nivel]:
            nivel = sub[0]                  # nunca acontece; só por segurança
        if not sub[-1]:
            informativas.append(origem)
        reasons += [r if r.startswith(origem) else f"{origem} — {r}" for r in sub[-1]]
    return (nivel,) + tuple(dec_result[1:-1]) + (reasons,), informativas


def _aggregate_results(resultados):
    """
    Junta os resultados de decisão de várias células numa região: valor
    mais conservador para VIS e base, união do resto. Os fenómenos
    informativos (ICE/TURB moderados) não entram na assinatura e podem
    existir só em parte da região — fica registado como "parcial".
    """
    vis_vals, base_vals = [], []
    ts_s, turb_s, turb_l = set(), set(), set()
    ice_s, ice_l, mt_s, va_s, reasons_s = set(), set(), set(), set(), set()
    n_com_ice = n_com_turb = 0
    for res in resultados:
        (_d, vis, base, ts, turb, turb_layers,
         ice, ice_layers, mt_obsc, va, reasons) = res
        if vis is not None:
            vis_vals.append(vis)
        if base is not None:
            base_vals.append(base)
        ts_s.update(ts)
        turb_s.update(turb)
        turb_l.update(l for l in turb_layers if l)
        ice_s.update(ice)
        ice_l.update(l for l in ice_layers if l)
        mt_s.update(mt_obsc)
        va_s.update(va)
        reasons_s.update(reasons)
        n_com_ice += bool(ice)
        n_com_turb += bool(turb)
    return {
        "vis":          min(vis_vals) if vis_vals else None,
        "base":         min(base_vals) if base_vals else None,
        "ts":           sorted(ts_s),
        "turb":         sorted(turb_s),
        "turb_layers":  sorted(turb_l),
        "turb_parcial": bool(turb_s) and n_com_turb < len(resultados),
        "ice":          sorted(ice_s),
        "ice_layers":   sorted(ice_l),
        "ice_parcial":  bool(ice_s) and n_com_ice < len(resultados),
        "mt_obsc":      sorted(mt_s),
        "va":           sorted(va_s),
        "reasons":      _dedupe_base_reasons(reasons_s),
    }


# 4.7.3 (pedido do Duarte a 7-nov-2026): motivo que só vale em parte de uma
# região fundida. Não é "LCA" (localmente, do GAMET): é parte da região.
_MOTIVO_PARCIAL = "parte da zona: "


def _sem_parcial(motivo):
    return motivo[len(_MOTIVO_PARCIAL):] if motivo.startswith(_MOTIVO_PARCIAL) else motivo


def _motivos_fundidos(motivos_a, motivos_b):
    """
    (4.7.3) Motivos de duas regiões que se fundem. Fica pleno o motivo que
    vale nas duas (a base conta pelo limiar, com o valor mais baixo); o que
    só vale numa delas, ou já era parcial, fica "parte da zona: …". Nenhum
    motivo desaparece. Até à 4.7.2 era a união: uma fatia com CB absorvida
    na região do interior norte punha "CB ISOL" em LPBG (GAMET real 061500).
    """
    def _chave(m):
        return _BASE_REASON_RE.sub(r"\1BASE #ft", m)

    plenos_a = [m for m in motivos_a if not m.startswith(_MOTIVO_PARCIAL)]
    plenos_b = [m for m in motivos_b if not m.startswith(_MOTIVO_PARCIAL)]
    comuns = {_chave(m) for m in plenos_a} & {_chave(m) for m in plenos_b}
    todos = [_sem_parcial(m) for m in list(motivos_a) + list(motivos_b)]
    plenos = _dedupe_base_reasons({m for m in todos if _chave(m) in comuns})
    parciais = _dedupe_base_reasons({m for m in todos if _chave(m) not in comuns})
    return plenos + [_MOTIVO_PARCIAL + m for m in parciais]


def _notas_fundidas(notas_a, notas_b):
    """
    (4.7.4) Notas de alcance ("BASE: apenas sobre a costa e o mar…") de duas
    regiões que se fundem, com a regra de _motivos_fundidos: fica plena a
    nota que vale nas duas; a que só vale numa delas, ou já era parcial, fica
    "parte da zona: …". Nenhuma nota desaparece. Até à 4.7.3 era a união: a
    fatia costeira com o CB absorvida no interior norte punha "BASE apenas
    sobre a costa e o mar" em LPBG, como se a base de 400 ft não contasse
    em terra (GAMET real 061500).
    """
    plenas_a = {n for n in notas_a if not n.startswith(_MOTIVO_PARCIAL)}
    plenas_b = {n for n in notas_b if not n.startswith(_MOTIVO_PARCIAL)}
    comuns = plenas_a & plenas_b
    todas = {_sem_parcial(n) for n in list(notas_a) + list(notas_b)}
    return sorted(comuns) + [_MOTIVO_PARCIAL + n for n in sorted(todas - comuns)]


def _absorb_values(alvo, peq):
    """
    Quando uma região absorve outra (lasca ou bolsa consolidada), os
    valores mostrados passam a cobrir ambas: o mais conservador para VIS e
    base, união para o resto. Até à 1.2 a região absorvente mantinha os
    seus — uma lasca com base 100 ft fundida numa região de 200 ft
    desaparecia do cartão.
    """
    for campo in ("turb", "ice"):
        # Parcial se já o era numa das partes, ou se só uma o tinha
        a_tem, p_tem = bool(alvo.get(campo)), bool(peq.get(campo))
        alvo[campo + "_parcial"] = bool(
            alvo.get(campo + "_parcial") or peq.get(campo + "_parcial")
            or (a_tem != p_tem))
    for campo in ("vis", "base"):
        vals = [v for v in (alvo.get(campo), peq.get(campo)) if v is not None]
        alvo[campo] = min(vals) if vals else None
    for campo in ("ts", "turb", "turb_layers", "ice", "ice_layers", "mt_obsc", "va"):
        alvo[campo] = sorted(set(alvo.get(campo, [])) | set(peq.get(campo, [])))
    alvo["reasons"] = _motivos_fundidos(alvo.get("reasons", []), peq.get("reasons", []))
    alvo["notas"] = _notas_fundidas(alvo.get("notas", []), peq.get("notas", []))


def _refine_cells(cells, splitters, tol=1e-3):
    """
    Parte cada célula pelos polígonos `splitters` que a cobrem só
    parcialmente (entre tol e 1-tol da área). Devolve células que estão,
    cada uma, inteiramente dentro ou fora de cada splitter.
    """
    def _partes(geom):
        geom = _clean_poly(geom)
        if geom is None or geom.is_empty:
            return []
        return [g for g in getattr(geom, "geoms", [geom]) if g.area > 1e-9]

    for sp in splitters:
        novas = []
        for c in cells:
            if not c.intersects(sp):
                novas.append(c)
                continue
            inter = c.intersection(sp).area
            frac = inter / c.area
            # Com tol=0 o critério é absoluto (área > 1e-9 de cada lado),
            # o mesmo que _tiles_touching usa.
            parcial = (tol < frac < 1 - tol) if tol > 0 else \
                      (inter > 1e-9 and c.area - inter > 1e-9)
            if parcial:
                novas.extend(_partes(c.intersection(sp)) + _partes(c.difference(sp)))
            else:
                novas.append(c)
        cells = novas
    return cells


def compute_dynamic_regions(blocks):
    """
    Constrói regiões de decisão dinâmica com base na geometria REAL de cada
    fenómeno do GAMET (não em sectores fixos).

    Método: junta as fronteiras de todos os polígonos activos + fronteira da
    FIR, usa polygonize() para particionar a FIR em células atómicas (as
    intersecções reais entre todos os fenómenos), calcula a decisão completa
    para cada célula com a mesma lógica decision(), e funde células com a
    mesma decisão — agregando também os campos (VIS, BASE, TS, TURB, ICE,
    MT_OBSC, VA) para que cada região mostre o mesmo detalhe que um sector
    fixo mostrava.

    Devolve lista de dicts:
      {"polygon", "label", "decision", "vis", "base", "ts", "turb",
       "turb_layers", "ice", "ice_layers", "mt_obsc", "va", "reasons"}
    """
    relevant = [b for b in blocks
                if b.polygon is not None and not b.polygon.is_empty
                and b.polygon.geom_type in ("Polygon", "MultiPolygon")
                and b.phenomenon in ("VIS", "BASE_AGL", "BASE_AMSL", "TS",
                                       "TURB", "ICE", "MT_OBSC", "VA",
                                       "WSPD", "MTW", "WX", "CB", "SIGMET",
                                       "SIGMET_ALTO", "SIGMET_COND", "AIRMET")]

    def _empty_region():
        dec, vis, base, ts, turb, turb_layers, ice, ice_layers, mt_obsc, va, reasons = decision([])
        return [{
            "polygon": FIR_POLYGON, "label": label_region(FIR_POLYGON),
            "decision": dec, "vis": vis, "base": base, "ts": ts,
            "turb": turb, "turb_layers": turb_layers, "turb_parcial": False,
            "ice": ice, "ice_layers": ice_layers, "ice_parcial": False,
            "mt_obsc": mt_obsc, "va": va, "reasons": reasons, "notas": [],
        }]

    if not relevant:
        return _empty_region()

    # 1. Fronteiras de todos os polígonos relevantes + fronteira da FIR
    boundaries = [FIR_POLYGON.boundary]
    for b in relevant:
        boundaries.append(b.polygon.boundary)
    merged_lines = unary_union(boundaries)

    # 2. Particionar em células atómicas
    atomic_cells = [c for c in polygonize(merged_lines) if not c.is_empty and c.area > 1e-9]
    if not atomic_cells:
        return _empty_region()

    # 2b. Rede de segurança: o polygonize descarta segmentos cujas pontas
    # não coincidem EXACTAMENTE com outra linha, e a célula fica por
    # partir. Partir explicitamente qualquer célula que um fenómeno cubra
    # só em parte garante que cada célula está toda dentro ou toda fora.
    atomic_cells = _refine_cells(atomic_cells, [b.polygon for b in relevant])
    # Com bases AMSL, partir também pela grelha de relevo — a conversão
    # para AGL é feita quadrícula a quadrícula. Aqui sem tolerância
    # relativa: _terrain_max_ft conta qualquer quadrícula que a célula
    # toque com área, por isso a célula tem de ser partida mesmo por uma
    # sobreposição mínima (senão Évora herdava o MEF de uma vizinha).
    if any(b.phenomenon == "BASE_AMSL" for b in relevant):
        atomic_cells = _refine_cells(atomic_cells, TERRAIN_TILES, tol=0.0)

    # 3. Calcular decisão completa por célula (com base no ponto representativo)
    cell_results = []
    cell_notes   = []   # anotações (superfície / janela temporal) por célula
    for cell in atomic_cells:
        # Pertença por ÁREA, não por ponto. Cada célula atómica está
        # inteiramente dentro ou fora de cada fenómeno, por isso basta ver
        # se mais de metade dela está coberta. Até à v31 usava-se
        # representative_point(), que numa célula degenerada devolveu um
        # vértice da fronteira (-9, 38) — fora de TODOS os fenómenos — e
        # 12% da FIR saíram GO com trovoada embebida em toda a área.
        cell_area = cell.area
        events = []
        notas = set()
        por_origem = defaultdict(list)     # AIRMET (4.0): eventos por origem
        rot_origem = defaultdict(set)
        for b in relevant:
            if b.polygon.intersection(cell).area < 0.5 * cell_area:
                continue
            if b.phenomenon == "BASE_AMSL":
                # Pior caso dentro da célula: terreno mais alto que ela toca.
                elev_ft = _terrain_max_ft(cell)
                agl_ft = max(0, round(b.value - elev_ft))
                ev = ("BASE", agl_ft, b.qualifier, b.layer)
            elif b.phenomenon == "BASE_AGL":
                ev = ("BASE", b.value, b.qualifier, b.layer)
            else:
                ev = (b.phenomenon, b.value, b.qualifier, b.layer)
            events.append(ev)
            origem = getattr(b, "origem", "")
            por_origem[origem].append(ev)

            # Anotações que não alteram a decisão mas restringem o alcance
            # real do aviso — mostradas no briefing para o piloto saber
            # que o fenómeno não cobre tudo o que está desenhado.
            rotulo = _PHENOM_LABEL.get(b.phenomenon, b.phenomenon)
            if origem:
                rot_origem[origem].add(f"{rotulo} {b.value}" if b.phenomenon in
                                       ("TURB", "ICE", "MTW") else rotulo)
                rotulo = f"{origem} {rotulo}"
            if getattr(b, "surface", ""):
                notas.add(f"{rotulo}: apenas sobre {_SURFACE_LABEL.get(b.surface, b.surface)} "
                          f"(área já recortada)")
            if getattr(b, "window", ""):
                notas.add(f"{rotulo}: apenas {b.window}")
            if getattr(b, "relevo", 0):
                # (7.1) "MT ABV nnnHFT AMSL …": só nas quadrículas de relevo
                notas.add(f"{rotulo}: apenas junto ao relevo com MEF ≥ {b.relevo} ft "
                          "(MT ABV no GAMET; junto às serras, não necessariamente na pista)")

        dec_result = decision(events)
        if any(por_origem.keys() - {""}):
            # AIRMET (4.0): a decisão é a mesma; os motivos dizem de onde vêm
            dec_result, informativas = _motivos_por_origem(dec_result, por_origem)
            for origem in informativas:
                notas.add(f"{origem}: {', '.join(sorted(rot_origem[origem]))} "
                          "(informativo, não altera a decisão)")
        cell_results.append((cell, dec_result))
        cell_notes.append(tuple(sorted(notas)))

    # 4. Agrupar células por (decisão + conjunto de causas).
    #
    # Agrupar só por decisão fazia com que faixas ADJACENTES com causas
    # diferentes — nevoeiro no Minho, gelo no Algarve, ambos NO-GO —
    # formassem um único cartão a listar todas as causas em todo o lado.
    # Um piloto no Algarve via "VIS 1000m FG" que estava a 500 km dele.
    #
    # Incluir a assinatura de causas no agrupamento garante que cada região
    # só mostra o que de facto se aplica à sua área. (defaultdict vem do
    # import do topo; um import local aqui torná-lo-ia local à função toda.)

    def _cause_signature(res):
        """
        Identidade das causas de uma célula, para agrupamento.

        Usa apenas os MOTIVOS da decisão — não todos os fenómenos
        presentes. Fenómenos informativos (ICE ou TURB moderados) não
        alteram a decisão e, se entrassem na assinatura, partiriam zonas
        com o mesmo risco real em vários cartões: um GAMET típico passava
        de 3 para 8 regiões sem acrescentar informação útil.
        """
        # A base exacta não entra na assinatura, só o limiar que ela
        # violou: com bases AMSL cada quadrícula de relevo dá uma base AGL
        # diferente e o briefing partia-se em dezenas de cartões. A região
        # mostra a base mínima (a conservadora) — ver _dedupe_base_reasons.
        return tuple(sorted(_BASE_REASON_RE.sub(r"\1BASE #ft", r) for r in res[-1]))

    grouped_cells = defaultdict(list)   # (decisão, assinatura) -> células
    group_results = defaultdict(list)   # (decisão, assinatura) -> resultados
    group_notes   = defaultdict(set)    # (decisão, assinatura) -> anotações
    for (cell, res), notas in zip(cell_results, cell_notes):
        key = (res[0], _cause_signature(res), notas)
        grouped_cells[key].append(cell)
        group_results[key].append(res)
        group_notes[key].update(notas)

    # 5. Dentro de cada grupo, separar por componente conexo — duas bolsas
    # geograficamente distintas com as mesmas causas continuam a ser
    # regiões independentes.
    regions = []
    for grupo_id, (key, cells) in enumerate(grouped_cells.items()):
        dec_level = key[0]
        resultados = group_results[key]
        merged = unary_union(cells)
        components = list(merged.geoms) if isinstance(merged, MultiPolygon) else [merged]

        for comp in components:
            if comp.is_empty or comp.area <= 1e-9:
                continue
            # Valores agregados SÓ com as células desta bolsa. Até à 1.2
            # eram agregados no grupo inteiro: duas bolsas separadas com as
            # mesmas causas (ex.: base 200 ft a norte, 100 ft a sul)
            # mostravam ambas a base mais baixa.
            meus = [res for cell, res in zip(cells, resultados)
                    if comp.intersection(cell).area > 0.5 * cell.area]
            regions.append(dict(
                polygon=comp,
                label=label_region(comp),
                decision=dec_level,
                notas=sorted(group_notes[key]),
                _grupo=grupo_id,
                **_aggregate_results(meus),
            ))

    # 6. Fundir fragmentos residuais.
    #
    # A partição em células atómicas pode gerar slivers — fatias muito
    # finas nas fronteiras entre fenómenos, sem significado operacional.
    # São absorvidos pela região vizinha compatível de maior área, para
    # não poluírem o briefing com cartões de 0,3% da FIR.
    regions = _merge_slivers(regions)
    regions = _consolidate_groups(regions)

    # Ordenar da pior decisão para a melhor e, dentro da mesma decisão,
    # da maior área para a menor (as zonas mais relevantes primeiro)
    _order = {"NO-GO": 0, "MARGINAL": 1, GO_COND: 2, "GO": 3}
    regions.sort(key=lambda r: (_order.get(r["decision"], 4), -r["polygon"].area))
    return regions


_MAX_REGIOES = 8

def _consolidate_groups(regions, max_regioes=_MAX_REGIOES):
    """
    Se o briefing tiver demasiadas regiões, juntar as bolsas separadas que
    têm exactamente a mesma decisão e as mesmas causas numa só região
    (multipolígono). Não se perde informação — os valores já eram
    agregados por grupo — e evita-se um briefing com 30 cartões quando
    bases AMSL sobre relevo variado dão um padrão em xadrez.
    """
    if len(regions) > max_regioes:
        por_grupo = defaultdict(list)
        for r in regions:
            por_grupo[r.get("_grupo")].append(r)
        juntas = []
        for membros in por_grupo.values():
            base = dict(membros[0])
            if len(membros) > 1:
                for m in membros[1:]:
                    _absorb_values(base, m)
                poly = unary_union([m["polygon"] for m in membros])
                base["polygon"], base["label"] = poly, label_region(poly)
            juntas.append(base)
        regions = juntas
    for r in regions:
        r.pop("_grupo", None)
    return regions


# Distância máxima a que uma bolsa residual se junta à região irmã (2.0)
_BOLSA_MAX_KM = 25.0

def _merge_slivers(regions, min_area_frac=0.015):
    """
    Absorve regiões residuais (< 1,5% da FIR) na vizinha compatível.

    A prioridade é uma região da MESMA decisão e com as MESMAS causas, para
    não misturar motivos. Se não houver, funde-se com a vizinha da mesma
    decisão de maior área — a decisão nunca muda, pelo que não há risco de
    um NO-GO desaparecer. Uma região pequena que seja a única com aquela
    decisão é sempre preservada.
    """
    if len(regions) <= 1:
        return regions

    limite = min_area_frac * FIR_POLYGON.area
    grandes = [r for r in regions if r["polygon"].area >= limite]
    pequenas = [r for r in regions if r["polygon"].area < limite]
    if not pequenas or not grandes:
        return regions

    def _assinatura(r):
        return (r["decision"], r["vis"], r["base"], tuple(r["ts"]),
                tuple(r["turb"]), tuple(r["ice"]),
                tuple(r["mt_obsc"]), tuple(r["va"]))

    def _motivos(r):
        # 4.7.3: um motivo parcial conta como o próprio motivo (a escolha da
        # vizinha fica igual à da 4.7.2; só muda o texto)
        return {_BASE_REASON_RE.sub(r"\1BASE #ft", _sem_parcial(m)) for m in r.get("reasons", [])}

    def _bolsa_irma(a, b):
        # Mesmo grupo de compute_dynamic_regions (mesma decisão, mesmos
        # motivos e mesmas anotações) e a menos de _BOLSA_MAX_KM: é a mesma
        # zona, partida só por uma reentrância da fronteira ou uma faixa
        # estreita de outra decisão.
        return (a.get("_grupo") is not None and a.get("_grupo") == b.get("_grupo")
                and a["polygon"].distance(b["polygon"]) * 111.0 <= _BOLSA_MAX_KM)

    orfas = []
    for peq in pequenas:
        # 0ª escolha (2.0): uma bolsa irmã — as mesmas causas e notas, a
        # poucos km. Junta-se mesmo sem ser contígua (fica um multipolígono,
        # como em _consolidate_groups): não se perde área nem se misturam
        # motivos. Antes, uma bolsa GO de 45 km² em Castro Laboreiro,
        # isolada pela fronteira e pela zona NO-GO a oeste de 8°10'W,
        # aparecia como cartão próprio (GAMET real 160300/160900). Bolsas
        # longe da irmã (ex.: faixa a norte de 42°N separada do resto por
        # uma banda NO-GO) continuam a ser preservadas, como desde a v28.
        candidatos = [g for g in grandes if _bolsa_irma(g, peq)]
        # 1ª escolha: mesma decisão e mesmas causas
        if not candidatos:
            candidatos = [g for g in grandes if _assinatura(g) == _assinatura(peq)]
        # 2ª escolha: mesma decisão e motivos que JÁ incluem os da região
        # pequena. Até à 3.1 bastava a mesma decisão, e os motivos da fatia
        # (ex.: TS numa faixa a sul) passavam para toda a região vizinha —
        # Alqueidão aparecia com "TS ISOL/EMBD" de uma zona a 100 km.
        # Sem vizinha assim, a região pequena fica como cartão próprio.
        if not candidatos:
            candidatos = [g for g in grandes if g["decision"] == peq["decision"]
                          and _motivos(peq) <= _motivos(g)]
        if not candidatos:
            orfas.append(peq)   # única com esta decisão — preservar
            continue

        # Preferir uma que toque a região pequena; senão, a mais próxima
        tocam = [c for c in candidatos if c["polygon"].intersects(peq["polygon"])]
        alvo = (max(tocam, key=lambda c: c["polygon"].area) if tocam
                else min(candidatos, key=lambda c: c["polygon"].distance(peq["polygon"])))

        fundido = unary_union([alvo["polygon"], peq["polygon"]])
        if isinstance(fundido, MultiPolygon) and not _bolsa_irma(alvo, peq):
            # Não são contíguos — fundir perderia área da FIR. Preservar o
            # fragmento como região autónoma; é preferível um cartão extra
            # a um buraco no mapa.
            orfas.append(peq)
            continue
        alvo["polygon"] = fundido
        alvo["label"] = label_region(fundido)
        _absorb_values(alvo, peq)

    return grandes + orfas


_CAB_BOLETIM_RE = re.compile(
    r"LPPC\s+(SIGMET|AIRMET)\s+(\S+)\s+VALID\s+(\d{2})(\d{2})(\d{2})/(\d{2})(\d{2})(\d{2})")
_CNL_RE = re.compile(r"\bCNL\s+(SIGMET|AIRMET)\s+([^\s=]+)(?:\s+(\d{6}/\d{6}))?")


def _periodo_boletim(b, ref):
    """(tipo, id, 'ddhhmm/ddhhmm', ini, fim) de um boletim, ou None."""
    cab = _CAB_BOLETIM_RE.match(b or "")
    if not cab:
        return None
    d1, h1, m1, d2, h2, m2 = (int(cab.group(i)) for i in range(3, 9))
    ini = _build_utc_date(d1, h1, m1, ref)
    fim = _build_utc_date(d2, h2, m2, ini) if ini else None
    if fim is not None and ini is not None and fim <= ini:
        fim = fim + timedelta(days=1)
    val = f"{cab.group(3)}{cab.group(4)}{cab.group(5)}/{cab.group(6)}{cab.group(7)}{cab.group(8)}"
    return cab.group(1), cab.group(2), val, ini, fim


def _boletins_cancelados(bulletins, ref):
    """
    Índices dos boletins cancelados por um "CNL SIGMET <id> <validade>". O
    cancelamento tem de bater no boletim CONCRETO: mesmo tipo, mesmo id e a
    mesma validade (a numeração recomeça todos os dias — um "CNL SIGMET T02"
    de ontem não cancela o T02 de hoje). Um CNL sem validade só cancela o
    boletim com esse id em vigor no início do próprio CNL.
    """
    info = [_periodo_boletim(b, ref) for b in bulletins]
    cancelados = set()
    for b, pc in zip(bulletins, info):
        for m in _CNL_RE.finditer(b or ""):
            tipo, num, val = m.group(1), m.group(2), m.group(3)
            for j, pj in enumerate(info):
                if not pj or pj[0] != tipo or pj[1] != num or re.search(r"\bCNL\b", bulletins[j]):
                    continue
                if val:
                    if pj[2] == val:
                        cancelados.add(j)
                elif pc and pc[3] and pj[3] and pj[4] and pj[3] <= pc[3] < pj[4]:
                    cancelados.add(j)
    return cancelados


def active_bulletins(bulletins, now=None):
    """
    A partir dos SIGMET/AIRMET LPPC lidos da página do IPMA, devolve
    (sigmets_activos, airmets_activos): os que estão dentro da validade e
    não foram cancelados (_boletins_cancelados). Os próprios boletins de
    cancelamento nunca contam como activos.

    Na dúvida (validade ilegível), o boletim conta como activo — é a
    leitura conservadora.
    """
    now = now or datetime.now(timezone.utc)
    cancelados = _boletins_cancelados(bulletins, now)
    sigmets, airmets = [], []
    for i, b in enumerate(bulletins):
        p = _periodo_boletim(b, now)
        if not p or re.search(r"\bCNL\s+(SIGMET|AIRMET)\b", b) or i in cancelados:
            continue
        tipo, _, _, ini, fim = p
        activo = (ini is None or fim is None) or (ini <= now < fim)
        if activo:
            (sigmets if tipo == "SIGMET" else airmets).append(b)
    return sigmets, airmets


# -------------------------------------------------
# ARQUIVO — GAMETs e SIGMETs recolhidos (ramo "dados" do repositório)
# -------------------------------------------------
# O índice (dados/indice.json) é gerado pelo scripts/recolher_gamet.py a
# cada recolha. Cada entrada traz o ficheiro, a hora de recolha e a validade
# (início/fim em UTC). As funções abaixo são puras — a rede fica de fora —
# para poderem ser testadas sem ligação.

def _iso_utc(txt):
    try:
        return datetime.strptime(txt, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return None


def ultimo_gamet_valido(indice, agora=None):
    """
    Entrada do índice do GAMET arquivado que está em vigor em `agora`, ou
    None. Havendo vários (GAMET + AMD/COR), fica o de início mais recente e,
    dentro desse, o recolhido por último — uma emenda é sempre recolhida
    depois do original que corrige.
    """
    agora = agora or datetime.now(timezone.utc)
    validos = []
    for e in (indice or {}).get("gamets", []):
        ini, fim = _iso_utc(e.get("inicio")), _iso_utc(e.get("fim"))
        if ini and fim and ini <= agora < fim:
            validos.append((ini, e.get("recolhido", ""), e))
    if not validos:
        return None
    return max(validos, key=lambda t: (t[0], t[1]))[2]


def boletins_do_periodo(indice, inicio, fim):
    """
    SIGMET e AIRMET arquivados cuja validade se sobrepõe a [inicio, fim).
    Devolve (sigmets, airmets) — textos. Os boletins de cancelamento não
    contam, mas um SIGMET cancelado a meio conta na mesma: esteve em vigor
    durante parte do período, que é o que interessa para rever um GAMET
    antigo (leitura conservadora). Validade ilegível também conta.
    """
    sigmets, airmets = [], []
    for e in (indice or {}).get("sigmets", []):
        txt = e.get("texto", "")
        cab = re.match(r"LPPC\s+(SIGMET|AIRMET)\b", txt)
        if not cab or re.search(r"\bCNL\s+(SIGMET|AIRMET)\b", txt):
            continue
        ini, fim_b = _iso_utc(e.get("inicio")), _iso_utc(e.get("fim"))
        sobrepoe = (ini is None or fim_b is None or inicio is None or fim is None
                    or (ini < fim and inicio < fim_b))
        if sobrepoe:
            (sigmets if cab.group(1) == "SIGMET" else airmets).append(txt)
    return sigmets, airmets


def boletins_arquivados(indice, agora=None, horas=24):
    """
    Textos dos SIGMET/AIRMET arquivados recolhidos nas últimas `horas`
    (incluindo os CNL), para passar a active_bulletins() — que trata a
    validade e os cancelamentos. O corte evita que um SIGMET de outro mês
    com o mesmo dia seja lido como sendo deste (o boletim só traz o dia);
    um SIGMET dura no máximo 6 h, por isso 24 h é folga larga.
    """
    agora = agora or datetime.now(timezone.utc)
    out = []
    for e in (indice or {}).get("sigmets", []):
        rec = _iso_utc(e.get("recolhido"))
        if e.get("texto") and (rec is None or agora - timedelta(hours=horas) <= rec <= agora + timedelta(hours=1)):
            out.append(e["texto"])
    return out


def gamet_de_recurso(fetch_indice, fetch_texto, agora=None):
    """
    Recurso para a janela em que o IPMA já retirou o GAMET anterior e ainda
    não publicou o novo (~45 min antes de cada emissão): o último GAMET
    arquivado que continua em vigor.

    fetch_indice() → (ok, indice|erro); fetch_texto(ficheiro) → (ok, texto|erro).
    Devolve (texto, entrada, boletins_arquivados) ou (None, motivo, []).
    O texto só é aceite se a validade lida do próprio GAMET também o der
    como em vigor — não se confia apenas no nome do ficheiro.
    """
    agora = agora or datetime.now(timezone.utc)
    ok, indice = fetch_indice()
    if not ok:
        return None, f"arquivo indisponível ({indice})", []
    entrada = ultimo_gamet_valido(indice, agora)
    if entrada is None:
        return None, "nenhum GAMET em vigor no arquivo", []
    ok, texto = fetch_texto(entrada["ficheiro"])
    if not ok:
        return None, f"não foi possível ler {entrada['ficheiro']} ({texto})", []
    texto = texto.strip()
    ini, fim = parse_validity(texto)[:2]
    if not (ini and fim and ini <= agora < fim):
        return None, "o GAMET arquivado já não está em vigor", []
    return texto, entrada, boletins_arquivados(indice, agora)


# -------------------------------------------------
# ÁREA DO SIGMET (3.0)
# -------------------------------------------------
# Um SIGMET completo (lido da página do IPMA ou do arquivo) traz a área:
# "WI N4150 W00745 - N3940 W00753 - …" (polígono), "WI 10NM OF N3845 W00930"
# (círculo), "N OF N4000", "BTN … AND …"… A app aplica NO-GO só nessa área,
# alargada por _SIGMET_MARGEM_NM e, se o SIGMET se desloca ("MOV E 15KT"),
# estendida na direcção do movimento durante toda a validade.
# Na dúvida — área que a app não percebe, "ENTIRE FIR", "LINE", "MOV" sem
# direcção/velocidade legível — fica NO-GO em toda a área (o erro optimista
# é inaceitável). O campo "SIGMET APPLICABLE" do GAMET só traz o
# identificador: conta como toda a área, salvo se o SIGMET completo com esse
# identificador estiver disponível.

_SIGMET_MARGEM_NM = 10
_NM_GRAUS = 1 / 60                      # 1 NM ≈ 1' de latitude
# Coordenada OACI (Anexo 3): Nnn[nn]/Snn[nn] Wnnn[nn]/Ennn[nn]. Os minutos
# podem faltar (3.5, decisão do Duarte a 19-out-2026; SIGMET real U02 de
# 18-out-2026: "N3347 W018") e valem 00'. As fronteiras de palavra impedem
# ler parte de outro token ("W0070000", "N390 W00700" não são coordenadas).
_COORD_RE = re.compile(r"\b([NS])(\d{2})(\d{2})?\s*([EW])(\d{3})(\d{2})?\b")
_RUMO = {"N": 0, "NNE": 22.5, "NE": 45, "ENE": 67.5, "E": 90, "ESE": 112.5,
         "SE": 135, "SSE": 157.5, "S": 180, "SSW": 202.5, "SW": 225,
         "WSW": 247.5, "W": 270, "WNW": 292.5, "NW": 315, "NNW": 337.5}


def _coord(m):
    lat = int(m[1]) + int(m[2] or 0) / 60
    lon = int(m[4]) + int(m[5] or 0) / 60
    return (-lon if m[3] == "W" else lon, -lat if m[0] == "S" else lat)


def _buffer_nm(geom, nm):
    """
    Buffer de pelo menos `nm` milhas náuticas reais em toda a geometria. A
    longitude é corrigida pelo cos da latitude MAIS A NORTE da geometria (o
    menor cos), para que a margem nunca fique abaixo de `nm` em lado nenhum.
    """
    from shapely import affinity
    _, miny, _, maxy = geom.bounds
    k = math.cos(math.radians(max(abs(miny), abs(maxy)) + nm * _NM_GRAUS))
    g = affinity.scale(geom, xfact=k, yfact=1, origin=(0, 0))
    g = g.buffer(nm * _NM_GRAUS, quad_segs=32)
    return affinity.scale(g, xfact=1 / k, yfact=1, origin=(0, 0))


def sigmet_id(texto):
    m = re.match(r"\s*LPPC\s+(?:SIGMET|AIRMET)\s+(\S+)", texto or "")
    return m.group(1) if m else None


_FIM_AREA_RE = re.compile(r"\b(?:SFC|TOP|ABV|BLW|FL\d{3}|STNR|MOV|INTSF|WKN|NC|FCST|OBS|AT)\b")


def _area_wi(seg):
    """
    Área de UM troço "WI …" (polígono ou círculo). Devolve a geometria ou None
    se houver alguma coisa que não se perceba (cai para toda a área).
    """
    m = re.match(r"\s*(\d{1,3})\s*NM\s+OF\s+([NS]\d{2}(?:\d{2})?\s*[EW]\d{3}(?:\d{2})?)\s*$", seg)
    if m:
        c = _COORD_RE.search(m.group(2))
        return _buffer_nm(Point(_coord(c.groups())), int(m.group(1)))
    # Polígono: tudo o que não for coordenada ou separador é motivo para não
    # confiar na área (ex.: "N39 W07", "N390 W00700"). Coordenadas só com
    # graus ("N39 W007", "W018") são lidas desde a 3.5 — até à 3.4 davam
    # toda a área.
    if _COORD_RE.sub(" ", seg).replace("-", " ").strip():
        return None
    pts = list(dict.fromkeys(_coord(c) for c in _COORD_RE.findall(seg)))
    if len(pts) < 3:
        return None
    pol = Polygon(pts)
    if not pol.is_valid or pol.area == 0:
        # Vértices fora de ordem (polígono que se cruza): a envolvente convexa
        # cobre todos os pontos — nunca fica menor do que o publicado.
        pol = Polygon(pts).convex_hull
    return pol if pol.area > 0 else None


def _corpo_boletim(texto):
    """(texto normalizado numa linha, corpo depois de 'LISBOA FIR …')."""
    t = re.sub(r"\s+", " ", normalize(texto or ""))
    corpo = re.split(r"LISBOA FIR(?:/MAINLAND AREA)?", t, maxsplit=1)
    corpo = corpo[1] if len(corpo) > 1 else t
    return t, corpo


def area_sigmet(texto, ref=None):
    """
    Área de um SIGMET já recortada à área do GAMET, com margem e movimento.
    Devolve (polígono, descrição). Polígono None = toda a área (não percebida
    ou o próprio SIGMET diz que é toda a FIR). Polígono vazio = fora da área.
    """
    t, corpo = _corpo_boletim(texto)
    antigas = []
    geom, desc = _area_boletim(t, corpo, ref, antigas)
    if geom is None:
        return None, desc
    geom = _buffer_nm(geom, _SIGMET_MARGEM_NM)
    for g in antigas:
        # (7.7.1) Os arcos da margem são aproximados por segmentos: sem isto a
        # área nova podia perder uns metros (até ~10 m) da margem da 7.7.
        g = _buffer_nm(g, _SIGMET_MARGEM_NM)
        if not geom.covers(g):
            geom = unary_union([geom, g])
    geom = _clean_poly(FIR_POLYGON.intersection(geom))
    return geom, f"{desc} + {_SIGMET_MARGEM_NM} NM"


# ---- "X OF LINE …" (4.5, pedido do Duarte a 1-nov-2026) ----
# SIGMETs reais T01 de 31-out e de 1-nov-2026 (EMBD TS na parte oceânica da
# FIR, a sul de 35°N e a oeste de 14°W): "SW OF LINE N3508 W01641 - N35
# W01628 AND W OF LINE N35 W01628 - N3149 W01734". Até à 4.4 qualquer LINE
# dava toda a área: NO-GO em todo o continente durante 7 h, por trovoada a
# mais de 100 NM. Agora cada "D OF LINE p1 - p2 [- …]" (Anexo 3) é o
# semiplano do lado D da linha, prolongada pelos troços das pontas (a linha
# vai até à fronteira da FIR), e vários são intersectados (com ou sem AND,
# como os qualificadores do GAMET). Na dúvida, sempre para o lado maior:
#  · linha degenerada (todos os pontos iguais: "N3430 W01728 - N3430 W01728",
#    gralha real do T01 de 1-nov) → esse qualificador não restringe nada;
#  · direcção quase paralela a um troço (< 20°) → não restringe nada;
#  · nenhum qualificador que restrinja, intersecção vazia, ou texto de área
#    que sobra (WI, BTN, N OF N…, coordenadas soltas, LINE sem "D OF") →
#    toda a área, como até à 4.4.
# A geometria é feita em graus (como os polígonos WI) e recortada a uma caixa
# à volta da área do GAMET alargada _LINHA_CAIXA_GRAUS; o MOV só é aceite se
# a deslocação couber nessa folga (senão toda a área).
_DIR_LINHA = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0),
              "NE": (1, 1), "NW": (-1, 1), "SE": (1, -1), "SW": (-1, -1)}
_COORD_TXT = r"[NS]\d{2}(?:\d{2})?\s*[EW]\d{3}(?:\d{2})?"
_LINHA_RE = re.compile(
    rf"\b(NE|NW|SE|SW|N|S|E|W)\s+OF\s+LINE\s+((?:{_COORD_TXT}\s*-\s*)+{_COORD_TXT})(?![\dA-Z])")
_LINHA_PARALELA_GRAUS = 20
_LINHA_CAIXA_GRAUS = 10
# Deslocação máxima aceite: 360 NM = 6° de latitude, ≈ 8,3° de longitude a
# 43°N — cabe nos 10° de folga da caixa com a margem de 10 NM.
_LINHA_MOV_MAX_NM = 360


def _caixa_linhas():
    x0, y0, x1, y1 = FIR_POLYGON.bounds
    g = _LINHA_CAIXA_GRAUS
    return box(x0 - g, y0 - g, x1 + g, y1 + g)


def _semiplano_linha(direc, pts):
    """
    Semiplano do lado `direc` da linha `pts` (lon, lat), recortado à caixa.
    None = não restringe (linha degenerada ou direcção quase paralela).
    """
    pts = [p for i, p in enumerate(pts) if i == 0 or p != pts[i - 1]]
    if len(set(pts)) < 2:
        return None
    dx, dy = _DIR_LINHA[direc]
    lat_m = sum(p[1] for p in pts) / len(pts)
    k = math.cos(math.radians(lat_m))
    for a, b in zip(pts, pts[1:]):
        # Ângulo entre o troço e a direcção, em graus e em distâncias reais:
        # o mais pequeno dos dois tem de passar o limite.
        for kx in (1.0, k):
            sx, sy = (b[0] - a[0]) * kx, b[1] - a[1]
            ux, uy = dx * kx, dy
            ns, nu = math.hypot(sx, sy), math.hypot(ux, uy)
            if ns == 0:
                continue
            sen = abs(sx * uy - sy * ux) / (ns * nu)
            if sen < math.sin(math.radians(_LINHA_PARALELA_GRAUS)):
                return None
    grande = 100.0
    def _prolonga(p, q):            # de q para lá de p, na direcção q→p
        vx, vy = p[0] - q[0], p[1] - q[1]
        n = math.hypot(vx, vy)
        return (p[0] + vx / n * grande, p[1] + vy / n * grande)
    linha = [_prolonga(pts[0], pts[1])] + pts + [_prolonga(pts[-1], pts[-2])]
    n = math.hypot(dx, dy)
    vx, vy = dx / n * grande * 2, dy / n * grande * 2
    faixas = []
    for a, b in zip(linha, linha[1:]):
        q = Polygon([a, b, (b[0] + vx, b[1] + vy), (a[0] + vx, a[1] + vy)])
        if not q.is_valid:
            q = q.buffer(0)
        faixas.append(q)
    return _clean_poly(unary_union(faixas).intersection(_caixa_linhas()))


def _area_linhas(corpo):
    """
    Área de um boletim descrita só por "D OF LINE …". Devolve
    (geometria, descrição), ou (None, motivo) → toda a área.
    """
    # Mais de uma posição ("OBS AT 1400Z … FCST AT 1800Z …", Anexo 3): a
    # intersecção das linhas das duas posições perdia a prevista (revisor do
    # #32: 52 aeródromos em GO com a área prevista sobre o continente).
    if len(re.findall(r"\b(?:OBS|FCST)\b", corpo)) > 1:
        return None, "toda a área (mais de uma posição)"
    # 2.ª ronda do revisor: a 2.ª posição pode vir sem OBS/FCST na 1.ª ("W OF
    # LINE … STNR NC FCST AT 1800Z W OF LINE …", "AT 1400Z … AT 1800Z …").
    # As linhas têm de estar seguidas (só AND entre elas) e nenhuma marca de
    # posição (OBS, FCST, AT hhmmZ) pode aparecer depois da 1.ª.
    linhas = list(_LINHA_RE.finditer(corpo))
    for a, b in zip(linhas, linhas[1:]):
        if corpo[a.end():b.start()].strip() not in ("", "AND"):
            return None, "toda a área (mais de uma posição)"
    if linhas and re.search(r"\b(?:OBS|FCST)\b|\bAT\s+\d{4}Z\b", corpo[linhas[0].start():]):
        return None, "toda a área (mais de uma posição)"
    resto = _LINHA_RE.sub(" ", corpo)
    # Texto de área que sobra: não se sabe combiná-lo com as linhas.
    if re.search(r"\b(?:LINE|WI|BTN|OF|PART|ALONG)\b|\b[NS]\d{2,4}\b|\b[EW]\d{3,5}\b", resto):
        return None, "toda a área (área ilegível)"
    geom, n_lidas, n_ignoradas = _caixa_linhas(), 0, 0
    for m in _LINHA_RE.finditer(corpo):
        pts = [_coord(c) for c in _COORD_RE.findall(m.group(2))]
        sp = _semiplano_linha(m.group(1), pts)
        if sp is None:
            n_ignoradas += 1
            continue
        geom = geom.intersection(sp)
        n_lidas += 1
    if n_lidas == 0:
        return None, "toda a área (linha ilegível)"
    geom = _clean_poly(geom)
    if geom.is_empty:
        return None, "toda a área (linhas sem área comum)"
    desc = "semiplano" if n_lidas == 1 else f"{n_lidas} semiplanos"
    if n_ignoradas:
        desc += f" ({n_ignoradas} linha{'s' if n_ignoradas > 1 else ''} ilegíve{'is' if n_ignoradas > 1 else 'l'} ignorada{'s' if n_ignoradas > 1 else ''})"
    return geom, desc


# Semiplano dos qualificadores de um boletim (4.5.1): fica só a parte a menos
# de 1° da área do GAMET (> 10 NM em latitude e em longitude até 60°N).
_QUAL_PERTO_GRAUS = 1


def _cos_deslocacao_wi(geom, dlat):
    """
    (7.7.1) Cossenos com que se desloca em longitude uma área "WI" que anda
    `dlat` graus em latitude: os dos dois extremos de latitude por onde ela
    passa (antes e depois de se mover). A envolvente das deslocações cobre
    qualquer latitude intermédia. Até à 7.7 usava-se só o da latitude mais a
    norte da área antes de se mover (o primeiro, que fica: a área nunca é menor
    do que a da 7.7): num MOV na diagonal a área ia parar longe ou perto demais
    e a margem de 10 NM ficava curta de um lado — 3,9 NM a menos no SIGMET real
    U02 211100/211500 de 21-dez-2026 (MOV SE 40KT).
    """
    _, y0, _, y1 = geom.bounds
    lats = [abs(y) for y in (y0, y1, y0 + dlat, y1 + dlat)]
    # 89°: só para uma deslocação absurda ("MOV N 999KT") não passar do pólo
    return [math.cos(math.radians(lat))
            for lat in (max(abs(y0), abs(y1)), min(lats), min(max(lats), 89))]


def _area_boletim(t, corpo, ref=None, antigas=None):
    """
    Área de um SIGMET/AIRMET, SEM margem e sem recorte à FIR: WI polígono ou
    círculo, "D OF LINE …" (4.5), ou os qualificadores do GAMET, estendida
    pelo MOV. Devolve (geometria, descrição) ou (None, "toda a área (…)") se
    não se perceber. Partilhada por area_sigmet (3.0) e ler_airmet (4.0).
    `antigas` (lista, 7.7.1) recebe a área que a 7.7 dava a um "WI" com MOV,
    contida na nova.
    """
    if re.search(r"\bENTIRE FIR\b", corpo):
        return None, "toda a área"
    por_linhas = bool(re.search(r"\bLINE\b", corpo))
    if por_linhas and (re.search(r"\bWI\b", corpo) or not _LINHA_RE.search(corpo)):
        return None, "toda a área"

    wis = [m.end() for m in re.finditer(r"\bWI\b", corpo)]
    qualificadores, geom45 = False, None
    if por_linhas:
        geom, desc = _area_linhas(corpo)
        if geom is None:
            return None, desc
    elif wis:
        # Todas as áreas "WI" (a observada e, com "FCST AT hhmmZ WI …", a
        # prevista): a envolvente de todas cobre também o caminho entre elas.
        partes = []
        for i, ini in enumerate(wis):
            fim_seg = wis[i + 1] - 2 if i + 1 < len(wis) else len(corpo)
            seg = corpo[ini:fim_seg]
            seg = _FIM_AREA_RE.split(seg)[0]
            g = _area_wi(seg)
            if g is None:
                return None, "toda a área (área ilegível)"
            partes.append(g)
        geom = unary_union(partes)
        if len(partes) > 1:
            geom = geom.convex_hull
        desc = "círculo" if "NM OF" in corpo and len(partes) == 1 else "polígono"
        if len(partes) > 1:
            desc = "área observada + prevista"
    else:
        # 4.5.1: o fenómeno ocupa o semiplano em toda a FIR LPPC, não só na
        # área do GAMET. Lê-se numa caixa à volta da área do GAMET (como as
        # linhas), para a margem do SIGMET e o MOV partirem dele — até à 4.5
        # partiam da parte recortada à área do GAMET e perdiam-se pontos a
        # menos de 10 NM do semiplano (degrau a N3800, costa a W01000;
        # revisor do PR #33). geom45 é a leitura da 4.5, que se junta no fim.
        # 4.6: coordenadas só com graus ("S OF N33" = 33°00', Anexo 3); geom45
        # é então a leitura da 4.5 da mesma linha com os minutos "00" escritos
        # (= extract_polygon com graus e o recorte antigo à FIR).
        geom = extract_polygon(corpo, base=_caixa_linhas(), graus=True)
        if geom is None:
            # BTN com os dois limites iguais (4.5.2): área ilegível
            return None, ("toda a área (área ilegível)" if _btn_degenerado(corpo, graus=True)
                          else "toda a área")
        geom45 = extract_polygon(corpo, graus=True)
        qualificadores = True
        desc = "área"

    # Movimento: estende a área na direcção indicada durante toda a validade
    if re.search(r"\bMOV\b", corpo):
        mv = re.search(r"\bMOV\s+([NSEW]{1,3})\s+(\d{1,3})\s*KT\b", corpo)
        val = re.search(r"VALID\s+(\d{2})(\d{2})(\d{2})/(\d{2})(\d{2})(\d{2})", t)
        if not mv or mv.group(1) not in _RUMO or not val:
            return None, "toda a área (movimento ilegível)"
        ref = ref or datetime.now(timezone.utc)
        g = [int(x) for x in val.groups()]
        ini = _build_utc_date(g[0], g[1], g[2], ref)
        fim = _build_utc_date(g[3], g[4], g[5], ini) if ini else None
        if not ini or not fim:
            return None, "toda a área (validade ilegível)"
        if fim <= ini:
            fim += timedelta(days=1)
        # A posição dada pode ser de uma observação ANTERIOR ao início da
        # validade ("OBS AT 1300Z" com VALID 1400/1800): o movimento conta a
        # partir da mais cedo das duas. Hora ilegível → toda a área.
        inicio_mov = ini
        for m_at in re.finditer(r"\b(?:OBS|FCST)\s+AT\b", corpo):
            hm = re.match(r"\s+(\d{2})(\d{2})Z\b", corpo[m_at.end():])
            if not hm or int(hm.group(1)) > 23 or int(hm.group(2)) > 59:
                return None, "toda a área (hora da observação ilegível)"
            h = ini.replace(hour=int(hm.group(1)), minute=int(hm.group(2)))
            if h > ini + timedelta(hours=12):
                h -= timedelta(days=1)
            elif h < ini - timedelta(hours=12):
                h += timedelta(days=1)
            inicio_mov = min(inicio_mov, h)
        from shapely import affinity
        dist_nm = int(mv.group(2)) * (fim - inicio_mov).total_seconds() / 3600
        if (por_linhas or qualificadores) and dist_nm > _LINHA_MOV_MAX_NM:
            # O semiplano foi recortado à caixa: uma deslocação maior do que a
            # folga podia trazer para a FIR área que ficou fora da caixa.
            return None, "toda a área (deslocação grande demais)"
        dist = dist_nm * _NM_GRAUS
        rumo = math.radians(_RUMO[mv.group(1)])
        if por_linhas or qualificadores:
            # O semiplano está recortado à caixa: os seus limites (até ~52°N)
            # não dizem a latitude onde a deslocação importa. Desloca-se com o
            # cos de cada extremo da área do GAMET (com folga) e fica a
            # envolvente: cobre qualquer latitude intermédia (revisor do #32:
            # com o k da caixa, um MOV na diagonal encurtava a margem).
            _, fy0, _, fy1 = FIR_POLYGON.bounds
            ks = [math.cos(math.radians(fy0 - 1)), math.cos(math.radians(fy1 + 1))]
        else:
            ks = _cos_deslocacao_wi(geom, dist * math.cos(rumo))
        movidos = [affinity.translate(geom, xoff=dist * math.sin(rumo) / k,
                                      yoff=dist * math.cos(rumo)) for k in ks]
        if antigas is not None and not (por_linhas or qualificadores):
            antigas.append(unary_union([geom, movidos[0]]).convex_hull)
        geom = unary_union([geom] + movidos).convex_hull
        if geom45 is not None and not geom45.is_empty:
            # A deslocação da 4.5 (área recortada, cos do seu extremo norte)
            k45 = math.cos(math.radians(max(abs(geom45.bounds[1]), abs(geom45.bounds[3]))))
            geom45 = unary_union([geom45, affinity.translate(
                geom45, xoff=dist * math.sin(rumo) / k45,
                yoff=dist * math.cos(rumo))]).convex_hull
        desc += f", deslocação {mv.group(1)} {mv.group(2)} kt"
    if qualificadores:
        # Só interessa o semiplano junto à área do GAMET: fora de 1° dela não
        # chega a 10 NM (e o cos da margem não desce por causa da caixa). A
        # leitura da 4.5 junta-se sempre: nunca menos área do que até à 4.5.
        x0, y0, x1, y1 = FIR_POLYGON.bounds
        g = _QUAL_PERTO_GRAUS
        geom = _clean_poly(geom.intersection(box(x0 - g, y0 - g, x1 + g, y1 + g)))
        if geom45 is not None and not geom45.is_empty:
            geom = _clean_poly(unary_union([geom, geom45]))
    return geom, desc


_LIGACAO_SIGMET = {"AND", "SIGMET", "SIGMETS", "LPPC", "NR", "NO", "Nº"}


def ids_sigmet_aplicavel(sigmet_text):
    """
    Identificadores no campo "SIGMET APPLICABLE" do GAMET. Devolve a lista,
    ou None se houver alguma palavra que não se perceba (→ toda a área).
    """
    ids = []
    for tok in re.split(r"[\s,;/]+", (sigmet_text or "").upper()):
        tok = tok.strip(".:=()")
        if not tok or tok in _LIGACAO_SIGMET:
            continue
        if re.fullmatch(r"[A-Z]{0,2}\d{1,3}", tok):
            ids.append(tok)
        else:
            return None
    return ids


def _fim_sigmet(texto, ref):
    """Fim da validade de um boletim (ou None se ilegível)."""
    m = re.search(r"VALID\s+(\d{2})(\d{2})(\d{2})/(\d{2})(\d{2})(\d{2})", texto or "")
    if not m:
        return None
    g = [int(x) for x in m.groups()]
    ini = _build_utc_date(g[0], g[1], g[2], ref)
    fim = _build_utc_date(g[3], g[4], g[5], ini) if ini else None
    if ini and fim and fim <= ini:
        fim += timedelta(days=1)
    return fim


def sigmets_terminados(conhecidos, ref, periodo_gamet=(None, None)):
    """
    {identificador: motivo} dos SIGMETs que se PROVA que já não estão em
    vigor em `ref`. Só contam os boletins com esse id cuja validade se
    sobrepõe à do GAMET (a numeração recomeça todos os dias: o T02 de ontem
    não diz nada sobre o T02 de hoje). Um id só é dado como terminado se
    houver pelo menos um desses boletins e TODOS estiverem expirados ou
    cancelados — nenhum activo, futuro ou com validade ilegível. Sem
    validade do GAMET, nada é dado como terminado.
    """
    g_ini, g_fim = periodo_gamet
    if not conhecidos or not g_ini or not g_fim:
        return {}
    cancelados = _boletins_cancelados(conhecidos, ref)
    por_id = defaultdict(list)
    for i, b in enumerate(conhecidos):
        if re.search(r"\bCNL\b", b):
            continue
        p = _periodo_boletim(b, ref)
        if not p:
            # Cabeçalho ilegível mas com id de SIGMET: esse id fica por provar
            if re.match(r"\s*LPPC\s+SIGMET\b", b or "") and sigmet_id(b):
                por_id[sigmet_id(b)].append(None)
            continue
        if p[0] != "SIGMET":
            continue
        _, sid, _, ini, fim = p
        if ini is None or fim is None:
            por_id[sid].append(None)            # ilegível → não se prova nada
            continue
        # A numeração recomeça às 00 UTC: o id referido pelo GAMET é o da
        # numeração do dia em que o GAMET começa. Um boletim de outro dia UTC
        # é outro SIGMET e nunca serve de prova. É ignorado se não se sobrepõe
        # ao GAMET ou se já terminou (4.8.1; até à 4.8 bloqueava sempre a prova
        # do do próprio dia). Se se sobrepõe e está activo ou futuro, o GAMET
        # pode estar a referi-lo (AMD emitido depois das 00Z a referir o T01
        # de ontem ainda em vigor; revisor do #46): o id fica por provar. Se
        # não houver nenhum do dia, o id também fica por provar — excepto se o
        # de outro dia estava em vigor no início do GAMET (6.0.2, abaixo; até
        # à 6.0.1 o AMD 180030 a referir o T02 172045/180045 do dia 17 dava
        # toda a área).
        if ini.date() != g_ini.date():
            # (6.0.2, pedido do Duarte a 21-nov-2026) Um boletim de outro dia
            # UTC que estava em vigor no início da validade do GAMET é o que o
            # GAMET pode estar a referir (GAMET real 210300/210900 de 21-nov:
            # "SIGMET APPLICABLE:U02", com o U02 202355/210355 de 20-nov em
            # vigor às 03Z e nenhum U02 de 21-nov). Esse serve de prova como um
            # do próprio dia: expirado ou cancelado → terminado; activo → por
            # provar. Os outros boletins de outro dia ficam como na 4.8.1.
            if ini <= g_ini < fim:
                if i in cancelados:
                    por_id[sid].append("cancelado")
                elif fim <= ref:
                    por_id[sid].append(f"expirou às {fim:%H%MZ}")
                else:
                    por_id[sid].append(None)
            elif (ini < g_fim and g_ini < fim and i not in cancelados
                    and fim > ref):
                por_id[sid].append(None)
            continue
        if ini < g_fim and g_ini < fim:
            if i in cancelados:
                por_id[sid].append("cancelado")
            elif fim <= ref:
                por_id[sid].append(f"expirou às {fim:%H%MZ}")
            else:
                por_id[sid].append(None)        # activo ou futuro
    return {sid: ests[-1] for sid, ests in por_id.items()
            if ests and all(e is not None for e in ests)}


# (6.0, decisão do Duarte a 19-nov-2026) O VFR não se faz acima do FL195
# (SERA.5005(d)(2), salvo reserva de espaço ou autorização do ATS até ao
# FL285). Um SIGMET de turbulência, gelo ou onda de montanha severos com o
# limite inferior ESCRITO acima do FL195 (SIGMET real U02 de 19-nov-2026:
# "SEV TURB FCST … FL220/430") não toca num voo VFR: entra como informativo
# (bloco "SIGMET_ALTO"), não como NO-GO. Continuam NO-GO: limite inferior na
# superfície ou até ao FL195, só o topo (TOP FL340), níveis por ler, TS, VA,
# TC, DS/SS, RDOACT e o SIGMET só referido no GAMET.
_SIGMET_VFR_MAX_FL = 195
_SIGMET_ALTO_NOTA = "(acima dos níveis VFR)"
_SIGMET_ALTO_FEN = ("SEV TURB", "SEV ICE", "SEV MTW")


def nivel_inferior_sigmet(texto):
    """(6.0) Limite inferior de um SIGMET, em centenas de pés (FL), a partir
    dos níveis escritos: `FL220/430` e `FL220/FL430` → 220, `ABV FL250` → 250;
    `SFC/…`, `BLW FL…`, `TOP [ABV|BLW] FL…` (sem limite inferior) e níveis em
    pés (`SFC/3000FT`, `3000/8000FT`) → 0. Com vários níveis, o mais baixo.
    Sem nenhum nível legível → None (na dúvida, o SIGMET conta)."""
    t = re.sub(r"\s+", " ", (texto or "").upper())
    inferiores = []
    if re.search(r"\bTOP\s+(?:ABV\s+|BLW\s+)?FL\d{2,3}\b", t):
        inferiores.append(0)
    t = re.sub(r"\bTOP\s+(?:ABV\s+|BLW\s+)?FL\d{2,3}\b", " ", t)
    if re.search(r"\bSFC/", t) or re.search(r"\bBLW\s+FL\d{2,3}\b", t):
        inferiores.append(0)
    if re.search(r"\b\d{3,5}(?:/\d{3,5})?FT\b", t):
        inferiores.append(0)
    for m in re.finditer(r"\bFL(\d{2,3})/(?:FL)?(\d{2,3})\b", t):
        inferiores.append(min(int(m.group(1)), int(m.group(2))))   # FL200/150 → 150
    for m in re.finditer(r"\bABV\s+FL(\d{2,3})\b", t):
        inferiores.append(int(m.group(1)))
    return min(inferiores) if inferiores else None


_NIVEL_ALTO_RE = re.compile(r"\bFL\d{3}/(?:FL)?\d{3}\b|\bABV\s+FL\d{3}\b")
# Qualquer outro nível que sobre depois de tirar os do _NIVEL_ALTO_RE (agente
# `parser`: "FL250/350 AND … FL150", "3000M/FL250", "SFC-FL100", "8000 FT",
# "OBS … FL220/430 FCST … FL180") → o SIGMET continua a contar.
_NIVEL_OUTRO_RE = re.compile(r"\bFL\s*\d|\d\s*FT\b|\b\d{3,5}M\b|\b(?:SFC|GND|TOP|BLW|ABV)\b")
# Outro fenómeno no mesmo texto → continua a contar (TS, CB, VA, TC, DS, SS,
# RDOACT, GR, FZRA, SQL/EMBD/OBSC/FRQ).
_OUTRO_FEN_RE = re.compile(r"\bTS\w*|\b(?:CB|VA|TC|DS|SS|RDOACT|GR|FZRA|SQL|EMBD|OBSC|FRQ)\b")


def nivel_inferior_estrito(texto):
    """(6.0) Limite inferior só quando TODOS os níveis do texto são da forma
    `FLaaa/bbb` ou `ABV FLaaa`; se sobra qualquer outro nível (lido ou não) →
    None. É a leitura usada para deixar um SIGMET de contar."""
    t = re.sub(r"\s+", " ", (texto or "").upper())
    if not _NIVEL_ALTO_RE.search(t) or _NIVEL_OUTRO_RE.search(_NIVEL_ALTO_RE.sub(" ", t)):
        return None
    return nivel_inferior_sigmet(t)


# (6.0, revisor do PR #58) Lista branca: o SIGMET só sai da decisão se, tirado
# o cabeçalho e as partes conhecidas, não sobrar mais nada — um fenómeno SEV
# TURB/ICE/MTW (uma só vez), OBS/FCST [AT hhmmZ], a área (coordenadas, WI, OF,
# BTN, LINE, nnNM, ENTIRE FIR, cardinais, AND, -), UM só grupo de níveis
# (FLaaa/bbb ou ABV FLaaa), MOV dir nnKT|KMH ou STNR, INTSF/WKN/NC e "=".
# Qualquer outra coisa ("OCNL TSRA", "040/060", "1500 M", "F050/150", um
# segundo fenómeno…) → continua a contar.
# Cabeçalho: até ao "FIR" que vem a seguir a "VALID ddhhmm/ddhhmm", sem
# atravessar "ENTIRE" (revisor do PR #58, 2.ª revisão: com "FIR/UIR" ou sem
# FIR no cabeçalho, cortar até ao 1.º "FIR " apagava um "EMBD TS" antes de
# "ENTIRE FIR").
# 3.ª revisão: só se corta um cabeçalho com a forma exacta dos boletins do IPMA,
# ancorado no início ("LPPC SIGMET U02 VALID 191700/192100 LPPT- LPPC LISBOA
# FIR "); com outra forma não se corta nada e o corpo não começa por "SEV" →
# o SIGMET conta.
# 4.ª revisão: fixo ao do IPMA — o nome da FIR e o identificador não podem
# esconder um nível ou um fenómeno ("LPPC SFC FIR", "SIGMET SFC/FL100").
_SIGMET_CAB_RE = re.compile(r"^LPPC SIGMET [A-Z]\d{1,2} VALID \d{6}/\d{6} LPPT- LPPC LISBOA FIR ")
_SIGMET_ALTO_FEN_RE = re.compile(r"\bSEV\s+(?:TURB|ICE|MTW)\b")
_SIGMET_LISTA_BRANCA = [
    re.compile(r"\b(?:OBS|FCST)(?:\s+AT\s+\d{4}Z)?\b"),
    re.compile(r"\bMOV\s+(?:N|NNE|NE|ENE|E|ESE|SE|SSE|S|SSW|SW|WSW|W|WNW|NW|NNW)\s+\d{1,3}\s*(?:KT|KMH)\b"),
    re.compile(r"\b(?:STNR|INTSF|WKN|NC)\b"),
    re.compile(r"\bENTIRE\s+FIR\b"),
    re.compile(r"\b\d{1,3}\s*NM\b"),
    re.compile(r"\b[NS]\d{2}(?:\d{2})?\b|\b[EW]\d{3}(?:\d{2})?\b"),
    re.compile(r"\b(?:WI|OF|BTN|LINE|AND|N|S|E|W|NE|NW|SE|SW)\b"),
    re.compile(r"[-=,]"),
]


def sigmet_acima_vfr(texto):
    """(6.0) Limite inferior (FL) se o SIGMET é SÓ de TURB/ICE/MTW severos, com
    um só grupo de níveis `FLaaa/bbb` ou `ABV FLaaa` acima do FL195, e nada
    mais no texto além do que está na lista branca. Senão None: na dúvida, o
    SIGMET conta."""
    ni = nivel_sigmet_lista_branca(texto)
    return ni if ni is not None and ni > _SIGMET_VFR_MAX_FL else None


def sigmet_condicional(texto):
    """(7.0) Limite inferior (FL) se o SIGMET passa a mesma lista branca da 6.0
    com o limite inferior entre o FL100 e o FL195: GO condicional abaixo de
    (limite − 1000 ft) na sua área. Senão None."""
    ni = nivel_sigmet_lista_branca(texto)
    return ni if ni is not None and _COND_MIN_FL <= ni <= _SIGMET_VFR_MAX_FL else None


def nivel_sigmet_lista_branca(texto):
    """(6.0/7.0) Limite inferior (FL) de um SIGMET SÓ de TURB/ICE/MTW severos,
    com um só grupo de níveis `FLaaa/bbb` ou `ABV FLaaa` e nada mais no texto
    além do que está na lista branca; senão None."""
    t = re.sub(r"\s+", " ", (texto or "")).strip()
    # 2.ª protecção: outro fenómeno em QUALQUER parte do texto → conta.
    if _OUTRO_FEN_RE.search(t.upper()):
        return None
    corpo = _SIGMET_CAB_RE.sub("", t, count=1)
    if len(_SIGMET_ALTO_FEN_RE.findall(corpo)) != 1 or not re.match(r"SEV\s+(?:TURB|ICE|MTW)\b", corpo):
        return None
    niveis = _NIVEL_ALTO_RE.findall(corpo)
    if len(niveis) != 1:
        return None
    ni = nivel_inferior_sigmet(niveis[0])
    if ni is None:
        return None
    resto = _NIVEL_ALTO_RE.sub(" ", _SIGMET_ALTO_FEN_RE.sub(" ", corpo, count=1))
    for rx in _SIGMET_LISTA_BRANCA:
        resto = rx.sub(" ", resto)
    return ni if not resto.strip() else None


def blocos_sigmet(sigmets, has_sigmet, sigmet_text, ref=None, conhecidos=None,
                  periodo_gamet=(None, None)):
    """
    MetBlocks "SIGMET" para compute_dynamic_regions, e a descrição de cada um.
    sigmets: textos completos em vigor. has_sigmet/sigmet_text: o campo
    "SIGMET APPLICABLE" do GAMET.
    """
    blocos, descr = [], []
    disponiveis = {}
    for s in sigmets:
        sid = sigmet_id(s) or "?"
        disponiveis[sid] = s
        try:
            geom, d = area_sigmet(s, ref)
        except Exception:  # noqa: BLE001 — um SIGMET mal escrito nunca tira o briefing
            geom, d = None, "toda a área (SIGMET com formato inesperado)"
        fen = re.search(r"\b(EMBD TS|OBSC TS|FRQ TS|SQL TS|SEV TURB|SEV ICE|SEV MTW|HVY DS|HVY SS|VA|TC|RDOACT CLD)\b", s)
        rot = f"{sid}" + (f" ({fen.group(1)})" if fen else "")
        cond = sigmet_condicional(s)
        if cond is not None:
            # (7.0) Limite inferior entre o FL100 e o FL195: GO condicional
            # abaixo de (limite − 1000 ft) na sua área (+ margem e MOV).
            if geom is not None and geom.is_empty:
                descr.append(f"SIGMET {rot}: fora da área do GAMET")
                continue
            blocos.append(MetBlock("SIGMET_COND", geom if geom is not None else FIR_POLYGON,
                                   f"{rot} — {d if geom is not None else 'toda a área'}",
                                   "", f"FL{cond:03d}"))
            blocos[-1].texto = s
            descr.append(f"SIGMET {rot}: a partir do FL{cond:03d} — **GO condicional abaixo "
                         f"do FL{cond - _COND_MARGEM_FL:03d}** na sua área "
                         f"({d if geom is not None else 'toda a área'})")
            continue
        alto = sigmet_acima_vfr(s)
        if alto is not None:
            # (6.0) Todo acima do FL195: informativo, não NO-GO.
            if geom is not None and geom.is_empty:
                descr.append(f"SIGMET {rot}: fora da área do GAMET")
                continue
            blocos.append(MetBlock("SIGMET_ALTO", geom if geom is not None else FIR_POLYGON,
                                   f"{rot} — {d if geom is not None else 'toda a área'}"))
            blocos[-1].texto = s
            descr.append(f"SIGMET {rot}: acima dos níveis VFR (limite inferior FL{alto:03d}; "
                         f"o VFR não se faz acima do FL195, SERA.5005) — informativo, "
                         f"não entra na decisão")
            continue
        if geom is None:
            blocos.append(MetBlock("SIGMET", FIR_POLYGON, f"{rot} — toda a área"))
            blocos[-1].texto = s
            descr.append(f"SIGMET {rot}: {d}")
        elif geom.is_empty:
            descr.append(f"SIGMET {rot}: fora da área do GAMET")
        else:
            blocos.append(MetBlock("SIGMET", geom, f"{rot} — {d}"))
            blocos[-1].texto = s
            descr.append(f"SIGMET {rot}: NO-GO na sua área ({d})")
    if has_sigmet:
        ids = ids_sigmet_aplicavel(sigmet_text)
        # (3.2, decisão do Duarte) Um SIGMET referido no GAMET que já se
        # sabe terminado — expirou ou foi cancelado — deixa de contar. Se o
        # estado for desconhecido, continua a contar em toda a área.
        terminados = (sigmets_terminados(conhecidos, ref or datetime.now(timezone.utc),
                                         periodo_gamet) if ids else {})
        for i in dict.fromkeys(ids or []):
            if i not in disponiveis and i in terminados:
                descr.append(f"SIGMET {i} referido no GAMET já não está em vigor "
                             f"({terminados[i]}) — não conta para a decisão")
        if ids:
            ids = [i for i in ids if i in disponiveis or i not in terminados]
            if not ids:
                return blocos, descr
        if not ids or any(i not in disponiveis for i in ids):
            blocos.append(MetBlock("SIGMET", FIR_POLYGON,
                                   f"{sigmet_text[:40]} (GAMET, sem área) — toda a área"))
            descr.append("SIGMET referido no GAMET sem o texto completo disponível: "
                         "NO-GO em toda a área")
    return blocos, descr


# -------------------------------------------------
# AIRMET NA DECISÃO (4.0)
# -------------------------------------------------
# Decisão do Duarte a 26-out-2026. Até à 3.10 um AIRMET em vigor era só
# mostrado. Caso real de 25-out-2026: GAMET 251500/252100 com GO em todo o
# lado e, às 18:10/18:40Z, "AIRMET 1 … BKN CLD OBS N OF N3930 COT 002HFT AGL"
# e "AIRMET 2 … SFC VIS 0200-5000M FG/BR OBS N OF N3930 COT AND LAN" — a app
# continuava 100% GO (erro optimista).
#
# Regras normais, não NO-GO automático: o fenómeno do AIRMET é lido pela
# mesma máquina do GAMET (parse_gamet, com uma Secção I sintética só com o
# valor) e avaliado pela mesma decision(). A área é a do AIRMET (WI polígono
# ou círculo, qualificadores do GAMET, LAN/MAR/COT), SEM a margem de 10 NM do
# SIGMET, estendida pelo MOV como no SIGMET. Na dúvida, em voz alta:
#  · área ilegível, MOV ilegível, LINE → toda a FIR + aviso;
#  · fenómeno ilegível → bloco "AIRMET" (MARGINAL) na área + aviso.
# Os blocos levam a origem ("AIRMET 2"), que aparece nos motivos.

# Fenómeno do AIRMET (Anexo 3, tabela A6-1) → campo do GAMET em que o texto é
# lido. O grupo "kw" sai do conteúdo (fica o valor e os qualificadores). Cada
# fenómeno vai do seu início ao início do seguinte ("SFC VIS 4000M BR AND BKN
# CLD 002/010HFT AGL" → dois fenómenos). Campo None = TCU, que sozinho não
# conta, como em SIG CLD (lido, sem efeito).
_AIRMET_CAMPOS = [
    (re.compile(r"\b(?P<kw>SFC\s+VIS)\b"), "SFC VIS"),
    (re.compile(r"\b(?:BKN|OVC)\s+(?P<kw>CLD)\b"), "SIG CLD"),
    # TS com precipitação ("OCNL TSRA", "ISOL TSGR") é TS, como no GAMET
    (re.compile(r"\b(?:ISOL|OCNL|FRQ|EMBD|OBSC|SQL)\s+TS(?:[A-Z]{2})*\b"), "SIGWX"),
    (re.compile(r"\b(?:ISOL|OCNL|FRQ|EMBD)\s+(?:TCU/)?CB\b"), "SIG CLD"),
    (re.compile(r"\b(?:ISOL|OCNL|FRQ)\s+TCU\b"), None),
    (re.compile(r"\b(?:(?:MOD|SEV|HVY)\s+)?(?P<kw>TURB)\b"), "TURB"),
    (re.compile(r"\b(?:(?:MOD|SEV|HVY)\s+)?(?P<kw>ICE)\b"), "ICE"),
    (re.compile(r"\b(?:(?:MOD|SEV|HVY)\s+)?(?P<kw>MTW)\b"), "MTW"),
    (re.compile(r"\b(?P<kw>MT\s+OBSC)\b"), "MT OBSC"),
    (re.compile(r"\b(?P<kw>SFC\s+(?:WIND|WSPD))\b"), "SFC WSPD"),
]
# Palavras do valor de um AIRMET que a app sabe o que são. Qualquer outra que
# sobre (4.0, revisor do PR #26: "ISOL TCU … XYZ" dava GO em silêncio) →
# "lido em parte" → MARGINAL + aviso. Cada palavra é partida em "/", "-", "()".
_AIRMET_PALAVRAS = {"", "SFC", "VIS", "WIND", "WSPD", "BKN", "OVC", "CLD", "ISOL", "OCNL",
                    "FRQ", "EMBD", "OBSC", "SQL", "CB", "TCU", "MOD", "SEV", "HVY", "TURB",
                    "ICE", "MTW", "MT", "LCA", "AGL", "AMSL", "ABV", "BLW", "TOP", "XXX"}
_AIRMET_PARTE_OK = re.compile(
    r"[+-]?(?:FG|BR|HZ|FU|DU|SA|RA|DZ|SN|SHRA|SHSN|BCFG|MIFG|PRFG|FZFG|FZRA|FZDZ|PL|GS|GR"
    r"|SG|DS|SS|SQ|FC|VA|PO|TS(?:[A-Z]{2})*)"
    r"|(?:FL|ABV|BLW)?\d+(?:[.,]\d+)?(?:M|KM|HFT|HTF|FT|KT|MPS|Z)?"
    r"|[NSEW]\d{2,5}")       # coordenada solta: a área já fica toda a FIR


def _resto_ilegivel_airmet(valor):
    """Palavras do valor de um AIRMET que a app não sabe ler."""
    return [tok for tok in valor.split()
            if not all(p in _AIRMET_PALAVRAS or _AIRMET_PARTE_OK.fullmatch(p)
                       for p in re.split(r"[/()\-]", tok))]
# O que não é valor: observação/previsão, área, movimento e tendência.
_AIRMET_NAO_VALOR = [re.compile(p) for p in (
    r"\b(?:OBS|FCST)\b(?:\s+AT\s+\d{4}Z)?",
    r"\bWI\b", r"\b\d{1,3}\s*NM\s+OF\b",
    _COORD_RE.pattern,
    r"\b(?:[NS][EW]?|[EW])\s+OF\s+(?:LINE\b|[NSEW]\d{2,5}\b)",
    r"(?:\b[NSEW]\s+)?\bBTN\s+[NSEW]\d{2,5}(?:\s*(?:AND|-)\s*[NSEW]\d{2,5})?",
    r"\bENTIRE\s+FIR\b", r"\b(?:COT|LAN|MAR)\b", r"\bAND\b",
    r"\bMOV\s+[NSEW]{1,3}(?:\s+\d{1,3}\s*KT)?", r"\bMOV\b", r"\bSTNR\b",
    # Hífen solto (restos de "WI … - …"), mas não entre números: "004 - 008"
    # é um intervalo de bases (4.0, revisor: apagá-lo dava a base 800).
    r"\b(?:NC|INTSF|WKN)\b", r"(?<=\s)(?<!\d\s)-(?=\s)(?!\s\d)", r"=")]
# Qualificadores geográficos do GAMET, para a descrição da área.
_AIRMET_QUAL_RE = re.compile(
    r"(?:\b[NSEW]\s+)?\bBTN\s+[NSEW]\d{2,5}(?:\s*(?:AND|-)\s*[NSEW]\d{2,5})?"
    r"|\b[NSEW]\s+OF\s+[NSEW]\d{2,5}\b")
_AIRMET_WX_RE = re.compile(r"\b(?:FG|BR|HZ|FU|DU|SA|RA|DZ|SN|SHRA|BCFG|MIFG|PRFG)"
                           r"(?:/(?:FG|BR|HZ|FU|DU|SA|RA|DZ|SN|SHRA))*\b")


def _rotulo_airmet(b, wx=""):
    v, f = b.value, b.phenomenon
    if f == "VIS":
        return f"VIS {v} m" + (" LCA" if b.qualifier == "LCA" else "") + (f" ({wx})" if wx else "")
    if f in ("BASE_AGL", "BASE_AMSL"):
        return f"base {v} ft {'AGL' if f == 'BASE_AGL' else 'AMSL'}"
    if f in ("TS", "CB"):
        return f"{f} {_ts_label(v)}"
    if f == "WSPD":
        return f"SFC WSPD {v} KT"
    if f == "WX":
        return f"SIGWX {v}"
    if f in ("MT_OBSC", "VA"):
        return _PHENOM_LABEL.get(f, f)
    return f"{_PHENOM_LABEL.get(f, f)} {v}"


def ler_airmet(texto, ref=None):
    """
    Lê um AIRMET LPPC (4.0). Devolve um dict com: id, origem ("AIRMET 2"),
    validade, blocos (MetBlocks para compute_dynamic_regions), descr (uma
    linha para o aviso), lido (False = fenómeno ilegível → bloco "AIRMET",
    MARGINAL), area_lida (False = toda a FIR por não se perceber a área),
    area (descrição) e fora (área fora da área do GAMET).
    """
    t, corpo = _corpo_boletim(texto)
    corpo = corpo.strip().rstrip("=").strip()
    sid = sigmet_id(t) or "?"
    origem = f"AIRMET {sid}"
    mv = re.search(r"VALID\s+(\d{6}/\d{6})", t)
    validade = mv.group(1) if mv else "validade ilegível"

    # ---- Valor: o corpo sem a área, o movimento e a tendência ----
    valor = corpo
    for p in _AIRMET_NAO_VALOR:
        valor = p.sub(" ", valor)
    valor = " ".join(valor.split())

    # ---- Área ----
    entire = bool(re.search(r"\bENTIRE\s+FIR\b", corpo))
    try:
        geom, desc = _area_boletim(t, corpo, ref)
    except Exception:  # noqa: BLE001 — um AIRMET mal escrito nunca tira o briefing
        geom, desc = None, "toda a área (formato inesperado)"
    # Restos de área que nenhum padrão leu ("N PART", "OF …"): não se confia
    # numa área lida só em parte.
    if geom is not None and re.search(r"\b(?:OF|BTN|LINE|PART|WI)\b|\b[NSEW]\d{2,5}\b", valor):
        geom, desc = None, "toda a área (área ilegível)"
    superficie = "/".join(s for s in ("COT", "LAN", "MAR") if re.search(rf"\b{s}\b", corpo))
    fora = False
    if geom is None:
        area_lida = entire and desc == "toda a área"
        geom = FIR_POLYGON
        superficie = ""        # toda a FIR: não se recorta nada
        if area_lida:
            area = "toda a FIR (ENTIRE FIR)"
        elif desc == "toda a área":
            area = "toda a FIR (área não reconhecida)"
        else:
            area = desc.replace("toda a área", "toda a FIR")
    else:
        area_lida = True
        geom = _clean_poly(FIR_POLYGON.intersection(geom))
        if superficie and not geom.is_empty:
            sp = surface_polygon(superficie)
            if sp is not None:
                geom = _clean_poly(geom.intersection(sp))
        fora = geom.is_empty
        if desc.startswith("área"):
            quals = " AND ".join(_AIRMET_QUAL_RE.findall(corpo)) or "área"
            area = quals + desc[len("área"):]
        else:
            wi = re.findall(r"\bWI\b.*?(?=\s+(?:SFC|TOP|ABV|BLW|FL\d{3}|STNR|MOV|INTSF"
                            r"|WKN|NC|FCST)\b|$)", corpo)
            area = f"{desc} ({' / '.join(wi)})" if wi else desc
        if superficie:
            area += f", só sobre {_SURFACE_LABEL.get(superficie, superficie)}"

    # ---- Fenómeno(s), com a máquina do GAMET ----
    # Um segmento por fenómeno, do seu início ao do seguinte (o 1.º desde o
    # início do valor). Sobrepostos ("ISOL TCU/CB" é CB e TCU): fica o maior.
    achados = sorted(((m.start(), -(m.end() - m.start()), i, m)
                      for i, (rx, _) in enumerate(_AIRMET_CAMPOS)
                      for m in rx.finditer(valor)), key=lambda x: x[:3])
    segs, fim_ant = [], -1
    for ini_m, _, i, m in achados:
        if ini_m >= fim_ant:
            segs.append((m, _AIRMET_CAMPOS[i][1]))
            fim_ant = m.end()
    lidos, falhou = [], False
    casou = bool(segs)
    for j, (m, campo) in enumerate(segs):
        if campo is None:
            continue                               # TCU: sem efeito
        ini_s = 0 if j == 0 else m.start()
        fim_s = segs[j + 1][0].start() if j + 1 < len(segs) else len(valor)
        if "kw" in m.re.groupindex:
            cont = valor[ini_s:m.start("kw")] + valor[m.end("kw"):fim_s]
        else:
            cont = valor[ini_s:fim_s]
        if campo == "SFC WSPD":
            # "SFC WIND 250/35KT" (Anexo 3): a direcção não é velocidade
            cont = re.sub(r"\b\d{3}/(?=\d{2,3}\s*(?:KT|MPS)\b)", "", cont)
        if campo == "SIG CLD":
            # Anexo 3 em metros ("BKN CLD 120/900M"): base em pés, por defeito
            cont = re.sub(r"\bSFC/(?:ABV\s*)?\d{2,5}M\b", "SFC/XXXFT", cont)
            cont = re.sub(r"(?<![\d/])(\d{1,4})(?:\s*-\s*(\d{1,4}))?(?:\s*/\s*(?:ABV\s*)?\d{2,5})?M\b",
                          lambda x: f"{int(min(int(g) for g in x.groups() if g) * 3.2808):03d}FT",
                          cont)
            # Base de 1–2 algarismos antes da barra (Anexo 3: "OVC CLD
            # 0/1000FT"). Só no AIRMET — no GAMET podia ser uma janela "06/".
            cont = re.sub(r"(?<![\d/])(\d{1,2})(?=\s*/)", lambda x: x.group(1).zfill(3), cont)
        # (7.1) Sem os cortes por "MT ABV": o AIRMET fica como na 7.0
        blocos_c, *_ = parse_gamet(f"SECN I {campo}: {' '.join(cont.split())}", _mt=False, _sem_int=False,
                                   _coord=False)
        # (7.0, revisor do PR #66) O GO COND. é só para o GAMET e os SIGMETs
        # (decisão do Duarte): um AIRMET com TURB/ICE/MTW SEV fica NO-GO como
        # na 6.1 — a camada deixa de ser só "ABV FLnnn".
        for b in blocos_c:
            if (b.phenomenon in ("TURB", "ICE", "MTW") and b.value == "SEV"
                    and inferior_camada(b.layer) is not None):
                b.layer += " (AIRMET)"
        if blocos_c:
            lidos.extend(blocos_c)
        else:
            falhou = True
    maus = _resto_ilegivel_airmet(valor)
    so_tcu = casou and all(c is None for _, c in segs) and not maus
    lido = casou and not falhou and not maus

    blocos = []
    if not fora:
        for b in lidos:
            blocos.append(MetBlock(b.phenomenon, geom, b.value, b.qualifier, b.layer,
                                   surface=superficie, origem=origem, precip=b.precip,
                                   base_max=b.base_max))
        if not lido:
            blocos.append(MetBlock("AIRMET", geom, sid, surface=superficie, origem=origem))

    # ---- Descrição para o aviso ----
    wx = "/".join(dict.fromkeys(_AIRMET_WX_RE.findall(valor)))
    rotulos = list(dict.fromkeys(_rotulo_airmet(b, wx) for b in lidos))
    cab = f"{origem} ({validade})"
    if fora:
        descr = f"{cab} — {', '.join(rotulos) or 'fenómeno'}: fora da área do GAMET ({area})"
    elif so_tcu:
        descr = f"{cab} — TCU: não conta para a decisão (como em SIG CLD) — {area}"
    elif not lido:
        descr = (f"{cab} — **não interpretado**"
                 + (f" (lido em parte: {', '.join(rotulos)})" if rotulos else "")
                 + (f" — texto não lido: «{' '.join(maus)}»" if maus else "")
                 + f": **MARGINAL** por precaução — área: {area}")
    else:
        ev = [("BASE" if b.phenomenon == "BASE_AGL" else b.phenomenon,
               b.value, b.qualifier, b.layer) for b in lidos if b.phenomenon != "BASE_AMSL"]
        nivel = decision(ev)[0]
        if any(b.phenomenon == "BASE_AMSL" for b in lidos):
            efeito = "conforme o relevo (base AMSL contra o MEF)" + (
                f", pelo menos **{nivel}**" if nivel != "GO" else "")
        elif nivel == "GO":
            efeito = "informativo — não altera a decisão"
        else:
            efeito = f"**{nivel}**"
        descr = f"{cab} — {', '.join(rotulos)}: {efeito} — área: {area}"
    return {"id": sid, "origem": origem, "texto": t, "validade": validade,
            "blocos": blocos, "descr": descr, "lido": lido, "area_lida": area_lida,
            "area": area, "fora": fora}


def blocos_airmet(airmets, ref=None):
    """MetBlocks dos AIRMETs em vigor (4.0) e a leitura de cada um (ler_airmet)."""
    blocos, leituras = [], []
    for a in airmets or []:
        la = ler_airmet(a, ref)
        blocos.extend(la["blocos"])
        leituras.append(la)
    return blocos, leituras


def apply_sigmet_override(regions, sigmet_text):
    """
    Quando existe um SIGMET activo aplicável ao GAMET, força NO-GO em todas
    as regiões dinâmicas. Não temos a geometria exacta do SIGMET (o campo
    SIGMET APPLICABLE no GAMET não descreve fronteiras), pelo que a postura
    mais segura é tratá-lo como aplicável a toda a área coberta, em vez de
    tentar (erradamente) restringi-lo a uma parte da FIR.
    """
    reason = f"SIGMET activo aplicável — {sigmet_text[:120]}"
    for region in regions:
        region["decision"] = "NO-GO"
        if reason not in region["reasons"]:
            region["reasons"] = sorted(set(region["reasons"]) | {reason})
    return regions


def find_region_for_point(regions, lat, lon):
    """
    Devolve a região dinâmica que contém o ponto (lat, lon). Se o ponto
    cair fora de todas as regiões — o que só deve acontecer perto da
    fronteira aproximada da FIR (ex.: aeródromos no extremo do território,
    como Bragança) — devolve a região geometricamente mais próxima, desde
    que a distância seja pequena (< 0.2°, ~20km). Só devolve None se o
    ponto estiver claramente fora da área coberta pelo GAMET.
    """
    pt = Point(lon, lat)
    for region in regions:
        if region["polygon"].contains(pt):
            return region
    # Fallback: região mais próxima, com tolerância para folgas na
    # fronteira aproximada da FIR
    closest = min(regions, key=lambda r: r["polygon"].distance(pt), default=None)
    if closest is not None and closest["polygon"].distance(pt) < 0.2:
        return closest
    return None


def check_strong_wind(wind_data, threshold_kt=20, level="1000FT AGL"):
    """
    Verifica se algum dos vento reportados na Secção II excede um limiar de
    velocidade a baixa altitude — relevante para ultraleves, que têm
    limites de vento cruzado tipicamente mais apertados que aviação geral
    convencional. Isto é um AVISO GERAL informativo — não é geometricamente
    atribuído a nenhuma região dinâmica (o vento é reportado por estação
    pontual, não por área), e não altera a decisão GO/MARGINAL/NO-GO.

    Devolve lista de strings de aviso, ou [] se nada de relevante.
    """
    warnings = []
    for station in wind_data:
        levels = station.get("levels", {})
        entry = levels.get(level)
        if entry and entry.get("spd") is not None and entry["spd"] >= threshold_kt:
            warnings.append(f"{station['station']}: {entry['spd']}KT a {level}")
    return warnings

# -------------------------------------------------
# DECISION — v25
# -------------------------------------------------

# Hierarquia de risco TS (do mais grave para o menos grave)
TS_RISK = {
    "FRQ":       3,   # NO-GO
    "EMBD":      3,   # NO-GO
    "ISOL_EMBD": 2,   # NO-GO (ISOL mas embutida — imprevisível)
    "OCNL":      2,   # NO-GO
    "ISOL":      1,   # MARGINAL
    "GEN":       2,   # NO-GO (genérico sem qualificador — conservador)
}

# (7.0, decisão do Duarte a 21-nov-2026) GO condicional: TURB/ICE/MTW severos
# (GAMET) ou SIGMET só de TURB/ICE/MTW SEV (lista branca da 6.0) com o limite
# inferior ESCRITO a partir do FL100 não tocam num voo VFR baixo — "não faz
# sentido dar NO-GO quando o piloto vai voar muito abaixo dessa altitude".
# A decisão passa a GO COND. (entre GO e MARGINAL) com o tecto 1000 ft abaixo
# do limite inferior ("GO abaixo do FL090" para ABV FL100). Com o limite no
# FL100, o tecto (FL090) fica sempre ≥ 1500 ft acima do relevo mais alto da
# FIR (MEF 7500 ft): não é preciso olhar para o relevo. Abaixo do FL100, um
# nível por ler, mais de um nível no texto, ou outro fenómeno → como até à 6.1.
GO_COND = "GO COND."
_COND_MIN_FL = 100
_COND_MARGEM_FL = 10
_COND_NOTA_RE = re.compile(r" — GO abaixo do FL(\d{3})$")
_CAMADA_COND_RE = re.compile(r"(?:ABV FL(\d{3})|FL(\d{3})/FL(\d{3}))(?: (?:INTSF|WKN))?")


# (7.0) Níveis escritos numa linha de TURB/ICE/MTW. Com mais de um, a camada
# guarda-os todos ("ABV FL100 SFC/FL050"): não é só `ABV FLnnn`, por isso
# nunca dá GO COND. (com um só, fica a camada de sempre).
_NIVEIS_LINHA_RE = re.compile(r"SFC/FL\d+|FL\d+/FL\d+|FL\d+/\d+|SFC/\d+FT|ABV\s+FL\d+|BLW\s+FL\d+"
                              r"|TOP\s+FL\d+|\bFL\d+\b|\b\d+\s*FT\b")


# (7.0, agente parser) Lista branca do CAMPO inteiro (TURB/ICE/MTW da Secção I):
# só há GO COND. se, tirados os pares intensidade + camada ("MOD/SEV ABV
# FL120"), a área, a superfície, LCA, as janelas, a tendência e a pontuação,
# não sobrar nada. Uma forma de nível que a app não conhece ("SFC/050", "A030",
# "1500M", "FL 030/060"), um nível sem intensidade numa linha de continuação,
# outro fenómeno ("FZRA", "LLWS") ou um campo desconhecido colado → o campo não
# dá GO COND. (como até à 6.1).
_UNIDADE_COND_RE = re.compile(r"\b(?:MOD/SEV|MOD/HVY|SEV|HVY|MOD)\s+(?:ABV\s+FL\d{3}|FL\d{3}/FL\d{3}|SFC/FL\d{3})\b")
_CORPO_COND_BRANCA = [
    re.compile(r"\bMOV\s+(?:N|NNE|NE|ENE|E|ESE|SE|SSE|S|SSW|SW|WSW|W|WNW|NW|NNW)\s+\d{1,3}\s*KT\b"),
    re.compile(r"\b\d{2}/\d{2}\b"),
    re.compile(r"\b[NS]\d{2}(?:\d{2})?\b|\b[EW]\d{3}(?:\d{2})?\b"),
    re.compile(r"\b\d{1,3}\s*NM\b"),
    re.compile(r"\b(?:OF|AND|BTN|WI|ENTIRE|FIR|PART|ALONG|LINE|N|S|E|W|NE|NW|SE|SW|MAR|LAN|COT|LCA"
               r"|INTSF|WKN|NC|STNR|NIL)\b"),
    re.compile(r"[-,.=:]"),
]
_CAMPO_SEGUINTE_RE = re.compile(r"\b(?:(?:SFC\s+VIS|SIG\s+VIS|SIG\s+CLD|SIGWX|TURB|ICE|MT\s+OBSC"
                                r"|SFC\s+(?:WSPD|WIND)|VA|SIGMET\s+APPLICABLE|SECN\s+II)\b"
                                r"|VIS\s*:|CLD\s*:|MTW\s*:)")
_CAMPO_COND_INI = {"TURB": r"\bTURB\b\s*:?", "ICE": r"\bICE\b\s*:?", "MTW": r"\bMTW\s*:"}


def _corpo_cond_ok(corpo):
    r = _UNIDADE_COND_RE.sub(" ", corpo)
    for rx in _CORPO_COND_BRANCA:
        r = rx.sub(" ", r)
    return not r.strip()


def campos_cond_ok(text):
    """(7.0) {"TURB"/"ICE"/"MTW": True} para os campos da Secção I cujo texto
    inteiro passa a lista branca; um campo que não aparece fica de fora
    (→ nunca GO COND.)."""
    t = re.sub(r"\s+", " ", normalize(text or ""))
    m = re.search(r"\bSECN\s+I\b", t)
    if not m:
        return {}
    s1, ok = t[m.end():], {}
    for campo, rx in _CAMPO_COND_INI.items():
        for mm in re.finditer(rx, s1):
            fim = _CAMPO_SEGUINTE_RE.search(s1, mm.end())
            corpo = s1[mm.end():fim.start() if fim else len(s1)]
            ok[campo] = ok.get(campo, True) and _corpo_cond_ok(corpo)
    return ok


_POR_CONFIRMAR = " (nível por confirmar)"


def _camada_cond_gate(layer, severity, ok):
    """(7.0) Se o campo não passou a lista branca, uma camada que daria GO
    COND. fica marcada e deixa de o dar (o motivo diz porquê)."""
    if severity == "SEV" and not ok and inferior_camada(layer) is not None:
        return layer + _POR_CONFIRMAR
    return layer


# (7.8, decisão do Duarte a 1-jan-2027) TURB/ICE/MTW com nível e sem intensidade
# (GAMET real 211500/212100 de 21-dez-2026: "TURB:18/21 N OF N4000 LAN AND COT LCA
# SFC/FL100"): não se sabe se é moderada ou severa, conta como severa. Até à 7.7.1
# não gerava fenómeno (GO, só com o aviso "Campo não interpretado"). Só se a linha
# não tiver mais nada: uma palavra que a app não conhece ("XYZ", "M0D") pode ser a
# intensidade mal escrita, e fica como estava, com esse aviso.
# Nunca dá GO COND.: a camada leva a nota e não é só `ABV FLnnn`.
_INT_NAO_ESCRITA = "(intensidade não escrita)"
_NIVEL_SEM_INT_RE = re.compile(
    r"(?<!\S)(?:(?:SFC|FL\d{3})\s*/\s*(?:FL\d{3}|\d{3}|XXX|FLXXX)|SFC/\d{3,5}(?:HFT|FT)"
    r"|(?:ABV|BLW|TOP)\s+FL\d{3}|FL\d{3})(?![^\s,;.=])")
_SEM_INT_NEUTRO_RE = re.compile(
    r"\bMOV\s+[NSEW]{1,3}\s+\d{1,3}\s*KT\b|\b(?:INTSF|WKN|NC|STNR)\b")


def _so_area(content):
    return all(_SO_AREA_TOK_RE.fullmatch(t) or _COORD_MAIS_TOK_RE.fullmatch(t)
               for t in re.findall(r"[^\s:,;.=]+", content))


def _camada_sem_intensidade(content):
    """A camada de uma linha só com nível (além de área, superfície, LCA, janela,
    movimento e tendência); "" se não tem nível ou se tem mais alguma coisa."""
    niveis = _NIVEL_SEM_INT_RE.findall(content)
    resto = _SEM_INT_NEUTRO_RE.sub(" ", _NIVEL_SEM_INT_RE.sub(" ", content))
    if not niveis or not _so_area(resto):
        return ""
    return " ".join(dict.fromkeys(niveis)) + " " + _INT_NAO_ESCRITA


def _varios_niveis(content):
    niveis = list(dict.fromkeys(_NIVEIS_LINHA_RE.findall(content or "")))
    return " ".join(niveis) if len(niveis) > 1 else ""


def inferior_camada(layer):
    """(7.0) Limite inferior (FL) de uma camada do GAMET que é SÓ `ABV FLnnn` ou
    `FLaaa/FLbbb` (com tendência opcional); qualquer outra forma → None."""
    m = _CAMADA_COND_RE.fullmatch((layer or "").strip())
    if not m:
        return None
    if m.group(1):
        return int(m.group(1))
    return min(int(m.group(2)), int(m.group(3)))


def _nota_cond(inferior):
    return f" — GO abaixo do FL{inferior - _COND_MARGEM_FL:03d}"


def _camadas_de(events, tipo, valor):
    """Camadas (sem repetições, pela ordem) dos eventos `tipo` com `valor` —
    para o texto do motivo mostrar só a camada do fenómeno que decide (4.7.1)."""
    return list(dict.fromkeys(layer for t, v, q, layer in events
                              if t == tipo and v == valor and layer))


def decision(events):
    vis_vals    = [v for t, v, *_ in events if t == "VIS"]
    base_vals   = [v for t, v, *_ in events if t == "BASE"]
    ts_vals     = [v for t, v, *_ in events if t == "TS"]
    turb_vals   = [v for t, v, *_ in events if t == "TURB"]
    ice_vals    = [v for t, v, *_ in events if t == "ICE"]
    mt_obsc     = [v for t, v, *_ in events if t == "MT_OBSC"]
    va_vals     = [v for t, v, *_ in events if t == "VA"]

    # Camadas verticais de TURB e ICE (para mostrar no briefing)
    turb_layers = [layer for t, v, q, layer in events if t == "TURB" and layer]
    ice_layers  = [layer for t, v, q, layer in events if t == "ICE"  and layer]

    # Separar LCA (local) do geral
    vis_lca  = [v for t, v, q, *_ in events if t == "VIS" and q == "LCA"]
    vis_gen  = [v for t, v, q, *_ in events if t == "VIS" and q != "LCA"]

    vis  = min(vis_vals)  if vis_vals  else None
    base = min(base_vals) if base_vals else None

    # Nível máximo de risco TS
    ts_max_risk = max((TS_RISK.get(v, 1) for v in ts_vals), default=0)

    reasons = []
    decision_level = "GO"

    # ---- Visibilidade ----
    # LCA não força NO-GO geral, mas é registada como aviso
    if vis_gen and min(vis_gen) < 1500:
        decision_level = "NO-GO"
        reasons.append(f"VIS {min(vis_gen)}m < 1500m")
    elif vis_lca and min(vis_lca) < 1500:
        # VIS local abaixo mínimo → MARGINAL (não NO-GO de área)
        if decision_level == "GO":
            decision_level = "MARGINAL"
        reasons.append(f"VIS LCA {min(vis_lca)}m < 1500m (local)")
    elif vis and vis < 5000:
        # (5.0, decisão do Duarte a 15-nov-2026) 5 km é o mínimo VMC do
        # SERA.5001 no espaço G abaixo de 3000 ft AMSL / 1000 ft AGL. A
        # redução a 1500 m só vale se a autoridade a prescrever, e o AIP
        # português não a publica para voos diurnos — joga-se pelo AIP.
        # Até à 4.9 o limiar era 3000 m (3000–4999 m dava GO).
        if decision_level == "GO":
            decision_level = "MARGINAL"
        lca_note = " (LCA)" if vis_lca and vis in vis_lca else ""
        reasons.append(f"VIS{lca_note} {vis}m < 5000m")

    # ---- Base de nuvens ----
    # (5.0, decisão do Duarte a 15-nov-2026) O manual VFR do AIP português
    # (ENR 1.2) proíbe voar abaixo de 500 ft AGL fora da descolagem e da
    # aterragem, e no espaço G é preciso estar livre de nuvens: com a base
    # abaixo de 500 ft o voo em rota não é possível → NO-GO. Entre 500 e
    # 1000 ft é possível mas sem margem (DWD/GAFOR: MIKE) → MARGINAL. Coincide
    # com o critério do SIG CLD (BKN/OVC < 1000 ft). Até à 4.9: NO-GO < 300 ft,
    # MARGINAL < 500 ft.
    if base is not None and base < 500:
        decision_level = "NO-GO"
        reasons.append(f"BASE {base}ft < 500ft")
    elif base is not None and base < 1000:
        if decision_level == "GO":
            decision_level = "MARGINAL"
        reasons.append(f"BASE {base}ft < 1000ft")

    # ---- Cinzas vulcânicas — sempre NO-GO ----
    if va_vals:
        decision_level = "NO-GO"
        reasons.append("VA (cinzas vulcânicas) — NO-GO imediato")

    # ---- Montanhas obscurecidas — NO-GO para VFR ----
    if mt_obsc:
        decision_level = "NO-GO"
        reasons.append("MT OBSC (montanhas obscurecidas) — NO-GO VFR")

    # ---- Trovoadas ----
    if ts_max_risk >= 2:
        decision_level = "NO-GO"
        reasons.append(f"TS {'/'.join(_ts_label(v) for v in ts_vals)} (risco alto)")
    elif ts_max_risk == 1:
        if decision_level == "GO":
            decision_level = "MARGINAL"
        reasons.append(f"TS {'/'.join(_ts_label(v) for v in ts_vals)}")

    # ---- Turbulência severa — NO-GO (risco de perda de controlo/estrutural,
    # especialmente crítico em ultraleves) ----
    # (7.0) Condicional se TODAS as TURB/ICE SEV da célula têm limite inferior
    # escrito ≥ FL100; senão NO-GO como até à 6.1.
    cond = []
    if "SEV" in turb_vals:
        # (4.7.1) Só as camadas da TURB SEV: com uma TURB MOD na mesma
        # célula, a camada dela aparecia colada ao motivo da SEV
        # ("TURB SEV SFC/FL070/SFC/FL060"). turb_layers continua com todas.
        sev_l = _camadas_de(events, "TURB", "SEV")
        layer_note = f" {'/'.join(sev_l)}" if sev_l else ""
        infs = [inferior_camada(l) for t, v, q, l in events if t == "TURB" and v == "SEV"]
        if all(i is not None and i >= _COND_MIN_FL for i in infs):
            cond.append(f"TURB SEV{layer_note} — risco severo{_nota_cond(min(infs))}")
        else:
            decision_level = "NO-GO"
            reasons.append(f"TURB SEV{layer_note} — risco severo")

    # ---- Gelo severo — NO-GO (a generalidade dos ultraleves não tem
    # sistemas de degelo) ----
    if "SEV" in ice_vals:
        sev_l = _camadas_de(events, "ICE", "SEV")
        layer_note = f" {'/'.join(sev_l)}" if sev_l else ""
        infs = [inferior_camada(l) for t, v, q, l in events if t == "ICE" and v == "SEV"]
        if all(i is not None and i >= _COND_MIN_FL for i in infs):
            cond.append(f"ICE SEV{layer_note} — risco severo{_nota_cond(min(infs))}")
        else:
            decision_level = "NO-GO"
            reasons.append(f"ICE SEV{layer_note} — risco severo")

    # ---- Vento generalizado à superfície (SFC WSPD) — NO-GO a partir de
    # 30 kt: fora dos limites de qualquer ultraleve ----
    wspd_vals = [v for t, v, *_ in events if t == "WSPD"]
    if wspd_vals and max(wspd_vals) >= 30:
        decision_level = "NO-GO"
        reasons.append(f"SFC WSPD {max(wspd_vals)}KT ≥ 30KT (vento à superfície)")

    # ---- Onda de montanha (MTW). SEV → NO-GO; MOD → MARGINAL, ao contrário
    # da turbulência moderada: as descendentes junto ao relevo são perigosas
    # para aeronaves com pouca potência ----
    mtw_vals = [v for t, v, *_ in events if t == "MTW"]
    mtw_nivel = "SEV" if "SEV" in mtw_vals else "MOD"
    mtw_layers = _camadas_de(events, "MTW", mtw_nivel)
    mtw_note = f" {'/'.join(mtw_layers)}" if mtw_layers else ""
    mtw_infs = [inferior_camada(l) for t, v, q, l in events if t == "MTW" and v == "SEV"]
    mtw_cond = bool(mtw_infs) and all(i is not None and i >= _COND_MIN_FL for i in mtw_infs)
    if "SEV" in mtw_vals and not mtw_cond:
        decision_level = "NO-GO"
        reasons.append(f"MTW SEV{mtw_note} (onda de montanha) — risco severo")
    elif "MOD" in mtw_vals:
        if decision_level == "GO":
            decision_level = "MARGINAL"
        if mtw_cond:            # (7.0) a camada do MOD, não a do SEV condicional
            mod_l = _camadas_de(events, "MTW", "MOD")
            reasons.append(f"MTW MOD{' ' + '/'.join(mod_l) if mod_l else ''} (onda de montanha)")
        else:
            reasons.append(f"MTW MOD{mtw_note} (onda de montanha)")
    if mtw_cond:
        cond.append(f"MTW SEV{mtw_note} (onda de montanha) — risco severo{_nota_cond(min(mtw_infs))}")

    # ---- Cumulonimbos em SIG CLD (2.0) — mesma escala da trovoada:
    # ISOL → MARGINAL; EMBD / OCNL / FRQ (ou sem qualificador) → NO-GO ----
    cb_vals = [v for t, v, *_ in events if t == "CB"]
    cb_max_risk = max((TS_RISK.get(v, 2) for v in cb_vals), default=0)
    if cb_vals:
        cb_desc = "/".join(sorted({_ts_label(v) for v in cb_vals}))
        if cb_max_risk >= 2:
            decision_level = "NO-GO"
            reasons.append(f"CB {cb_desc} (cumulonimbos, risco alto)")
        else:
            if decision_level == "GO":
                decision_level = "MARGINAL"
            reasons.append(f"CB {cb_desc} (cumulonimbos)")

    # ---- Outros fenómenos severos de SIGWX — NO-GO ----
    wx_codes = sorted({c for t, v, *_ in events if t == "WX" for c in v.split("/")})
    if wx_codes:
        decision_level = "NO-GO"
        desc = ", ".join(f"{c} ({_SIGWX_SEVEROS.get(c, c)})" for c in wx_codes)
        reasons.append(f"SIGWX {desc}")

    # ---- SIGMET em vigor (3.0): NO-GO na área do SIGMET (+ margem) ----
    sig_vals = sorted({v for t, v, *_ in events if t == "SIGMET"})
    if sig_vals:
        decision_level = "NO-GO"
        for v in sig_vals:
            reasons.append(f"SIGMET {v}")
    # (6.0) SIGMET todo acima do FL195 (TURB/ICE/MTW SEV): informativo, não
    # muda a decisão — o VFR não se faz acima do FL195 (SERA.5005(d)(2)).
    for v in sorted({v for t, v, *_ in events if t == "SIGMET_ALTO"}):
        reasons.append(f"SIGMET {v} {_SIGMET_ALTO_NOTA}")
    # (7.0) SIGMET só de TURB/ICE/MTW SEV a partir do FL100: GO condicional.
    for v, l in sorted({(v, l) for t, v, q, l in events if t == "SIGMET_COND"}):
        cond.append(f"SIGMET {v}{_nota_cond(int(l[2:]))}")

    # ---- AIRMET em vigor cujo fenómeno a app não leu (4.0): MARGINAL na área
    # do AIRMET, por precaução — nunca GO em silêncio. Os AIRMETs lidos entram
    # como os fenómenos do GAMET (VIS, BASE, TS…), com os limiares de cima ----
    air_vals = sorted({v for t, v, *_ in events if t == "AIRMET"})
    if air_vals:
        if decision_level == "GO":
            decision_level = "MARGINAL"
        for v in air_vals:
            reasons.append(f"AIRMET {v} não interpretado (MARGINAL por precaução)")

    # (7.0) No fim: os motivos condicionais contam sempre (o tecto é uma
    # condição extra também numa zona MARGINAL); só um GO passa a GO COND.
    if cond:
        reasons += cond
        if decision_level == "GO":
            decision_level = GO_COND

    return decision_level, vis, base, ts_vals, turb_vals, turb_layers, ice_vals, ice_layers, mt_obsc, va_vals, reasons

# -------------------------------------------------
# PDF EXPORT — v14
# -------------------------------------------------

def _pdf_briefing_page(pdf, regions, gamet_text, validity_label, wind=None, blocos=None, zonas=None):
    """Página 1 — veredicto, mapa com as zonas numeradas e quadro por fenómeno."""
    ordem = zonas["ordem"] if zonas else zonas_ordem(regions)
    rotulos = zonas["rotulos"] if zonas else [str(z) for z in range(1, len(ordem) + 1)]
    partes = {i for g in zonas["grupos"] if len(g) > 1 for i in g} if zonas else set()
    fig = plt.figure(figsize=(8.27, 11.69))  # A4
    fig.patch.set_facecolor("white")
    fig.text(0.5, 0.975, "LPPC GAMET – Briefing VFR", ha="center", va="top",
             fontsize=16, fontweight="bold")
    if validity_label:
        fig.text(0.5, 0.952, validity_label, ha="center", va="top", fontsize=9, color="#555")

    area = FIR_POLYGON.area
    por_dec = defaultdict(float)
    for g in regions:
        por_dec[g["decision"]] += g["polygon"].area
    pior = next((d for d in ("NO-GO", "MARGINAL", GO_COND, "GO") if por_dec.get(d)), "GO")
    titulo = ("GO — condições favoráveis em toda a FIR" if pior == "GO"
              else f"{pior} em {100 * por_dec[pior] / area:.0f}% da FIR")
    fig.text(0.06, 0.925, titulo, va="top", fontsize=15, fontweight="bold",
             color=_PDF_COR.get(pior, "#333"))
    resumo = "   ".join(f"{d} {100 * por_dec[d] / area:.0f}%"
                        for d in ("NO-GO", "MARGINAL", GO_COND, "GO") if por_dec.get(d))
    fig.text(0.94, 0.925, resumo, va="top", ha="right", fontsize=8.5, color="#555")
    porque = porque_veredicto(regions, blocos)
    if porque:
        import textwrap
        fig.text(0.06, 0.900, "\n".join(textwrap.wrap(porque, 100)[:2]), va="top",
                 fontsize=9, color="#333")

    # Mapa com as zonas numeradas
    axm = fig.add_axes([0.06, 0.46, 0.88, 0.40])
    for z, i in enumerate(ordem, 1):
        reg = regions[i]
        poly = zonas["poligono"][i] if zonas else reg["polygon"]
        cor = _PDF_COR.get(reg["decision"], "grey")
        geoms = [g for g in (poly.geoms if isinstance(poly, MultiPolygon) else [poly])
                 if not g.is_empty and hasattr(g, "exterior") and g.exterior is not None]
        for g in geoms:
            x, y = g.exterior.xy
            axm.fill(x, y, alpha=0.35, color=cor)
            if i in partes:
                axm.plot(x, y, color="#333", linewidth=0.5, linestyle=(0, (4, 4)))
            else:
                axm.plot(x, y, color=cor, linewidth=1.0)
        if geoms:
            p = max(geoms, key=lambda g: g.area).representative_point()
            axm.text(p.x, p.y, rotulos[z - 1], ha="center", va="center", fontsize=9,
                     fontweight="bold", color="white",
                     bbox=dict(boxstyle="circle,pad=0.3", facecolor="#1f2a36",
                               edgecolor="white", linewidth=1))
    for g in (zonas["grupos"] if zonas else []):
        if len(g) > 1:
            for forma in _geoms_zona(None, contorno_grupo(zonas, g)):
                axm.plot(*forma.exterior.xy, linewidth=1.2,
                         color=_PDF_COR.get(regions[g[0]]["decision"], "grey"))
    terra = LAND_POLYGON
    for g in (terra.geoms if isinstance(terra, MultiPolygon) else [terra]):
        x, y = g.exterior.xy
        axm.plot(x, y, color="#555", linewidth=0.5)
    for name, (lat, lon) in CITIES.items():
        axm.plot(lon, lat, "ko", markersize=1.8)
        codigo = name[name.rfind("(") + 1:name.rfind(")")] if "(" in name else name
        axm.text(lon + 0.03, lat, codigo, fontsize=4.5, color="#333", va="center")
    axm.set_aspect(1 / math.cos(math.radians(39.5)))
    axm.tick_params(labelsize=6)
    axm.grid(True, linestyle="--", alpha=0.3)
    presentes = {r["decision"] for r in regions}
    axm.legend(handles=[Patch(facecolor=_PDF_COR[d], alpha=0.35, label=d)
                        for d in ("GO", GO_COND, "MARGINAL", "NO-GO") if d in presentes],
               fontsize=7, loc="lower left")

    # Quadro por fenómeno
    axq = fig.add_axes([0.04, 0.03, 0.92, 0.40])
    axq.axis("off")
    axq.text(0.0, 1.0, "PORQUÊ · POR FENÓMENO E ZONA", va="top", fontsize=9,
             fontweight="bold", color="#555", transform=axq.transAxes)
    linhas, ordem = quadro_zonas(regions, ordem, wind, blocos)
    if not linhas:
        axq.text(0.0, 0.92, "Sem fenómenos significativos neste GAMET.", va="top",
                 fontsize=9, transform=axq.transAxes)
    else:
        n = len(ordem)
        larg_rot = 0.24
        larg = (1 - larg_rot) / n
        texto = [[rot] + [(c["valor"] + (" *" if c["parcial"] else "")) if c else "—"
                          for c in cels] for rot, cels in linhas]
        cab = ["Fenómeno"] + [f"Zona {z}" for z in rotulos]
        alt = min(0.07, 0.86 / (len(linhas) + 1))
        tbl = axq.table(cellText=texto, colLabels=cab, loc="upper left", cellLoc="center",
                        colWidths=[larg_rot] + [larg] * n,
                        bbox=[0.0, 0.94 - alt * (len(linhas) + 1), 1.0, alt * (len(linhas) + 1)])
        tbl.auto_set_font_size(False)
        tbl.set_fontsize(7 if n <= 5 else 6)
        for z, i in enumerate(ordem, 1):
            cel = tbl[(0, z)]
            cel.set_facecolor(_PDF_COR.get(regions[i]["decision"], "#ddd"))
            cel.get_text().set_color("white")
            cel.get_text().set_fontweight("bold")
        tbl[(0, 0)].get_text().set_fontweight("bold")
        for r_i, (rot, cels) in enumerate(linhas, 1):
            tbl[(r_i, 0)].get_text().set_fontweight("bold")
            tbl[(r_i, 0)].set_text_props(ha="left")
            tbl[(r_i, 0)].PAD = 0.04
            for z, c in enumerate(cels, 1):
                if c:
                    tbl[(r_i, z)].get_text().set_color(_PDF_TXT.get(c["nivel"], "#333"))
                    if c["nivel"] in ("NO-GO", "MARGINAL"):
                        tbl[(r_i, z)].get_text().set_fontweight("bold")
                else:
                    tbl[(r_i, z)].get_text().set_color("#aaa")
        presentes = {rot for rot, _ in linhas}
        notas = []
        if "Trovoada" not in presentes and "CB" not in presentes:
            notas.append("Sem trovoada nem CB neste GAMET.")
        if any(c and c["parcial"] for _, cels in linhas for c in cels):
            notas.append("* só em parte da zona.")
        notas.append("Vermelho: dá NO-GO · laranja: dá MARGINAL · azul: dá GO COND. (abaixo do tecto) · "
                     "cinzento: só informativo · "
                     "(local) = LCA no GAMET. Detalhe de cada zona na página seguinte.")
        axq.text(0.0, 0.92 - alt * (len(linhas) + 1), "\n".join(notas), va="top",
                 fontsize=7, color="#666", transform=axq.transAxes)

    fig.text(0.5, 0.012, "Ferramenta de apoio à decisão. Não substitui o briefing oficial "
             "nem o juízo do piloto.", ha="center", fontsize=6.5, color="#888")
    pdf.savefig(fig)
    plt.close(fig)


# (5.1) O PDF segue a organização do ecrã (pedido do Duarte a 17-nov-2026):
# página 1 — veredicto com o porquê, mapa com as zonas numeradas (N→S) e o
# quadro por fenómeno; página 2 — cada zona por extenso (motivos, alcance,
# aeródromos) e o texto do GAMET; página 3 — Secção II. As funções do quadro
# (zonas_ordem, quadro_zonas, motivo_legivel…) estão na secção "BRIEFING 5.1".

_PDF_COR = {"GO": "#2ecc71", GO_COND: "#3b82f6", "MARGINAL": "#e67e22", "NO-GO": "#e74c3c"}
_PDF_TXT = {"NO-GO": "#c0392b", "MARGINAL": "#b9770e", GO_COND: "#1d4ed8", "INFO": "#5d6d7e"}


def _pdf_zonas_page(pdf, regions, gamet_text, blocos=None, nao_lidos=(), periodo=None,
                    zonas=None, notas_mar=None):
    """Página 2 (e seguintes, se não couber) — cada zona por extenso e o texto
    original do GAMET."""
    import textwrap
    ordem = zonas["ordem"] if zonas else zonas_ordem(regions)
    # (7.6.1) Início e instante de `periodo`: os mesmos do «Resto do período»
    inicio, instante = ((periodo[0], periodo[2]) if periodo and periodo[0]
                        else (parse_validity(gamet_text)[0], None))
    estado = {}

    def nova():
        fig, ax = plt.subplots(figsize=(8.27, 11.69))
        ax.axis("off")
        fig.patch.set_facecolor("white")
        estado.update(fig=fig, ax=ax, y=0.97)

    def fecha():
        pdf.savefig(estado["fig"], bbox_inches="tight")
        plt.close(estado["fig"])

    def linha(txt, dy=0.019, **kw):
        if estado["y"] < 0.04:
            fecha()
            nova()
        estado["ax"].text(kw.pop("x", 0.05), estado["y"], txt, va="top",
                          transform=estado["ax"].transAxes, **kw)
        estado["y"] -= dy

    nova()
    linha("Zonas — de norte para sul", dy=0.035, fontsize=13, fontweight="bold")
    for z, i in enumerate(ordem, 1):
        reg = regions[i]
        poly = zonas["poligono"][i] if zonas else reg["polygon"]
        pct = 100 * poly.area / FIR_POLYGON.area
        linha(f"Zona {zonas['rotulos'][z - 1] if zonas else z} — {reg['decision']}   ({pct:.0f}% da FIR)", dy=0.024,
              fontsize=11, fontweight="bold", color=_PDF_COR.get(reg["decision"], "#333"))
        ib = info_base(reg, blocos)
        motivos = [_com_info_sigmet(_com_info_base(classificar_motivo(m), ib), blocos) for m in reg.get("reasons") or []]
        if not motivos:
            linha("• Sem fenómenos significativos.", x=0.07, fontsize=8)
        for c in motivos:
            for k, parte in enumerate(textwrap.wrap(motivo_legivel(c), 105) or [""]):
                linha(("• " if k == 0 else "  ") + parte, x=0.07, fontsize=8)
        bi = base_informativa(reg, blocos)
        if bi:
            for k, parte in enumerate(textwrap.wrap(
                    motivo_legivel(bi, com_nivel=False) + " — informativo, não entra na decisão",
                    105)):
                linha(("• " if k == 0 else "  ") + parte, x=0.07, fontsize=8, color="#555")
        ip = info_precip(reg, blocos)
        if ip:
            for k, parte in enumerate(textwrap.wrap(precip_legivel(ip), 105)):
                linha(("• " if k == 0 else "  ") + parte, x=0.07, fontsize=8, color="#555")
        _lin, _onde, _pior = tabela_alcance(reg, annotate_window_notes(reg.get("notas"), inicio, instante),
                                            blocos, nao_lidos, periodo)
        for j, t, e in _lin:
            for k, parte in enumerate(textwrap.wrap(f"{j}  {t}" + (f"  ({e})" if e else ""), 105)):
                linha("  " + parte, x=0.07, fontsize=7.5, color="#666", style="italic")
        _mar = (notas_mar or {}).get(i)
        for o in _onde + ([_mar] if _mar else []) + ([_pior] if _pior and _lin else []):
            for parte in textwrap.wrap(o, 105):
                linha("  " + parte, x=0.07, fontsize=7.5, color="#666", style="italic")
        pontos = _pontos_da_regiao(regions, reg)
        codigos = [p[p.rfind("(") + 1:p.rfind(")")] if "(" in p else p for p in pontos]
        txt = (f"Aeródromos e pistas ({len(pontos)}): " + ", ".join(codigos)
               if pontos else "Sem aeródromos nesta zona.")
        for k, parte in enumerate(textwrap.wrap(txt, 115)):
            linha(("  " if k else "") + parte, x=0.07, fontsize=7, color="#444")
        estado["y"] -= 0.012

    estado["y"] -= 0.01
    linha("Texto GAMET original:", dy=0.024, fontsize=8, fontweight="bold", color="#555")
    # Quebrar por palavras, não a meio delas (um corte fixo partia "W00835")
    for rl in textwrap.wrap(" ".join(gamet_text.split()), width=105):
        linha(rl, fontsize=6, fontfamily="monospace", color="#666")
    fecha()


def _pdf_secn2_page(pdf, fzlvl_min, qnh_min):
    """Página 3 — Dados adicionais Secção II."""
    fig, ax = plt.subplots(figsize=(8.27, 11.69))
    ax.axis("off")
    fig.patch.set_facecolor("white")

    ax.text(0.5, 0.95, "Dados Adicionais – Secção II",
            ha="center", va="top", fontsize=14, fontweight="bold",
            transform=ax.transAxes)

    entries = []
    if fzlvl_min:
        entries.append(f"Nível de gelo mínimo (FZLVL): {fzlvl_min} ft AMSL")
    if qnh_min:
        entries.append(f"QNH mínimo: {qnh_min} hPa")

    y = 0.85
    for entry in entries:
        ax.text(0.1, y, entry, va="top", fontsize=11,
                transform=ax.transAxes)
        y -= 0.06

    pdf.savefig(fig, bbox_inches="tight")
    plt.close(fig)


def generate_pdf(regions, gamet_text, fzlvl_min, qnh_min, validity_label, wind=None,
                 blocos=None, nao_lidos=(), periodo=None, zonas=None, notas_mar=None) -> bytes:
    """Gera um PDF completo (veredicto + mapa + quadro; zonas e texto; secção
    II) e devolve os bytes. `wind` (5.1, opcional): vento a 1000 ft no quadro.
    `nao_lidos` e `periodo` (7.6.1): r["blocos_nao_lidos"] e (início, fim, agora),
    para a tabela de alcance (`tabela_alcance`). `zonas` e `notas_mar` (7.9):
    `zonas_mapa(r)` e {índice: nota_faixa_mar}; sem eles, uma zona por região."""
    buf = io.BytesIO()
    with PdfPages(buf) as pdf:
        _pdf_briefing_page(pdf, regions, gamet_text, validity_label, wind, blocos, zonas)
        _pdf_zonas_page(pdf, regions, gamet_text, blocos, nao_lidos, periodo, zonas, notas_mar)
        if fzlvl_min or qnh_min:
            _pdf_secn2_page(pdf, fzlvl_min, qnh_min)
        # Metadados
        d = pdf.infodict()
        d["Title"]   = "LPPC GAMET Briefing VFR"
        d["Author"]  = f"GAMET Decoder v{APP_VERSION}"
        d["Subject"] = "Briefing meteorológico VFR – FIR LPPC"
    buf.seek(0)
    return buf.getvalue()


# -------------------------------------------------
# ANÁLISE COMPLETA — partilhada pelas interfaces (2.6)
# -------------------------------------------------
# Tudo o que vai do texto do GAMET ao briefing: validade, regiões, SIGMETs
# (do GAMET, do IPMA ou do arquivo) e os avisos a mostrar. A app Streamlit e
# a NiceGUI chamam esta função e só desenham o resultado — assim a lógica
# dos SIGMETs existe num sítio só e está coberta pelos testes.
#
# fonte: "ipma" | "arquivo_recurso" (GAMET actual) | "arquivo_hist" (GAMET
# antigo do arquivo) | "manual" (colado ou editado: SIGMETs não verificados).
# Avisos: lista de (tipo, texto em markdown), tipo ∈ erro/aviso/info/ok.

# Nuvens baixas na Secção II (3.6, pedido do Duarte a 20-out-2026). O CLD da
# Secção II é a nuvem que NÃO cumpre os critérios de SIG CLD (ex.: SCT ST 004,
# GAMET real 192100/200300) — não entra na decisão, mas um piloto quer saber
# que há ST baixo. Lê-se o campo com a mesma máquina do SIG CLD (áreas,
# janelas, AGL/AMSL) e só se devolve o que tem base baixa.
# (5.0, decisão do Duarte a 15-nov-2026) Bases AGL: < 1000 ft, o limiar de
# MARGINAL da Secção I. Bases AMSL: a menos de 500 ft do MEF da quadrícula, como
# até à 4.9 — o MEF já inclui obstáculos e margem, e com 1000 ft a nota dobrava
# os pontos assinalados no arquivo (228 → 460) sem acrescentar informação.
_NUVEM_BAIXA_AGL_FT = 1000
_NUVEM_BAIXA_FT = 500   # bases AMSL, acima do MEF
_SECN2_CLD_RE = re.compile(
    r"(?:\bSIG\s+)?\bCLD\s*:(.*?)(?=\b(?:WIND/T|FZLVL|MNM\s+QNH|PSYS|SFC\s+VIS|SFC\s+(?:WSPD|WIND)"
    r"|SIGWX|TURB|ICE|MTW|SEA|VA|MT\s+OBSC)\b\s*:?|\bMNM\b|=|$)", re.DOTALL)


def nuvens_baixas_secn2(texto):
    """
    Nuvens da Secção II (CLD) com base baixa: AGL < 1000 ft, ou AMSL a menos
    de 500 ft do MEF da quadrícula. Devolve
    (conteúdo do campo CLD, [(base_ft, ref, janela, superfície, pontos, área_lida, lca)]),
    em que `pontos` são os nomes de AERODROMES abrangidos (bases AMSL: onde a
    base fica a menos de 500 ft do MEF). Só informativo: nunca
    entra em compute_dynamic_regions.
    """
    norm = normalize(texto)
    partes = re.split(r"SECN\s+II", norm, maxsplit=1)
    if len(partes) < 2:
        return "", []
    m = _SECN2_CLD_RE.search(partes[1])
    if not m or not m.group(1).strip() or re.fullmatch(r"\s*NIL\W*", m.group(1)):
        return "", []
    conteudo = " ".join(m.group(1).split())
    cab = partes[0].split("SECN I", 1)[0]
    sem_area = []
    texto_cld = f"{cab} SECN I SIG CLD:{conteudo} SECN II"
    # (7.1) Sem os cortes por "MT ABV": a nota fica como na 7.0 (nunca perde bases)
    # (7.5.1) Coordenada com algarismos a mais que deu toda a FIR: a nota diz que
    # a área não foi reconhecida (como uma área ilegível)
    coords = []
    blocos, *_ = parse_gamet(texto_cld, sem_area, _cb_solto=False, _mt=False,
                             coords_mais=coords)
    # (4.8, revisor do PR #45) Garantia da nota: com "LINE" no campo, cada
    # base fica com a área da 4.8 unida com a que a 4.7.6 dava à mesma base
    # (fenómeno e valor), e uma base da 4.7.6 sem nenhuma igual na 4.8 entra
    # como a 4.7.6 a lia. Vale para as subentradas abertas por "D OF LINE …"
    # (ou que herdam a área dela, MetBlock.linha) e também para as outras do
    # campo, que a quebra antes da linha pode ler de outra forma (ex.: "… MAR
    # BKN SC 004… W OF LINE … MAR AND COT …": na 4.7.6 o BKN 004 ficava em
    # COT∪MAR). GAMET real 091500/092100: o "SCT/BKN AS/AC 060…HFT AMSL" depois
    # de "S OF LINE … FEW/SCT SC/CU …" pode valer para toda a FIR — a nota
    # mantém LPBG/LPSE/LP66. A Secção I não muda.
    if _LINE_RE.search(conteudo):
        antigos = [v for v in parse_gamet(texto_cld, _modo476=True, _cb_solto=False, _mt=False)[0]
                   if v.phenomenon in ("BASE_AGL", "BASE_AMSL")]
        novos = []
        for b in blocos:
            iguais = [v for v in antigos if (v.phenomenon, v.value) == (b.phenomenon, b.value)]
            if iguais:
                sup = b.surface if all(v.surface == b.surface for v in iguais) else ""
                b = MetBlock(b.phenomenon, _clean_poly(unary_union(
                    [b.polygon] + [v.polygon for v in iguais])), b.value, b.qualifier,
                    b.layer, sup, b.window, b.origem, b.janela_ambigua, b.parte, b.linha)
            novos.append(b)
        novos += [v for v in antigos if not any(
            (b.phenomenon, b.value) == (v.phenomenon, v.value) for b in blocos)]
        blocos = novos
    saida = []
    for b in blocos:
        if b.phenomenon not in ("BASE_AGL", "BASE_AMSL"):
            continue
        pontos = []
        for nome, (la, lo) in AERODROMES.items():
            if not b.polygon.buffer(1e-9).contains(Point(lo, la)):
                continue
            if b.phenomenon == "BASE_AGL":
                baixa = b.value < _NUVEM_BAIXA_AGL_FT
            else:
                baixa = b.value - _terrain_elevation_ft(lo, la) < _NUVEM_BAIXA_FT
            if baixa:
                pontos.append(nome)
        if b.phenomenon == "BASE_AGL" and b.value >= _NUVEM_BAIXA_AGL_FT:
            continue
        if b.phenomenon == "BASE_AMSL" and not pontos:
            continue
        # área_lida=False: alguma linha do campo ficou sem área (toda a FIR, 3.4)
        saida.append((b.value, "AGL" if b.phenomenon == "BASE_AGL" else "AMSL",
                      b.window, b.surface, pontos,
                      not sem_area and not any(c["toda"] for c in coords),
                      "LCA" in (b.qualifier or "")))
    return conteudo, saida


def _txt_coords(coords):
    """(7.5.1) "`N39300` lida como **N3930**", para cada coordenada."""
    return "; ".join(
        f"`{c}` lida como **{lida}**" if ok else
        f"`{c}` não tem leitura possível ("
        + (f"teria {lida[-2:]} minutos)" if c == lida else f"{lida} teria {lida[-2:]} minutos)")
        for c, lida, ok in dict.fromkeys(coords))


def avisos_coordenadas(coords):
    """(7.5.1, decisão do Duarte a 18-dez-2026) Avisos das coordenadas com
    algarismos a mais (ou, desde a 7.6.1, com minutos impossíveis) da Secção I
    (`coordenadas_a_mais`): o texto, o que foi
    escrito, como foi lido e onde os valores contam."""
    av = []
    for c in coords:
        sups = sorted(c["sups"])
        onde = ("" if not sups or "" in sups else
                " (só sobre " + " e ".join(_SURFACE_LABEL.get(s, s) for s in sups) + ")")
        if not c["nb"]:
            efeito = "A app não leu nenhum valor nessa área"
        elif c["toda"]:
            porque = {"minutos": "", "ilegivel": "O resto da área não foi lido: "}.get(
                c["toda"], "Com essa leitura a área fica vazia ou fora da área do GAMET: ")
            # Parte da linha pode ter área com essa leitura ("E OF W006300 LAN …
            # MAR …": só o MAR fica sem área)
            quais = "os valores" if c["nb_fir"] == c["nb"] else "os valores sem área"
            efeito = (f"{porque}{quais} contam em **toda a FIR**{onde}"
                      + ("" if c["nb_fir"] == c["nb"] else "; os outros contam com essa leitura"))
        elif c["solta"]:
            efeito = ("A coordenada ficou separada do resto da área: a decisão conta só com "
                      "as outras coordenadas da linha (área maior)")
        else:
            efeito = "A decisão conta com essa leitura"
        # (7.6.1) O CB/TCU colado a outra nuvem (ou a uma coordenada com
        # algarismos a mais) conta em toda a FIR (4.9), não na área lida
        if c["nb_cb"] and not (c["toda"] and c["nb_fir"] == c["nb"] and not onde):
            cb = "o CB (com a base que tiver) conta em **toda a FIR**, não só nessa área"
            efeito = cb if c["nb_cb"] == c["nb"] else f"{efeito}; {cb}"
        titulo = ("Coordenada com minutos impossíveis" if _so_minutos(c["coords"])
                  else "Coordenada com algarismos a mais")
        av.append(("aviso", f"⚠️ **{titulo}** — «`"
                            f"{c['texto'].replace('`', '')}`»: {_txt_coords(c['coords'])}. "
                            f"{efeito[0].upper()}{efeito[1:]}. Confirma no texto do GAMET "
                            "onde se aplica."))
    return av


def _aviso_nuvens_baixas(texto):
    conteudo, nuvens = nuvens_baixas_secn2(texto)
    if not nuvens:
        return None
    linhas, por_ler, cs = [], False, _coords_a_mais(conteudo)   # (7.5.1)
    for base, ref, janela, sup, pontos, lida, lca in nuvens:
        por_ler = por_ler or not lida
        quando = f", {janela}" if janela else ""
        onde = f" sobre {_SURFACE_LABEL.get(sup, sup)}" if sup else ""
        cod = [re.search(r"\(([A-Z0-9]{4})\)", p) for p in pontos]
        cod = [c.group(1) if c else p for c, p in zip(cod, pontos)]
        if ref == "AMSL":
            # 4.4: a base AMSL é comparada com o MEF da quadrícula (relevo mais
            # alto + obstáculos), não com a elevação do aeródromo — a nota não
            # pode dar a ideia de nuvem baixa na própria pista.
            alvo = (f"fica a menos de 500 ft do **relevo mais alto** (MEF) da "
                    f"quadrícula de: {', '.join(cod)} — junto às serras, não "
                    f"necessariamente na pista")
        else:
            alvo = (f"aeródromos abrangidos: {', '.join(cod)}" if cod
                    else "nenhum dos aeródromos da lista")
        local = " (LCA — localmente)" if lca else ""
        linhas.append(f"- base **{base} ft {ref}**{local}{onde}{quando} — {alvo}")
    return ("info",
            "☁️ **Nuvens baixas na Secção II** (informativo — **não altera** a decisão "
            "GO/MARGINAL/NO-GO; o GAMET não as considera significativas, porque não "
            "estão em SIG CLD). Base abaixo de 1000 ft acima do solo, ou, nas bases "
            "AMSL, a menos de 500 ft do relevo mais alto da quadrícula:\n\n" + "\n".join(linhas)
            + ("\n\n⚠️ Uma linha deste campo tem **área não reconhecida** e foi lida "
               "como **toda a FIR** — confirma no texto onde se aplica." if por_ler else "")
            + (f"\n\n⚠️ Coordenada com **{'minutos impossíveis' if _so_minutos(cs) else 'algarismos a mais'}** "
               f"neste campo: {_txt_coords(cs)}. "
               "Confirma no texto onde se aplica." if cs else "")
            + f"\n\nTexto: `{conteudo.replace('`', '')}`")


# Resto do período (4.2, pedido do Duarte a 28-out-2026). A decisão principal
# continua a ser o pior caso de TODO o período (a janela HH/HH não a altera).
# Isto é uma segunda decisão, só informativa: de agora até ao fim da validade,
# sem os blocos do GAMET cuja janela já terminou. Os sem janela, os activos e
# os que ainda não começaram contam; SIGMET/AIRMET contam sempre; um bloco
# cuja linha tem outra janela (MetBlock.janela_ambigua) conta sempre. Mesmas
# decision()/regiões, mesmos limiares. Nunca substitui o veredicto principal.
_DEC_GRAV = {"GO": 0, GO_COND: 1, "MARGINAL": 2, "NO-GO": 3}


# Margem (decisão do Duarte, 28-out-2026): uma janela só deixa de contar no
# resto do período 1 h depois do fim (09/11 → a partir das 12:00), para cobrir
# nevoeiro ou nuvem baixa que levantem mais tarde do que o previsto.
_RESTO_MARGEM = timedelta(hours=1)


def resto_do_periodo(blocos_gamet, outros_blocos, ini, fim, agora):
    """
    Decisão "do resto do período" (de `agora` até `fim`). Devolve None fora
    da validade, ou se nenhuma janela de um bloco do GAMET já terminou (seria
    igual à principal). Senão: {"janela": "12–15Z", "regioes", "por_dec",
    "decisao" (pior do resto), "ignorados" (blocos ignorados)}.
    """
    if ini is None or fim is None or agora is None or not (ini <= agora < fim):
        return None
    ignorados = [b for b in blocos_gamet if _ja_nao_conta(b, ini, fim, agora)]
    if not ignorados:
        return None
    ids = {id(b) for b in ignorados}
    ficam = [b for b in blocos_gamet if id(b) not in ids] + list(outros_blocos)
    regioes = compute_dynamic_regions(ficam)
    por_dec = {}
    for g in regioes:
        por_dec[g["decision"]] = por_dec.get(g["decision"], 0) + g["polygon"].area
    pior = max(por_dec, key=_DEC_GRAV.get) if por_dec else "GO"
    return {"janela": f"{agora:%H}–{fim:%H}Z", "regioes": regioes, "por_dec": por_dec,
            "decisao": pior, "ignorados": ignorados}


def resto_da_regiao(resto, regiao, tol=1e-7):
    """Decisão do resto do período numa região principal: a pior das regiões
    do resto que a tocam (com área). None se não há resto."""
    if not resto:
        return None
    decs = []
    for g in resto["regioes"]:
        try:
            if g["polygon"].intersection(regiao["polygon"]).area > tol:
                decs.append(g["decision"])
        except Exception:
            decs.append(g["decision"])
    return max(decs, key=_DEC_GRAV.get) if decs else None


def resto_do_ponto(resto, lat, lon):
    """Decisão do resto do período num ponto (aeródromo). None se não há resto."""
    if not resto:
        return None
    g = find_region_for_point(resto["regioes"], lat, lon)
    return g["decision"] if g else None


def resto_par(r, regiao=None, ponto=None):
    """(janela, decisão do resto) para as interfaces, a partir do resultado de
    analisar_gamet: global (sem argumentos), da região de índice `regiao`, ou
    do `ponto` (lat, lon). None se não há resto do período."""
    resto = r.get("resto")
    if not resto:
        return None
    if regiao is not None:
        dec = resto["por_regiao"][regiao]
    elif ponto is not None:
        dec = resto_do_ponto(resto, *ponto)
    else:
        dec = resto["decisao"]
    return (resto["janela"], dec) if dec else None


# (7.4, proposta B escolhida pelo Duarte a 5-dez-2026) Linha do tempo da zona:
# a decisão de cada troço do período, com o mesmo cálculo do resto do período
# (`resto_do_periodo`): em cada troço contam os blocos sem janela, os de janela
# ambígua ou fora da validade, os SIGMET/AIRMET e os de janela que toca o
# troço — cada janela conta até 1 h depois de acabar (`_RESTO_MARGEM`). Só
# apresentação: a decisão de cada troço nunca passa a da zona (a do período
# todo, com mais blocos), e a cor do mapa continua a ser o pior do período.
def _janela_util(b, ini, fim):
    """(início, fim + margem) da janela do bloco, ou None se o bloco conta
    em todo o período (sem janela, janela ambígua ou fora da validade)."""
    if not getattr(b, "window", "") or getattr(b, "janela_ambigua", False):
        return None
    iv = janela_intervalo(b.window, ini)
    if iv is None or not (ini <= iv[0] and iv[1] <= fim):
        return None
    return iv[0], min(iv[1] + _RESTO_MARGEM, fim)


def _ja_nao_conta(b, ini, fim, agora):
    """(7.6.1) O critério único de "já não conta": True se, em `agora`, a janela
    do bloco do GAMET já acabou há `_RESTO_MARGEM` ou mais. Usado pelo resto do
    período e pela tabela de alcance do PDF; a linha do tempo usa os mesmos
    limites (`_janela_util`). Um bloco sem janela, de janela ambígua ou fora
    da validade (4.3: "21/24" num GAMET 0900/1500 — o dia é incerto) conta sempre."""
    util = _janela_util(b, ini, fim)
    return util is not None and agora >= util[1]


def linha_do_tempo(blocos_gamet, outros_blocos, ini, fim, regioes):
    """Troços do período [{"ini", "fim", "regioes"}] (os blocos em vigor em
    cada troço passam por `compute_dynamic_regions`), ou None se nenhum bloco
    do GAMET tem janela útil. `regioes` (as principais) servem o troço em que
    estão todos os blocos."""
    if ini is None or fim is None:
        return None
    janelas = {id(b): _janela_util(b, ini, fim) for b in blocos_gamet}
    if not any(janelas.values()):
        return None
    cortes = sorted({ini, fim} | {t for iv in janelas.values() if iv for t in iv
                                  if ini < t < fim})
    tro, cache = [], {}
    for a, z in zip(cortes, cortes[1:]):
        ativos = tuple(b for b in blocos_gamet
                       if janelas[id(b)] is None
                       or (janelas[id(b)][0] < z and a < janelas[id(b)][1]))
        chave = frozenset(id(b) for b in ativos)
        if tro and tro[-1]["chave"] == chave:
            tro[-1]["fim"] = z
            continue
        if chave not in cache:
            cache[chave] = (regioes if len(ativos) == len(blocos_gamet)
                            else compute_dynamic_regions(list(ativos) + list(outros_blocos)))
        tro.append({"ini": a, "fim": z, "regioes": cache[chave], "chave": chave})
    return tro


# (7.5, pedido do Duarte a 14-dez-2026; relatório W50, g.3) Texto que a app
# não leu ("Campo não interpretado"): na área desse texto o resto do período e a
# linha do tempo não ficam mais brandos do que o pior caso. GAMET real 120900 de
# 12-dez (até à 7.4.2 o "LCA BKN001-BKN003/008HFT AGL" a N de N4030 e E de
# W00800 não era lido; a partir das 13Z o resto dava MARGINAL nessa área, porque
# a base de 300 ft das 09–12Z deixava de contar). Cada bloco do GAMET com janela
# que o resto/linha do tempo podiam ignorar e que toca a área do texto ganha uma
# CÓPIA recortada a essa área, com `janela_ambigua` (conta sempre) e
# `nao_lido`. As cópias nunca entram na decisão principal (regiões, mapa,
# veredicto): só em `resto_do_periodo`, `linha_do_tempo` e nos grupos do painel.
_NAO_LIDO_TOL = 1e-7


def blocos_nao_lidos(blocos_gamet, nao_lidos, ini, fim, tol=_NAO_LIDO_TOL):
    """Cópias (ver acima) dos blocos do GAMET com janela útil (`_janela_util`)
    que tocam (área > `tol`) a área de algum texto não lido. `nao_lidos` =
    [(texto, área)] de `parse_gamet(…, nao_lidos=…)`."""
    if not nao_lidos or ini is None or fim is None:
        return []
    areas = [_clean_poly(a.intersection(FIR_POLYGON)) for _, a in nao_lidos
             if a is not None and not a.is_empty]
    areas = [a for a in areas if not a.is_empty]
    if not areas:
        return []
    area = areas[0] if len(areas) == 1 else _clean_poly(unary_union(areas))
    copias = []
    for b in blocos_gamet:
        if _janela_util(b, ini, fim) is None:
            continue
        try:
            inter = _clean_poly(b.polygon.intersection(area))
        except Exception:
            inter = b.polygon            # na dúvida, o bloco inteiro
        if inter.is_empty or inter.area <= tol:
            continue
        copias.append(_dc_replace(b, polygon=inter, janela_ambigua=True, nao_lido=True))
    return copias


def linha_da_regiao(r, i):
    """[(início, fim, decisão)] da zona de índice `i` do resultado de
    analisar_gamet (calculado uma vez e guardado em `r`), ou None. Troços
    seguidos com a mesma decisão juntam-se. A decisão de um troço é a pior das
    regiões desse troço que tocam a zona, sem passar a decisão da zona."""
    if "_linha_tempo" not in r:
        blocos = r.get("blocos") or []
        n_gam = r.get("n_blocos_gamet", len(blocos))
        gam, outros = blocos[:n_gam], blocos[n_gam:]
        # (7.5) As cópias dos textos não lidos contam sempre
        outros = outros + list(r.get("blocos_nao_lidos") or [])
        r["_linha_tempo"] = linha_do_tempo(gam, outros, r.get("ini"), r.get("fim"),
                                           r.get("regioes") or [])
    tro = r["_linha_tempo"]
    if not tro:
        return None
    reg = r["regioes"][i]
    saida = []
    for t in tro:
        d = resto_da_regiao({"regioes": t["regioes"]}, reg) or reg["decision"]
        if _DEC_GRAV.get(d, 3) > _DEC_GRAV.get(reg["decision"], 3):
            d = reg["decision"]
        if saida and saida[-1][2] == d:
            saida[-1] = (saida[-1][0], t["fim"], d)
        else:
            saida.append((t["ini"], t["fim"], d))
    return saida


# (7.6) Texto próprio do aviso da linha com "MT ABV" logo a seguir à área: é por
# ele que `aviso_visivel` o deixa sempre aberto.
_FRASE_MT_76 = "esta linha **entra na decisão**,"


def avisos_relevo(relevo, blocos):
    """
    (7.1) Avisos das leituras de "MT ABV nnnHFT AMSL …" (`parse_gamet(…,
    relevo=…)`). Lido: tipo "aviso" — muda onde o valor conta, por isso
    "entra na decisão" (etiqueta "conta para a decisão"), com os aeródromos
    abrangidos (na forma da 7.6 a linha inteira, com o aviso sempre aberto, ver
    `aviso_visivel`) e a ressalva da nota AMSL da 4.4 (o MEF é o relevo mais alto da
    quadrícula, não a pista). Em dúvida: "Área não reconhecida" — o valor fica
    na área da subentrada, como na 7.0.
    """
    av = []
    for tipo, campo, txt, limiar in relevo:
        t = f"{campo}: {txt}".replace("`", "")
        if tipo == "outro":
            av.append(("aviso", f"⚠️ **MT ABV não interpretado** — «`{t}`»: neste campo a app "
                                "não lê o `MT ABV` escrito desta forma (só o lê na SFC VIS "
                                "e, logo a seguir à área, no SIG CLD): a linha é lida **como "
                                "até à 7.0** (o nível pode ter sido lido como um valor). "
                                "Confirma no texto do GAMET onde se aplica."))
            continue
        if tipo == "duvida":
            av.append(("aviso", f"⚠️ **Área não reconhecida** em «`{t}`» — o `MT ABV` não "
                                "foi lido: os valores ficam na **área da subentrada**, "
                                "como até à 7.0. Confirma no texto do GAMET onde se "
                                "aplica."))
            continue
        polys = [b.polygon for b in blocos if b.relevo == limiar and b.parte == txt]
        # (7.6) "MT ABV" logo a seguir à área: a linha inteira conta só no
        # relevo (na forma da 7.1 a parte lida começa pelo "MT ABV")
        inteira = not _MT_ABV_RE.match(txt)
        if inteira and txt.startswith(campo):
            t = f"{campo}: {txt[len(campo):].lstrip(' :')}".replace("`", "")
        area = unary_union(polys) if polys else Polygon()
        cod = []
        for nome, (la, lo) in AERODROMES.items():
            if not area.is_empty and area.buffer(1e-9).contains(Point(lo, la)):
                c = re.search(r"\(([A-Z0-9]{4})\)", nome)
                cod.append(c.group(1) if c else nome)
        alvo = (f"aeródromos abrangidos: {', '.join(cod)}" if cod
                else "nenhum dos aeródromos da lista")
        if inteira:
            av.append(("aviso", f"⛰️ **Valor só junto ao relevo** — «`{t}`»: {_FRASE_MT_76} "
                                f"dentro da área escrita, só nas quadrículas com relevo mais "
                                f"alto (MEF) ≥ **{limiar} ft** — junto às serras, não "
                                f"necessariamente na pista; {alvo}. Fora delas esta linha "
                                "não conta."))
            continue
        av.append(("aviso", f"⛰️ **Valor só junto ao relevo** — «`{t}`»: o que vem depois "
                            f"do `MT ABV` **entra na decisão** só nas quadrículas com "
                            f"relevo mais alto (MEF) ≥ **{limiar} ft**, sem o LCA da "
                            "linha — junto às serras, não necessariamente na pista; "
                            f"{alvo}. O resto da linha vale como escrito."))
    return av


# (7.5) Frase do aviso "Campo não interpretado"
_FRASE_NAO_LIDO_75 = (" Na área deste texto, o «Resto do período» e a linha do tempo "
                      "da zona ficam iguais ao pior caso do período.")


# (7.4.2) Até quanto tempo antes do início um GAMET ainda é "o próximo" e não
# "fora do período": o IPMA emite-o ~1 h antes (AIP GEN 3.5); 2 h dá folga.
_ANTES_DO_INICIO = timedelta(hours=2)


# (7.6.3) Até quanto antes do fim do GAMET em vigor se diz que o novo ainda
# não foi publicado (emissão ~1 h antes do fim; o anterior sai ~45 min antes).
_RECURSO_PERTO_DO_FIM = timedelta(hours=2)
# (7.8) Idade máxima do sinal da recolha (de 15 em 15 min): acima disto avisa, e
# a faixa deixa de poder dizer "NIL" com base no arquivo.
_RECOLHA_MAX = timedelta(minutes=45)


def analisar_gamet(texto, fonte="manual", boletins=None, boletins_at=None,
                   boletins_fonte="", indice=None, entrada=None, agora=None,
                   boletins_arquivo=None, ipma_consultado=True, recolha=None):
    """ipma_consultado=False (7.6.5): GAMET do arquivo aberto sem se ter tentado
    o IPMA — sem o aviso de que o IPMA falhou.
    recolha (7.8): estado_recolha(...) ou None; só conta com o GAMET do arquivo
    e sem a página do IPMA vista nesta sessão."""
    agora = agora or datetime.now(timezone.utc)
    entrada = entrada or {}
    r = {"texto": texto, "avisos": [], "validity_label": "",
         "faixa_val": "—", "faixa_exp": "—"}
    av = r["avisos"]

    ini, fim, activo = parse_validity(texto, agora)
    r.update(ini=ini, fim=fim, activo=activo)
    if ini and fim:
        r["validity_label"] = f"Válido: {ini:%d/%H%MZ} – {fim:%d/%H%MZ}"
        r["faixa_val"] = f"{ini:%d} {ini:%H}–{fim:%H}Z"
        if activo:
            # Quanto tempo falta — ajuda a decidir se vale a pena esperar
            # pelo próximo GAMET antes de planear o voo
            minutos = max(0, int((fim - agora).total_seconds() // 60))
            horas, mins = divmod(minutos, 60)
            r["faixa_exp"] = f"{horas}h{mins:02d}m" if horas else f"{mins} min"
            if minutos <= 30:
                av.append(("aviso", f"⏳ O GAMET expira em **{r['faixa_exp']}** — o próximo "
                                    "está prestes a ser emitido."))
        elif ini > agora and ini - agora <= _ANTES_DO_INICIO:
            # (7.4.2, pedido do Duarte a 12-dez-2026) O IPMA emite cada GAMET
            # ~1 h antes do início (AIP GEN 3.5: às 08:00 o de 09–15Z). Nessa
            # hora é normal ter o GAMET seguinte: nota informativa, não o aviso
            # "fora do período de validade". Só texto; decisões iguais.
            minutos = max(1, -int((agora - ini).total_seconds() // 60))
            horas, mins = divmod(minutos, 60)
            falta = f"{horas}h{mins:02d}m" if horas else f"{minutos} min"
            r["faixa_exp"] = f"ENTRA ÀS {ini:%H}Z"
            av.append(("info", f"🕘 **Ainda não está em vigor — entra às {ini:%H%M}Z** "
                               f"(daqui a {falta}). {r['validity_label']}. O IPMA emite "
                               "cada GAMET cerca de 1 h antes do início; até lá vale o "
                               "GAMET anterior."))
        else:
            r["faixa_exp"] = "EXPIRADO" if fim <= agora else "AINDA NÃO"
            av.append(("aviso", f"⏱️ {r['validity_label']} — ⚠️ **FORA DO PERÍODO DE "
                                "VALIDADE**: os dados podem estar desactualizados."))

    sem_area, alargadas, sem_fenomeno, relevo, nao_lidos = [], [], [], [], []
    coords_mais, sem_int = [], []
    blocks, fz, qnh, wind = parse_gamet(texto, sem_area, alargadas, sem_fenomeno,
                                        relevo=relevo, nao_lidos=nao_lidos,
                                        coords_mais=coords_mais, sem_intensidade=sem_int)
    has_sigmet, sigmet_text = extract_sigmet_applicable(texto)
    # Falhar em voz alta (3.9, pedido do Duarte a 21-out-2026): subentrada da
    # Secção I com conteúdo que não gerou nenhum fenómeno — quase sempre uma
    # gralha do IPMA (GAMET real 201500/202100 até à 3.6: "BKN 008/010HTF
    # AGL" desaparecia e a app dava GO sem dizer nada). Só aviso: não muda a
    # decisão.
    # (7.5) Na área desse texto o resto do período e a linha do tempo da zona
    # não ficam mais brandos do que o pior caso (`blocos_nao_lidos`).
    for s in sem_int:
        av.append(("aviso", f"⚠️ **Intensidade não escrita** — «`{s.replace('`', '')}`»: o "
                            "GAMET não diz se é moderada (MOD) ou severa (SEV). Por "
                            "precaução, entra na decisão como **severa**. Lê o GAMET original."))
    for s in sem_fenomeno:
        av.append(("aviso", f"⚠️ **Campo não interpretado** — «`{s.replace('`', '')}`»: a "
                            "app não conseguiu ler este texto e ele **NÃO entra na "
                            "decisão**. Lê o GAMET original." + _FRASE_NAO_LIDO_75))
    # Falhar em voz alta (6.1, relatório W45 g.2): nome de campo da Secção I
    # que a app não conhece — o texto não abre campo e fica colado ao campo
    # anterior (ou é ignorado). Só aviso: não muda a decisão.
    for s in campos_desconhecidos(texto):
        av.append(("aviso", f"⚠️ **Campo desconhecido** — «`{s.replace('`', '')}`»: a app "
                            "não conhece este nome de campo e **não o lê como campo** "
                            "(o texto pode ter ficado junto do campo anterior). Lê o "
                            "GAMET original."))
    # Falhar em voz alta (3.4): a subentrada foi aplicada a toda a FIR porque
    # a área não foi lida. O texto vai como código; as interfaces escapam-no.
    for s in sem_area:
        av.append(("aviso", f"⚠️ **Área não reconhecida** em «`{s.replace('`', '')}`» — "
                            "aplicada a **toda a FIR**. Confirma no texto do GAMET onde "
                            "se aplica."))
    # Cardinal solto antes de BTN (3.5): lido de forma alargada, nunca menor
    # do que a faixa BTN — mas o piloto tem de saber que houve interpretação.
    for s, leitura in alargadas:
        av.append(("aviso", f"⚠️ **Área alargada** em «`{s.replace('`', '')}`» — cardinal "
                            f"solto antes de BTN: lido como **{leitura}** (inclui a faixa "
                            "BTN). Confirma no texto do GAMET onde se aplica."))
    av.extend(avisos_relevo(relevo, blocks))
    av.extend(avisos_coordenadas(coords_mais))
    av.extend(avisos_gralhas(texto))

    if fonte == "arquivo_hist":
        av.append(("aviso", "📚 **GAMET DO ARQUIVO — não é o GAMET actual.** Serve para rever "
                            "uma situação passada; não o uses para planear um voo."))
    elif fonte == "arquivo_recurso":
        # (7.6.3, pedido do Duarte a 22-dez-2026) A frase do intervalo antes
        # da emissão só quando o GAMET seguinte está para sair (o IPMA emite
        # cerca de 1 h antes do fim do que está em vigor e retira-o ~45 min
        # antes). Fora disso a página não trouxe o GAMET por outra razão (site
        # em baixo, página mudada): às 17:25 com o 15–21Z dizia-se "ainda não
        # publicou o novo".
        if not ipma_consultado:
            pass   # (7.6.5) aberto pelo arquivo sem tentar o IPMA: sem alerta
        elif fim and timedelta(0) <= fim - agora <= _RECURSO_PERTO_DO_FIM:
            av.append(("aviso", "🕓 **O IPMA ainda não publicou o novo GAMET** (o anterior é retirado "
                                "cerca de 45 min antes da emissão). A mostrar o **último GAMET "
                                "arquivado, ainda em vigor**. Recarrega dentro de alguns "
                                "minutos para obter o novo."))
        else:
            av.append(("aviso", "🕓 **Não foi possível obter o GAMET do IPMA** (o site não "
                                "respondeu ou a página veio sem GAMET). A mostrar o **último "
                                "GAMET arquivado, ainda em vigor** — é o mesmo que o IPMA tem "
                                "publicado. Recarrega mais tarde."))

    # SIGMETs. Três casos:
    #  · GAMET actual (IPMA ou recurso ao arquivo): os SIGMET/AIRMET em vigor
    #    AGORA — da página do IPMA e/ou do arquivo. Cobrem o caso que o GAMET
    #    não cobre: um SIGMET emitido DEPOIS do GAMET.
    #  · GAMET do arquivo: os SIGMETs arquivados em vigor durante a validade
    #    desse GAMET.
    #  · Colado ou editado: não se sabe a que momento corresponde — só conta o
    #    "SIGMET APPLICABLE" do próprio texto.
    # Desde a 3.0 cada SIGMET completo põe NO-GO só na sua área (+ margem);
    # sem área legível, ou só com o identificador do GAMET, toda a área.
    sig, air, verificado, onde, lido = [], [], False, "", ""
    if fonte in ("ipma", "arquivo_recurso") and boletins is not None:
        sig, air = active_bulletins(boletins, agora)
        # (7.6.4, decisão do Duarte a 25-dez-2026) No recurso ao arquivo só é
        # "verificado" se a página do IPMA foi vista (boletins_at): o arquivo
        # pode estar parado e não ter um SIGMET emitido depois do GAMET.
        # (7.8) Ou se a recolha viu a página há pouco e os boletins dela estão
        # no índice que a app leu.
        if fonte == "arquivo_recurso" and boletins_at is None and recolha:
            if recolha["boletins_em"] and agora - recolha["boletins_em"] <= _RECOLHA_MAX:
                boletins_at = recolha["boletins_em"]

            def _ha(h):
                idade = max(0, int((agora - h).total_seconds() // 60))
                return f"{idade // 60}h{idade % 60:02d}m" if idade >= 60 else f"{idade} min"
            if agora - recolha["em"] > _RECOLHA_MAX:
                av.append(("aviso", f"📡 **Recolha do IPMA parada há {_ha(recolha['em'])}** — a última foi a "
                                    f"{recolha['em']:%d/%m às %H:%MZ}. Pode faltar um SIGMET, um "
                                    "AIRMET ou uma emenda ao GAMET emitidos depois disso. "
                                    "Recarrega do IPMA ou confirma no Self-Briefing."))
            else:
                # Sem SIGMET conta a última página que trazia boletins, que pode ser
                # anterior à última leitura (a página vem vazia antes de cada emissão)
                h = boletins_at if boletins_at and not sig and not air else recolha["em"]
                lido = f"IPMA lido há {_ha(h)} ({h:%H:%MZ})"
        verificado = fonte == "ipma" or boletins_at is not None
        onde = ("em vigor no IPMA" if fonte == "ipma"
                else f"em vigor ({boletins_fonte or 'arquivo'})")
    elif fonte == "arquivo_hist" and indice:
        sig, air = boletins_do_periodo(indice, _iso_utc(entrada.get("inicio")),
                                       _iso_utc(entrada.get("fim")))
        verificado = True
        onde = "durante a validade deste GAMET (arquivo)"

    conhecidos = None
    if fonte in ("ipma", "arquivo_recurso") and boletins is not None:
        conhecidos = list(boletins) + list(boletins_arquivo or [])
    sblocos, sdescr = blocos_sigmet(sig, has_sigmet, sigmet_text, agora, conhecidos,
                                    (ini, fim))
    # AIRMETs (4.0, decisão do Duarte a 26-out-2026): entram na decisão com as
    # regras do GAMET, na área do AIRMET (sem margem). Mesmas fontes dos
    # SIGMETs; colado à mão não há AIRMETs.
    ablocos, aleituras = blocos_airmet(air, agora)
    regioes = compute_dynamic_regions(blocks + sblocos + ablocos)

    # (6.0) Todos os SIGMETs em vigor acima do FL195 e nenhum outro a contar:
    # informativo — não decidem, por isso não aparecem como erro.
    so_altos = (bool(sig) and all(sigmet_acima_vfr(x) is not None for x in sig)
                and not any(b.phenomenon == "SIGMET" for b in sblocos))
    # (7.0) Nenhum SIGMET a dar NO-GO e pelo menos um condicional (FL100–195).
    conds = [sigmet_condicional(x) for x in sig if sigmet_condicional(x) is not None]
    so_cond = (bool(conds) and not so_altos
               and all(sigmet_acima_vfr(x) is not None or sigmet_condicional(x) is not None
                       for x in sig)
               and not any(b.phenomenon == "SIGMET" for b in sblocos))
    if so_cond:
        av.append(("aviso",
                   f"⚠️ **{len(sig)} SIGMET {onde} — a partir do FL{min(conds):03d}: GO "
                   f"condicional abaixo do FL{min(conds) - _COND_MARGEM_FL:03d}** na área do "
                   "SIGMET (turbulência, gelo ou onda de montanha severos só acima desse "
                   "nível). Não voes acima do tecto nessa área.\n\n"
                   + "\n".join(f"- {d}" for d in sdescr)
                   + "\n\nLê o SIGMET completo:\n\n" + "\n\n".join(f"`{b}`" for b in sig)))
    elif so_altos:
        av.append(("info",
                   f"ℹ️ **{len(sig)} SIGMET {onde} — acima dos níveis VFR** (limite inferior "
                   "acima do FL195; o VFR não se faz acima do FL195, SERA.5005). Não "
                   "entra(m) na decisão.\n\n"
                   + "\n".join(f"- {d}" for d in sdescr)
                   + "\n\nLê o SIGMET completo:\n\n" + "\n\n".join(f"`{b}`" for b in sig)))
    elif sig:
        # (6.0, relatório W46 g.6) O GAMET é BLW FL150 e não tem de referir um
        # SIGMET todo acima do FL150: aí "provavelmente emitido depois dele" é
        # inexacto. Só muda o texto.
        _acima_gamet = all((nivel_inferior_estrito(x) or 0) > 150 for x in sig)
        av.append(("erro",
                   f"🚨 **{len(sig)} SIGMET {onde}**"
                   + ("" if has_sigmet else
                      " — **não referido no GAMET** (fica acima do FL150, que o GAMET não "
                      "cobre)" if _acima_gamet else
                      " — **não referido no GAMET**, provavelmente emitido depois dele")
                   + ".\n\n"
                   + "\n".join(f"- {d}" for d in sdescr)
                   + "\n\nLê o SIGMET completo:\n\n" + "\n\n".join(f"`{b}`" for b in sig)))
    if air:
        av.append(("aviso", f"⚠️ **{len(air)} AIRMET {onde}** — entra(m) na decisão com as "
                            "regras do GAMET, na área de cada um (sem margem):\n\n"
                            + "\n".join(f"- {la['descr']}" for la in aleituras)
                            + "\n\nLê o AIRMET completo:\n\n"
                            + "\n\n".join(f"`{b.replace('`', '')}`" for b in air)))
    # Falhar em voz alta (4.0): AIRMET cujo fenómeno a app não leu (MARGINAL
    # por precaução) ou cuja área não percebeu (toda a FIR).
    for la in aleituras:
        if not la["lido"] and not la["fora"]:
            av.append(("aviso", f"⚠️ **AIRMET não interpretado** — «`{la['texto'].replace('`', '')}`»: "
                                "a app não conseguiu ler o fenómeno e marcou **MARGINAL** por "
                                f"precaução (área: {la['area']}). Lê o AIRMET."))
        if not la["area_lida"]:
            av.append(("aviso", f"⚠️ **Área do AIRMET não reconhecida** — «`{la['texto'].replace('`', '')}`»: "
                                f"aplicado a **toda a FIR** ({la['area']}). Confirma no texto do "
                                "AIRMET onde se aplica."))
    if not verificado and fonte == "arquivo_recurso" and boletins is not None:
        pass   # (7.6.5, pedido do Duarte) sem alerta: a faixa diz "N/VERIF."
    elif not verificado:
        av.append(("info", "ℹ️ SIGMETs do IPMA **não verificados**: o GAMET em análise não "
                           "foi carregado do IPMA nem do arquivo nesta sessão. Só conta o "
                           "campo \"SIGMET APPLICABLE\" do próprio GAMET."))
    elif not sig and not air:
        if fonte == "arquivo_hist":
            av.append(("ok", "✅ Nenhum SIGMET/AIRMET LPPC arquivado durante a validade "
                             "deste GAMET."))
        elif lido:
            # (7.8.2, pedido do Duarte) uma só linha, sem repetir a hora
            av.append(("ok", f"✅ Sem SIGMET/AIRMET em vigor · {lido}."))
            lido = ""
        elif boletins_at:
            av.append(("ok", f"✅ Sem SIGMET/AIRMET LPPC em vigor "
                             f"({boletins_fonte or 'página do IPMA'}, "
                             f"verificado às {boletins_at:%H:%MZ})."))

    if lido:
        av.append(("ok", f"📡 {lido}."))

    if has_sigmet:
        coberto = not any("GAMET, sem área" in b.value for b in sblocos)
        # (7.6.1; GAMET real 191500/192100 de 19-dez-2026: U02 terminado às 16Z e
        # o U05, FL160/400, em vigor às 20Z — o aviso dava ao U02 o nível do U05)
        # Um SIGMET referido que se sabe terminado diz sempre "já não está em
        # vigor", haja ou não outros; o aviso dos restantes fala só deles.
        # Só texto: regiões e faixa não dependem disto.
        ids_ref = ids_sigmet_aplicavel(sigmet_text) or []
        fins = [(i, d) for i in dict.fromkeys(ids_ref) for d in sdescr
                if d.startswith(f"SIGMET {i} referido no GAMET já não está em vigor")]
        restantes = [i for i in dict.fromkeys(ids_ref) if i not in {i for i, _ in fins}]
        if fins:
            nomes = (sigmet_text if not restantes and len(set(ids_ref)) == len(ids_ref)
                     else _juntar([i for i, _ in fins]))
            av.append(("aviso",
                       f"⚠️ **O GAMET refere o SIGMET {nomes}, que já não está em vigor.** "
                       + ". ".join(d for _, d in fins) + ". "
                       + ("O que está em vigor vem no aviso acima." if sig else
                          "Confirma no IPMA que não há outro SIGMET.")))
        txt_ref = _juntar(restantes) if fins else sigmet_text
        # Nível do aviso: só o dos SIGMETs referidos (não o de outros em vigor)
        nref = [(sigmet_condicional(x), sigmet_acima_vfr(x)) for x in sig
                if sigmet_id(x) in restantes]
        conds_ref = [c for c, _ in nref if c is not None]
        altos_ref = bool(nref) and all(a is not None for _, a in nref)
        if fins and not restantes:
            pass
        elif so_cond and coberto and not altos_ref:
            fl = min(conds_ref or conds)
            av.append(("aviso",
                       f"⚠️ **O GAMET refere o SIGMET {txt_ref}, a partir do "
                       f"FL{fl:03d}.** GO condicional abaixo do "
                       f"FL{fl - _COND_MARGEM_FL:03d} na sua área — ver acima. "
                       "Consulta o SIGMET completo antes de voar; esta app não o substitui."))
        elif (so_altos or (so_cond and altos_ref)) and coberto:
            av.append(("aviso",
                       f"⚠️ **O GAMET refere o SIGMET {txt_ref}, todo acima dos níveis VFR "
                       "(limite inferior acima do FL195).** Não entra na decisão — ver acima. "
                       "Consulta o SIGMET completo antes de voar; esta app não o substitui."))
        else:
            av.append(("erro",
                       f"🚨 **SIGMET APLICÁVEL A ESTE GAMET ({txt_ref}).** "
                       + ("A área vem do SIGMET completo, acima. " if coberto else
                          "Sem o texto completo do SIGMET, a decisão foi forçada a NO-GO em "
                          "toda a área. ")
                       + "Consulta o SIGMET completo antes de voar; esta app não o substitui."))

    # A faixa nunca diz NIL se os SIGMETs não foram verificados
    if so_cond:
        r["faixa_sig"] = (f"≥ FL{min(conds):03d}", GO_COND)   # (7.0) só condicionais
    elif so_altos:
        r["faixa_sig"] = ("ACIMA FL195", None)       # (6.0) só informativos
    elif sig or any(b.phenomenon == "SIGMET" for b in sblocos):
        r["faixa_sig"] = ("ACTIVO", "NO-GO")
    elif verificado:
        r["faixa_sig"] = ("NIL", "GO")
    else:
        r["faixa_sig"] = ("N/VERIF.", None)

    if looks_unparseable(texto):
        av.append(("erro",
                   "⚠️ **Nenhum campo meteorológico reconhecido no texto.** "
                   "Isto pode significar que o GAMET está incompleto, mal colado, "
                   "ou num formato não suportado — **não** que as condições estão "
                   "calmas. Confirma o texto antes de confiar na decisão abaixo."))
    nb = _aviso_nuvens_baixas(texto)
    if nb:
        av.append(nb)
    ventos = check_strong_wind(wind)
    if ventos:
        av.append(("aviso",
                   "💨 **Vento forte reportado a 1000ft AGL** (aviso geral — não "
                   "afecta a decisão GO/MARGINAL/NO-GO nem está atribuído a uma "
                   "região específica, já que o vento é reportado por estação "
                   "pontual, não por área). Confirma os limites de vento cruzado "
                   "da tua aeronave:\n\n" + "\n".join(f"- {w}" for w in ventos)))

    area = FIR_POLYGON.area
    por_dec = {}
    for g in regioes:
        por_dec[g["decision"]] = por_dec.get(g["decision"], 0) + g["polygon"].area
    r.update(regioes=regioes, por_dec=por_dec, area=area, fz=fz, qnh=qnh, wind=wind,
             sigmets=sig, airmets=air, airmet_leituras=aleituras,
             sigmet_gamet=has_sigmet, verificado=verificado)
    # Resto do período (4.2): só informativo; o veredicto e as regiões acima
    # continuam a ser o pior caso de todo o período.
    # (7.5) Cópias dos blocos com janela na área dos textos não lidos: contam
    # sempre no resto do período e na linha do tempo; nunca nas regiões acima.
    copias = blocos_nao_lidos(blocks, nao_lidos, ini, fim)
    r["blocos_nao_lidos"] = copias
    r["areas_nao_lidas"] = nao_lidos
    resto = (resto_do_periodo(blocks, sblocos + ablocos + copias, ini, fim, agora)
             if activo else None)
    if resto:
        resto["por_regiao"] = [resto_da_regiao(resto, g) for g in regioes]
    r["resto"] = resto
    # (5.1.2) Os blocos que entraram nas regiões — só para o briefing dizer de
    # onde vem a base (LCA, AMSL convertida, sem referência); não decidem nada.
    r["blocos"] = blocks + sblocos + ablocos
    r["n_blocos_gamet"] = len(blocks)
    return r


# -------------------------------------------------
# UI — COMPONENTES HTML (2.2)
# -------------------------------------------------
# Funções puras que devolvem HTML para o briefing (testáveis sem Streamlit).
# Todo o texto vindo do GAMET passa por html.escape. As classes gv-* estão
# em _CSS, no início da app.

_DEC_ORDEM = ("NO-GO", "MARGINAL", GO_COND, "GO")
_DEC_BARRA = {"NO-GO": "#E5534B", "MARGINAL": "#E3B341", GO_COND: "#3B82F6", "GO": "#3FB970"}
_DEC_FUNDO = {"NO-GO": ("#3A1414", "#7A2A26", "#FF8A80"),
              "MARGINAL": ("#3D3110", "#7A6420", "#F5CF6B"),
              GO_COND: ("#10223F", "#2B4F8F", "#8DB6FF"),
              "GO": ("#11301F", "#23683F", "#6FD39A")}


def _e(txt):
    return html.escape(str(txt), quote=True)


def _classe_dec(dec):
    """Classe CSS de uma decisão ("GO COND." → "GO-COND")."""
    return re.sub(r"[^A-Z0-9-]", "", str(dec).upper().replace(" ", "-"))


def html_chip(dec):
    return f'<span class="gv-chip gv-{_classe_dec(dec)}">{_e(dec)}</span>'


def html_faixa(validade, expira, sigmet, sigmet_dec=None):
    """Faixa de 3 colunas: validade, tempo até expirar, estado dos SIGMETs.
    sigmet_dec colore o valor do SIGMET (NO-GO = activo, GO = nenhum)."""
    cor = _DEC_FUNDO[sigmet_dec][2] if sigmet_dec in _DEC_FUNDO else "#E6EDF3"
    # (7.4.2) GAMET que ainda não entrou em vigor: "ENTRA EM VIGOR · ÀS 09Z"
    rot_exp = "EXPIRA"
    if str(expira).startswith("ENTRA ÀS "):
        rot_exp, expira = "ENTRA EM VIGOR", str(expira)[len("ENTRA "):]
    return (
        '<div class="gv-faixa">'
        f'<div><span class="gv-k">VÁLIDO</span><span class="gv-v">{_e(validade)}</span></div>'
        f'<div><span class="gv-k">{rot_exp}</span><span class="gv-v">{_e(expira)}</span></div>'
        f'<div><span class="gv-k">SIGMET</span><span class="gv-v" style="color:{cor}">{_e(sigmet)}</span></div>'
        '</div>')


def html_resto(resto, pior):
    """(4.2) Linha secundária "Resto do período (12–15Z): GO · pior do período:
    MARGINAL". `resto` = (janela, decisão) ou None. Só aparece se a decisão do
    resto for MENOS severa do que `pior` (o veredicto principal); senão "".
    Nunca substitui o veredicto principal."""
    if not resto or resto[1] not in _DEC_GRAV or pior not in _DEC_GRAV:
        return ""
    janela, dec = resto
    if _DEC_GRAV[dec] >= _DEC_GRAV[pior]:
        return ""
    return (f'<div class="gv-resto">Resto do período ({_e(janela)}): '
            f'<b>{_e(dec)}</b> · pior do período: {_e(pior)}</div>')


def html_veredicto(area_por_dec, area_total, resto=None, porque=""):
    """Cartão do veredicto global: pior decisão, % da FIR e barra. `resto`
    (4.2): (janela, decisão do resto do período) — linha secundária. `porque`
    (5.1): uma frase com o motivo principal (porque_veredicto)."""
    pct = {d: 100 * area_por_dec.get(d, 0) / area_total for d in _DEC_ORDEM}
    pior = next((d for d in _DEC_ORDEM if area_por_dec.get(d)), "GO")
    fundo, borda, cor = _DEC_FUNDO[pior]
    if pior == "GO":
        titulo = (f'<span class="gv-big" style="color:{cor}">GO</span> '
                  '<span>— condições favoráveis em toda a FIR</span>')
    else:
        titulo = (f'<span class="gv-big" style="color:{cor}">{pior}</span> '
                  f'<span class="gv-mono">em {pct[pior]:.0f}% da FIR</span>')
    barra = "".join(
        f'<div style="width:{pct[d]:.2f}%;background:{_DEC_BARRA[d]}"></div>'
        for d in _DEC_ORDEM if area_por_dec.get(d))
    leg = "".join(f"<span>{d} {pct[d]:.0f}%</span>" for d in _DEC_ORDEM if area_por_dec.get(d))
    rotulo = ", ".join(f"{d} {pct[d]:.0f}%" for d in _DEC_ORDEM if area_por_dec.get(d))
    return (
        f'<div class="gv-veredicto" style="background:{fundo};border:1px solid {borda}">'
        f'<div style="display:flex;align-items:baseline;gap:10px;flex-wrap:wrap">{titulo}</div>'
        + (f'<div class="gv-porque">{_e(porque)}</div>' if porque else "")
        + f'<div class="gv-barra" role="img" aria-label="{_e(rotulo)}">{barra}</div>'
        f'<div class="gv-leg">{leg}</div>{html_resto(resto, pior)}</div>')


def _camadas(vals, layers, parcial):
    txt = ", ".join(
        f"{v} ({layers[i]}){_trend_icon(layers[i])}" if i < len(layers) and layers[i] else v
        for i, v in enumerate(vals))
    return txt + (" (parte da zona)" if parcial else "")


def _cb_ts(region):
    if region.get("ts"):
        return ", ".join(_ts_label(v) for v in region["ts"])
    motivos = [str(r) for r in region.get("reasons", [])]
    if any(re.match(r"(?:AIRMET \S+ — )?CB\b", r) for r in motivos):
        return "CB"
    if any(re.match(r"(?:AIRMET \S+ — )?CB\b", _sem_parcial(r)) for r in motivos):
        return "CB (parte da zona)"      # 4.7.3: só numa parte da região
    return "—"


def html_regiao(region, pct, notas=(), resto=None):
    """Cartão de uma região: nome, % da FIR, decisão, VIS/BASE/CB-TS e o resto.
    `resto` (4.2): (janela, decisão do resto do período) — linha secundária."""
    vis = f"{region['vis']}M" if region.get("vis") is not None else "—"
    base = f"{region['base']}FT" if region.get("base") is not None else "—"
    det = []
    if region.get("turb"):
        det.append(f"TURB {_camadas(region['turb'], region.get('turb_layers', []), region.get('turb_parcial'))}")
    if region.get("ice"):
        det.append(f"ICE {_camadas(region['ice'], region.get('ice_layers', []), region.get('ice_parcial'))}")
    if region.get("va"):
        det.append("VA — CINZAS VULCÂNICAS")
    if region.get("mt_obsc"):
        det.append("MT OBSC — MONTANHAS OBSCURECIDAS")
    partes = []
    if region.get("reasons"):
        partes.append(" · ".join(_e(r) for r in region["reasons"]))
    if det:
        partes.append('<span class="gv-mono">' + " · ".join(_e(d) for d in det) + "</span>")
    if notas:
        partes.append('<span class="gv-mono">Alcance restrito: '
                      + " · ".join(_e(n) for n in notas) + "</span>")
    det_html = ('<div class="gv-det">' + "<br>".join(partes) + "</div>") if partes else ""
    return (
        '<div class="gv-card">'
        '<div class="gv-rtop"><div style="display:flex;flex-direction:column;gap:2px;min-width:0">'
        f'<span class="gv-rnome">{_e(region["label"])}</span>'
        f'<span class="gv-k">{pct:.0f}% DA FIR</span>{html_resto(resto, region["decision"])}'
        f'</div>{html_chip(region["decision"])}</div>'
        '<div class="gv-metr">'
        f'<div><span class="gv-k">VIS</span><span class="gv-v">{_e(vis)}</span></div>'
        f'<div><span class="gv-k">BASE AGL</span><span class="gv-v">{_e(base)}</span></div>'
        f'<div><span class="gv-k">CB/TS</span><span class="gv-v">{_e(_cb_ts(region))}</span></div>'
        f'</div>{det_html}</div>')


def html_aerodromo(nome, region, resto=None):
    """Resultado da consulta rápida: zona e decisão do aeródromo escolhido.
    `resto` (4.2): (janela, decisão do resto do período) — linha secundária."""
    if region is None:
        return (f'<div class="gv-ad"><span class="gv-det" style="border:0;padding:0">'
                f'{_e(nome)} está fora da área coberta por este GAMET.</span></div>')
    motivos = "; ".join(region.get("reasons") or []) or "sem fenómenos significativos"
    return (
        '<div class="gv-ad"><div style="display:flex;flex-direction:column;gap:2px;min-width:0">'
        f'<span style="font-size:14px;color:#E6EDF3">{_e(nome)}: {_e(region["decision"])}'
        f'{_e(_txt_tecto(region))}</span>'
        f'<span class="gv-mono" style="font-size:12px;color:#8FA3B5">{_e(motivos)}</span>'
        f'{html_resto(resto, region["decision"])}</div>'
        f'{html_chip(region["decision"])}</div>')


# -------------------------------------------------
# BRIEFING 5.1 — mapa em destaque, zonas numeradas e quadro por fenómeno
# -------------------------------------------------
# Pedido do Duarte a 17-nov-2026 (maqueta "Briefing VFR — novo design", 2.ª
# proposta). SÓ APRESENTAÇÃO: as regiões, decisões, motivos e avisos vêm do
# motor tal como estão; aqui só se numeram, arrumam e escrevem por extenso.
#   · Zonas numeradas de norte para sul (zona 1 = a mais a norte), só o número.
#   · Quadro: uma linha por fenómeno com dados em alguma zona, uma coluna por
#     zona; a cor de cada célula diz o que esse motivo causa (NO-GO/MARGINAL)
#     ou que é só informativo. O nível vem do TEXTO do motivo que decision()
#     escreveu (limiar incluído) — `test_v51` verifica em todo o arquivo que o
#     pior nível de cada região é exactamente a decisão da região.
#   · Avisos: título curto + etiqueta; o texto completo fica a um toque.
#   · A base das nuvens diz sempre "AGL" (5.1.1, pedido do Duarte a 18-nov-2026):
#     a base que decide é AGL — as AMSL já vêm convertidas contra o MEF.

_NIVEL_GRAV = {"INFO": 0, GO_COND: 1, "MARGINAL": 2, "NO-GO": 3}

# (chave, rótulo da linha) — pela ordem do quadro
_QUADRO_LINHAS = (
    ("SIGMET", "SIGMET"),
    ("AIRMET", "AIRMET por ler"),
    ("BASE", "Base das nuvens"),
    ("VIS", "Visibilidade"),
    ("PRECIP", "Precipitação"),
    ("TS", "Trovoada"),
    ("CB", "CB"),
    ("TURB", "Turbulência"),
    ("ICE", "Gelo"),
    ("MTW", "Onda de montanha"),
    ("WSPD", "Vento à superfície"),
    ("SIGWX", "Fenómenos severos"),
    ("MT_OBSC", "Montanhas obscurecidas"),
    ("VA", "Cinzas vulcânicas"),
    ("VENTO1000", "Vento a 1000 ft"),
    ("OUTRO", "Outros"),
)
_QUADRO_ROTULO = dict(_QUADRO_LINHAS)


def zonas_ordem(regions):
    """(5.1) Índices das regiões de norte para sul: a zona 1 é a do centróide
    mais a norte (empate: a mais a oeste). Determinístico para o mesmo GAMET."""
    def chave(i):
        c = regions[i]["polygon"].centroid
        return (-round(c.y, 6), round(c.x, 6), i)
    return sorted(range(len(regions)), key=chave)


# (7.9, pedido do Duarte a 2-jan-2027: "para um país como Portugal, são muitas
# zonas") Zonas vizinhas com a mesma decisão durante todo o período são uma só
# mancha no mapa, com as partes 1A, 1B… (os motivos mudam de uma para a outra).
# Só apresentação: as regiões, as decisões e os motivos do motor não mudam.
_ZONA_TOQUE_GRAUS = 0.05     # fronteira comum mínima (~5 km) para juntar
_FAIXA_TERRA_MAX = 0.01      # fracção em terra até à qual uma zona é "só mar"


def _letra_parte(k):
    """0 → A, 25 → Z, 26 → AA."""
    txt = ""
    k += 1
    while k:
        k, resto = divmod(k - 1, 26)
        txt = chr(65 + resto) + txt
    return txt


def _tocam_se(a, b, minimo=_ZONA_TOQUE_GRAUS, eps=1e-3):
    """As duas áreas têm uma fronteira comum de pelo menos `minimo` graus."""
    return a.buffer(eps).intersection(b.buffer(eps)).area > 2 * eps * minimo


def _motivos_plenos(region):
    return {m for m in region.get("reasons") or [] if not m.startswith(_MOTIVO_PARCIAL)}


def _motivos_sem_prefixo(region):
    return {m[len(_MOTIVO_PARCIAL):] if m.startswith(_MOTIVO_PARCIAL) else m
            for m in region.get("reasons") or []}


def _pedacos_da_faixa(faixa, vizinhas, serve):
    """{índice: geometria} — a faixa de mar repartida pelas zonas `vizinhas`
    ({índice: polígono}): cortada pelos limites delas e cada pedaço dado à mais
    próxima das que `serve(índice, pedaço)` aceita. Um pedaço sem nenhuma → None
    (a faixa não se junta)."""
    x0, y0, x1, y1 = faixa.bounds
    xs, ys = {x0, x1}, {y0, y1}
    for g in vizinhas.values():
        a, b, c, d = g.bounds
        xs |= {v for v in (a, c) if x0 < v < x1}
        ys |= {v for v in (b, d) if y0 < v < y1}
    xs, ys = sorted(xs), sorted(ys)
    saida = defaultdict(list)
    for xa, xb in zip(xs, xs[1:]):
        for ya, yb in zip(ys, ys[1:]):
            ped = _clean_poly(faixa.intersection(box(xa, ya, xb, yb)))
            for g in (ped.geoms if isinstance(ped, MultiPolygon) else [ped]):
                if g.is_empty or g.area <= 1e-9:
                    continue
                c = g.centroid
                aceites = [i for i in vizinhas if serve(i, g)]
                if not aceites:
                    return None
                saida[min(aceites, key=lambda i: (round(vizinhas[i].distance(c), 6), i))].append(g)
    return {i: _clean_poly(unary_union(gs)) for i, gs in saida.items()}


def zonas_mapa(r):
    """(7.9) Como as regiões de analisar_gamet se mostram: {"ordem": [índices],
    "rotulos": ["1A", "1B", "2"…] (a par da ordem), "grupos": [[índices]…],
    "poligono": {índice: área a desenhar}, "faixas": {índice: [índices das
    faixas de mar que mostra]}}. Duas zonas ficam no mesmo grupo se se tocam e
    têm a mesma decisão em todos os troços do período. Uma zona só de mar e sem
    aeródromos junta-se às vizinhas do grupo (deixa de ter número) só se tudo o
    que lá conta também contar na vizinha que a recebe; senão é uma parte como
    as outras. Calculado uma vez por análise (guardado em `r`)."""
    if "_zonas_mapa" in r:
        return r["_zonas_mapa"]
    regs = r.get("regioes") or []
    pol = [g["polygon"] for g in regs]
    igual = [(g["decision"], tuple(linha_da_regiao(r, i) or ())) for i, g in enumerate(regs)]
    mar = [i for i, g in enumerate(regs)
           if pol[i].intersection(LAND_POLYGON).area <= _FAIXA_TERRA_MAX * pol[i].area
           and not _pontos_da_regiao(regs, g)]
    blocos = list(r.get("blocos") or []) + list(r.get("blocos_nao_lidos") or [])

    def conta(b, g, fraccao):
        return b.polygon.intersection(g).area > fraccao * g.area

    poligono, faixas, absorvidas = dict(enumerate(pol)), {}, set()
    for k in mar:
        viz = {i: pol[i] for i in range(len(regs))
               if i not in mar and igual[i] == igual[k] and _tocam_se(pol[i], pol[k])}
        if not viz:
            continue
        plenos = _motivos_plenos(regs[k])
        ped = _pedacos_da_faixa(pol[k], viz, lambda i, g: (
            plenos <= _motivos_plenos(regs[i])
            and all(conta(b, pol[i], 0.5) for b in blocos if conta(b, g, 0.02))))
        if not ped or not _motivos_sem_prefixo(regs[k]) <= set().union(
                *(_motivos_sem_prefixo(regs[i]) for i in ped)):
            continue
        absorvidas.add(k)
        for i, g in ped.items():
            poligono[i] = _clean_poly(unary_union([poligono[i], g.buffer(1e-6)]))
            faixas.setdefault(i, []).append(k)

    por_ver = [i for i in zonas_ordem(regs) if i not in absorvidas]
    poligono = {i: poligono[i] for i in por_ver}
    grupos = []
    while por_ver:
        grupo, fila = [], [por_ver.pop(0)]
        while fila:
            i = fila.pop()
            grupo.append(i)
            perto = [j for j in por_ver if igual[j] == igual[i]
                     and _tocam_se(poligono[i], poligono[j])]
            fila += perto
            por_ver = [j for j in por_ver if j not in perto]
        grupos.append(grupo)
    posicao = {i: k for k, i in enumerate(zonas_ordem(regs))}
    grupos = [sorted(g, key=posicao.get) for g in grupos]

    def norte(g):
        c = unary_union([poligono[i] for i in g]).centroid
        return (-round(c.y, 6), round(c.x, 6), g[0])
    grupos.sort(key=norte)
    ordem, rotulos = [], []
    for n, g in enumerate(grupos, 1):
        for k, i in enumerate(g):
            ordem.append(i)
            rotulos.append(f"{n}{_letra_parte(k)}" if len(g) > 1 else str(n))
    r["_zonas_mapa"] = {"ordem": ordem, "rotulos": rotulos, "grupos": grupos,
                        "poligono": poligono, "faixas": faixas}
    return r["_zonas_mapa"]


def nota_faixa_mar(r, i):
    """(7.9) Frase do painel quando a zona `i` mostra também uma faixa de mar
    sem aeródromos: o que conta na zona mas não está previsto lá."""
    regs = r.get("regioes") or []
    ks = zonas_mapa(r)["faixas"].get(i)
    if not ks:
        return ""
    la = set().union(*(_motivos_sem_prefixo(regs[k]) for k in ks))
    nomes = []
    for m in regs[i].get("reasons") or []:
        if m not in la and not m.startswith(_MOTIVO_PARCIAL):
            nome = _QUADRO_ROTULO.get(classificar_motivo(m)["linha"], "Outros").lower()
            if nome not in nomes:
                nomes.append(nome)
    txt = ("Inclui a faixa de mar ao largo, sem aeródromos e com a mesma decisão "
           f"({regs[i]['decision']})")
    return txt + (f"; lá não está prevista esta condição: {_juntar(nomes)}." if len(nomes) == 1
                  else f"; lá não estão previstas: {_juntar(nomes)}." if nomes else ".")


def classificar_motivo(motivo):
    """(5.1) Lê um motivo escrito por decision() e devolve a linha do quadro,
    o nível que esse motivo causa e o valor curto para a célula:
    {"linha", "nivel" (NO-GO/MARGINAL ou None se desconhecido), "valor",
     "limite" (ex.: "500 ft"), "parcial", "origem", "texto"}."""
    texto = str(motivo)
    t, parcial, origem = texto, False, ""
    if t.startswith(_MOTIVO_PARCIAL):
        t, parcial = t[len(_MOTIVO_PARCIAL):], True
    mo = re.match(r"(AIRMET \S+) — (.*)$", t, re.S)
    if mo:
        origem, t = mo.group(1), mo.group(2)
    c = {"linha": "OUTRO", "nivel": None, "valor": t, "limite": "",
         "parcial": parcial, "origem": origem, "texto": texto}
    # (7.0) "… — GO abaixo do FLnnn": o mesmo motivo, mas dá GO COND.
    mc = _COND_NOTA_RE.search(t)
    if mc:
        c = classificar_motivo(texto[:len(texto) - len(mc.group(0))])
        if c["nivel"] == "NO-GO":
            c.update(nivel=GO_COND, limite=f"FL{mc.group(1)}", texto=texto)
        else:
            c.update(nivel=None, texto=texto)   # forma inesperada → desconhecido
        return c

    m = re.match(r"VIS(?: \(LCA\)| LCA)? (\d+)m < (\d+)m", t)
    if m:
        local = "LCA" in t.split("<")[0] or "(local)" in t
        lim = int(m.group(2))
        c.update(linha="VIS", valor=f"{m.group(1)} m" + (" (local)" if local else ""),
                 limite=f"{lim} m",
                 nivel="NO-GO" if lim <= 1500 and not local else "MARGINAL")
        return c
    m = re.match(r"BASE (\d+)ft < (\d+)ft", t)
    if m:
        lim = int(m.group(2))
        c.update(linha="BASE", valor=f"{m.group(1)} ft AGL", limite=f"{lim} ft",
                 nivel="NO-GO" if lim <= 500 else "MARGINAL")
        return c
    if t.startswith("VA"):
        c.update(linha="VA", valor="sim", nivel="NO-GO")
        return c
    if t.startswith("MT OBSC"):
        c.update(linha="MT_OBSC", valor="sim", nivel="NO-GO")
        return c
    m = re.match(r"TS (\S+)( \(risco alto\))?$", t)
    if m:
        c.update(linha="TS", valor=m.group(1),
                 nivel="NO-GO" if m.group(2) else "MARGINAL")
        return c
    m = re.match(r"(TURB|ICE) SEV(?: (.+?))? — risco severo$", t)
    if m:
        c.update(linha=m.group(1), valor="SEV" + (f" {m.group(2)}" if m.group(2) else ""),
                 nivel="NO-GO")
        return c
    m = re.match(r"SFC WSPD (\d+)KT", t)
    if m:
        c.update(linha="WSPD", valor=f"{m.group(1)} kt", limite="30 kt", nivel="NO-GO")
        return c
    m = re.match(r"MTW (SEV|MOD)(?: (.+?))? \(onda de montanha\)", t)
    if m:
        c.update(linha="MTW", valor=m.group(1) + (f" {m.group(2)}" if m.group(2) else ""),
                 nivel="NO-GO" if m.group(1) == "SEV" else "MARGINAL")
        return c
    m = re.match(r"CB (.+?) \(cumulonimbos(, risco alto)?\)$", t)
    if m:
        c.update(linha="CB", valor=m.group(1), nivel="NO-GO" if m.group(2) else "MARGINAL")
        return c
    m = re.match(r"SIGWX (.+)$", t)
    if m:
        codigos = re.findall(r"\b([A-Z]{2,4}) \(", m.group(1))
        c.update(linha="SIGWX", valor=", ".join(codigos) or m.group(1), nivel="NO-GO")
        return c
    m = re.match(r"AIRMET (\S+) não interpretado", t)
    if m:
        c.update(linha="AIRMET", valor=m.group(1), nivel="MARGINAL")
        return c
    m = re.match(r"SIGMET (\S+)", t)
    if m:
        alto = t.endswith(" " + _SIGMET_ALTO_NOTA)        # (6.0) informativo
        c.update(linha="SIGMET", valor=m.group(1), nivel="INFO" if alto else "NO-GO")
        return c
    return c


def info_base(region, blocos):
    """(5.1.2, pedido do Duarte a 18-nov-2026) De onde vem a base de nuvem que
    a região mostra: {"lca": bool, "amsl": ft AMSL ou None, "sem_ref": bool},
    ou {} se não se sabe. Procura, entre os blocos de base que tocam a região,
    os que dão exactamente a base dela (AGL tal como vem; AMSL convertida pelo
    MEF de cada quadrícula da sobreposição, como em compute_dynamic_regions).
    Só diz "local" se TODOS esses blocos forem LCA; só diz AMSL ou "sem
    referência" se nenhum bloco AGL explícito der a mesma base. Não muda
    decisões — é só texto."""
    base = region.get("base")
    if base is None or not blocos:
        return {}
    poly = region["polygon"]
    lca, achou, amsl, agl_expl, agl_sem = True, False, [], False, False
    ates, amsl_ate = [], []   # (7.2) fim do intervalo das bases que dão a base
    for b in blocos:
        if b.phenomenon not in ("BASE_AGL", "BASE_AMSL"):
            continue
        inter = b.polygon.intersection(poly)
        if inter.is_empty or inter.area <= 1e-9:
            continue
        if b.phenomenon == "BASE_AGL":
            if b.value != base:
                continue
            if getattr(b, "sem_ref", False):
                agl_sem = True
            else:
                agl_expl = True
            ates.append(getattr(b, "base_max", 0) or b.value)
        else:
            ks = [k for k in _tiles_touching(inter) if k in _TERRAIN_MAX_FT
                  and max(0, round(b.value - _TERRAIN_MAX_FT[k])) == base]
            if not ks:
                continue
            amsl.append(b.value)
            amsl_ate.append(getattr(b, "base_max", 0) or b.value)
            ates.extend(max(0, round((getattr(b, "base_max", 0) or b.value)
                                     - _TERRAIN_MAX_FT[k])) for k in ks)
        achou = True
        lca = lca and b.qualifier == "LCA"
    if not achou:
        return {}
    ate = max(ates) if ates else None
    return {"lca": lca, "amsl": (min(amsl) if amsl and not agl_expl and not agl_sem else None),
            "amsl_ate": (max(amsl_ate) if amsl and not agl_expl and not agl_sem
                         and max(amsl_ate) > min(amsl) else None),
            "sem_ref": agl_sem and not agl_expl, "base": base,
            "ate": (ate if ate is not None and ate > base else None)}


def _com_info_base(c, info):
    """(5.1.2) Junta a origem da base ao motivo classificado: valor curto para
    a célula do quadro e valor longo para o texto por extenso."""
    if c["linha"] != "BASE" or not info:
        return c
    c = dict(c)
    # (7.2, pedido do Duarte a 29-nov-2026) Intervalo das bases escrito no
    # GAMET ("200–800 ft AGL"); a decisão usa a base mais baixa.
    if info.get("ate") is not None and info.get("base") is not None:
        c["valor"] = re.sub(rf"^{info['base']} ft\b", f"{info['base']}–{info['ate']} ft",
                            c["valor"])
    curto, longo = [], []
    if info.get("lca"):
        curto.append("local"); longo.append("local")
    if info.get("amsl") is not None:
        curto.append("de AMSL")
        am = (f"{info['amsl']}–{info['amsl_ate']}" if info.get("amsl_ate")
              else f"{info['amsl']}")
        longo.append(f"{am} ft AMSL no GAMET, junto ao relevo")
    if info.get("sem_ref"):
        curto.append("sem ref.")
        longo.append("sem referência no GAMET, lida como AGL")
    if curto:
        c["longo"] = f"{c['valor']} ({'; '.join(longo)})"
        c["valor"] = f"{c['valor']} ({', '.join(curto)})"
    return c


_SIGMET_FEN_RE = re.compile(
    r"\b(?:(OBSC|EMBD|FRQ|SQL)\s+TS(GR)?|SEV\s+(TURB|ICE(?:\s*\(FZRA\))?|MTW)"
    r"|HVY\s+(DS|SS)|(VA(?:\s+ERUPTION|\s+CLD)?)|(TC)|(RDOACT\s+CLD))(?!\w)")
_SIGMET_TS_PT = {"OBSC": "trovoada obscurecida", "EMBD": "trovoada embebida",
                 "FRQ": "trovoada frequente", "SQL": "linha de borrasca com trovoada"}
_SIGMET_SEV_PT = {"TURB": "turbulência severa", "MTW": "onda de montanha severa"}


def _fen_sigmet_pt(texto):
    """(5.1.5) Fenómeno de um SIGMET em português ("turbulência severa",
    "trovoada embebida com granizo"…) e o código curto do texto ("SEV TURB").
    Fenómeno que não conhece → (None, None)."""
    m = _SIGMET_FEN_RE.search(texto or "")
    if not m:
        return None, None
    ts, gr, sev, hvy, va, tc, rd = m.groups()
    if ts:
        pt = _SIGMET_TS_PT[ts] + (" com granizo" if gr else "")
    elif sev:
        pt = ("gelo severo" + (" (chuva gelada)" if "FZRA" in sev else "")
              if sev.startswith("ICE") else _SIGMET_SEV_PT[sev])
    elif hvy:
        pt = "tempestade de poeira forte" if hvy == "DS" else "tempestade de areia forte"
    elif va:
        pt = "cinzas vulcânicas"
    elif tc:
        pt = "ciclone tropical"
    else:
        pt = "nuvem radioactiva"
    return pt, re.sub(r"\s+", " ", m.group(0))


def _nivel_pt(n):
    return "a superfície" if n == "SFC" else (f"FL{int(n[2:]):03d}" if n.startswith("FL")
                                              else f"{int(n[:-2])} ft")


def descrever_sigmet(texto):
    """(5.1.5, pedido do Duarte a 19-nov-2026) O que um SIGMET avisa, por
    extenso: fenómeno, observado ou previsto, níveis, movimento e evolução —
    ex.: "turbulência severa prevista, FL220–FL430, desloca-se para E a 40 kt,
    a intensificar". Só lê o texto: não muda a área nem a decisão. Partes que
    não lê ficam de fora (o texto completo continua no aviso do SIGMET)."""
    t = re.sub(r"\s+", " ", (texto or "").upper())
    fen, _ = _fen_sigmet_pt(t)
    partes = []
    if fen:
        obs = re.search(r"\b(OBS|FCST)\b", t)
        if obs:
            # concordância: "gelo severo previsto", "cinzas vulcânicas previstas"
            fim = ("as" if fen.startswith("cinzas") else
                   "o" if fen.split()[0] in ("gelo", "ciclone") else "a")
            fen += (" observad" if obs.group(1) == "OBS" else " previst") + fim
        partes.append(fen)
    nv = r"(SFC|FL\d{2,3}|\d{3,5}FT)"
    m = re.search(rf"\bTOP\s+(ABV|BLW)?\s*FL(\d{{2,3}})\b", t)
    m2 = re.search(rf"\b{nv}/(?:FL)?(\d{{2,3}}|\d{{3,5}}FT)\b", t)
    m3 = re.search(r"\b(ABV|BLW)\s+FL(\d{2,3})\b", t)
    if m2:
        a, b = m2.group(1), m2.group(2)
        b = b if b.endswith("FT") else f"FL{b}"
        partes.append(f"da superfície ao {_nivel_pt(b)}" if a == "SFC"
                      else f"{_nivel_pt(a)}–{_nivel_pt(b)}")
    elif m:
        q = {"ABV": "acima do ", "BLW": "abaixo do "}.get(m.group(1) or "", "")
        partes.append(f"topo {q}FL{int(m.group(2)):03d}")
    elif m3:
        partes.append(("acima do " if m3.group(1) == "ABV" else "abaixo do ")
                      + f"FL{int(m3.group(2)):03d}")
    mv = re.search(r"\bMOV\s+([NSEW]{1,3})\s+(\d{1,3})\s*(KT|KMH)\b", t)
    if mv:
        partes.append(f"desloca-se para {mv.group(1)} a {int(mv.group(2))} "
                      f"{'kt' if mv.group(3) == 'KT' else 'km/h'}")
    elif re.search(r"\bSTNR\b", t):
        partes.append("estacionário")
    ev = re.search(r"\b(INTSF|WKN|NC)\s*=?\s*$", t)
    if ev:
        partes.append({"INTSF": "a intensificar", "WKN": "a enfraquecer",
                       "NC": "sem alteração"}[ev.group(1)])
    return ", ".join(partes)


def _com_info_sigmet(c, blocos):
    """(5.1.5) Junta ao motivo "SIGMET Xnn" o que o SIGMET avisa: no quadro o
    código curto ("U01 SEV TURB"), por extenso a descrição (`descrever_sigmet`).
    Sem o texto do SIGMET (só referido no GAMET), diz isso."""
    if c["linha"] != "SIGMET":
        return c
    c = dict(c)
    sid = c["valor"]
    resto = _sem_parcial(c["texto"])[len("SIGMET "):]
    alto = resto.endswith(" " + _SIGMET_ALTO_NOTA)
    if alto:
        resto = resto[:-len(" " + _SIGMET_ALTO_NOTA)]
    mcond = _COND_NOTA_RE.search(resto)
    if mcond:
        resto = resto[:mcond.start()]
    texto = next((b.texto for b in blocos or () if b.phenomenon in ("SIGMET", "SIGMET_ALTO", "SIGMET_COND")
                  and b.texto and b.value == resto), "")
    if not texto and "(GAMET, sem área)" in resto:
        c["longo"] = f"{sid} — referido no GAMET, sem o texto completo: conta em toda a área"
        return c
    d = descrever_sigmet(texto) if texto else ""
    if not d:
        m = re.search(r"\(([^)]*)\)", resto)
        fen = _fen_sigmet_pt(m.group(1))[0] if m else None
        d = fen or ""
    curto = _fen_sigmet_pt(texto or resto)[1]
    if curto:
        c["valor"] = f"{sid} {curto}"
    if alto:
        c["longo"] = (f"{sid} — {d + ' — ' if d else ''}acima dos níveis VFR (o VFR não se "
                      f"faz acima do FL195): informativo, não entra na decisão")
    elif mcond:
        c["longo"] = (f"{sid} — {d + ' — ' if d else ''}GO condicional (tecto 1000 ft "
                      f"abaixo do limite inferior do SIGMET)")
    elif d:
        c["longo"] = f"{sid} — {d}"
    return c


def motivo_legivel(c, com_nivel=True):
    """(5.1) Motivo classificado escrito por extenso, ex.: "Base das nuvens
    200 ft — abaixo de 500 ft → NO-GO". Motivo desconhecido: o texto do motor."""
    if c["linha"] == "OUTRO":
        txt = _sem_parcial(c["texto"])
    else:
        rot = _QUADRO_ROTULO[c["linha"]]
        valor = c["valor"]
        if c["linha"] in ("VA", "MT_OBSC"):
            txt = rot
        elif c["linha"] == "AIRMET":
            txt = f"AIRMET {valor} — a app não leu o fenómeno"
        else:
            txt = f"{rot} {c.get('longo', valor)}"
        if c["limite"]:
            txt += (f" — a partir de {c['limite']}" if c["linha"] == "WSPD"
                    else f" — abaixo de {c['limite']}")
        if c["origem"]:
            txt += f" ({c['origem']})"
        if com_nivel and c["nivel"]:
            txt += f" → {c['nivel']}"
    return ("Só em parte da zona: " + txt) if c["parcial"] else txt


def _celula_mais_grave(a, b):
    ga = _NIVEL_GRAV.get(a["nivel"], 4)
    gb = _NIVEL_GRAV.get(b["nivel"], 4)
    if gb != ga:
        return b if gb > ga else a
    return a if not a["parcial"] else b       # pleno antes de parcial


_PRECIP_PT = {"RA": "chuva", "DZ": "chuvisco", "SN": "neve", "GS": "granizo pequeno",
              "GR": "granizo", "PL": "grãos de gelo", "SG": "neve granulada"}
_PRECIP_NOTA_PISTA = ("pistas de terra podem estar encharcadas — confirmar o estado "
                      "da pista")


def _precip_pt(tok):
    """(7.2) "+SHRA" → "aguaceiros de chuva (fortes)"; "DZ" → "chuvisco"."""
    m = _PRECIP_TOKEN_RE.match(tok)
    if not m:
        return tok
    inten, desc, cods = m.groups()
    nomes = " e ".join(_PRECIP_PT[cods[i:i + 2]] for i in range(0, len(cods), 2))
    if desc == "SH":
        txt = f"aguaceiros de {nomes}"
    elif desc == "FZ":
        txt = f"{nomes} que gela"
    elif desc == "TS":
        txt = f"trovoada com {nomes}"
    else:
        txt = nomes
    if inten == "+":
        txt += " (forte)"
    elif inten == "-":
        txt += " (intensidade fraca)"
    return txt


def _precip_pede_nota(tok):
    """(7.2, decisão do Duarte a 29-nov-2026) Chuva forte ou aguaceiros de
    chuva: as pistas de terra podem estar encharcadas."""
    m = _PRECIP_TOKEN_RE.match(tok)
    return bool(m) and "RA" in [m.group(3)[i:i + 2] for i in range(0, len(m.group(3)), 2)] \
        and (m.group(1) == "+" or m.group(2) == "SH")


def info_precip(region, blocos):
    """(7.2) Precipitação escrita no SFC VIS dos blocos que tocam a região:
    {"codigos": [...], "texto", "lca", "parcial", "nota_pista"} ou {}. Só
    informativa — não muda decisões. "parcial" se as áreas desses blocos
    cobrem menos de 95% da região; um toque de menos de 2% não conta."""
    if not blocos:
        return {}
    poly = region["polygon"]
    if poly.is_empty or poly.area <= 0:
        return {}
    cods, geoms, lca = [], [], True
    for b in blocos:
        if b.phenomenon != "VIS" or not getattr(b, "precip", ""):
            continue
        inter = b.polygon.intersection(poly)
        if inter.is_empty or inter.area < 0.02 * poly.area:
            continue
        geoms.append(inter)
        lca = lca and b.qualifier == "LCA"
        for t in b.precip.split("/"):
            if t and t not in cods:
                cods.append(t)
    if not cods:
        return {}
    cob = unary_union(geoms).area / poly.area
    textos = list(dict.fromkeys(_precip_pt(t) for t in cods))
    return {"codigos": cods, "texto": ", ".join(textos), "lca": lca,
            "parcial": cob < 0.95, "nota_pista": any(_precip_pede_nota(t) for t in cods)}


def precip_legivel(ip, curto=False):
    """(7.2) Texto da precipitação de `info_precip` para o quadro (curto) ou
    para o painel e o PDF."""
    if not ip:
        return ""
    txt = ip["texto"] + (" (local)" if ip["lca"] else "")
    if curto:
        return txt
    txt = f"Precipitação: {txt}"
    if ip["parcial"]:
        txt += ", só em parte da zona"
    txt += " — informativo, não entra na decisão"
    if ip["nota_pista"]:
        txt += f"; {_PRECIP_NOTA_PISTA}"
    return txt + "."


def html_precip(ip):
    """(7.6.2, pedido do Duarte a 22-dez-2026) A precipitação de `info_precip`
    num cartão próprio do painel da zona: o que cai em destaque, a nota das
    pistas de terra e, em pequeno, "informativo, não entra na decisão". Só
    apresentação — as decisões não mudam."""
    if not ip:
        return ""
    val = ip["texto"] + (" (local)" if ip["lca"] else "")
    val = val[:1].upper() + val[1:]
    rod = ("Só em parte da zona · " if ip["parcial"] else "") + \
        "Informativo, não entra na decisão."
    nota = (f'<div class="gv-zprec-n">⚠️ {_e(_PRECIP_NOTA_PISTA[:1].upper() + _PRECIP_NOTA_PISTA[1:])}.</div>'
            if ip["nota_pista"] else "")
    return (f'<div class="gv-zprec"><div class="gv-zprec-l">🌧️ PRECIPITAÇÃO</div>'
            f'<div class="gv-zprec-v">{_e(val)}</div>{nota}'
            f'<div class="gv-zprec-f">{_e(rod)}</div></div>')


def base_informativa(region, blocos):
    """(7.2, pedido do Duarte a 29-nov-2026) A base de nuvem da região quando
    não é motivo (≥ 1000 ft AGL: não decide), como célula INFO com o
    intervalo escrito ("1000–1500 ft AGL"), ou None."""
    if region.get("base") is None:
        return None
    if any(classificar_motivo(m)["linha"] == "BASE" for m in region.get("reasons") or ()):
        return None
    ib = info_base(region, blocos)
    if not ib:
        return None
    txt = f"{ib['base']}–{ib['ate']} ft AGL" if ib.get("ate") else f"{ib['base']} ft AGL"
    c = {"linha": "BASE", "nivel": "INFO", "valor": txt, "limite": "", "parcial": False,
         "origem": "", "texto": ""}
    return _com_info_base(c, dict(ib, ate=None))   # o intervalo já está no valor


def quadro_zonas(regions, ordem=None, wind=None, blocos=None):
    """(5.1) Quadro por fenómeno. Devolve (linhas, colunas): `colunas` é a
    lista de índices de região pela ordem das zonas; `linhas` é uma lista de
    (rótulo, [célula ou None por zona]) só com os fenómenos presentes em alguma
    zona. Célula = {"valor", "nivel" (NO-GO/MARGINAL/INFO), "parcial", ...}.
    Turbulência/gelo MOD entram como INFO (não decidem); o vento a 1000 ft
    (estações dentro da zona, o mais forte) também."""
    ordem = list(ordem) if ordem is not None else zonas_ordem(regions)
    colunas = []
    for i in ordem:
        reg = regions[i]
        cel = {}
        ib = info_base(reg, blocos)
        for m in reg.get("reasons") or []:
            c = _com_info_sigmet(_com_info_base(classificar_motivo(m), ib), blocos)
            if c["nivel"] is None:          # desconhecido: conta como a região
                c["nivel"] = reg["decision"] if reg["decision"] in _NIVEL_GRAV else "INFO"
            ant = cel.get(c["linha"])
            cel[c["linha"]] = c if ant is None else _celula_mais_grave(ant, c)
        for chave, campo, camadas in (("TURB", "turb", "turb_layers"),
                                       ("ICE", "ice", "ice_layers")):
            vals = reg.get(campo) or []
            if chave not in cel and vals:
                cam = sorted({l for l in (reg.get(camadas) or []) if l})
                cel[chave] = {"linha": chave, "nivel": "INFO",
                              "valor": "/".join(sorted(set(vals))) + (f" {'/'.join(cam)}" if cam else ""),
                              "limite": "", "parcial": bool(reg.get(f"{campo}_parcial")),
                              "origem": "", "texto": ""}
        if "BASE" not in cel:
            bi = base_informativa(reg, blocos)
            if bi:
                cel["BASE"] = bi
        ip = info_precip(reg, blocos)
        if ip:
            cel["PRECIP"] = {"linha": "PRECIP", "nivel": "INFO",
                             "valor": precip_legivel(ip, curto=True), "limite": "",
                             "parcial": ip["parcial"], "origem": "", "texto": ""}
        if wind:
            poly = reg["polygon"]
            kts = [s["levels"]["1000FT AGL"]["spd"] for s in wind
                   if s.get("levels", {}).get("1000FT AGL")
                   and poly.covers(Point(s["lon"], s["lat"]))]
            if kts:
                cel["VENTO1000"] = {"linha": "VENTO1000", "nivel": "INFO",
                                    "valor": f"{max(kts)} kt", "limite": "", "parcial": False,
                                    "origem": "", "texto": ""}
        colunas.append(cel)
    linhas = [(rot, [col.get(k) for col in colunas])
              for k, rot in _QUADRO_LINHAS if any(k in col for col in colunas)]
    return linhas, ordem


def tecto_regiao(region):
    """(7.0) O tecto mais baixo (FL) dos motivos condicionais da região ("… —
    GO abaixo do FL110" → 110), também os parciais; None se não houver."""
    t = [int(m.group(1)) for x in region.get("reasons") or ()
         for m in [_COND_NOTA_RE.search(_sem_parcial(x))] if m]
    return min(t) if t else None


def _txt_tecto(region):
    # Só em GO COND.: ao lado de um NO-GO/MARGINAL lia-se "NO-GO só abaixo do
    # FL110" (revisor do PR #66); aí o tecto fica nos motivos.
    if region.get("decision") != GO_COND:
        return ""
    t = tecto_regiao(region)
    return f" · abaixo do FL{t:03d}" if t is not None else ""


def porque_veredicto(regions, blocos=None):
    """(5.1) Uma frase com o porquê do veredicto: os motivos que causam a pior
    decisão e que valem em TODAS as regiões com essa decisão; se não houver
    nenhum comum, os da maior dessas regiões. "" se tudo GO."""
    piores = [g for g in regions if g["decision"] != "GO"]
    if not piores:
        return ""
    pior = max((g["decision"] for g in piores), key=lambda d: _NIVEL_GRAV[d])
    regs = [g for g in regions if g["decision"] == pior]

    def causas(g):
        out = []
        ib = info_base(g, blocos)
        for m in g.get("reasons") or []:
            c = _com_info_sigmet(_com_info_base(classificar_motivo(m), ib), blocos)
            if c["nivel"] == pior and not c["parcial"]:
                out.append(c)
        return out

    if pior == GO_COND:
        # (7.0, revisor do PR #66) Em GO COND. o tecto é a própria decisão:
        # o porquê mostra o MAIS BAIXO de todas as zonas, e o motivo que o dá.
        t = min(tecto_regiao(g) for g in regs if tecto_regiao(g) is not None)
        cs = [c for g in regs for c in causas(g) if c["limite"] == f"FL{t:03d}"]
        vistos, esc = set(), []
        for c in cs:
            k = (c["linha"], c["valor"], c["origem"])
            if k not in vistos:
                vistos.add(k)
                esc.append(c)
        return f"GO abaixo do FL{t:03d} — " + " · ".join(
            motivo_legivel(c, com_nivel=False) for c in esc[:2])

    comuns = None
    for g in regs:
        chaves = {(c["linha"], c["valor"], c["origem"]) for c in causas(g)}
        comuns = chaves if comuns is None else comuns & chaves
    maior = max(regs, key=lambda g: g["polygon"].area)
    escolhidas = [c for c in causas(maior)
                  if (c["linha"], c["valor"], c["origem"]) in (comuns or set())]
    if not escolhidas:
        escolhidas = causas(maior)
    return " · ".join(motivo_legivel(c, com_nivel=False) for c in escolhidas[:2])


_QUADRO_COR = {"NO-GO": ("#FF8A80", 600), "MARGINAL": ("#F5CF6B", 600),
               GO_COND: ("#8DB6FF", 600),
               "INFO": ("#AAB4BE", 400)}


def html_quadro(regions, ordem=None, sel=None, wind=None, blocos=None, rotulos=None):
    """(5.1) Quadro por fenómeno em HTML. `sel` = número da zona escolhida
    (1…n), realçada. Com scroll horizontal se houver muitas zonas.
    `rotulos` (7.9): nomes das zonas a par de `ordem` ("1A", "1B", "2"…)."""
    linhas, ordem = quadro_zonas(regions, ordem, wind, blocos)
    if not linhas:
        return ('<div class="gv-quadro-vazio">Sem fenómenos significativos neste '
                'GAMET.</div>')
    n = len(ordem)
    grid = f"grid-template-columns: 100px repeat({n}, minmax(64px, 1fr))"
    cab = ['<span class="gv-qh gv-k">FENÓMENO</span>']
    for z, i in enumerate(ordem, 1):
        dec = regions[i]["decision"]
        cor = _DEC_FUNDO.get(dec, ("#15202A", "#22303C", "#E6EDF3"))
        realce = " gv-qsel" if sel == z else ""
        cab.append(f'<span class="gv-qh gv-qz{realce}" style="color:{cor[2]};'
                   f'border-bottom:3px solid {_DEC_BARRA.get(dec, "#888")}">ZONA {_e(rotulos[z - 1] if rotulos else z)}</span>')
    corpo = []
    parcial = False
    for rot, cels in linhas:
        corpo.append(f'<span class="gv-qr">{_e(rot)}</span>')
        for z, c in enumerate(cels, 1):
            realce = " gv-qsel" if sel == z else ""
            if c is None:
                corpo.append(f'<span class="gv-qc gv-qnada{realce}">—</span>')
                continue
            cor, peso = _QUADRO_COR.get(c["nivel"], ("#E6EDF3", 400))
            marca = " *" if c["parcial"] else ""
            parcial = parcial or c["parcial"]
            corpo.append(f'<span class="gv-qc{realce}" style="color:{cor};font-weight:{peso}" '
                         f'title="{_e(motivo_legivel(c) if c.get("texto") else c["valor"])}">'
                         f'{_e(c["valor"])}{marca}</span>')
    notas = []
    presentes = {rot for rot, _ in linhas}
    if "Trovoada" not in presentes and "CB" not in presentes:
        notas.append("Sem trovoada nem CB neste GAMET.")
    if parcial:
        notas.append("* só em parte da zona.")
    notas.append("Cabeçalho: decisão da zona · vermelho dá NO-GO · amarelo dá MARGINAL · "
                 "azul dá GO COND. (abaixo do tecto) · cinzento é só informativo · "
                 "(local) = LCA no GAMET.")
    return ('<div class="gv-quadro" role="table" aria-label="Fenómenos por zona">'
            f'<div class="gv-qgrid" style="{grid}">' + "".join(cab) + "".join(corpo) + "</div></div>"
            + '<div class="gv-qnota">' + "<br>".join(_e(x) for x in notas) + "</div>")


def _pontos_da_regiao(regions, region):
    return [nome for nome, (la, lo) in AERODROMES.items()
            if find_region_for_point(regions, la, lo) is region]


# (7.2.2, pedido do Duarte a 29-nov-2026) A superfície por extenso no alcance:
# "apenas sobre a costa e terra" não dizia que o mar fica de fora.
_ALCANCE_SUP = {
    "apenas sobre terra": "apenas sobre terra (não sobre o mar)",
    "apenas sobre a faixa costeira": "apenas na faixa costeira (cerca de 10 km para cada lado da costa)",
    "apenas sobre o mar": "apenas sobre o mar (não em terra)",
    "apenas sobre a costa e o mar": "apenas sobre o mar e a faixa costeira (não no interior)",
    "apenas sobre a costa e terra": "apenas sobre terra e a faixa costeira (não sobre o mar)",
}
_ALCANCE_SUP_RE = re.compile("(" + "|".join(sorted(map(re.escape, _ALCANCE_SUP),
                                                   key=len, reverse=True)) + r")(?=\s*(?:—|;|,|$))")


def _alcance_legivel(nota):
    """(5.1) Nota de alcance sem jargão interno ("(área já recortada)").
    (7.2.2) Com a superfície por extenso ("… (não sobre o mar)")."""
    txt = re.sub(r"\s*\(área já recortada\)", "", str(nota))
    return _ALCANCE_SUP_RE.sub(lambda m: _ALCANCE_SUP[m.group(1)], txt)


# (7.3, pedido do Duarte a 30-nov-2026) Alcance da zona em tabela: "Continuo
# a não gostar como a informação aparece … é melhor uma tabela com as horas".
# Uma linha por janela horária (horas, o que está previsto, já passou / agora),
# e o "onde" numa linha por superfície, com os fenómenos juntos. Só texto.
_NOTA_RE = re.compile(r"^(?P<parte>parte da zona: )?(?P<rot>[^:]+?): apenas (?P<resto>.*)$")
_ROTULO_PT = {
    "VIS": "Visibilidade", "BASE": "Base", "TS": "Trovoada", "CB": "CB",
    "TURB": "Turbulência", "ICE": "Gelo", "MT OBSC": "Montanhas obscurecidas",
    "VA": "Cinzas vulcânicas", "SFC WSPD": "Vento à superfície",
    "MTW": "Onda de montanha", "SIGWX": "Tempo significativo",
}
_ESTADO_CURTO = (("activo agora", "agora"), ("já terminou", "já passou"),
                 ("ainda não começou", "ainda não começou"))


def _rot_pt(rot):
    """"AIRMET 2 VIS" → "AIRMET 2 Visibilidade"; "VIS" → "Visibilidade"."""
    if rot in _ROTULO_PT:
        return _ROTULO_PT[rot]
    m = re.match(r"^(AIRMET \S+ )(.+)$", rot)
    if m and m.group(2) in _ROTULO_PT:
        return m.group(1) + _ROTULO_PT[m.group(2)]
    return rot


def _juntar(nomes):
    nomes = list(dict.fromkeys(nomes))
    if len(nomes) <= 1:
        return "".join(nomes)
    return ", ".join(nomes[:-1]) + " e " + nomes[-1]


def _valor_janela(rot, janela, region, blocos):
    """Valor mais severo do fenómeno `rot` com a janela `janela` ("09–12Z")
    nos blocos que tocam a região (≥ 2% dela), como texto curto."""
    poly = region["polygon"]
    if not blocos or poly.is_empty or poly.area <= 0:
        return _rot_pt(rot)
    vis, agl, amsl, outros, lca = [], [], [], [], True
    for b in blocos:
        if getattr(b, "window", "") != janela:
            continue
        r = _PHENOM_LABEL.get(b.phenomenon, b.phenomenon)
        if getattr(b, "origem", ""):
            r = f"{b.origem} {r}"
        if r != rot:
            continue
        inter = b.polygon.intersection(poly)
        if inter.is_empty or inter.area < 0.02 * poly.area:
            continue
        lca = lca and b.qualifier == "LCA"
        if b.phenomenon == "VIS":
            vis.append(b.value)
        elif b.phenomenon == "BASE_AGL":
            agl.append(b.value)
        elif b.phenomenon == "BASE_AMSL":
            amsl.append(b.value)
        else:
            outros.append(str(b.value))
    nome = _rot_pt(rot)
    if vis:
        txt = f"{nome} {min(vis)} m"
    elif agl:
        txt = f"{nome} {min(agl)} ft"
    elif amsl:
        txt = f"{nome} {min(amsl)} ft AMSL"
    elif outros:
        txt = f"{nome} {'/'.join(dict.fromkeys(outros))}"
    else:
        return nome
    return txt + (" (local)" if lca else "")


def _ainda_conta(rot, janela, region, blocos, periodo):
    """(7.6.1) True se o «Resto do período» ainda conta, na zona, o fenómeno
    `rot` com a janela `janela`: algum bloco dele que toca a zona (ou a cópia na
    área de um texto não lido) não passa em `_ja_nao_conta`. `periodo` =
    (início, fim, agora). Sem blocos, decide só pela janela."""
    ini, fim, agora = periodo
    achou = False
    for b in blocos:
        if b.window != janela:
            continue
        r = _PHENOM_LABEL.get(b.phenomenon, b.phenomenon)
        if (f"{b.origem} {r}" if b.origem else r) != rot:
            continue
        inter = b.polygon.intersection(region["polygon"])
        if inter.is_empty or inter.area <= 0:
            continue
        achou = True
        # Os blocos de um AIRMET (com origem) contam sempre no resto do período
        if b.origem or not _ja_nao_conta(b, ini, fim, agora):
            return True
    return not achou and not _ja_nao_conta(
        MetBlock("", Polygon(), None, "", window=janela), ini, fim, agora)


def tabela_alcance(region, notas, blocos=None, nao_lidos=(), periodo=None):
    """(7.3) O alcance da zona arrumado: (linhas, onde, pior_caso).

    linhas: [(janela "21–24Z", "Base 200 ft · Visibilidade 3000 m", estado)]
    por ordem das notas (estado "agora" / "já passou" / "ainda não começou" /
    ""; (7.6.1) com `periodo` = (início, fim, agora) e o GAMET em vigor, "ainda
    conta" em vez de "já passou" enquanto o «Resto do período» conta o fenómeno na
    zona (`_ainda_conta`; `nao_lidos` = r["blocos_nao_lidos"]) — uma janela em que
    só parte dos fenómenos ainda conta dá duas linhas); onde: ["Base e visibilidade: só sobre terra (não sobre o mar)", …]
    (fenómenos com o mesmo alcance juntos); pior_caso: a frase de
    `nota_pior_caso` ou "". Uma nota "parte da zona" leva "(parte da zona)"."""
    janelas, ordem_j, onde, ordem_o = {}, [], {}, []
    em_vigor = periodo is not None and None not in periodo and periodo[0] <= periodo[2] < periodo[1]
    for nota in notas or ():
        m = _NOTA_RE.match(str(nota))
        if not m:
            onde.setdefault(_alcance_legivel(nota), [])
            if _alcance_legivel(nota) not in ordem_o:
                ordem_o.append(_alcance_legivel(nota))
            continue
        rot, resto = m.group("rot"), m.group("resto")
        parte = " (parte da zona)" if m.group("parte") else ""
        mj = re.match(r"(\d{2}–\d{2}Z)(?: — (.*))?$", resto)
        if mj:
            janela, est = mj.group(1), mj.group(2) or ""
            estado = next((curto for longo, curto in _ESTADO_CURTO if est.startswith(longo)), "")
            if (em_vigor and estado == "já passou" and _ainda_conta(
                    rot, janela, region, list(blocos or ()) + list(nao_lidos or ()), periodo)):
                estado = "ainda conta"
            chave_j = (janela, estado)
            if chave_j not in janelas:
                janelas[chave_j] = []
                ordem_j.append(chave_j)
            janelas[chave_j].append(_valor_janela(rot, janela, region, blocos) + parte)
            continue
        txt = _alcance_legivel(f"{rot}: apenas {resto}").split(": ", 1)[1]
        txt = re.sub(r"^apenas ", "só ", txt)
        chave = txt + parte
        if chave not in onde:
            onde[chave] = []
            ordem_o.append(chave)
        onde[chave].append(_rot_pt(rot))
    # Por ordem cronológica: com horas da noite e da madrugada (21–24Z e
    # 00–03Z no mesmo GAMET) as da madrugada vêm depois.
    h1s = [int(j[:2]) for j, _ in ordem_j]
    vira = any(h >= 18 for h in h1s) and any(h <= 6 for h in h1s)
    ordem_j = sorted(ordem_j, key=lambda k: int(k[0][:2]) + (24 if vira and int(k[0][:2]) < 12 else 0))
    linhas = [(j, " · ".join(dict.fromkeys(janelas[j, e])), e) for j, e in ordem_j]
    onde_txt = []
    for chave in ordem_o:
        nomes = onde[chave]
        if nomes:
            nomes = list(dict.fromkeys(nomes))
            # "Base e visibilidade": só o primeiro com maiúscula (as siglas ficam)
            nomes = [nomes[0]] + [x if x.isupper() or x.startswith("AIRMET") else x[0].lower() + x[1:]
                                  for x in nomes[1:]]
            onde_txt.append(f"{_juntar(nomes)}: {chave}")
        else:
            onde_txt.append(chave)
    return linhas, onde_txt, nota_pior_caso(notas)


def html_alcance(region, notas, blocos=None, nao_lidos=(), periodo=None):
    """(7.3) HTML da tabela de horas e das linhas "onde" do painel da zona."""
    linhas, onde, pior = tabela_alcance(region, notas, blocos, nao_lidos, periodo)
    out = ""
    if linhas:
        corpo = "".join(
            f'<tr class="{"gv-agora" if e == "agora" else ("gv-passou" if e == "já passou" else "")}">'
            f'<td>{_e(j)}</td><td>{_e(t)}</td><td>{_e(e)}</td></tr>' for j, t, e in linhas)
        out += ('<table class="gv-horas"><thead><tr><th>Horas</th><th>O que está previsto</th>'
                f'<th></th></tr></thead><tbody>{corpo}</tbody></table>')
    out += "".join(f'<p class="gv-onde">{_e(o)}</p>' for o in onde)
    if pior and linhas:
        out += f'<p class="gv-onde gv-pior">{_e(pior)}</p>'
    return out


# (7.4, pedido do Duarte a 3-dez-2026) Painel da zona "claro e simples":
# captura da Zona 3 às 12:37 com um NO-GO grande de uma janela 09–11Z que já
# tinha passado, o GO de agora numa linha pequena por cima, e a mesma coisa
# três vezes (lista, tabela de horas e a frase do pior caso). Agora: o que
# vale agora em destaque e o pior do período por baixo; os motivos agrupados
# pelas horas (cada um uma vez). Só o painel: o mapa, o veredicto, o quadro e
# o PDF ficam como estavam (escolha do Duarte). Decisões e motivos iguais.
_LINHA_ROT = {"VIS": "VIS", "BASE": "BASE", "TS": "TS", "CB": "CB", "TURB": "TURB",
              "ICE": "ICE", "MT_OBSC": "MT OBSC", "VA": "VA", "WSPD": "SFC WSPD",
              "MTW": "MTW", "SIGWX": "SIGWX"}
_MARGEM_RE = re.compile(r"só a deixa de contar a partir das (\d{2}Z)")


def _estados_janelas(notas):
    """{"09–11Z": "já passou" | "agora" | "ainda não começou" |
    "terminou às 11Z, ainda conta até às 12Z" | ""} a partir das notas já
    anotadas por `annotate_window_notes`."""
    est = {}
    for nota in notas or ():
        m = _NOTA_RE.match(str(nota))
        mj = re.match(r"(\d{2}–\d{2}Z)(?: — (.*))?$", m.group("resto")) if m else None
        if not mj:
            continue
        txt = mj.group(2) or ""
        if txt.startswith("já terminou"):
            mm = _MARGEM_RE.search(txt)
            fim = mj.group(1)[-3:]
            txt = (f"terminou às {fim}, ainda conta até às {mm.group(1)}" if mm
                   else "já passou")
        elif txt.startswith("activo agora"):
            txt = "agora"
        elif txt.startswith("ainda não começou"):
            txt = "ainda não começou"
        else:
            txt = ""
        est.setdefault(mj.group(1), txt)
    return est


def _janelas_do_motivo(c, region, blocos, nao_lidos=()):
    """Janelas ("09–11Z", …) a que o motivo classificado `c` se limita na
    zona, ou () se vale para todo o período. Conservador: () se não há
    blocos, se o fenómeno não tem janela própria (SIGMET, AIRMET ilegível,
    motivo desconhecido) ou se algum bloco dele que toca a zona não tem
    janela ou tem janela ambígua (conta sempre no resto do período)."""
    lab = _LINHA_ROT.get(c["linha"])
    if not lab or not blocos:
        return ()
    rot = f'{c["origem"]} {lab}' if c.get("origem") else lab
    poly = region["polygon"]
    janelas = []
    # (7.5) As cópias dos textos não lidos (janela_ambigua) contam sempre: o
    # motivo delas fica em "Todo o período" na zona que tocam
    for b in list(blocos) + list(nao_lidos or ()):
        r = _PHENOM_LABEL.get(b.phenomenon, b.phenomenon)
        if getattr(b, "origem", ""):
            r = f"{b.origem} {r}"
        if r != rot:
            continue
        inter = b.polygon.intersection(poly)
        if inter.is_empty or inter.area <= 0:
            continue
        if not getattr(b, "window", "") or getattr(b, "janela_ambigua", False):
            return ()
        janelas.append(b.window)
    return tuple(dict.fromkeys(janelas))


def _ordem_cronologica(janelas):
    h1s = [int(j[:2]) for j in janelas]
    vira = any(h >= 18 for h in h1s) and any(h <= 6 for h in h1s)
    return sorted(janelas, key=lambda j: int(j[:2]) + (24 if vira and int(j[:2]) < 12 else 0))


def grupos_zona(region, notas=(), blocos=None, nao_lidos=()):
    """(7.4) Motivos da zona agrupados pelas horas: [{"janelas": (…),
    "titulo": "09–11Z · já passou" | "Todo o período", "passou": bool,
    "motivos": [motivo classificado, …]}]. "Todo o período" primeiro; depois
    por ordem cronológica. Cada motivo aparece uma vez."""
    ib = info_base(region, blocos)
    est = _estados_janelas(notas)
    grupos = {}
    for m in region.get("reasons") or []:
        c = _com_info_sigmet(_com_info_base(classificar_motivo(m), ib), blocos)
        js = tuple(_ordem_cronologica(_janelas_do_motivo(c, region, blocos, nao_lidos)))
        grupos.setdefault(js, []).append(c)
    saida = []
    for js in sorted(grupos, key=lambda k: (bool(k), [int(j[:2]) for j in _ordem_cronologica(list(k))])):
        if not js:
            titulo, passou = "Todo o período", False
        else:
            estados = [est.get(j, "") for j in js]
            if len(js) == 1:
                titulo = js[0] + (f" · {estados[0]}" if estados[0] else "")
            else:
                titulo = _juntar([j + (f" ({e})" if e else "") for j, e in zip(js, estados)])
            passou = all(e == "já passou" for e in estados)
        saida.append({"janelas": js, "titulo": titulo, "passou": passou, "motivos": grupos[js]})
    return saida


def _li_motivo(c, decisao):
    return (f'<li><span class="gv-pt" style="background:'
            f'{_DEC_BARRA.get(c["nivel"] or decisao, "#9CD2FF")}"></span>'
            f'{_e(motivo_legivel(c))}</li>')


def _horas_txt(janelas):
    return _juntar(list(janelas)) if janelas else "todo o período"


def _linha_motivo(c, decisao, janelas, mostrar_horas=True):
    """(7.4) Uma linha do painel: em cima, pequeno, o fenómeno, "local",
    "parte da zona" e as horas; o valor em destaque; o limite pequeno."""
    c2 = dict(c, parcial=False)
    txt = motivo_legivel(c2, com_nivel=False)
    rot = "" if c["linha"] == "OUTRO" else _QUADRO_ROTULO.get(c["linha"], "")
    if rot and txt.startswith(rot + " "):
        txt = txt[len(rot) + 1:]
    elif rot and txt == rot:
        txt = "previsto"
    local = "(local)" in txt
    txt = re.sub(r"\s*\(local\)", "", txt)
    valor, _, limite = txt.partition(" — ")
    cab = [x for x in (rot, "local" if local else "", "parte da zona" if c["parcial"] else "",
                       _horas_txt(janelas) if mostrar_horas else "") if x]
    # (7.4.1, pedido do Duarte a 5-dez-2026) sem a etiqueta do nível em cada
    # linha: um filete de cor à esquerda diz o nível que o fenómeno causa
    # (vermelho NO-GO, amarelo MARGINAL…), para se ver qual pesa mais
    nivel = c["nivel"] or decisao
    cor = _DEC_BARRA.get(nivel, "#5B6B7A")
    return (f'<div class="gv-lin" style="border-left:4px solid {cor}" title="{_e(nivel)}">'
            f'<div class="gv-lin-t"><div class="gv-lin-f">{_e(" · ".join(cab))}</div>'
            f'<div class="gv-lin-v">{_e(valor)}</div>'
            + (f'<div class="gv-lin-l">{_e(limite)}</div>' if limite else "")
            + '</div></div>')


def html_linha_tempo(tro, agora=None):
    """(7.4) Barra do período com a decisão de cada troço, o que já passou
    esbatido e um traço na hora actual. `tro` = [(início, fim, decisão)]."""
    if not tro:
        return ""
    t0, t1 = tro[0][0], tro[-1][1]
    total = (t1 - t0).total_seconds()
    if total <= 0:
        return ""
    seg = ""
    for a, z, d in tro:
        w = 100 * (z - a).total_seconds() / total
        passou = agora is not None and z <= agora
        seg += (f'<div class="gv-tl-s gv-{_classe_dec(d)}{" gv-tl-p" if passou else ""}" '
                f'style="width:{w:.2f}%" title="{_e(f"{a:%H}–{z:%H}Z: {d}")}">'
                f'{_e(d) if w >= 18 else ""}</div>')
    marca = ""
    if agora is not None and t0 <= agora < t1:
        x = 100 * (agora - t0).total_seconds() / total
        marca = (f'<div class="gv-tl-m" style="left:{x:.2f}%"></div>'
                 f'<div class="gv-tl-ml" style="left:{x:.2f}%">{agora:%H:%M}Z</div>')
    horas = [tro[0][0]] + [z for _, z, _ in tro]
    eixo = "".join(
        f'<span style="left:{100 * (h - t0).total_seconds() / total:.2f}%">{h:%H}Z</span>'
        for h in horas)
    return (f'<div class="gv-tl"><div class="gv-tl-b">{seg}</div>{marca}</div>'
            f'<div class="gv-tl-x">{eixo}</div>')


def html_zona(n, region, pct, regions, notas=(), resto=None, blocos=None, tempo=None,
              nao_lidos=(), nota_mar=""):
    """(5.1) Painel da zona escolhida. (7.4, proposta B do Duarte) Em cima, a
    decisão de agora até ao fim da validade, em grande; por baixo, a linha do
    tempo (`tempo` = {"tro": linha_da_regiao, "agora", "fim", "activo"});
    depois "O que conta agora" e "Já passou", uma linha por fenómeno; o "onde"
    (superfície, relevo) e a lista de aeródromos (a abrir). A decisão da zona
    no mapa continua a ser o pior de todo o período."""
    dec = region["decision"]
    tempo = tempo or {}
    agora = tempo.get("agora") if tempo.get("activo") else None
    fim = tempo.get("fim")
    grupos = grupos_zona(region, notas, blocos, nao_lidos)   # (7.5) r["blocos_nao_lidos"]
    pontos = _pontos_da_regiao(regions, region)

    # Decisão em destaque
    dec_ag, rot_ag = dec, "PIOR DO PERÍODO"
    if agora is not None and fim is not None:
        rot_ag = f"AGORA ATÉ ÀS {fim:%H}Z"
        if (resto and resto[1] in _DEC_GRAV and dec in _DEC_GRAV
                and _DEC_GRAV[resto[1]] < _DEC_GRAV[dec]):
            dec_ag = resto[1]
    cor = _DEC_FUNDO.get(dec_ag, ("", "", "#E6EDF3"))[2]
    tecto = _txt_tecto(region) if dec_ag == dec else ""
    topo = ('<div class="gv-zcab"><span class="gv-znome">Zona ' + _e(n) + '</span>'
            f'<span class="gv-zk">{pct:.0f}% da FIR · {len(pontos)} '
            f'{"aeródromo" if len(pontos) == 1 else "aeródromos e pistas"}</span></div>'
            f'<div class="gv-zdec"><span class="gv-zdec-r">{_e(rot_ag)}</span>'
            f'<span class="gv-zdec-d" style="color:{cor}">{_e(dec_ag)}</span></div>')
    if tecto:
        topo += f'<div class="gv-zdec-n">{_e(tecto.strip(" ·"))}</div>'

    # Linha do tempo (só se a zona tem fenómenos com horas)
    com_horas = any(g["janelas"] for g in grupos)
    barra = ""
    if com_horas and tempo.get("tro"):
        barra = html_linha_tempo(tempo["tro"], agora)
        nota = "Cada janela conta até 1 h depois de acabar."
        if dec_ag != dec:
            nota += f" No mapa a zona fica com o pior do período ({dec})."
        barra += f'<p class="gv-tl-n">{_e(nota)}</p>'
    elif dec_ag != dec:
        barra = f'<p class="gv-tl-n">{_e(f"No mapa a zona fica com o pior do período ({dec}).")}</p>'

    # Fenómenos: o que conta agora e o que já passou
    agora_l, passou_l, passou_j = [], [], []
    for g in grupos:
        for c in g["motivos"]:
            if g["passou"] and agora is not None:
                passou_l.append(_linha_motivo(c, dec, g["janelas"], mostrar_horas=False))
                passou_j.extend(g["janelas"])
            else:
                agora_l.append(_linha_motivo(c, dec, g["janelas"], mostrar_horas=com_horas))
    info = []
    bi = base_informativa(region, blocos)
    if bi:
        info.append(motivo_legivel(bi, com_nivel=False) + " — informativo, não entra na decisão")
    prec = html_precip(info_precip(region, blocos))
    corpo = ""
    if agora_l or not passou_l:
        tit = "O QUE CONTA AGORA" if agora is not None else ("PREVISTO" if com_horas else "")
        if tit:
            corpo += f'<div class="gv-ztit">{_e(tit)}</div>'
        corpo += "".join(agora_l) if agora_l else \
            '<div class="gv-lin"><div class="gv-lin-t"><div class="gv-lin-v">Sem fenómenos significativos.</div></div></div>'
    corpo += prec
    if info:
        corpo += "".join(f'<p class="gv-zinfo">{_e(x)}</p>' for x in info)
    if passou_l:
        corpo += (f'<div class="gv-ztit gv-ztit-p">JÁ PASSOU ({_e(_juntar(list(dict.fromkeys(passou_j))))})</div>'
                  f'<div class="gv-zpassou">{"".join(passou_l)}</div>')
    _, onde, _ = tabela_alcance(region, notas, blocos)     # só o "onde": sem estados
    corpo += "".join(f'<p class="gv-onde">{_e(o)}</p>'
                     for o in onde + ([nota_mar] if nota_mar else []))
    lista = (f'<details class="gv-pts"><summary>Ver os {len(pontos)} aeródromos e pistas</summary>'
             f'<p>{_e(", ".join(pontos))}</p></details>' if pontos
             else '<p class="gv-k" style="margin:6px 0 0">SEM AERÓDROMOS NESTA ZONA</p>')
    return f'<div class="gv-zona">{topo}{barra}{corpo}{lista}</div>'


def html_meu_aerodromo(nome, n_zona, region, resto=None):
    """(5.1) Linha "O meu aeródromo": nome, zona e decisão (e o resto do
    período, se for menos severo)."""
    if region is None:
        return html_aerodromo(nome, None)
    return (
        '<div class="gv-meu"><div class="gv-ad" style="padding:0">'
        '<div style="display:flex;flex-direction:column;gap:2px;min-width:0">'
        f'<span style="font-size:15px;color:#E6EDF3"><b>{_e(nome)}: {_e(region["decision"])}'
        f'{_e(_txt_tecto(region))}</b>'
        f' <span class="gv-k">· ZONA {_e(n_zona)}</span></span>'
        f'{html_resto(resto, region["decision"])}</div>{html_chip(region["decision"])}</div></div>')


def _aneis_folium(g):
    """Anéis de um Polygon para o folium.Polygon ([lat, lon]): só o exterior,
    ou exterior + buracos (lista de anéis), para os buracos não ficarem pintados."""
    ext = [[la, lo] for lo, la in g.exterior.coords]
    if not g.interiors:
        return ext
    return [ext] + [[[la, lo] for lo, la in r.coords] for r in g.interiors]


_ZONA_CLIQUE_RE = re.compile(r"^\s*Zona (\d+[A-Z]*):")


def zona_do_clique(tooltip, n_zonas, rotulos=None):
    """(5.1.3, pedido do Duarte a 19-nov-2026) Número da zona tocada no mapa,
    a partir do tooltip do objecto clicado ("Zona 3: GO" — polígono ou número
    da zona). Outro objecto (aeródromo, nada) ou número fora de 1..n → None. Com
    `rotulos` (7.9) lê "Zona 1B: …" e devolve a posição (1…n) desse rótulo."""
    m = _ZONA_CLIQUE_RE.match(tooltip or "") if isinstance(tooltip, str) else None
    if not m:
        return None
    if rotulos:
        return rotulos.index(m.group(1)) + 1 if m.group(1) in rotulos else None
    if not m.group(1).isdigit():
        return None
    z = int(m.group(1))
    return z if 1 <= z <= n_zonas else None


def mapa_zonas_html(regions, ordem, sel, aerodromo=None, mudam=None, zonas=None):
    """(5.1/5.1.1) Página HTML do mapa Folium (`mapa_zonas`). Devolve a página
    completa (get_root().render()), com o mapa a 100% da altura do iframe — o
    _repr_html_ dos notebooks dá altura = 60% da largura e no telemóvel sobrava
    um grande espaço vazio por baixo do mapa (captura do Duarte, 18-nov-2026).
    Desde a 5.1.3 só se usa sem o streamlit-folium."""
    return mapa_zonas(regions, ordem, sel, aerodromo, mudam, zonas).get_root().render()


def _geoms_zona(region, poly=None):
    poly = region["polygon"] if poly is None else poly
    return [g for g in (poly.geoms if isinstance(poly, MultiPolygon) else [poly])
            if not g.is_empty and hasattr(g, "exterior") and g.exterior is not None]


def _icone_zona(z, escolhida, muda=False):
    """Número da zona no mapa. (7.4.1) `muda`: a decisão da zona muda ao
    longo do período — o número leva um relógio ⏱ ao lado."""
    import folium
    relogio = ('<span style="position:absolute;left:24px;top:-6px;font-size:14px;'
               'line-height:14px;background:#0E151C;border-radius:8px;padding:1px">⏱</span>'
               if muda else "")
    return folium.DivIcon(
        icon_size=(28, 28), icon_anchor=(14, 14),
        html=(f'<div style="position:relative;width:{26 if len(str(z)) < 2 else 30}px;'
              'height:26px;border-radius:13px;'
              'background:#0E151C;border:2px solid '
              f'{"#FFFFFF" if escolhida else "#C9D3DC"};color:#E6EDF3;'
              'font:600 13px IBM Plex Mono,monospace;display:flex;'
              f'align-items:center;justify-content:center">{z}{relogio}</div>'))


def zonas_que_mudam(r, agora=None):
    """(7.4.1, pedido do Duarte a 5-dez-2026) Zonas cuja decisão muda ao
    longo do período (a linha do tempo tem mais de uma decisão): {índice da
    região: texto para o tooltip}. No mapa ficam com o contorno tracejado e um
    ⏱ no número, para o piloto abrir o painel — a cor continua a ser o pior do
    período. O texto diz a decisão de agora até ao fim, se for outra."""
    saida = {}
    for i, reg in enumerate(r.get("regioes") or []):
        tro = linha_da_regiao(r, i)
        if not tro or len({d for _, _, d in tro}) < 2:
            continue
        txt = "muda ao longo do período — vê o painel da zona"
        rp = resto_par(r, regiao=i) if r.get("activo") else None
        fim = r.get("fim")
        if (rp and fim is not None and rp[1] in _DEC_GRAV and reg["decision"] in _DEC_GRAV
                and _DEC_GRAV[rp[1]] < _DEC_GRAV[reg["decision"]]):
            txt = f"agora até às {fim:%H}Z: {rp[1]} — vê o painel da zona"
        saida[i] = txt
    return saida


def contorno_grupo(zonas, grupo):
    """(7.9) Área de um grupo de zonas, sem as fronteiras entre as partes. As
    partes são alargadas ~10 m para se colarem (não se desfaz: um buffer
    negativo tão pequeno chegou a devolver uma área vazia)."""
    return _clean_poly(unary_union([zonas["poligono"][i].buffer(1e-4) for i in grupo]))


def mapa_zonas(regions, ordem, sel, aerodromo=None, mudam=None, zonas=None):
    """(5.1) Mapa Folium: zonas coloridas pela decisão e numeradas, os 52
    pontos e o aeródromo preferido realçado; com `sel`, a camada da zona
    escolhida (`camada_zona`) por cima. Cada zona e o seu número têm o tooltip
    "Zona n: DECISÃO", que é o que `zona_do_clique` lê (5.1.3). Sem `sel` o
    mapa não depende da zona escolhida (5.1.4: no Streamlit fica igual entre
    toques e não é montado de novo; só a camada muda). Com `zonas`
    (`zonas_mapa`, 7.9) um grupo de zonas é uma só mancha: contorno cheio à
    volta e um tracejado fino entre as partes (1A, 1B…)."""
    import folium
    fmap = folium.Map(location=[39.6, -8.0], zoom_start=6, tiles="OpenStreetMap",
                      control_scale=True)
    # (5.1.3) Sem o rectângulo de foco do browser à volta da zona tocada.
    fmap.get_root().header.add_child(folium.Element(
        "<style>.leaflet-interactive:focus{outline:none}</style>"))
    mudam = mudam or {}
    partes = {i for g in zonas["grupos"] if len(g) > 1 for i in g} if zonas else set()
    for z, i in enumerate(ordem, 1):
        region = regions[i]
        color = _DEC_BARRA.get(region["decision"], "#888")
        geoms = _geoms_zona(region, zonas["poligono"][i] if zonas else None)
        rot = zonas["rotulos"][z - 1] if zonas else z
        dica = f"Zona {rot}: {region['decision']}"
        if i in mudam:
            dica += f" · {mudam[i]}"
        for g in geoms:
            folium.Polygon(
                locations=_aneis_folium(g),
                color="#0E151C" if i in partes else "#E6EDF3" if i in mudam else color,
                weight=1 if i in partes else 2.5 if i in mudam else 1.5,
                dash_array="3 4" if i in partes else "6 5" if i in mudam else None,
                fill=True, fill_color=color, fill_opacity=0.35,
                tooltip=dica,
            ).add_to(fmap)
        if geoms:
            p = max(geoms, key=lambda g: g.area).representative_point()
            folium.Marker(location=[p.y, p.x], icon=_icone_zona(rot, False, i in mudam),
                          tooltip=dica).add_to(fmap)
    for g in (zonas["grupos"] if zonas else []):
        if len(g) < 2:
            continue
        muda = g[0] in mudam                 # igual em todo o grupo
        for forma in _geoms_zona(None, contorno_grupo(zonas, g)):
            for anel in [forma.exterior, *forma.interiors]:
                folium.PolyLine(
                    locations=[[la, lo] for lo, la in anel.coords],
                    color="#E6EDF3" if muda else _DEC_BARRA.get(regions[g[0]]["decision"], "#888"),
                    weight=2.5, opacity=1, dash_array="6 5" if muda else None,
                    interactive=False).add_to(fmap)
    for name, (lat, lon) in CITIES.items():
        folium.CircleMarker(location=[lat, lon], radius=3, color="#0E151C",
                            fill=True, fill_color="#0E151C", fill_opacity=0.9,
                            tooltip=name).add_to(fmap)
    if aerodromo in AERODROMES:
        folium.CircleMarker(location=list(AERODROMES[aerodromo]), radius=8, color="#7CC4FF",
                            weight=3, fill=True, fill_color="#7CC4FF", fill_opacity=0.35,
                            tooltip=aerodromo).add_to(fmap)
    x0, y0, x1, y1 = FIR_POLYGON.bounds
    fmap.fit_bounds([[y0, x0], [y1, x1]])
    if sel:
        camada_zona(regions, ordem, sel, mudam, zonas).add_to(fmap)
    return fmap


def camada_zona(regions, ordem, sel, mudam=None, zonas=None):
    """(5.1.4) Camada da zona escolhida: contorno branco (exterior e buracos;
    5.1.2) e o número com aro branco. Nada nela recebe toques (interactive=
    False): o toque passa para a zona por baixo. É desenhada depois de todas
    as zonas, para nenhuma lhe tapar o contorno nas fronteiras comuns."""
    import folium
    fg = folium.FeatureGroup(name="zona escolhida", control=False)
    if not sel or not 1 <= sel <= len(ordem):
        return fg
    i = ordem[sel - 1]
    geoms = _geoms_zona(regions[i], zonas["poligono"][i] if zonas else None)
    for g in geoms:
        for anel in [g.exterior, *g.interiors]:
            folium.PolyLine(locations=[[la, lo] for lo, la in anel.coords],
                            color="#FFFFFF", weight=4, opacity=1,
                            interactive=False).add_to(fg)
    if geoms:
        p = max(geoms, key=lambda g: g.area).representative_point()
        folium.Marker(location=[p.y, p.x],
                      icon=_icone_zona(zonas["rotulos"][sel - 1] if zonas else sel, True,
                                       i in (mudam or {})),
                      interactive=False).add_to(fg)
    return fg


def html_legenda_mapa(muda=False, partes=False):
    """(5.1.1, pedido do Duarte a 18-nov-2026) Legenda por baixo do mapa:
    só as três cores da decisão, numa caixa pequena (como na maqueta).
    (7.4.1) Com `muda`, explica o tracejado e o ⏱ das zonas que mudam.
    (7.9) Com `partes`, explica o 1A, 1B…"""
    cor = "".join(f'<span><i style="background:{_DEC_BARRA[d]}"></i>{d}</span>'
                  for d in ("NO-GO", "MARGINAL", GO_COND, "GO"))
    if muda:
        cor += ('<span><i style="background:none;border:2px dashed #E6EDF3"></i>'
                '⏱ muda durante o período: a cor é o pior; toca na zona</span>')
    if partes:
        cor += ('<span><i style="background:none;border:1px dashed #8FA3B5"></i>'
                '1A, 1B…: a mesma decisão, com motivos diferentes</span>')
    return f'<div class="gv-legmapa" role="img" aria-label="Legenda: NO-GO, MARGINAL, GO COND., GO">{cor}</div>'


_AVISO_EMOJI_RE = re.compile(r"^(?:[^\w«(\"']|[\u2139\ufe0f])+", re.U)   # ℹ️ é "letra"


def titulo_aviso(md):
    """(5.1) Título curto de um aviso (o texto completo fica no corpo):
    sem emojis nem marcação, até ao primeiro " (", ": ", ". ", " — " ou fim de
    linha, no máximo 90 caracteres."""
    t = md.split("\n", 1)[0].replace("**", "").replace("`", "")
    t = _AVISO_EMOJI_RE.sub("", t).strip()
    corte = len(t)
    for sep in (" (", ": ", ". ", " — ", " – "):
        k = t.find(sep)
        if 0 < k < corte:
            corte = k
    t = t[:corte].strip().rstrip(".:")
    return t if len(t) <= 90 else t[:87].rstrip() + "…"


def etiqueta_aviso(tipo, md):
    """(5.1) Etiqueta de um aviso em "A ter em conta": "conta para a decisão",
    "informativo" ou "verificar"."""
    baixo = md.replace("**", "").lower()
    if re.search(r"(?<!não )entra(?:\(m\))? na decisão", baixo):
        return "conta para a decisão"
    if tipo == "info" or "não afecta" in baixo or "não altera" in baixo:
        return "informativo"
    return "verificar"


def aviso_visivel(tipo, md):
    """(5.1) Avisos que ficam sempre abertos (não vão para "A ter em conta"):
    os de erro, GAMET fora da validade e GAMET do arquivo (não é o actual).
    (7.4.2) Também a nota de um GAMET que entra em vigor dentro de 2 h.
    (7.6) E o "Valor só junto ao relevo" de uma linha com "MT ABV" logo a seguir
    à área: fora do relevo a linha não conta (aviso sempre visível, decisão do
    Duarte a 21-dez-2026).
    (7.7) E a "Possível gralha no boletim do IPMA": a app pode ter lido mal."""
    return (tipo == "erro" or "FORA DO PERÍODO" in md or "GAMET DO ARQUIVO" in md
            or "Ainda não está em vigor" in md or _FRASE_MT_76 in md
            or "**Possível gralha no boletim do IPMA**" in md
            or "**Recolha do IPMA parada" in md)      # (7.8)

# -------------------------------------------------
# EXECUÇÃO
# -------------------------------------------------

# Recurso ao arquivo quando o IPMA não tem GAMET (pedido no carregamento,
# mas só aqui o motor — parse_validity — já está definido).
if st.session_state.pop("_tentar_recurso", False):
    _idx_r = fetch_arquivo_indice()
    _txt_r, _info_r, _bol_arq = gamet_de_recurso(lambda: _idx_r, fetch_arquivo)
    if _txt_r:
        # (7.8) Os boletins que esta sessão conhece, para os comparar com o sinal
        st.session_state["_recolha_ficheiros"] = [
            e.get("ficheiro") for e in _idx_r[1]["sigmets"]]
        st.session_state["gamet_loaded"] = _txt_r
        st.session_state["gamet_loaded_at"] = (
            datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%MZ") + " (arquivo)")
        st.session_state["gamet_fonte"] = "arquivo_recurso"
        st.session_state["arquivo_entrada"] = _info_r
        st.session_state["_active_gamet_text"] = _txt_r.strip()
        # SIGMETs: os do arquivo (recolhidos de 15 em 15 min) mais os da
        # página do IPMA, se respondeu — a união é a leitura conservadora
        _pag = st.session_state.get("_pagina_sem_gamet") or []
        st.session_state["ipma_boletins"] = _bol_arq + [b for b in _pag if b not in _bol_arq]
        # Hora a que a página foi vista; None = não foi vista (7.6.4: "N/VERIF.")
        st.session_state["ipma_boletins_at"] = st.session_state.get("_pagina_sem_gamet_at")
        st.session_state["ipma_boletins_fonte"] = (
            "página do IPMA + arquivo" if _pag else "arquivo (recolha de 15 em 15 min)")
        st.rerun()
    elif not st.session_state.get("_ipma_consultado"):
        # (7.6.5) O arquivo não serve: agora sim, o IPMA
        with st.spinner("A carregar GAMET do Self-Briefing IPMA..."):
            _carregar_do_ipma()
        st.rerun()
    else:
        st.session_state["gamet_fetch_error"] = (
            st.session_state.get("gamet_fetch_error", "") + f"\n\nArquivo: {_info_r}.")
        st.rerun()   # o erro é mostrado lá em cima, no expander do IPMA

with _c_ctrl:
    if st.button("🔍 Analisar GAMET", width="stretch") and gamet_text.strip():
        st.session_state["_active_gamet_text"] = gamet_text.strip()
        st.rerun()

# O bloco do briefing vai para _c_brief (topo do ecrã). Indentação de 2
# espaços no "with" para não reindentar a legenda, que é um texto longo.
if st.session_state.get("_active_gamet_text"):
  with _c_brief:
    gamet_text = st.session_state["_active_gamet_text"]
    _agora = datetime.now(timezone.utc)

    # Toda a análise (validade, regiões, SIGMETs, avisos) está no motor:
    # analisar_gamet, partilhada com a interface NiceGUI.
    _carregado = gamet_text.strip() == st.session_state.get("gamet_loaded", "").strip()
    _r = analisar_gamet(
        gamet_text,
        fonte=st.session_state.get("gamet_fonte", "ipma") if _carregado else "manual",
        boletins=st.session_state.get("ipma_boletins"),
        boletins_at=st.session_state.get("ipma_boletins_at"),
        boletins_fonte=st.session_state.get("ipma_boletins_fonte", "página do IPMA"),
        indice=st.session_state.get("arquivo_indice"),
        entrada=st.session_state.get("arquivo_entrada"),
        agora=_agora,
        boletins_arquivo=_boletins_arquivo_recentes(_agora) if _carregado else None,
        ipma_consultado=st.session_state.get("_ipma_consultado", False),
        recolha=(estado_recolha(_sinais_recolha(), st.session_state.get("_recolha_ficheiros"), _agora)
                 if _carregado and st.session_state.get("gamet_fonte") == "arquivo_recurso"
                 else None),
    )
    validity_label, start_dt = _r["validity_label"], _r["ini"]
    dynamic_regions = _r["regioes"]
    fzlvl_min, qnh_min, wind_data = _r["fz"], _r["qnh"], _r["wind"]

    st.markdown(html_faixa(_r["faixa_val"], _r["faixa_exp"], *_r["faixa_sig"]),
                unsafe_allow_html=True)
    _mostrar = {"erro": st.error, "aviso": st.warning, "info": st.info, "ok": st.caption}
    for _tipo, _txt in _r["avisos"]:
        if _tipo == "ok":
            st.caption(_txt)

    # Zonas numeradas de norte para sul (5.1): zona 1 = a mais a norte
    # (7.9) As vizinhas com a mesma decisão são partes da mesma zona (1A, 1B…)
    _zonas = zonas_mapa(_r)
    _ordem, _rot = _zonas["ordem"], _zonas["rotulos"]
    _zona_de = {_i: _z for _z, _i in enumerate(_ordem, 1)}

    # ---- Veredicto global, com o porquê ----
    st.markdown(html_veredicto(_r["por_dec"], _r["area"], resto_par(_r),
                               porque_veredicto(dynamic_regions, _r.get("blocos"))),
                unsafe_allow_html=True)
    # Falhar em voz alta: os erros, o GAMET fora da validade e o GAMET do
    # arquivo ficam sempre abertos, logo a seguir ao veredicto
    for _tipo, _txt in _r["avisos"]:
        if _tipo != "ok" and aviso_visivel(_tipo, _txt):
            _mostrar[_tipo](_txt)

    # ---- O meu aeródromo ----
    airport_options = ["— Seleccionar —"] + sorted(AERODROMES.keys())
    # A escolha fica memorizada entre análises — quem voa sempre do mesmo
    # sítio não tem de o seleccionar de cada vez
    _guardado = st.session_state.get("aerodromo_preferido", "— Seleccionar —")
    _idx = airport_options.index(_guardado) if _guardado in airport_options else 0
    selected_airport = st.selectbox(
        "O meu aeródromo",
        options=airport_options,
        index=_idx,
        help="Mostra a decisão VFR exacta para esse aeródromo, com base na "
             "geometria real do GAMET. A escolha fica memorizada nesta sessão.",
    )
    _meu_reg = _meu_ponto = None
    if selected_airport != "— Seleccionar —":
        _meu_ponto = AERODROMES[selected_airport]
        _meu_reg = find_region_for_point(dynamic_regions, *_meu_ponto)
    _meu_z = next((_zona_de[_i] for _i, _g in enumerate(dynamic_regions) if _g is _meu_reg), None)
    if _meu_ponto:
        st.markdown(html_meu_aerodromo(selected_airport, _rot[_meu_z - 1] if _meu_z else None, _meu_reg,
                                       resto_par(_r, ponto=_meu_ponto)),
                    unsafe_allow_html=True)

    # Zona escolhida: começa na do meu aeródromo (ou na 1); um GAMET novo ou
    # um aeródromo novo voltam a pôr a zona do aeródromo
    _opcoes = list(range(1, len(_ordem) + 1))
    _zona_ini = _meu_z or 1
    _chave_g = (hash(gamet_text), selected_airport)
    if (st.session_state.get("_zona_gamet") != _chave_g
            or st.session_state.get("zona_sel") not in _opcoes):
        st.session_state["_zona_gamet"] = _chave_g
        st.session_state["zona_sel"] = _zona_ini
    if selected_airport != _guardado:
        st.session_state["aerodromo_preferido"] = selected_airport
    # ---- Mapa, botões ZONA, painel da zona e quadro (5.1.4) ----
    # Num fragmento: tocar numa zona ou num botão só corre esta secção (não a
    # análise, o PDF nem o resto da página). O mapa base não depende da zona
    # escolhida e tem chave fixa: o componente não o monta de novo, só troca a
    # camada da zona (feature_group_to_add). O toque é lido do session_state no
    # início da volta, para o contorno e o painel já irem com a zona nova.
    _chave_mapa = f"mapa_{abs(hash(_chave_g)) % 10**8}"

    @st.fragment
    def _secao_zonas():
        if _FOLIUM_OK and _ST_FOLIUM_OK:
            _v = st.session_state.get(_chave_mapa) or {}
            _cnt = (_chave_mapa, _v.get("last_object_clicked_count") or 0)
            if _cnt[1] and st.session_state.get("_mapa_toque") != _cnt:
                st.session_state["_mapa_toque"] = _cnt
                _z = zona_do_clique(_v.get("last_object_clicked_tooltip"), len(_opcoes), _rot)
                if _z:
                    st.session_state["zona_sel"] = _z
        _sel = st.session_state.get("zona_sel") or _zona_ini
        _aer = selected_airport if _meu_ponto else None
        _mudam = zonas_que_mudam(_r)
        if _FOLIUM_OK and _ST_FOLIUM_OK:
            st_folium(mapa_zonas(dynamic_regions, _ordem, None, _aer, _mudam, _zonas), key=_chave_mapa,
                      feature_group_to_add=camada_zona(dynamic_regions, _ordem, _sel, _mudam, _zonas),
                      height=460, use_container_width=True,
                      returned_objects=["last_object_clicked_tooltip",
                                        "last_object_clicked_count"])
            st.markdown(html_legenda_mapa(bool(_mudam), len(_zonas["grupos"]) < len(_ordem)), unsafe_allow_html=True)
        elif _FOLIUM_OK:
            _mapa_html = mapa_zonas_html(dynamic_regions, _ordem, _sel, _aer, _mudam, _zonas)
            # st.iframe substitui st.components.v1.html (descontinuado)
            if hasattr(st, "iframe"):
                st.iframe(_mapa_html, height=460)
            else:
                st.components.v1.html(_mapa_html, height=460)
            st.markdown(html_legenda_mapa(bool(_mudam), len(_zonas["grupos"]) < len(_ordem)), unsafe_allow_html=True)
        else:
            st.warning("Folium não instalado — mapa estático disponível no PDF.")

        _sel = st.segmented_control(
            "Zona", _opcoes, format_func=lambda n: f"ZONA {_rot[n - 1]}", key="zona_sel",
            label_visibility="collapsed", width="stretch") or _zona_ini
        _i_sel = _ordem[_sel - 1]
        _reg_sel = dynamic_regions[_i_sel]
        st.markdown(html_zona(_rot[_sel - 1], _reg_sel,
                              100 * _zonas["poligono"][_i_sel].area / FIR_POLYGON.area,
                              dynamic_regions, annotate_window_notes(_reg_sel.get("notas"), start_dt),
                              resto_par(_r, regiao=_i_sel), _r.get("blocos"),
                              {"tro": linha_da_regiao(_r, _i_sel), "agora": _agora,
                               "fim": _r.get("fim"), "activo": _r.get("activo")},
                              _r.get("blocos_nao_lidos") or (), nota_faixa_mar(_r, _i_sel)),
                    unsafe_allow_html=True)
        st.subheader("Porquê · por fenómeno e zona")
        st.markdown(html_quadro(dynamic_regions, _ordem, _sel, wind_data, _r.get("blocos"), _rot),
                    unsafe_allow_html=True)

    _secao_zonas()

    # ---- A ter em conta: título + etiqueta; o texto completo a um toque ----
    _conta = [(_t, _x) for _t, _x in _r["avisos"]
              if _t != "ok" and not aviso_visivel(_t, _x)]
    if _conta:
        st.subheader(f"A ter em conta · {len(_conta)}")
        _badge = {"verificar": ":orange-badge[verificar]",
                  "informativo": ":blue-badge[informativo]",
                  "conta para a decisão": ":red-badge[conta para a decisão]"}
        for _tipo, _txt in _conta:
            with st.expander(f"{titulo_aviso(_txt)} {_badge[etiqueta_aviso(_tipo, _txt)]}"):
                _mostrar[_tipo](_txt)

    # ---- Resto do briefing, em separadores ----
    tab_vento, tab_s2, tab_txt, tab_leg = st.tabs(
        ["Vento/Temp", "Secção II", "Texto GAMET", "Legenda"])

    with tab_vento:
        if wind_data:
            header = ["Nível"] + [s["station"] for s in wind_data]
            rows = []
            for lvl in _WIND_LEVELS:
                row = [lvl]
                for s in wind_data:
                    entry = s["levels"].get(lvl)
                    if entry:
                        sign = "+" if entry["temp"] >= 0 else ""
                        row.append(f"{entry['dir']:03d}°/{entry['spd']:03d}kt "
                                   f"{sign}{entry['temp']}°C")
                    else:
                        row.append("—")
                rows.append(row)
            if _PANDAS_OK:
                st.dataframe(pd.DataFrame(rows, columns=header),
                             width="stretch", hide_index=True)
            else:
                md = "| " + " | ".join(header) + " |\n"
                md += "| " + " | ".join(["---"] * len(header)) + " |\n"
                for row in rows:
                    md += "| " + " | ".join(row) + " |\n"
                st.markdown(md)
        else:
            st.caption("Este GAMET não traz vento e temperatura por níveis.")

    with tab_s2:
        _t1 = f"{qnh_min} hPa" if qnh_min else "—"
        _t2 = f"{fzlvl_min} ft AMSL" if fzlvl_min else "—"
        st.markdown(
            '<div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px">'
            f'<div class="gv-tile"><span class="gv-k">QNH MÍN.</span><br><span class="gv-v">{_e(_t1)}</span></div>'
            f'<div class="gv-tile"><span class="gv-k">ISO 0 °C MÍN. (FZLVL)</span><br><span class="gv-v">{_e(_t2)}</span></div>'
            '</div>', unsafe_allow_html=True)

    with tab_txt:
        try:
            st.code(gamet_text, language=None, wrap_lines=True)
        except TypeError:   # Streamlit antigo, sem wrap_lines
            st.code(gamet_text, language=None)

    with tab_leg:
        st.markdown("""
### 📐 Referência técnica

**Decisão VFR:**
- 🟢 GO – Condições VFR aceitáveis
- 🔵 GO COND. – GO abaixo de um tecto: TURB/ICE/MTW severos (GAMET ou SIGMET) só a partir do FL100; voar 1000 ft abaixo do limite inferior (ex.: ABV FL120 → GO abaixo do FL110)
- 🟠 MARGINAL – Próximo dos mínimos (precaução)
- 🔴 NO-GO – Abaixo dos mínimos ou fenómeno perigoso (trovoada, CB, gelo/turbulência severos, SIGMET…)

A decisão é o **pior caso de todo o período** do GAMET. As janelas horárias (ex.: 09/11) não a mudam; só a linha "Resto do período" (ver abaixo).

**Campos:**
- 👁️ VIS – Visibilidade horizontal em metros. LCA = condição localizada (não cobre toda a área)
- 🌧️ Precipitação – Chuva (RA), chuvisco (DZ), aguaceiros (SH), granizo pequeno (GS) escritos na visibilidade. Só informativo
- ☁️ BASE – Base das nuvens significativas (SIG CLD: BKN/OVC baixas e CB/TCU) em ft AGL (acima do solo). Bases em AMSL são comparadas com o relevo mais alto (MEF) de cada quadrícula. Uma base sem AGL nem AMSL no GAMET é lida como AGL
- ⛈️ TS – Trovoadas: ISOL / OCNL / FRQ / EMBD
- ☁️ CB – Cumulonimbos em SIG CLD (com ou sem trovoada no SIGWX). TCU sozinho não conta
- 🌪 TURB – Turbulência: MOD (moderada) / SEV (severa)
- ❄️ ICE – Gelo em voo: MOD (moderado) / SEV (severo)

**Regras de decisão** (limiares do AIP português; coincidem com o GAFOR alemão na visibilidade e na base):
- VIS < 1500 m → NO-GO (MARGINAL se LCA) · VIS < 5000 m → MARGINAL
- BASE < 500 ft AGL → NO-GO · BASE < 1000 ft AGL → MARGINAL (conta sempre a base mais baixa)
- TS ISOL → MARGINAL · TS OCNL / GEN / ISOL/EMBD / EMBD / FRQ → NO-GO
- CB ISOL → MARGINAL · CB EMBD / OCNL / FRQ / sem qualificador → NO-GO
- TURB ou ICE SEV/HVY → NO-GO; com limite inferior escrito a partir do FL100 (ABV FL100, FL120/FL150) → GO COND. abaixo de 1000 ft desse limite (MOD é só informativo)
- MTW (onda de montanha) SEV → NO-GO · MOD → MARGINAL
- TURB, ICE ou MTW sem intensidade escrita (nem MOD nem SEV) → NO-GO, como se fosse SEV, com um aviso
- SFC WSPD / SFC WIND ≥ 30 kt → NO-GO
- SIGWX: SQL, FZRA, FZDZ, DS, SS, GR, FC → NO-GO
- MT OBSC, VA → NO-GO
- SIGMET em vigor → NO-GO na sua área + 10 NM; só de TURB/ICE/MTW severos com o limite inferior entre o FL100 e o FL195 → GO COND.; todo acima do FL195 → só informativo
- AIRMET em vigor → as mesmas regras do GAMET, na área do AIRMET (TURB/ICE SEV num AIRMET → NO-GO, sem GO COND.)
- Precipitação (RA, DZ, SHRA, GS…) → não decide: o que conta é a visibilidade da mesma linha

---

### 🧑‍✈️ O que significa para mim?

**Decisão:**
- 🟢 GO – As condições estão dentro dos mínimos. Voo VFR possível com atenção normal.
- 🔵 GO COND. – Podes voar, mas só abaixo do tecto indicado (ex.: "GO abaixo do FL110"): há turbulência, gelo ou onda de montanha severos acima dele. Planeia a altitude de cruzeiro com margem.
- 🟠 MARGINAL – As condições estão no limite. Voa apenas se tiveres experiência e alternativas claras. Monitoriza a meteorologia em voo.
- 🔴 NO-GO – Não descolares em VFR. As condições estão abaixo dos mínimos legais ou há fenómenos perigosos.

**Resto do período:**
- Quando uma janela horária do GAMET já terminou há mais de 1 h, a app mostra também "Resto do período (12–15Z): …" com a decisão de agora até ao fim da validade, se for melhor do que a do período inteiro. É só informativa: a cor da zona continua a ser o pior caso.

**Visibilidade (VIS):**
- Abaixo de 5000m estás abaixo do mínimo VMC do SERA no espaço G (abaixo de 3000 ft AMSL / 1000 ft acima do terreno). A redução a 1500 m só existe se a autoridade a autorizar, e o AIP português não a publica.
- Abaixo de 1500m nem com essa redução o voo VFR seria possível.
- LCA significa que a má visibilidade é localizada — pode ser nevoeiro numa zona específica, não em toda a rota.
- "MT ABV 035HFT AMSL 0200M SN" — o valor depois do MT ABV só conta junto ao relevo acima dessa altitude (serras), não necessariamente na pista. A app avisa quando o faz.
- "N OF N3900 MT ABV 050HFT AMSL LCA BKN 002-008/010HFT AGL" — com o MT ABV logo a seguir à área (visibilidade e nuvens), a linha inteira só conta nas quadrículas dessa área com relevo (MEF) a essa altitude ou mais. Fora delas não conta, e o aviso fica sempre aberto.

**Precipitação:**
- Chuva, chuvisco ou granizo pequeno aparecem no quadro e na zona, a cinzento: não impedem o voo por si só, mas reduzem a visibilidade e o conforto.
- Com chuva forte ou aguaceiros (+RA, SHRA) a app junta a nota "pistas de terra podem estar encharcadas — confirmar o estado da pista". Atenção às pistas de ultraleves em terra batida.
- O que entra na decisão é a visibilidade escrita na mesma linha, e o CB ou a trovoada nos seus campos.

**Base das nuvens (BASE):**
- Indica a que altura acima do solo começam as nuvens significativas previstas no GAMET (nebulosidade fragmentada ou encoberta, ou nuvens convectivas).
- O intervalo (ex.: "200–800 ft AGL", de BKN 002-008) diz entre que alturas está a base. A decisão usa sempre a mais baixa.
- "(local)" = LCA no GAMET · "(… ft AMSL no GAMET, junto ao relevo)" = base dada em altitude, convertida contra o relevo · "(sem referência no GAMET, lida como AGL)" = o GAMET não dizia AGL nem AMSL.
- Uma base de 1000 ft AGL ou mais aparece a cinzento: não decide, é só informação.
- Abaixo de 1000ft AGL tens muito pouco espaço para voar por baixo das nuvens.
- Abaixo de 500ft AGL não consegues cumprir a altura mínima de 500 ft do AIP e ficar livre de nuvens ao mesmo tempo.
- Nuvens baixas da Secção II (CLD) não entram na decisão; se ficarem abaixo de 1000 ft AGL (ou a menos de 500 ft do relevo) a app dá uma nota informativa.

**Trovoadas (TS) e cumulonimbos (CB):**
- ISOL (isoladas) – Menos de 25% da área afetada. Visíveis e evitáveis, mas requerem desvio.
- OCNL (ocasionais) – Entre 25% e 50% da área. Difíceis de evitar completamente.
- FRQ (frequentes) – Mais de 50% da área. Praticamente impossível voar sem atravessar áreas perigosas.
- EMBD (embutidas) – Trovoadas escondidas dentro de nuvens. Não as consegues ver. Extremamente perigosas — evitar sempre.
- ISOL/EMBD – Isoladas mas embutidas em nuvens. Invisíveis ao piloto — tratar como OCNL.
- Um CB colado a outra nuvem no SIG CLD, sem área própria, conta em toda a FIR: o GAMET não diz onde está.

**Turbulência (TURB):**
- MOD (moderada) – Dificulta o controlo da aeronave. Objetos soltos podem mover-se na cabine. Reduz o conforto e aumenta a fadiga.
- SEV (severa) – Pode causar perda temporária de controlo. Objetos podem ser projetados. Evitar esta área.

**Gelo em voo (ICE):**
- Forma-se quando a aeronave voa através de nuvens com temperatura abaixo de 0°C.
- MOD (moderado) – Acumulação significativa. Perigoso para aeronaves sem sistema anti-gelo.
- SEV (severo) – Acumulação rápida e intensa. Perigoso mesmo com sistema anti-gelo. Evitar.
- O FZLVL (nível de gelo) indica a altitude a partir da qual a temperatura desce abaixo de 0°C.

**QNH mínimo:**
- Pressão atmosférica mínima prevista na área. Usa este valor para calibrar o altímetro se voares para o ponto mais baixo da FIR.

**Outros fenómenos:**
- ⛰️ MT OBSC – Montanhas obscurecidas por nuvens ou neblina. NO-GO imediato para VFR — terreno elevado invisível.
- 🌋 VA – Cinzas vulcânicas. NO-GO imediato — perigo para motores e visibilidade.
- 💨 SFC WSPD / SFC WIND – Vento médio generalizado à superfície (o GAMET só o indica a partir de 30 kt). NO-GO: fora dos limites de qualquer ultraleve.
- 🌊 MTW – Onda de montanha. SEV → NO-GO. MOD → MARGINAL: as descendentes junto ao relevo podem exceder a razão de subida de uma aeronave com pouca potência.
- SQL – Linha de borrasca · FZRA / FZDZ – Chuva / chuvisco que gela · DS / SS – Tempestade de poeira / areia · GR – Granizo · FC – Nuvem funil. Todos NO-GO.
- 🚨 SIGMET – Aviso de fenómeno perigoso. A app usa o campo "SIGMET APPLICABLE" do GAMET **e** os SIGMETs em vigor na página do IPMA (que podem ter saído depois do GAMET). Um SIGMET com área legível põe NO-GO nessa área + 10 NM (estendida na direcção do movimento, se o SIGMET se desloca); sem área legível, ou só com o identificador no GAMET, NO-GO em toda a área. Um SIGMET referido pelo GAMET que já expirou ou foi cancelado deixa de contar (com aviso) — lê sempre o SIGMET completo.
- 🚨 Níveis do SIGMET – O VFR não se faz acima do FL195 (SERA). Um SIGMET só de turbulência, gelo ou onda de montanha severos com o limite inferior acima do FL195 é só informativo; entre o FL100 e o FL195 dá GO COND. (GO 1000 ft abaixo do limite). Na dúvida (níveis por ler, outro fenómeno), conta como NO-GO.
- AIRMET – Desde a 4.0 entra na decisão com as mesmas regras do GAMET (VIS, base, TS/CB, MTW, MT OBSC, SFC WSPD; TURB/ICE MOD são informativos), só na área do AIRMET (sem margem). Os motivos dizem "AIRMET n — …". Um AIRMET que a app não consegue ler dá MARGINAL na sua área, com aviso.

**Quadro e mapa:**
- As zonas estão numeradas de norte para sul. Zonas vizinhas com a mesma decisão durante todo o período são uma só mancha no mapa, dividida a tracejado em partes (1A, 1B…): a decisão é a mesma, os motivos é que mudam. Uma faixa só de mar, sem aeródromos, pode ir junta com a parte ao lado; o painel diz o que lá não está previsto. Toca numa zona do mapa ou no botão ZONA para ver o porquê.
- Quadro: vermelho dá NO-GO · amarelo dá MARGINAL · azul dá GO COND. · cinzento é só informativo · um asterisco a seguir ao valor = só em parte da zona.
- "Parte da zona: …" = o motivo vale só numa parte da zona (zonas pequenas juntas à vizinha).

**Avisos ("A ter em conta"):**
- verificar – A app não leu tudo (campo não interpretado, campo desconhecido, área não reconhecida…). Lê o texto do GAMET nesse ponto.
- conta para a decisão – O aviso explica algo que muda onde ou como um valor conta (ex.: valor só junto ao relevo).
- informativo – Só para saberes; não muda a decisão.
- Possível gralha no boletim do IPMA – A Secção I tem uma palavra que a app não conhece (ex.: SCF/FL060 em vez de SFC/FL060). A decisão não muda, mas a app pode não ter lido bem essa parte: confirma no texto do GAMET. Uma gralha com ar de texto certo (N3805 por N3800) não é apanhada.
- Área não reconhecida – A app não conseguiu ler a área de uma linha e aplicou o fenómeno a toda a FIR (leitura conservadora).
- Área alargada – Uma área como "S BTN N3720 - N3800" foi lida para o lado maior (S OF N3800).

**Abreviaturas:**
- LCA – Local · MAR – Sobre o mar · LAN – Sobre terra · COT – Na costa
- BLW – Abaixo de (ex: VIS BLW 1500M → visibilidade inferior a 1500m).
- ABV – Acima de (ex: VIS ABV 5000M → visibilidade superior a 5000m).
- HVY – Intensidade elevada (equivale a SEV para decisão VFR).
- OBS / FCST – Observado / previsto.
- INTSF – Fenómeno em intensificação (tendência de agravamento).
- WKN – Fenómeno em enfraquecimento (tendência de melhoria).
- NC – Sem alteração de intensidade.
- STNR – Fenómeno estacionário.
- MOV – Fenómeno em movimento (ex: MOV NE 15KT).
""")

    # ---- Exportar PDF ----
    with st.spinner("A gerar PDF..."):
        pdf_bytes = generate_pdf(dynamic_regions, gamet_text, fzlvl_min, qnh_min, validity_label,
                                 wind_data, _r.get("blocos"),
                                 _r.get("blocos_nao_lidos") or (),
                                 (_r.get("ini"), _r.get("fim"), _agora), _zonas,
                                 {_i: nota_faixa_mar(_r, _i) for _i in _zonas["faixas"]})
    st.download_button(
        label="⬇️ Descarregar briefing (PDF)",
        data=pdf_bytes,
        file_name=f"briefing_lppc_{_agora.strftime('%Y%m%d_%H%MZ')}.pdf",
        mime="application/pdf",
        width="stretch",
    )
    st.markdown('<p class="gv-nota">Ferramenta de apoio à decisão. Não substitui o '
                'briefing oficial nem o juízo do piloto.</p>', unsafe_allow_html=True)
