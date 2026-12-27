"""Lê de volta os arquivos exportados e compara com o resultado do cálculo."""

import csv
import io
import json
from dataclasses import replace
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import box

from geoanalyzer.exceptions import ExportError
from geoanalyzer.geo.validate import validate_aoi, validate_theme
from geoanalyzer.io import export
from geoanalyzer.models import AnalysisRequest, AnalysisResult
from geoanalyzer.services.analysis import analyze, run_analysis

RAIZ = Path(__file__).parents[1]
SINTETICAS = RAIZ / "tests" / "fixtures" / "sinteticas"
EXEMPLO = RAIZ / "examples" / "dados"
TEMAS = [
    "tema_disjunto",
    "tema_sobreposto",
    "tema_classe_nula",
    "tema_externo",
    "tema_toque_borda",
]


def rodar(tema="tema_disjunto", **extra) -> AnalysisResult:
    area, camada = (SINTETICAS / f"{nome}.geojson" for nome in ("aoi_quadrada", tema))
    return run_analysis(AnalysisRequest(area, camada, "classe", **extra))


def exemplo() -> AnalysisResult:
    area, camada = EXEMPLO / "area_exemplo.geojson", EXEMPLO / "uso_exemplo.geojson"
    return run_analysis(AnalysisRequest(area, camada, "uso"))


def com_classes(*classes) -> AnalysisResult:
    """Resultado com uma faixa de 100 m para cada classe dada."""
    x, y = 333_000, 7_394_000
    aoi = gpd.GeoDataFrame(geometry=[box(x, y, x + 1000, y + 1000)], crs=31983)
    faixas = [box(x + 100 * i, y, x + 100 * (i + 1), y + 1000) for i in range(len(classes))]
    coluna = pd.Series(classes, dtype=object)
    tema = gpd.GeoDataFrame({"classe": coluna}, geometry=faixas, crs=31983)
    r = analyze(validate_aoi(aoi), validate_theme(tema, "classe"))
    return replace(r, provenance=rodar().provenance)


def ler_csv(r: AnalysisResult) -> list[dict[str, str]]:
    texto = export.to_csv(r).decode("utf-8-sig")
    return list(csv.DictReader(io.StringIO(texto), delimiter=";"))


def ler_mapa(r: AnalysisResult) -> list[dict]:
    return json.loads(export.to_geojson(r))["features"]


def decimal(texto: str) -> float:
    return float(texto.replace(",", "."))


def test_csv_do_caso_conhecido():
    linhas = {x["classe"]: x for x in ler_csv(rodar())}
    assert list(linhas) == [
        "agropecuaria",
        "vegetacao",
        "Coberto",
        "Sem dados",
        "Classes sobrepostas",
        "Área total",
    ]
    vegetacao = linhas["vegetacao"]
    assert (vegetacao["tipo"], vegetacao["feicoes"]) == ("classe", "1")
    assert decimal(vegetacao["area_m2"]) == pytest.approx(400_000, abs=0.1)
    assert decimal(vegetacao["area_ha"]) == pytest.approx(40, abs=1e-5)
    assert decimal(vegetacao["area_km2"]) == pytest.approx(0.4, abs=1e-7)
    assert decimal(vegetacao["percentual_da_area"]) == pytest.approx(40, abs=1e-5)
    assert decimal(linhas["Sem dados"]["area_ha"]) == pytest.approx(10, abs=1e-5)


def test_csv_abre_no_pandas_com_as_opcoes_brasileiras():
    tabela = pd.read_csv(io.BytesIO(export.to_csv(exemplo())), sep=";", decimal=",")
    assert tabela["classe"][1] == "Vegetação nativa"
    classes = tabela[tabela["tipo"].isin(["classe", "sem_classe"])]
    total = tabela.loc[tabela["tipo"] == "total", "area_ha"].item()
    sem_dados = tabela.loc[tabela["tipo"] == "sem_dados", "area_ha"].item()
    assert classes["area_ha"].sum() + sem_dados == pytest.approx(total, abs=1e-4)


def test_csv_comeca_com_a_marca_que_o_excel_usa_para_ler_acentos():
    assert export.to_csv(rodar()).startswith(b"\xef\xbb\xbf")


def test_csv_nao_confunde_classe_com_o_que_o_programa_escreve():
    tipos = [x["tipo"] for x in ler_csv(com_classes("Sem dados", "Área total", None))]
    assert tipos[:3] == ["classe", "classe", "sem_classe"]


@pytest.mark.parametrize("nome", ["=1+1", "+a", "-a", "@a", "\ta"])
def test_csv_nao_deixa_classe_virar_formula(nome):
    r = com_classes(nome)
    assert ler_csv(r)[0]["classe"] == f"'{nome}"
    assert ler_mapa(r)[0]["properties"]["classe"] == nome  # nos outros arquivos fica como veio


def test_csv_guarda_separador_aspas_e_quebra_de_linha():
    nome = 'mata; "densa"\nalta'
    assert ler_csv(com_classes(nome))[0]["classe"] == nome


@pytest.mark.parametrize("tema", TEMAS)
def test_mapa_tem_a_mesma_area_da_tabela(tema, tmp_path):
    r = rodar(tema)
    arquivo = tmp_path / "mapa.geojson"
    arquivo.write_bytes(export.to_geojson(r))
    mapa = gpd.read_file(arquivo).to_crs(r.calc_crs)
    assert mapa.is_valid.all()
    esperado = {linha.label: linha.area_m2 for linha in r.rows if linha.area_m2 > 0}
    if r.uncovered_area_m2 > r.tolerance_m2:
        esperado["Sem dados"] = r.uncovered_area_m2
    assert dict(zip(mapa["rotulo"], mapa.area, strict=True)) == pytest.approx(esperado, abs=0.2)


