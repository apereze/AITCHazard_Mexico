#!/usr/bin/env python
"""SwAIther-Precip Step 1 (bias correction) training files for Mexico.

Builds, per season, the layout expected by
swaither.datasets.downscaling_dataset.CustomDownscalingDatasetWithLeadFast_Time:
  inputs  (time, prediction_delta, lat, lon): AIFS block 1 regional fields, time = valid time
  target  (time, lat, lon): MSWEP V3 6 h regridded conservatively to the AIFS 0.25 deg grid
Latitude ascending, lon in 0-360, precipitation in mm per 6 h, leads 6-72 h (no lead 0).

Subcommands
  build   one NetCDF per season               step1_mexico_{YYYY}.nc
  concat  seasons into one training file      step1_mexico_{Y0}_{Y1}.nc
  stats   robust min/max (P0.5, P99.5) JSON on the given (training) seasons, in the
          space the dataset normalises (log1p for the precipitation channel 0 and the target)
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

BASE = Path("/work/FAC/FGSE/IDYST/tbeucler/default/apereze")
LEADS_H = np.arange(6, 73, 6)
# block 1 name -> SwAIther name (order = channel order; total precipitation must be channel 0)
VARS = {"tp": "total_precipitation_NoNeg", "cp": "convective_precipitation_NoNeg", "tcc": "total_cloud_cover",
        "u10": "wind_10m_u", "v10": "wind_10m_v",
        "q_500": "specific_humidity_500hPa", "q_850": "specific_humidity_850hPa",
        "t_500": "temperature_500hPa", "t_850": "temperature_850hPa",
        "z_500": "geopotential_500hPa", "z_850": "geopotential_850hPa"}
PRECIP_M = ("tp", "cp")                       # m -> mm, clipped at 0
TARGET = "precip6h"


def edges(c):
    """Cell edges from regular centres (ascending)."""
    m = 0.5 * (c[:-1] + c[1:])
    return np.concatenate([[c[0] - (m[0] - c[0])], m, [c[-1] + (c[-1] - m[-1])]])


def overlap_weights(src_e, dst_e):
    """W[d, s] = overlap(src s, dst d) / width(dst d); rows sum to 1 where dst is covered."""
    lo = np.maximum(dst_e[:-1, None], src_e[None, :-1])
    hi = np.minimum(dst_e[1:, None], src_e[None, 1:])
    return np.clip(hi - lo, 0, None) / (dst_e[1:] - dst_e[:-1])[:, None]


def conservative(field, slat, slon, dlat, dlon):
    """Area-conservative regrid of (T, lat, lon) on regular grids; latitude weighted in sin(lat)."""
    wy = overlap_weights(np.sin(np.deg2rad(edges(slat))), np.sin(np.deg2rad(edges(dlat))))
    wx = overlap_weights(edges(slon), edges(dlon))
    assert np.allclose(wy.sum(1), 1, atol=1e-6) and np.allclose(wx.sum(1), 1, atol=1e-6), "target not covered"
    return np.einsum("ij,tjk,lk->til", wy, field, wx, optimize=True)


def regional_path(root, init):
    return root / f"{init:%Y}" / f"{init:%m}" / f"aifs11_regional_{init:%Y%m%d%H}.nc"


def open_regional(path, bbox):
    ds = xr.open_dataset(path, decode_timedelta=False).rename({"latitude": "lat", "longitude": "lon"}).sortby("lat")
    if bbox is not None:
        ds = ds.sel(lat=slice(bbox[0], bbox[1]), lon=slice(bbox[2], bbox[3]))
    return ds


def build(a):
    out = Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    for y in a.years:
        # valid times with all 12 leads available inside the season (inits 1 May 00 - 30 Nov 18 UTC)
        vt = pd.date_range(f"{y}-05-04 00:00", f"{y}-12-01 00:00", freq="6h")
        inits = pd.date_range(f"{y}-05-01 00:00", f"{y}-11-30 18:00", freq="6h")
        g = open_regional(regional_path(a.regional_root, inits[0]), a.bbox)
        lat, lon = g["lat"].values, g["lon"].values
        assert lon.min() >= 0, "expected longitudes in 0-360"
        X = np.full((len(vt), len(LEADS_H), len(VARS), len(lat), len(lon)), np.nan, np.float32)
        pos = {t: i for i, t in enumerate(vt)}
        missing = []
        for init in inits:
            p = regional_path(a.regional_root, init)
            if not p.exists():
                missing.append(init); continue
            ds = open_regional(p, a.bbox)
            tv = pd.DatetimeIndex(ds["time"].values)
            for k, L in enumerate(LEADS_H):
                t = init + pd.Timedelta(hours=int(L))
                if t not in pos:
                    continue
                j = tv.get_loc(t)
                for c, v in enumerate(VARS):
                    f = ds[v].isel(time=j).values
                    X[pos[t], k, c] = np.clip(f * 1000.0, 0, None) if v in PRECIP_M else f
            ds.close()

        # MSWEP target, conservative to the AIFS grid
        m = xr.open_dataset(Path(a.mswep_dir) / f"mswep_v3_6h_{y}.nc")
        if float(m["lon"].min()) < 0:
            m = m.assign_coords(lon=(m["lon"] % 360))
        m = m.sortby("lat").sortby("lon")
        mt = pd.DatetimeIndex(m["time"].values)
        ok_t = vt.isin(mt)
        P = np.full((len(vt), len(lat), len(lon)), np.nan, np.float32)
        P[ok_t] = conservative(m["precipitation"].sel(time=vt[ok_t]).values.astype(np.float64),
                               m["lat"].values, m["lon"].values, lat, lon).astype(np.float32)

        # keep complete, wet-enough valid times (drop_dry_times_fraction = 0.995, as upstream)
        complete = np.isfinite(X).all(axis=(1, 2, 3, 4)) & np.isfinite(P).all(axis=(1, 2))
        wet = (P == 0).mean(axis=(1, 2)) < 0.995
        keep = complete & wet
        print(f"{y}: {len(vt)} valid times, {len(missing)} missing inits, "
              f"{(~complete).sum()} incomplete, {(complete & ~wet).sum()} dry, {keep.sum()} kept; "
              f"grid {len(lat)} x {len(lon)}", flush=True)

        dims4, dims3 = ("time", "prediction_delta", "lat", "lon"), ("time", "lat", "lon")
        data = {name: (dims4, X[keep, :, c]) for c, name in enumerate(VARS.values())}
        data[TARGET] = (dims3, P[keep], {"units": "mm", "long_name": "MSWEP V3 6 h, conservative to 0.25 deg"})
        ds_out = xr.Dataset(data, coords={"time": vt[keep], "lat": lat, "lon": lon,
                                          "prediction_delta": pd.to_timedelta(LEADS_H, unit="h")})
        ds_out.attrs.update(source="AITCHazard block 1 (AIFS-single v1.1, ERA5 init) + MSWEP V3 6 h",
                            history="scripts/block2/prepare_step1_mexico.py build",
                            bbox=str(a.bbox), missing_inits=len(missing))
        f = out / f"step1_mexico_{y}.nc"
        ds_out.to_netcdf(f)
        print("saved", f, flush=True)


def concat(a):
    """Seasons into one file (the upstream dataset reads a single file and preloads it in memory anyway)."""
    files = [Path(a.out_dir) / f"step1_mexico_{y}.nc" for y in a.years]
    ds = xr.concat([xr.open_dataset(f) for f in files], dim="time")
    f = Path(a.out_dir) / f"step1_mexico_{a.years[0]}_{a.years[-1]}.nc"
    ds.to_netcdf(f)
    print("saved", f, dict(ds.sizes))


def stats(a, n_per_year=60, seed=0):
    """P0.5/P99.5 per channel on a random subset of valid times of the given (training) seasons."""
    rng = np.random.default_rng(seed)
    names = list(VARS.values()) + [TARGET]
    pool = {n: [] for n in names}
    for y in a.years:
        ds = xr.open_dataset(Path(a.out_dir) / f"step1_mexico_{y}.nc")
        idx = np.sort(rng.choice(ds.sizes["time"], size=min(n_per_year, ds.sizes["time"]), replace=False))
        sub = ds.isel(time=idx)
        for n in names:
            pool[n].append(sub[n].values.astype(np.float64).ravel())
        ds.close()
    res = {"input": {}, "output": {}}
    for n in names:
        v = np.concatenate(pool[n])
        if n in (names[0], TARGET):                      # the dataset applies log1p to these before normalising
            v = np.log1p(np.clip(v, 0, None))
        lo, hi = np.percentile(v[np.isfinite(v)], [0.5, 99.5])
        res["output" if n == TARGET else "input"][n] = {"min": float(lo), "max": float(hi)}
    f = Path(a.stats_file); f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(res, indent=2))
    print("saved", f)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["build", "concat", "stats"])
    ap.add_argument("--years", type=int, nargs="+", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--regional-root", type=Path, default=BASE / "outputs/block1/regional")
    ap.add_argument("--mswep-dir", type=Path, default=BASE / "data/mswep_v3_6h")
    ap.add_argument("--bbox", type=float, nargs=4, metavar=("LAT0", "LAT1", "LON0", "LON1"), default=None,
                    help="crop, e.g. 10 33.75 245 284.75 (0.25 deg centres); default = full regional domain")
    ap.add_argument("--stats-file", default=None, help="output JSON for `stats` (training seasons only)")
    a = ap.parse_args()
    {"build": build, "concat": concat, "stats": stats}[a.cmd](a)
