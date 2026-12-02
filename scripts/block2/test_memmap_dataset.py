"""Equivalence test: memmap dataset vs the in-memory upstream class on one season (SwAIther-Precip, step 1).

Run inside the container from the swaither-precip clone (PYTHONPATH=$PWD), with ~16 GB of memory:
  python -u $REPO/scripts/block2/test_memmap_dataset.py --year 2021 \
      --nc $D/step1_mini/step1_mexico_2021.nc --memmap-dir $D/step1_memmap --stats $D/step1_mini/stats_step1_mini.json
Passes if lengths, time(), time_ids() and 200 random samples agree. Channels zeroed only by the upstream
non-negativity (if the clone is not patched) are reported separately, not as failures.
"""
import argparse
import importlib.util
import json
import time
from pathlib import Path

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--year", type=int, required=True)
ap.add_argument("--nc", required=True)
ap.add_argument("--memmap-dir", required=True)
ap.add_argument("--stats", default=None)
ap.add_argument("--n", type=int, default=200)
a = ap.parse_args()

meta = json.loads((Path(a.memmap_dir) / f"meta_{a.year}.json").read_text())
inputs, outputs = meta["inputs"], [meta["target"]]

from swaither.datasets.downscaling_dataset import CustomDownscalingDatasetWithLeadFast_Time  # noqa: E402

spec = importlib.util.spec_from_file_location("mm", Path(__file__).with_name("swaither_memmap_dataset.py"))
mm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mm)

t0 = time.time()
ref = CustomDownscalingDatasetWithLeadFast_Time(a.nc, a.nc, inputs, outputs, stats_path=a.stats)
print(f"en memoria: {len(ref)} muestras, {time.time() - t0:.0f} s de carga")
t0 = time.time()
new = mm.MemmapDownscalingDatasetWithLead_Time(a.memmap_dir, [a.year], inputs, outputs, stats_path=a.stats)
print(f"memmap:     {len(new)} muestras, {time.time() - t0:.1f} s de carga")

assert len(ref) == len(new), "longitud distinta"
assert ref.image_shape() == new.image_shape(), (ref.image_shape(), new.image_shape())
assert np.array_equal(ref.time_ids(), new.time_ids()), "time_ids distintos"
assert ref.time() == new.time(), "time() distinto"

rng = np.random.default_rng(0)
idx = rng.choice(len(ref), min(a.n, len(ref)), replace=False)
worst_x = np.zeros(len(inputs))
worst_y = 0.0
t_new = 0.0
for i in idx:
    yr, xr_, lr, tr = ref[int(i)]
    t1 = time.time()
    yn, xn, ln, tn = new[int(i)]
    t_new += time.time() - t1
    assert int(lr) == int(ln) and int(tr) == int(tn), f"plazo o time_id distinto en {i}"
    worst_x = np.maximum(worst_x, (xr_ - xn).abs().amax(dim=(1, 2)).numpy())
    worst_y = max(worst_y, float((yr - yn).abs().max()))

print(f"máx |Δy| = {worst_y:.2e}")
for v, d, nn in zip(inputs, worst_x, new._nn_x):
    flag = "" if d < 1e-6 else ("  <- solo no negatividad upstream (esperado sin parche)" if not nn else "  <- DIFERENCIA")
    print(f"  {v:<32s} máx |Δx| = {d:.2e}{flag}")
print(f"lectura memmap: {1e3 * t_new / len(idx):.1f} ms por muestra (caché fría)")
bad = worst_y > 1e-6 or any(d > 1e-6 and nn for d, nn in zip(worst_x, new._nn_x))
print("RESULTADO:", "FALLA" if bad else "OK")
