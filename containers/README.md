# Containers

One environment per block. The built images live on Curnagl in `$BASE/aifs/` (not in git); this folder keeps the
recipes and package lists needed to rebuild them. Containers never include credentials (`.cdsapirc`, tokens, SSH
keys).

| File | Content | Used by |
|---|---|---|
| `aifs_single_v2_era5.def` | Recipe of `aifs_single_v2_era5.sif` (`$SIF`): `dawn_containers/AIFS/aifs-ens.sif` plus the ERA5 tools | Block 1: AIFS campaign, tracking, environmental predictors; preparation of the SwAIther data |
| `aifs_single_v2_era5.freeze.txt` | `pip freeze` of that image (exact versions) | Reproducibility record |
| `aifs11_overlay.freeze.txt` | The three packages of the overlay `$BASE/aifs/pylibs/aifs11` that load the AIFS 1.1 checkpoint: torch_geometric 2.4.0, anemoi-models 0.5.0, anemoi-inference 0.6.3 (the image has anemoi-models 0.9.3, which does not load it; D6) | Block 1 inference |
| `swaither_precip_mx.def` | SwAIther-Precip recipe: copy of the upstream recipe with `"numpy<2" "pandas<3"` (the original now resolves pandas 3 with numpy 1.26 and fails to import) | Block 2: `$BASE/aifs/swaither_precip.sif` |

## Block 1 (AIFS Single 1.1)

```bash
apptainer exec --bind /work --env PYTHONPATH=$BASE/aifs/pylibs/aifs11 $BASE/aifs/aifs_single_v2_era5.sif python ...
```

The overlay is installed with `pip install --no-deps --target` (see `docs/block1-aifs.md`). The campaign keeps the
image plus overlay instead of a single image so that timings and the Emily benchmark stay comparable (D16).

## Block 2 (SwAIther-Precip)

```bash
apptainer run --nv --bind /work --env PYTHONPATH=$PWD $BASE/aifs/swaither_precip.sif python ...
```

Use `run`, not `exec`: the micromamba environment is only activated by the runscript. Build on a compute node with a
local temporary directory (on `/work` the build fails on the subordinate UID quota with `--fakeroot`):

```bash
APPTAINER_TMPDIR=/tmp/$USER apptainer build --fakeroot swaither_precip.sif containers/swaither_precip_mx.def
```

## Image checksums (sha256, 2026-11-12)

Chain: aifs-ens.sif (dawn_containers, outside this project) -> aifs_single_v2_era5.sif (+ PYTHONPATH overlay aifs11).

    eca036a2daf2e5728ae4a79661cf68462fb5dd540a2692b726bfdd0615a01898  /work/FAC/FGSE/IDYST/tbeucler/default/dawn_containers/AIFS/aifs-ens.sif
    4096278037da5169aa7291dbc0b6970f8bf67988eef46f27a5d36cbb56760dfe  /work/FAC/FGSE/IDYST/tbeucler/default/apereze/aifs/aifs_single_v2_era5.sif

Verify: `sha256sum <path>`. If aifs-ens.sif changes or disappears, aifs_single_v2_era5.def no longer rebuilds the same
image; keep a copy of aifs_single_v2_era5.sif with the campaign outputs.