def test_mapa_do_exemplo_volta_para_o_programa_com_os_mesmos_numeros(tmp_path):
    r = exemplo()
    arquivo = tmp_path / "mapa.geojson"
    arquivo.write_bytes(export.to_geojson(r))
    volta = run_analysis(AnalysisRequest(EXEMPLO / "area_exemplo.geojson", arquivo, "rotulo"))
    antes = {linha.label: linha.area_m2 for linha in r.rows} | {"Sem dados": r.uncovered_area_m2}
    depois = {linha.label: linha.area_m2 for linha in volta.rows}
    assert depois == pytest.approx(antes, abs=2)  # 2 m² em 1.674 ha, pelo arredondamento
    assert volta.uncovered_area_m2 < 2


def test_mapa_segue_a_norma_do_geojson():
    r = exemplo()
    conteudo = json.loads(export.to_geojson(r))
    assert "crs" not in conteudo
    for feicao in conteudo["features"]:
        partes = feicao["geometry"]["coordinates"]
        for poligono in partes if feicao["geometry"]["type"] == "MultiPolygon" else [partes]:
            fora = poligono[0]
            assert fora[0] == fora[-1]
            assert all(-180 <= x <= 180 and -90 <= y <= 90 for x, y in fora)
            assert all(round(v, 9) == v for ponto in fora for v in ponto)
            dobro = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(fora, fora[1:], strict=False))
            assert dobro > 0  # anti-horário


def test_mapa_mantem_o_tipo_da_classe_e_separa_os_vazios():
    propriedades = [f["properties"] for f in ler_mapa(com_classes(3, 1.5, True, None))]
    por_tipo = {(p["tipo"], p["rotulo"]): p["classe"] for p in propriedades}
    assert por_tipo[("classe", "3")] == 3
    assert por_tipo[("classe", "1.5")] == 1.5
    assert por_tipo[("sem_classe", "Sem classe")] is None
    assert por_tipo[("sem_dados", "Sem dados")] is None


def test_lado_longo_continua_no_lugar():
    # Dois retângulos de 40 km em metros. Sem pontos no meio, o lado comum sairia do lugar.
    x, y = 300_000, 7_394_000
    aoi = gpd.GeoDataFrame(geometry=[box(x, y, x + 40_000, y + 2_000)], crs=31983)
    tema = gpd.GeoDataFrame(
        {"classe": ["a"]}, geometry=[box(x, y, x + 40_000, y + 1_000)], crs=31983
    )
    r = replace(
        analyze(validate_aoi(aoi), validate_theme(tema, "classe")), provenance=rodar().provenance
    )
    # Os pontos a mais mostram por onde passa a reta em graus, que é o que o QGIS desenha.
    em_graus = gpd.GeoDataFrame.from_features(ler_mapa(r), crs=4326).segmentize(0.0005)
    volta = em_graus.to_crs(31983)
    assert volta.iloc[0].hausdorff_distance(tema.geometry[0]) < 0.001


def test_mapa_com_area_errada_nao_e_gravado():
    r = rodar()
    primeira = replace(r.rows[0], area_m2=r.rows[0].area_m2 + 100)
    with pytest.raises(ExportError, match="diferente da tabela"):
        export.to_geojson(replace(r, rows=(primeira, *r.rows[1:])))


def test_ficha_guarda_o_numero_sem_arredondar():
    r = rodar("tema_sobreposto", source_metadata={"camada": "Órgão X, 2024"})
    ficha = json.loads(export.to_metadata(r).decode("utf-8"))
    assert ficha["resultado"]["area_total_m2"] == r.aoi_area_m2
    assert [c["area_m2"] for c in ficha["resultado"]["classes"]] == [x.area_m2 for x in r.rows]
    assert ficha["resultado"]["classes_formam_um_todo"] is False
    assert ficha["entradas"]["fontes"] == {"camada": "Órgão X, 2024"}
    assert ficha["entradas"]["camada"]["sha256"] == r.provenance.theme_sha256
    assert ficha["metodo"]["crs_do_calculo"] == "EPSG:31983"
    assert ficha["avisos"] == list(r.warnings)
    assert str(SINTETICAS) not in json.dumps(ficha)  # não revela pastas do computador


def test_grava_os_tres_arquivos_e_nao_sobrescreve(tmp_path):
    r = rodar()
    caminhos = export.export_results(r, tmp_path / "nova" / "pasta")
    assert [c.name.split("_", 2)[2] for c in caminhos] == [
        "tabela.csv",
        "mapa.geojson",
        "ficha.json",
    ]
    assert len({c.name.split("_")[1] for c in caminhos}) == 1
    antes = caminhos[0].read_bytes()
    with pytest.raises(ExportError, match="Não deu para gravar"):
        export.export_results(r, tmp_path / "nova" / "pasta")
    assert caminhos[0].read_bytes() == antes


def test_sem_origem_nao_exporta():
    with pytest.raises(ExportError, match="run_analysis"):
        export.to_metadata(replace(rodar(), provenance=None))


def test_codigo_negativo_nao_ganha_apostrofo():
    rotulos = {x["classe"] for x in ler_csv(com_classes(-1, "-1"))}
    assert {"-1", "'-1"} <= rotulos
