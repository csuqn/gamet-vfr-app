"""7.8.1 — os números das zonas no mapa (captura do Duarte de 1-jan-2027: imagens
partidas). O folium 1.1.0 passou o setIcon do marcador para um sítio que o
streamlit-folium não lê; requirements.txt fica em folium < 1.1. O teste olha para
o JavaScript que o st_folium envia ao browser, com as versões instaladas."""
import re

import pytest

from conftest import build_gamet


def test_numeros_das_zonas_chegam_ao_browser(eng):
    pytest.importorskip("folium")
    sf = pytest.importorskip("streamlit_folium")
    r = eng.analisar_gamet(build_gamet("SECN I SIG CLD:N OF N4000 BKN 002/010HFT AGL"))
    ordem = eng.zonas_ordem(r["regioes"])
    assert len(ordem) >= 2
    mapa = eng.mapa_zonas(r["regioes"], ordem, None)
    mapa.get_root().render()
    mapa.render()
    js = sf._get_map_string(mapa)
    camada = sf._get_feature_group_string(eng.camada_zona(r["regioes"], ordem, 1), map=mapa)
    for texto, n in ((js, len(ordem)), (camada, 1)):
        marcadores = set(re.findall(r"(\w+) = L\.marker\(", texto))
        assert len(marcadores) == n
        assert set(re.findall(r"(\w+)\.setIcon\(", texto)) == marcadores
