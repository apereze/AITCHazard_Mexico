"""Disk-backed version of CustomDownscalingDatasetWithLeadFast_Time (SwAIther-Precip, step 1).

Reads inputs_{YYYY}.npy (T, L, C, H, W) and target_{YYYY}.npy (T, H, W) written by
scripts/block2/step1_to_memmap.py with np.load(mmap_mode="r"): nothing is preloaded, so memory does
not grow with the number of seasons. Sample order, time(), time_ids() and the output of __getitem__
are those of the in-memory class, so train_yearly.py (validation = last two seasons) is unchanged.

Differences on purpose:
  - non-negativity only on `nonneg_variables` (default: names containing "precip"), as in
    patches/swaither_nonneg_precip_only.patch; the upstream class also zeroes negative u10, v10;
  - invariant_variables (altitude) not supported yet (O9).

Hydra (keys of the in-memory class such as low_res_file are accepted and ignored):
  ++dataset.type=$REPO/scripts/block2/swaither_memmap_dataset.py::MemmapDownscalingDatasetWithLead_Time
  ++dataset.memmap_dir=$BASE/data/swaither_mx/step1_memmap  ++dataset.years=[2000,...,2024]
"""
import json
import os
import sys
from pathlib import Path
from typing import List, Optional

import numpy as np
import pandas as pd
import torch

import swaither.datasets as _sd  # PYTHONPATH must contain the swaither-precip clone

