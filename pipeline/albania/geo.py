"""Albanian atlas coordinates. Renderer dimensions are scaled to retain original sprite sizes."""

from math import cos, radians
from pipeline.core.hexgrid import HexGrid

WEST = 15.96
SHARE_OFFSET_Y = (
    900  # 24 original rows; retain the first atlas’s geography and share coordinates.
)
WIDTH, HEIGHT = 11000, 6150 + SHARE_OFFSET_Y
UNITS_PER_KM = 16
KM_LAT = 111.195
NORTH = 42.88 + SHARE_OFFSET_Y / (UNITS_PER_KM * KM_LAT)
KM_LON = KM_LAT * cos(radians(41.15))
GRID = HexGrid.covering(WIDTH, HEIGHT, 25)


def project(lon, lat):
    return (lon - WEST) * KM_LON * UNITS_PER_KM, (NORTH - lat) * KM_LAT * UNITS_PER_KM


def lonlat(x, y):
    return WEST + x / (KM_LON * UNITS_PER_KM), NORTH - y / (KM_LAT * UNITS_PER_KM)
