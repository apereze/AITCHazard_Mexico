"""Convert step1_mexico_{YYYY}.nc into raw float32 arrays for disk-backed training (SwAIther-Precip, step 1).

Per season, in --out-dir:
  inputs_{YYYY}.npy  (T, L, C, H, W)  AIFS inputs per lead (all variables with a lead dimension)
  target_{YYYY}.npy  (T, H, W)        MSWEP 6 h target, stored once (not copied per lead)
  meta_{YYYY}.json                    times, lead hours, lat, lon, channel names, shapes

The grid is trimmed exactly as CustomDownscalingDatasetWithLeadFast_Time does (crop_mult), so
samples match the in-memory class. Files are written under a temporary name and renamed at the end.

Usage:
  python -u scripts/block2/step1_to_memmap.py --years 2021 --in-dir $D/step1_mini --out-dir $D/step1_memmap
"""
import argparse
import json
import os
from pathlib import Path

import numpy as np
import xarray as xr

LEAD = "prediction_delta"


def trim_to_mult(n: int, mult: int) -> tuple[int, int]:
    # same rule as _trim_to_mult_from_bottom_left in the upstream class: keep the last (n // mult) * mult indices
    k = (n // mult) * mult if mult > 1 else n
    return (n - k, n) if k > 0 else (0, n)


def convert(year: int, in_dir: Path, out_dir: Path, target: str, inputs: list[str] | None,
            crop_mult: int, overwrite: bool) -> None:
    final = {k: out_dir / f"{k}_{year}.npy" for k in ("inputs", "target")}
    meta_f = out_dir / f"meta_{year}.json"
    if meta_f.exists() and all(f.exists() for f in final.values()) and not overwrite:
        print(f"{year}: ya existe, se omite")
        return

    with xr.open_dataset(in_dir / f"step1_mexico_{year}.nc", decode_timedelta=True) as ds:
        names = inputs or [v for v in ds.data_vars if v != target and LEAD in ds[v].dims]
        bad = [v for v in names if set(ds[v].dims) != {"time", LEAD, "lat", "lon"}]
        if bad:
            raise ValueError(f"{year}: entradas sin dims (time, {LEAD}, lat, lon): {bad}")
        if LEAD in ds[target].dims:
            raise ValueError(f"{year}: el objetivo '{target}' tiene dimensión de plazo; no esperado")

        T, L = ds.sizes["time"], ds.sizes[LEAD]
        y0, y1 = trim_to_mult(ds.sizes["lat"], crop_mult)
        x0, x1 = trim_to_mult(ds.sizes["lon"], crop_mult)
        sub = dict(lat=slice(y0, y1), lon=slice(x0, x1))
        H, W, C = y1 - y0, x1 - x0, len(names)

        tmp = {k: out_dir / f"{k}_{year}.part.npy" for k in final}
        xi = np.lib.format.open_memmap(tmp["inputs"], mode="w+", dtype=np.float32, shape=(T, L, C, H, W))
        for c, v in enumerate(names):                      # one variable at a time: ~0.6 GB per season
            xi[:, :, c] = ds[v].transpose("time", LEAD, "lat", "lon").isel(**sub).values.astype(np.float32)
        xi.flush()
        del xi
        yt = np.lib.format.open_memmap(tmp["target"], mode="w+", dtype=np.float32, shape=(T, H, W))
        yt[:] = ds[target].transpose("time", "lat", "lon").isel(**sub).values.astype(np.float32)
        yt.flush()
        del yt

        meta = dict(
            year=year, source=str(in_dir / f"step1_mexico_{year}.nc"), crop_mult=crop_mult,
            times=np.datetime_as_string(ds["time"].values, unit="s").tolist(),
            lead_hours=(ds[LEAD].values / np.timedelta64(1, "h")).astype(float).tolist(),
            lat=ds["lat"].values[y0:y1].astype(float).tolist(),
            lon=ds["lon"].values[x0:x1].astype(float).tolist(),
            inputs=names, target=target, shape_inputs=[T, L, C, H, W], shape_target=[T, H, W],
        )

    for k in final:
        os.replace(tmp[k], final[k])
    meta_f.write_text(json.dumps(meta))
    gb = sum(f.stat().st_size for f in final.values()) / 1e9
    print(f"{year}: T={T} L={L} C={C} H={H} W={W} | {gb:.2f} GB")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--years", type=int, nargs="+", required=True)
    ap.add_argument("--in-dir", type=Path, required=True, help="carpeta con step1_mexico_{YYYY}.nc")
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--target", default="precip6h")
    ap.add_argument("--inputs", nargs="*", default=None, help="por omisión, todas las variables con plazo")
    ap.add_argument("--crop-mult", type=int, default=16)
    ap.add_argument("--overwrite", action="store_true")
    a = ap.parse_args()
    a.out_dir.mkdir(parents=True, exist_ok=True)
    for y in a.years:
        convert(y, a.in_dir, a.out_dir, a.target, a.inputs, a.crop_mult, a.overwrite)


if __name__ == "__main__":
    main()
