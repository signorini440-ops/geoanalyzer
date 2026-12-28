"""Tela do programa. Para abrir:  python -m streamlit run app.py

A tela só pede os arquivos, chama o núcleo e mostra o resultado. Nenhuma conta é feita aqui.
"""

import hashlib
import tempfile
from dataclasses import dataclass
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

from geoanalyzer.config import DEFAULT_LIMITS
from geoanalyzer.exceptions import GeoAnalyzerError
from geoanalyzer.formatting import numero
from geoanalyzer.geo.validate import class_fields, validate_aoi, validate_theme
from geoanalyzer.io import export
from geoanalyzer.io.vector import load_vector
from geoanalyzer.models import AnalysisRequest, AnalysisResult, ValidatedLayer
from geoanalyzer.services.analysis import run_analysis
from geoanalyzer.ui.charts import composition_chart
from geoanalyzer.ui.map_view import preview_map, result_map
from geoanalyzer.ui.text import texto_markdown

EXEMPLO = Path(__file__).parent / "examples" / "dados"
LIMITE_MB = DEFAULT_LIMITS.max_bytes // 1024**2
OPCOES_MAPA = {
    "displaylogo": False,
    "scrollZoom": True,
    "modeBarButtonsToRemove": ["select2d", "lasso2d"],
}


@dataclass(frozen=True)
class Arquivo:
    nome: str
    conteudo: bytes
    fonte: str = ""  # só o exemplo já vem com a fonte escrita


@dataclass(frozen=True)
class Pedido:
    """O que a pessoa escolheu na conferência."""

    campo: str
    crs: str | None
    fontes: dict[str, str]


@dataclass(frozen=True)
class Baixavel:
    rotulo: str
    explicacao: str
    nome: str
    conteudo: bytes
    tipo: str


def main() -> None:
    st.set_page_config(page_title="Uso do Solo Rio Claro", layout="wide")
    st.title("Uso do Solo Rio Claro")
    st.write("Calcula a área de cada classe de um mapa dentro de um limite.")

    area, camada = escolher_arquivos()
    if area is None:
        return
    pedido = conferir(area, camada)
    if pedido is None:
        return

    # O resultado só aparece enquanto valer para os arquivos e as opções que estão na tela.
    chave = (_resumo(area), _resumo(camada), pedido)
    st.subheader("3. Resultado")
    if st.button("Calcular", type="primary"):
        st.session_state.pop("resultado", None)
        try:
            with st.spinner("Calculando. Um mapa com milhares de polígonos leva até um minuto."):
                resultado = calcular(area, camada, pedido)
                arquivos = preparar_arquivos(resultado)
                # O desenho também demora, então fica guardado com o resultado.
                mapa = result_map(resultado, pedido.campo)
                st.session_state["resultado"] = (chave, resultado, arquivos, mapa)
        except GeoAnalyzerError as erro:
            st.error(texto_markdown(str(erro)))
            return
    guardado = st.session_state.get("resultado")
    if guardado and guardado[0] == chave:
        _, resultado, arquivos, mapa = guardado
        mostrar_resultado(resultado, mapa)
        oferecer_arquivos(arquivos)
    else:
        st.write("Confira os dados acima e clique em Calcular.")


def escolher_arquivos() -> tuple[Arquivo | None, Arquivo | None]:
    st.subheader("1. Arquivos")
    exemplo = st.toggle("Usar o exemplo inventado", help="Uma área e um mapa que não existem.")
    ajuda = f"GeoJSON com polígonos, até {LIMITE_MB} MB."
    colunas = st.columns(2)
    enviados = [
        coluna.file_uploader(
            rotulo, type=["geojson", "json"], help=ajuda, key=chave, disabled=exemplo
        )
        for coluna, rotulo, chave in zip(
            colunas, ("Área de interesse", "Camada com as classes"), ("area", "camada"), strict=True
        )
    ]
    # O envio continua na tela durante o exemplo; se saísse, os arquivos da pessoa se perderiam.
    if exemplo:
        st.info("Exemplo inventado. Os números não descrevem nenhum lugar real.")
        return _ler_exemplo("area_exemplo.geojson"), _ler_exemplo("uso_exemplo.geojson")
    area, camada = (Arquivo(e.name, e.getvalue()) if e else None for e in enviados)
    if area is None:
        st.write("Envie a área para começar, ou use o exemplo.")
    return area, camada