_DATASETS_DIR = os.path.dirname(_sd.__file__)
_HELPERS_DIR = os.path.normpath(os.path.join(_DATASETS_DIR, "..", "helpers"))
for _p in (_DATASETS_DIR, _HELPERS_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from base import ChannelMetadata, DownscalingDataset  # same imports as downscaling_dataset.py
from generate_helpers import convert_datetime_to_cftime


class MemmapDownscalingDatasetWithLead_Time(DownscalingDataset):
    def __init__(
        self,
        memmap_dir: str,
        years: List[int],
        input_variables: List[str],
        output_variables: List[str],
        stats_path: Optional[str] = None,
        log_precip: bool = False,
        normalize: bool = True,
        invariant_variables: Optional[List[str]] = None,
        nonneg_variables: Optional[List[str]] = None,
        **kwargs,
    ):
        if invariant_variables:
            raise NotImplementedError("invariant_variables (altitud, O9) aún no; usar la clase en memoria")
        self.dir = Path(memmap_dir)
        self.years = sorted(int(y) for y in years)
        self.input_variables = list(input_variables)
        self.output_variables = list(output_variables)
        self.log_precip, self.normalize = log_precip, normalize

        # ---- metadata: same grid, leads and channels in every season ----
        metas = [json.loads((self.dir / f"meta_{y}.json").read_text()) for y in self.years]
        m0 = metas[0]
        for m in metas[1:]:
            for k in ("lead_hours", "lat", "lon", "inputs", "target"):
                if m[k] != m0[k]:
                    raise ValueError(f"meta_{m['year']}.json: '{k}' distinto de {self.years[0]}")
        if self.output_variables != [m0["target"]]:
            raise ValueError(f"output_variables {self.output_variables} != objetivo guardado [{m0['target']}]")
        missing = [v for v in self.input_variables if v not in m0["inputs"]]
        if missing:
            raise ValueError(f"entradas que no están en los memmap: {missing}")
        idx = [m0["inputs"].index(v) for v in self.input_variables]
        contiguous = idx == list(range(idx[0], idx[0] + len(idx)))
        self._ch = slice(idx[0], idx[0] + len(idx)) if contiguous else np.asarray(idx)

        self.lead_hours = np.asarray(m0["lead_hours"], np.float32)
        self.hr_lats = self.lr_lats = np.asarray(m0["lat"])
        self.hr_lons = self.lr_lons = np.asarray(m0["lon"])
        L = len(self.lead_hours)

        # ---- samples (season, time, lead) in the order of the in-memory class: all leads per time ----
        yi, ti, li, tid, tv = [], [], [], [], []
        n_time = 0
        for k, m in enumerate(metas):
            T = len(m["times"])
            yi.append(np.full(T * L, k, np.int16))
            ti.append(np.repeat(np.arange(T, dtype=np.int32), L))
            li.append(np.tile(np.arange(L, dtype=np.int16), T))
            tid.append(np.repeat(np.arange(n_time, n_time + T, dtype=np.int64), L))
            tv.append(pd.DatetimeIndex(m["times"]))
            n_time += T
        self._yi, self._ti, self._li = np.concatenate(yi), np.concatenate(ti), np.concatenate(li)
        self.sample_time_id = np.concatenate(tid)
        self._times = [t for t_k in tv for t in t_k]          # one per valid time, indexed by time_id

        # ---- non-negativity only on precipitation channels ----
        nonneg = nonneg_variables if nonneg_variables is not None else \
            [v for v in self.input_variables + self.output_variables if "precip" in v.lower()]
        self._nn_x = np.array([v in nonneg for v in self.input_variables])
        self._nn_y = np.array([v in nonneg for v in self.output_variables])
        print(f"[memmap] {len(self.years)} temporadas, {len(self)} muestras; no negativos: {sorted(set(nonneg))}")

        # ---- min-max statistics (same defaults as the in-memory class) ----
        num_in, num_out = len(self.input_variables), len(self.output_variables)
        if stats_path and stats_path != "???":
            stats = json.loads(Path(stats_path).read_text())
            si, so = stats.get("input", {}), stats.get("output", {})
            get = lambda s, names, key, d: np.array([s.get(v, {}).get(key, d) for v in names], np.float32)
            self.input_min, self.input_max = get(si, self.input_variables, "min", 0.0), get(si, self.input_variables, "max", 1.0)
            self.output_min, self.output_max = get(so, self.output_variables, "min", 0.0), get(so, self.output_variables, "max", 1.0)
        else:
            self.input_min, self.input_max = np.zeros(num_in, np.float32), np.ones(num_in, np.float32)
            self.output_min, self.output_max = np.zeros(num_out, np.float32), np.ones(num_out, np.float32)

        self._x = self._y = None                               # opened lazily in each process

    # ---- memmaps: opened per process; never pickled (np.memmap would be copied whole) ----
    def _open(self):
        self._x = [np.load(self.dir / f"inputs_{y}.npy", mmap_mode="r") for y in self.years]
        self._y = [np.load(self.dir / f"target_{y}.npy", mmap_mode="r") for y in self.years]

    def __getstate__(self):
        state = self.__dict__.copy()
        state["_x"] = state["_y"] = None
        return state

    # ---- interface of DownscalingDataset / the in-memory class ----
    def longitude(self):
        return self.hr_lons

    def latitude(self):
        return self.hr_lats

    def input_channels(self):
        return [ChannelMetadata(name=v) for v in self.input_variables]

    def output_channels(self):
        return [ChannelMetadata(name=v) for v in self.output_variables]

    def time(self):
        return [convert_datetime_to_cftime(self._times[i]) for i in self.sample_time_id]

    def time_ids(self):
        return self.sample_time_id.copy()

    def image_shape(self):
        return len(self.hr_lats), len(self.hr_lons)

    def low_res_shape(self):
        return len(self.lr_lats), len(self.lr_lons)

    def __len__(self):
        return len(self._yi)

    def get_prob_channel_index(self) -> List[int]:
        return [0]

    def __getitem__(self, idx: int):
        if self._x is None:
            self._open()
        k, t, l = int(self._yi[idx]), int(self._ti[idx]), int(self._li[idx])
        x_arr = np.array(self._x[k][t, l, self._ch], dtype=np.float32)    # (C, H, W), copied off disk
        y_arr = np.array(self._y[k][t], dtype=np.float32)[None]             # (1, H, W)

        x_arr[self._nn_x] = np.maximum(x_arr[self._nn_x], 0.0)
        y_arr[self._nn_y] = np.maximum(y_arr[self._nn_y], 0.0)
        np.nan_to_num(x_arr, copy=False, nan=0.0, posinf=1e6, neginf=-1e6)
        np.nan_to_num(y_arr, copy=False, nan=0.0, posinf=1e6, neginf=-1e6)
        if self.log_precip:
            x_arr[0] = np.log1p(x_arr[0])
            y_arr[0] = np.log1p(y_arr[0])
            np.nan_to_num(x_arr[0:1], copy=False, nan=0.0, posinf=30.0, neginf=-30.0)
            np.nan_to_num(y_arr[0:1], copy=False, nan=0.0, posinf=30.0, neginf=-30.0)

        lead_t = torch.tensor([l], dtype=torch.long)
        time_id_t = torch.tensor([self.sample_time_id[idx]], dtype=torch.long)
        if not self.normalize:
            return torch.from_numpy(y_arr).float(), torch.from_numpy(x_arr).float(), lead_t, time_id_t

        inp_min = np.nan_to_num(self.input_min[:, None, None], nan=0.0, posinf=0.0, neginf=0.0)
        out_min = np.nan_to_num(self.output_min[:, None, None], nan=0.0, posinf=0.0, neginf=0.0)
        inp_max = np.nan_to_num(self.input_max[:, None, None], nan=1.0, posinf=1.0, neginf=1.0)
        out_max = np.nan_to_num(self.output_max[:, None, None], nan=1.0, posinf=1.0, neginf=1.0)
        x_norm = (x_arr - inp_min) / np.maximum(inp_max - inp_min, 1e-6)
        y_norm = (y_arr - out_min) / np.maximum(out_max - out_min, 1e-6)
        np.nan_to_num(x_norm, copy=False, nan=0.0, posinf=1e6, neginf=-1e6)
        np.nan_to_num(y_norm, copy=False, nan=0.0, posinf=1e6, neginf=-1e6)
        return torch.from_numpy(y_norm).float(), torch.from_numpy(x_norm).float(), lead_t, time_id_t
