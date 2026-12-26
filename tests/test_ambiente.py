"""Sanidade do ambiente: o pacote instala e as bibliotecas geográficas funcionam offline."""

from importlib.metadata import version

import pytest
from pyproj import CRS, Transformer

import geoanalyzer


def test_versao_do_pacote_bate_com_a_instalada():
    assert geoanalyzer.__version__ == version("geoanalyzer")


def test_crs_de_calculo_e_metrico():
    crs = CRS.from_epsg(31983)
    assert crs.is_projected
    assert {eixo.unit_name for eixo in crs.axis_info} == {"metre"}


def test_transformacao_de_ida_e_volta():
    ida = Transformer.from_crs(31983, 4326, always_xy=True)
    volta = Transformer.from_crs(4326, 31983, always_xy=True)
    x, y = volta.transform(*ida.transform(333_000, 7_394_000))
    assert (x, y) == pytest.approx((333_000, 7_394_000), abs=1e-3)