def conferir(area: Arquivo, camada: Arquivo | None) -> Pedido | None:
    """Mostra o que há nos arquivos. Devolve as escolhas da pessoa, ou None se faltar algo."""
    st.subheader("2. Conferência")
    esquerda, direita = st.columns([3, 2])
    with direita:
        aoi = _tentar(lambda: validate_aoi(*_abrir(area)), "Área")
        if aoi is None:
            return None
        _descrever("Área", area.nome, aoi)
        if camada is None:
            esquerda.plotly_chart(preview_map(aoi.data, None), config=OPCOES_MAPA, theme=None)
            st.write("Agora envie a camada com as classes.")
            return None

        lida = _tentar(lambda: _abrir(camada), "Camada")
        if lida is None:
            return None
        dados, avisos = lida
        campos = class_fields(dados)
        campo = st.selectbox("Campo que guarda a classe", campos, index=_campo_provavel(dados))
        tema = _tentar(lambda: validate_theme(dados, campo or "", avisos), "Camada")
        if tema is None:
            return None
        _descrever("Camada", camada.nome, tema)
        with st.expander("Opções de cálculo"):
            crs = st.text_input(
                "CRS do cálculo",
                placeholder="automático",
                help="Deixe em branco para o programa escolher. Exemplo: EPSG:31983.",
            ).strip()
        fontes = _perguntar_fontes(area, camada)
    esquerda.plotly_chart(preview_map(aoi.data, tema.data), config=OPCOES_MAPA, theme=None)
    return Pedido(campo, crs or None, fontes)


def _perguntar_fontes(area: Arquivo, camada: Arquivo) -> dict[str, str]:
    """Fonte de cada arquivo, para a ficha do cálculo. Só entra o que foi preenchido."""
    if area.fonte and camada.fonte:
        return {"area": area.fonte, "camada": camada.fonte}
    with st.expander("De onde vieram os dados (opcional)"):
        st.write("Vai para a ficha do cálculo. Exemplo: órgão, ano e endereço da página.")
        fontes = {
            "area": st.text_input("Fonte da área", key="fonte_area", max_chars=300),
            "camada": st.text_input("Fonte da camada", key="fonte_camada", max_chars=300),
        }
    return {nome: texto.strip() for nome, texto in fontes.items() if texto.strip()}


def calcular(area: Arquivo, camada: Arquivo, pedido: Pedido) -> AnalysisResult:
    """Grava os arquivos em uma pasta temporária, calcula e apaga a pasta."""
    with tempfile.TemporaryDirectory(prefix="geoanalyzer-") as pasta:
        caminho_area = _gravar(area, Path(pasta) / "area")
        caminho_camada = _gravar(camada, Path(pasta) / "camada")
        return run_analysis(
            AnalysisRequest(caminho_area, caminho_camada, pedido.campo, pedido.crs, pedido.fontes)
        )


def preparar_arquivos(r: AnalysisResult) -> list[Baixavel]:
    return [
        Baixavel(
            "Tabela (CSV)",
            "Abre no Excel ou no LibreOffice.",
            export.file_name(r, "tabela"),
            export.to_csv(r),
            "text/csv",
        ),
        Baixavel(
            "Mapa (GeoJSON)",
            "Abre no QGIS, com uma feição por classe.",
            export.file_name(r, "mapa"),
            export.to_geojson(r),
            "application/geo+json",
        ),
        Baixavel(
            "Ficha do cálculo (JSON)",
            "Diz o que entrou, o método e os avisos.",
            export.file_name(r, "ficha"),
            export.to_metadata(r),
            "application/json",
        ),
    ]


def oferecer_arquivos(arquivos: list[Baixavel]) -> None:
    st.subheader("4. Baixar")
    for coluna, arquivo in zip(st.columns(len(arquivos)), arquivos, strict=True):
        with coluna:
            st.download_button(
                arquivo.rotulo,
                arquivo.conteudo,
                arquivo.nome,
                arquivo.tipo,
                on_click="ignore",  # baixar não precisa recarregar a página
                width="stretch",
            )
            st.caption(arquivo.explicacao)


