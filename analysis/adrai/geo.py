"""Minimal, dependency-free geospatial helpers.

Reads ESRI polygon shapefiles (+ dBASE attributes) and answers point-in-polygon
queries. Sufficient for HydroBASINS level-6 basins; not a general GIS library.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Polygon:
    bbox: tuple[float, float, float, float]  # xmin, ymin, xmax, ymax
    rings: list[list[tuple[float, float]]]
    attrs: dict


def _read_dbf(path: Path) -> list[dict]:
    data = path.read_bytes()
    nrec, hlen, rlen = struct.unpack("<IHH", data[4:12])
    fields = []
    pos = 32
    while data[pos] != 0x0D:
        name = data[pos:pos + 11].split(b"\x00")[0].decode("ascii")
        ftype = chr(data[pos + 11])
        flen = data[pos + 16]
        fields.append((name, ftype, flen))
        pos += 32
    out = []
    for i in range(nrec):
        rec = data[hlen + i * rlen: hlen + (i + 1) * rlen]
        off = 1  # deletion flag
        row = {}
        for name, ftype, flen in fields:
            raw = rec[off:off + flen].decode("latin-1").strip()
            off += flen
            if ftype in "NF":
                try:
                    row[name] = float(raw) if ("." in raw or "e" in raw.lower()) else int(raw)
                except ValueError:
                    row[name] = None
            else:
                row[name] = raw
        out.append(row)
    return out


def read_polygon_shapefile(shp: Path) -> list[Polygon]:
    shp = Path(shp)
    attrs = _read_dbf(shp.with_suffix(".dbf"))
    data = shp.read_bytes()
    pos = 100
    polys = []
    idx = 0
    while pos < len(data):
        _, clen = struct.unpack(">II", data[pos:pos + 8])
        pos += 8
        content = data[pos:pos + clen * 2]
        pos += clen * 2
        stype = struct.unpack("<i", content[:4])[0]
        if stype == 0:
            idx += 1
            continue
        if stype not in (5, 15, 25):
            raise ValueError(f"unsupported shape type {stype}")
        xmin, ymin, xmax, ymax = struct.unpack("<4d", content[4:36])
        nparts, npts = struct.unpack("<ii", content[36:44])
        parts = list(struct.unpack(f"<{nparts}i", content[44:44 + 4 * nparts]))
        pstart = 44 + 4 * nparts
        pts = [struct.unpack("<2d", content[pstart + 16 * k: pstart + 16 * (k + 1)]) for k in range(npts)]
        parts.append(npts)
        rings = [pts[parts[k]:parts[k + 1]] for k in range(nparts)]
        polys.append(Polygon((xmin, ymin, xmax, ymax), rings, attrs[idx]))
        idx += 1
    return polys


def _in_ring(x: float, y: float, ring: list[tuple[float, float]]) -> bool:
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def point_in_polygon(x: float, y: float, poly: Polygon) -> bool:
    """Even-odd rule across all rings (handles holes in shapefile polygons)."""
    xmin, ymin, xmax, ymax = poly.bbox
    if not (xmin <= x <= xmax and ymin <= y <= ymax):
        return False
    inside = False
    for ring in poly.rings:
        if _in_ring(x, y, ring):
            inside = not inside
    return inside


class PolygonIndex:
    """Coarse grid index over polygon bounding boxes for fast lookups."""

    def __init__(self, polys: list[Polygon], cell: float = 1.0):
        self.polys = polys
        self.cell = cell
        self.grid: dict[tuple[int, int], list[int]] = {}
        for i, p in enumerate(polys):
            xmin, ymin, xmax, ymax = p.bbox
            for gx in range(int(xmin // cell), int(xmax // cell) + 1):
                for gy in range(int(ymin // cell), int(ymax // cell) + 1):
                    self.grid.setdefault((gx, gy), []).append(i)

    def lookup(self, lon: float, lat: float) -> Polygon | None:
        key = (int(lon // self.cell), int(lat // self.cell))
        for i in self.grid.get(key, []):
            if point_in_polygon(lon, lat, self.polys[i]):
                return self.polys[i]
        return None
