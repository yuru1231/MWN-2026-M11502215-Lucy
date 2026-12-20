#!/usr/bin/env python3
"""Simple NTN geometry: elevation angle -> RTT_c and D_diff for a transparent LEO satellite.

Model (spherical Earth, one satellite, one Earth-fixed cell):
* Slant range from a ground point at elevation e to a satellite at altitude h:
      d(e) = sqrt((Re sin e)^2 + h^2 + 2 h Re) - Re sin e
* Transparent payload: the signal goes UE -> satellite -> gateway and back, so
      RTT = 2 (d_UE + d_GW) / c
  The gateway is assumed to see the satellite at the same elevation as the cell
  centre (TR 38.821 uses the same minimum elevation for both links).
* The cell is a disc of diameter D on the ground, centred where the elevation is e.
  Its nearest and farthest points lie in the plane of the satellite, the cell
  centre and the Earth centre, at central angles psi0 -/+ D / (2 Re).
      RTT_c  = RTT of the nearest point  (every UE pays at least this)
      D_diff = 2 (d_far - d_near) / c   (spread over the cell; the gateway link is common)
* The UE positions are not drawn: the simulator keeps d_u ~ U[0, D_diff].

Motion during one burst is ignored: a burst lasts about 0.1 s, in which a LEO-600
satellite moves about 0.76 km (7.56 km/s), much less than the slant range.

    python scripts/ntn_geometry.py              # self-check + table
"""

from __future__ import annotations

import math
from dataclasses import dataclass

RE_KM = 6371.0
C_KM_PER_MS = 299.792458
LEO600_KM = 600.0


def slant_range_km(elev_deg: float, h_km: float = LEO600_KM) -> float:
    s = RE_KM * math.sin(math.radians(elev_deg))
    return math.sqrt(s * s + h_km * h_km + 2.0 * h_km * RE_KM) - s


def central_angle(elev_deg: float, h_km: float = LEO600_KM) -> float:
    """Earth-centre angle between the sub-satellite point and a point at this elevation."""
    e = math.radians(elev_deg)
    return math.acos(RE_KM / (RE_KM + h_km) * math.cos(e)) - e


def range_at_angle_km(psi: float, h_km: float = LEO600_KM) -> float:
    rs = RE_KM + h_km
    return math.sqrt(RE_KM ** 2 + rs ** 2 - 2.0 * RE_KM * rs * math.cos(psi))


@dataclass(frozen=True)
class CellDelay:
    elev_deg: float
    cell_km: float
    rtt_c_ms: float   # common part (nearest UE)
    diff_ms: float    # extra RTT of the farthest UE
    d_centre_km: float


def cell_delay(elev_deg: float, cell_km: float, h_km: float = LEO600_KM) -> CellDelay:
    psi0 = central_angle(elev_deg, h_km)
    half = cell_km / 2.0 / RE_KM
    ranges = [range_at_angle_km(abs(p), h_km) for p in (psi0 - half, psi0 + half)]
    if psi0 - half < 0.0 < psi0 + half:      # cell contains the sub-satellite point
        ranges.append(h_km)
    near, far = min(ranges), max(ranges)
    d_gw = slant_range_km(elev_deg, h_km)
    return CellDelay(elev_deg, cell_km, 2.0 * (near + d_gw) / C_KM_PER_MS,
                     2.0 * (far - near) / C_KM_PER_MS, slant_range_km(elev_deg, h_km))


def _self_check() -> None:
    # Transparent LEO-600 at 10 deg: TR 38.821 max RTT 25.77 ms (UE and gateway both at 10 deg).
    rtt10 = 4.0 * slant_range_km(10.0) / C_KM_PER_MS
    assert abs(rtt10 - 25.77) < 0.01, rtt10
    assert abs(slant_range_km(90.0) - LEO600_KM) < 1e-9
    assert abs(math.degrees(central_angle(90.0))) < 1e-9
    # A zero-size cell has no spread, and its RTT is the point RTT.
    z = cell_delay(30.0, 0.0)
    assert z.diff_ms < 1e-9 and abs(z.rtt_c_ms - 4.0 * slant_range_km(30.0) / C_KM_PER_MS) < 1e-9
    # The spread grows with the cell and shrinks toward nadir.
    assert cell_delay(10.0, 100.0).diff_ms > cell_delay(10.0, 50.0).diff_ms
    assert cell_delay(90.0, 50.0).diff_ms < cell_delay(10.0, 50.0).diff_ms
    print(f"self-check PASS: 4 d(10 deg)/c = {rtt10:.3f} ms (TR 38.821: 25.77 ms)")


def cell_for_diff(elev_deg: float, diff_ms: float) -> float:
    """Cell diameter (km) whose spread at this elevation equals diff_ms (bisection)."""
    lo, hi = 0.0, 3000.0
    for _ in range(60):
        mid = (lo + hi) / 2.0
        lo, hi = (mid, hi) if cell_delay(elev_deg, mid).diff_ms < diff_ms else (lo, mid)
    return (lo + hi) / 2.0


if __name__ == "__main__":
    _self_check()
    print(f"cell diameter giving E2's round-trip D_diff = 3.12 ms at 10 deg: {cell_for_diff(10.0, 3.12):.0f} km")
    print("elev  cell_km  d_centre_km  RTT_c_ms  D_diff_ms")
    for cell in (50.0, 100.0, 500.0):
        for e in (10.0, 30.0, 50.0, 70.0, 90.0):
            c = cell_delay(e, cell)
            print(f"{e:4.0f}  {cell:7.0f}  {c.d_centre_km:11.1f}  {c.rtt_c_ms:8.2f}  {c.diff_ms:9.3f}")