def mostrar_resultado(r: AnalysisResult, mapa: go.Figure) -> None:
    for coluna, rotulo, m2 in zip(
        st.columns(3),
        ("Área total", "Coberta pela camada", "Sem dados"),
        (r.aoi_area_m2, r.covered_area_m2, r.uncovered_area_m2),
        strict=True,
    ):
        coluna.metric(rotulo, f"{numero(m2 / 10_000)} ha")
        coluna.caption(f"{numero(100 * m2 / r.aoi_area_m2)}% da área")
    # Os avisos dos arquivos já aparecem na conferência; aqui entram só os do cálculo.
    dos_arquivos = [a for a in r.warnings if a.startswith(("Área: ", "Camada: "))]
    for aviso in r.warnings:
        if aviso not in dos_arquivos:
            st.warning(texto_markdown(aviso))

    esquerda, direita = st.columns([3, 2])
    with esquerda:
        st.plotly_chart(mapa, config=OPCOES_MAPA, theme=None)
        st.caption("Clique em um nome da legenda para esconder. Dois cliques deixam só ele.")
    with direita:
        st.table(_tabela(r), hide_index=True)
        grafico = composition_chart(r)
        if grafico is None:
            st.write("Sem gráfico: há classes sobrepostas, e a soma delas passa da parte coberta.")
        else:
            st.plotly_chart(grafico, config={"displayModeBar": False}, theme=None)
            if not r.classes_are_exclusive:
                st.caption(
                    f"As classes se repetem em {numero(r.overlap_area_m2, 1)} m². "
                    "As barras somam um pouco mais que a parte coberta."
                )

    with st.expander("Como foi calculado"):
        origem = r.provenance
        diferenca = 100 * (r.aoi_area_m2 / r.aoi_geodesic_area_m2 - 1)
        linhas = [
            f"Área: {origem.aoi_file} ({origem.aoi_original_crs})",
            f"Camada: {origem.theme_file} ({origem.theme_original_crs})",
            f"Campo de classe: {origem.class_field}",
            f"CRS do cálculo: {r.calc_crs}. {r.calc_crs_reason}",
            f"Diferença para a área medida no terreno: {numero(diferenca, 3)}%",
            f"Calculado em {origem.created_at_utc}, com a versão "
            f"{origem.software_versions['geoanalyzer']}",
        ]
        linhas += [f"Aviso. {aviso}" for aviso in dos_arquivos]
        st.markdown("\n".join(f"- {texto_markdown(linha)}" for linha in linhas))
        st.write(
            "Os percentuais são sobre a área toda. Este resultado não substitui vistoria nem "
            "parecer ambiental ou jurídico."
        )


def _tabela(r: AnalysisResult) -> list[dict[str, str]]:
    linhas = [(linha.label, linha.area_m2, linha.percent_of_aoi) for linha in r.rows]
    linhas.append(("Sem dados", r.uncovered_area_m2, 100 * r.uncovered_area_m2 / r.aoi_area_m2))
    return [
        {"Classe": texto_markdown(nome), "Hectares": numero(m2 / 10_000), "%": numero(percentual)}
        for nome, m2, percentual in linhas
    ]


def _descrever(titulo: str, nome: str, camada: ValidatedLayer) -> None:
    quantas = (
        "1 feição" if camada.feature_count == 1 else f"{numero(camada.feature_count, 0)} feições"
    )
    st.success(f"{titulo}: {texto_markdown(nome)}, {quantas}, {camada.original_crs}")
    for aviso in camada.warnings:
        st.warning(texto_markdown(aviso))


def _tentar(etapa, titulo: str):
    try:
        return etapa()
    except GeoAnalyzerError as erro:
        st.error(f"{titulo}: {texto_markdown(str(erro))}")
        return None


def _campo_provavel(dados) -> int:
    """Sugere o primeiro campo com valores que se repetem, sem ser todos iguais ou todos únicos."""
    for posicao, campo in enumerate(class_fields(dados)):
        if 1 < dados[campo].astype(str).nunique() < len(dados):
            return posicao
    return 0


def _ler_exemplo(nome: str) -> Arquivo:
    fonte = "Exemplo inventado. Não descreve nenhum lugar real."
    return Arquivo(nome, (EXEMPLO / nome).read_bytes(), fonte)


@st.cache_data(max_entries=4, show_spinner="Lendo o arquivo...")
def _abrir_bytes(nome: str, conteudo: bytes):
    with tempfile.TemporaryDirectory(prefix="geoanalyzer-") as pasta:
        return load_vector(_gravar(Arquivo(nome, conteudo), Path(pasta)))


def _abrir(arquivo: Arquivo):
    return _abrir_bytes(arquivo.nome, arquivo.conteudo)


def _gravar(arquivo: Arquivo, pasta: Path) -> Path:
    pasta.mkdir(exist_ok=True)
    caminho = pasta / Path(arquivo.nome).name  # só o nome: nada de "../" vindo de fora
    caminho.write_bytes(arquivo.conteudo)
    return caminho


def _resumo(arquivo: Arquivo) -> str:
    return arquivo.nome + hashlib.sha256(arquivo.conteudo).hexdigest()


main()
