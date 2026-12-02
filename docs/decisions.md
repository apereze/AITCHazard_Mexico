# Decision log

Last updated: 2026-11-18. One line per decision; the rationale is in the block documents.

## Decided

| ID | Block | Decision | Date |
|---|---|---|---|
| D1 | 1 | AIFS Single v1.1 (`ecmwf/aifs-single-1.1`, `aifs-single-mse-1.1.ckpt`); v2 discarded for the study period | 2026-09 |
| D2 | 1 | Initial conditions from ERA5 via CDS (no MARS access), t−6 h and t0 | 2026-09 |
| D3 | 1 | Full May–November seasons 2000–2025, 4 cycles per day (00/06/12/18 UTC), 0–72 h every 6 h | 2026-10-20 |
| D4 | 1 | Global N320 run; batched regridding to 0.25° restricted to the domain box | 2026-11-08 |
| D5 | 1 | Two domains: regional 5–35°N 230–300°E (Block 2) and extended −5–45°N 220–310°E (tracking) | 2026-10-20 |
| D6 | 1 | Environment: `aifs_single_v2_era5.sif` + `aifs/pylibs/aifs11` (torch_geometric 2.4.0, anemoi-models 0.5.0, anemoi-inference 0.6.3); the 1.1 checkpoint does not load with anemoi-models 0.9.3 | 2026-11-08 |
| D7 | 1 | `tp` and `cp` are per 6 h step (no differencing); t0 is taken from ERA5 because `runner.run` does not yield it | 2026-11-08 |
| D8 | 2 | Target: MSWEP V3.16 hourly aggregated to 6 h, window (T−6 h, T], reusing the ITCHI 6 h product | 2026-11-08 |
| D9 | 2 | Static altitude from the INEGI Continuo de Elevaciones Mexicano 15 m (`continuonacional_15m`) | 2026-11-08 |
| D10 | Tracking | TempestExtremes with the fields and parameters of TCBench (Gomez et al. 2026): msl, 10u, 10v, z300, z500 (+ zs); systems present at t0, matched to IBTrACS; minimum duration 12 h | 2026-11-08 |
| D11 | 3 | Wind hazard follows ITCHI: Willoughby et al. (2006) profile per quadrant, outer limit where the wind falls to 2 m/s (R_W06, Pérez-Alarcón et al. 2021), hazard normalised to Saffir-Simpson categories | 2026-11-08 |
| D12 | 3–4 | AIFS outputs are converted into ITCHI inputs (track table + 6 h precipitation) so ITCHI can be computed per lead time | 2026-11-08 |
| D18 | All | AIFS v1.1 with ERA5 initial conditions is a proof of concept, not a claim of operational skill (Tom, `docs/meetings/2026-11-16_tom.md`) | 2026-11-16 |
| D19 | All | Central argument: the lightweight nature of the end-to-end high-resolution hazard forecasting system | 2026-11-16 |
| D20 | 1, 3 | Extra variables (closes O4): T850 (already stored) and u, v at 1000, 850, 500 and 300 hPa, as Tom listed; u, v at 200 hPa (850–200 hPa shear) and `sp` are also stored (confirmed by Tom); 100u/100v not added | 2026-11-16 |
| D21 | 3 | Predictor selection is justified with arXiv:2510.02050, appendix included | 2026-11-16 |
| D22 | 2–4 | Precipitation bias (closes O10), staged: baseline = raw AIFS `tp` ranked against its own climatology by lead time (no correction in mm), used for the first forecast ITCHI (John 2024, tutorial meeting 2026-12-03); target = SwAIther-Precip retrained for Mexico, evaluated against the baseline. Before adopting the baseline, check on 2023 that high AIFS ranks match MSWEP P95 exceedances (reliability or Brier score by lead) | 2026-11-18 |
| D23 | 4 | Antecedent window A72 (closes O14): MSWEP up to t0, AIFS after t0, no weighting; MSWEP latency accepted under D18 | 2026-11-18 |
| D24 | Tracking | Tracking parameters follow the TCBench example (`dev/TempestExtremes_example.sh`, github.com/msgomez06/tcbench): DetectNodes `--mergedist 6.0`; StitchNodes `--range 8.0 --mintime 12h --threshold "wind10,>=,10.0,2;lat,<=,50.0,1;lat,>=,-50.0,1"`, no `--maxgap` (default 0), no topography filter; matching to IBTrACS with `huracanpy.assess.match` (`dev/track_matcher.py`). Replaces the control settings (`--range 5.0`, wind in 1 step); details of D10 | 2026-11-18 |
| D25 | 3 | Wind hazard normalisation (closes O13): as in itchi-core v0.3.0, the v0.2.2 scheme agreed after the v0.2.1 progress report: Saffir-Simpson nodes (34, 0.2), (64, 0.4), (83, 0.6), (96, 0.8), (137, 1.0) kt and tail cut at 12 m/s (`constants.SAFFIR_SIMPSON_HAZARD_NODES`, `TAIL_END_WIND_MS`). AITCHazard pins itchi-core `v0.3.0` | 2026-11-18 |
| D26 | 1 | Full campaign 2000–2025 (closes O1; approved by Tom): 2024 and 2025 next, then 2000–2022 | 2026-11-18 |

## Open

| ID | Block | Question | Who decides | Needed before |
|---|---|---|---|---|
| O1 | 1 | Closed by D26 | — | — |
| O2 | 1 | Output layout: `split` (0.51 TB) or `single` (0.65 TB) | Adolfo | Campaign |
| O3 | 1 | Eastern edge of the extended domain: 310°E or 330°E (+0.14 TB) | Milton | Campaign |
| O4 | 1 | Closed by D20 | — | — |
| O5 | 1 | Keep or delete the monthly ERA5 GRIB after verification (4.4 TB if kept) | Adolfo, DCSR quota | Campaign |
| O6 | 2 | Is Stage 2 worth it with a 2.5× factor (0.25° → 0.1°)? Compare against conservative interpolation | Tom | Block 2 training |
| O7 | 2 | Disable the per-image gamma capping at the 99.5th percentile (it removes TC rain extremes) | Tom | Block 2 preprocessing |
| O8 | 2 | Closed by D17 | — | — |
| O9 | 2 | DEM outside Mexico (INEGI covers Mexico only): fill with GMTED or ERA5 orography | Adolfo | Block 2 preprocessing |
| O10 | 2–4 | Closed by D22 (decision delegated to Adolfo by the tutor, 2026-11-17) | — | — |
| O11 | 3 | Intensity correction of AIFS (Emily: ~60 hPa too weak already at t0 in ERA5) | Milton | Block 3 |
| O12 | 3 | R34 per quadrant: from the AIFS 10 m wind field or parametric (PA21) from corrected Vmax | Milton, tutor | Block 3 |
| O13 | 3 | Closed by D25 | — | — |
| O14 | 4 | Closed by D23 | — | — |
| O15 | Tracking | Genesis inside the 72 h window; spurious minima over high terrain at landfall | Milton | Tracking evaluation |
| O16 | 1 | Subset with operational initial conditions to measure the ERA5 → operational shift | Tom | Optional |
| O17 | 2 | ITCHI in the SwAIther-Precip loss to mitigate its limitations (arXiv:2605.16163, sec. 6b) | Tom | Block 2 training |
| O18 | Tracking | Split tracks when a TC weakens over land and regenerates (John 2024) with `--maxgap 0`: allow a gap or merge segments matched to the same IBTrACS SID | Milton | Tracking evaluation |

## Decisions of 2026-11-12 (Block 1 production)

**D13. Forecast file format: CF `time` dimension.** Forecast files are
`(time, latitude, longitude)`; `time` is the valid time encoded as `hours since <t0>`
(calendar `standard`, int32). `lead_time` (hours, `standard_name = forecast_period`) is a
coordinate along `time` and `init_time` a scalar coordinate (`forecast_reference_time`).
`latitude` and `longitude` carry no `_FillValue`. Reason: TempestExtremes `DetectNodes`
stops with *Dimension "time" or equivalent not found* on `lead_time` files (tested
2026-11-12 on the Emily benchmark); the converted file is read and Emily is detected at all
13 times. Readers that index by lead time use `ds.swap_dims(time="lead_time")`.
Implemented in `src/aitchazard/block1/output.py` (commit ce0cad0).

**D14. TempestExtremes build.** Commit `cafb070` (master, 2026-11-11), built on Curnagl with
`gcc/11.5.0`, `cmake/3.31.9`, `netcdf-c/4.9.3`, `-DENABLE_MPI=OFF`,
`-DCMAKE_INSTALL_RPATH_USE_LINK_PATH=ON` (the Spack `netcdf-c` module does not set
`LD_LIBRARY_PATH`; without the RPATH the installed binaries fail to find `libnetcdf.so.22`).
Executables: `$BASE/software/tempestextremes/bin`. Pending: compare with the version used by
Gomez et al. 2026 (TCBench).

**D15. Production runner.** `scripts/block1/run_aifs_month.py` runs one (year, month) array
task (`slurm/block1_campaign.slurm`; task 161 = 2023-05). Output
`outputs/block1/{domain}/{YYYY}/{MM}/aifs11_{domain}_{YYYYMMDDHH}.nc` plus
`outputs/block1/{domain}/static_{domain}.nc`; forecasts with files for every domain are
skipped; atomic writes; manifest `outputs/block1/manifests/YYYY-MM.json` rewritten after each
forecast and on SIGTERM (status, counts, failures, NaN/range issues, timings, commit, versions).

**D16. Campaign environment.** The campaign keeps `aifs_single_v2_era5.sif` plus the
`PYTHONPATH` overlay used in the benchmark, so timings and Emily results stay comparable.
`containers/aifs_single_v1_1.def` documents the equivalent single image (overlay packages
installed with `--no-deps`); it is built after the campaign. The image chain starts from
`dawn_containers/AIFS/aifs-ens.sif`, outside this project: checksums are recorded in
`containers/README.md` and a copy of the v2_era5 image is kept with the campaign outputs.

## Decision agreed earlier with Tom (recorded 2026-11-15)

**D17. Training years and block structure.** AIFS Single v1.1 is pre-trained on ERA5
1979–2022 and fine-tuned on operational analyses 2016–2022 (Moldovan et al. 2026, GMD 19,
4703). SwAIther-Precip is trained on years up to 2022, validated on 2023–2024 and tested on
2025; if those years hold too few TC cases, some in-sample years are used for validation.
The wind hazard model needs feature selection (few samples), diagnosed on the validation
years. Blocks 2 and 3 are parallel: SwAIther outputs are not inputs to the wind model.
WeatherNext 3 (historical forecasts from 2024) is the external comparison on 2024–2025.

### Notes for open questions (2026-11-12)

- **O1 / O5, ERA5 throughput.** May 2023 (sfc 3.4 GB, pl 19 GB, soil 1.0 GB) took about
  55 min from the CDS, about 45 min of it for pressure levels. Sequentially, 182 months need
  about 170 h of downloads against about 80 GPU hours: the CDS, not the GPU, sets the campaign
  pace unless downloads run ahead or in parallel.
- **O2, output size.** Smoke test (2023-05-01 00 and 06 UTC): 12 MB regional + 11 MB tempest
  per forecast, i.e. 0.51 TB for 22 256 forecasts with `split`, as estimated in the benchmark.
- **O3, eastern edge.** `DetectNodes` on the Emily file returns spurious candidates on the
  domain boundary (e.g. 44.75 N). Proposal: restrict candidates with
  `--minlat/--maxlat/--minlon/--maxlon` to at least 6.5 deg (the largest closed-contour
  radius) inside the stored domain. With -5-45 N, 220-310 E this keeps the regional domain
  plus a margin.
- **Resources.** Smoke test with `--cpus-per-task=2 --mem=16G`: 13.1 s per forecast after the
  first (53.8 s, includes lazy checkpoint load, CUDA initialisation and the first scan of the
  monthly GRIB), RSS peak 5.6 GiB, VRAM peak 20.7 GiB. Final values from the 2023-05 pilot.

## 2026-11-25

- **D20 (enmienda).** Criterio de revisión: sin NaN salvo `tp`, `cp` y `tcc` en el plazo 0 (no están en las
  entradas de ERA5).
- **D24 (nota).** Confirmado con M. Gómez: lo que no está en `TempestExtremes_example.sh` de TCBench usa los valores
  predeterminados de TempestExtremes (sin filtro de topografía, `maxgap` 0). El viento del modelo se divide entre 0.88
  y IBTrACS se deja en sus valores originales; es una convención, no una corrección física. Aplicado en `te_month.sh`
  (`--range 8.0`, viento ≥ 10 m/s en 2 nodos).
- **D27.** Variables regionales para la corrección de intensidad (campos centrados en la tormenta de AIFS-TC, Allen
  et al. 2026, arXiv:2608.09959): u, v, t, z, q en 700 hPa; t, z, q en 200 hPa (30 variables). Desde AIFS 2025 y
  2000–2022; 2023–2024 (22 variables) se repiten al final de la campaña. El código y los pesos de AIFS-TC no están
  publicados todavía (cambridge-mlg/aifs-tc, 25 nov 2026).
- **O19 (abierta). Corrección de intensidad, prueba piloto 2023–2024** (itchi-core `notebooks/v03/14` y `15`):
  sesgo de AIFS −27 kt en t0 y −33 kt a 48 h; la regresión lineal por cuantiles (Vmax de AIFS, Vmax observado en t0,
  plazo) baja el MAE a 48 h de 33 a 17 kt, con cobertura 0.1–0.9 de ~0.78; los predictores ambientales y el potencial
  de intensificación no mejoran de forma clara; H3–H5 quedan en ~−30 kt a 48 h. Decidir con Tom (7 dic) el modelo
  para 2000–2022.
## 2026-12-01

- **D28. Campaña AIFS 2000–2025 cerrada con D27.** 26 temporadas × 856 pronósticos = 22 256, todos con 30 variables
  regionales; 2023–2024 relanzados (job 21235407) y sus salidas D20 movidas a `outputs/block1/_pre_d27/`. Seguimiento
  de 2023–2024 repetido con los `tempest` de D27 (`slurm/tracking_te.slurm`): 613 y 539 trayectorias (antes 614 y
  539); los cambios son de una celda de 0.25° o décimas de Pa o de m/s (variabilidad numérica de la GPU).
- **D29. Emparejamiento 2000–2025** en `outputs/tracking/match_d24_2000_2025/` (versión con 2023–2024 en D20 en
  `_pre_d27/`): 1079 tormentas de IBTrACS; 8387 pares en t0 de 613 tormentas; error mediano de trayectoria 30, 40, 67
  y 98 km a 0, 24, 48 y 72 h; sesgo de Vmax −24.5 kt en t0 y −29.2 kt a 48 h (viento del modelo / 0.88). Predictores
  ambientales con `slurm/env_predictors.slurm` (un año por tarea): 87 187 filas; skt falta en ~9 % de los pares.
- **D30. Evaluación de la corrección de intensidad.** Entrenamiento 2000–2022 (548 tormentas), validación 2023–2024
  (45), 2025 cerrado como prueba final. El sesgo por categoría observada es el mismo en los dos periodos (TS −13,
  H1–H2 −33, H3–H5 −64 kt): la diferencia del total se debía a la mezcla de tormentas, así que entrenar con
  2000–2022 es válido. Intervalos por remuestreo de tormentas completas.
- **O19 (actualización).** itchi-core `notebooks/v03/17`. EAM a 48 h (34 tormentas): crudo 33.3, persistencia 29.8,
  A 22.3, B 16.1, C 15.1, C con ambiente 14.3 kt [12.0–17.0]; las diferencias pareadas entre B, C y C con ambiente
  incluyen el 0. Sesgo H3–H5 a 48 h con ambiente −22.7 kt [−31.3, −14.3]: se cumple el criterio fijado (> 15 kt)
  para pasar al nivel 4 (campos centrados en la tormenta de D27, tipo AIFS-TC). El sesgo condicionado a la categoría
  observada refleja sobre todo falta de discriminación (AIFS satura en ~50 kt); en el nivel 4 se agrega una métrica
  de discriminación. Cobertura 0.1–0.9: B 0.79, C 0.70, C con ambiente 0.71; con cuantiles conformalizados por plazo,
  0.83 (ancho a 48 h de 33 a 44 kt) y 0.60 en H3–H5. Decidir con Tom (7 dic) el modelo de referencia y el paso al
  nivel 4.
- **O20 (abierta). Detección en t0** (POD por categoría observada, 2000–2024): TD 0.25, TS 0.65, H1–H2 0.88,
  H3–H5 0.96. Opciones: aceptar y documentar, usar la posición del aviso oficial en t0, o relajar el seguimiento.
- **O21 (abierta). ERA5 2000–2022** (~3.7 TB en `/work`): los predictores ambientales ya están calculados; decidir
  con Tom si se borra.
## 2026-12-02

- **D31 (propuesta). Objetivo y no negatividad en SwAIther-Precip.** Objetivo MSWEP 6 h sin el recorte gamma ni el
  tope global del artículo (O7). Las tres clases de `swaither/datasets/downscaling_dataset.py` aplican
  `np.maximum(x, 0)` a todos los canales de entrada, lo que anula u10 y v10 negativos (u10 de −10.2 a 7.7 m/s en el
  recorte de México); `patches/swaither_nonneg_precip_only.patch` lo limita a los canales con "precip" en el nombre.
  En AIFS 1.1 la lluvia total y la convectiva no tienen negativos en el dominio (mínimo 0 en 2000–2022), así que en
  la lluvia el recorte solo protege. Aviso a Tom por correo; a Dan, según lo que diga Tom. Receta del contenedor en
  `containers/swaither_precip_mx.def`.
- **D32 (propuesta). Dominio y carga desde disco.** Entrenamiento con el recorte de México (10–33.75 °N,
  245–284.75 °E; 96 × 160). La clase original carga todo en memoria y copia el objetivo en cada plazo (~9.4 GB por
  temporada, ~235 GB para 2000–2024; nodos GPU de 514 GB compartidos por dos A100). Clase nueva
  `scripts/block2/swaither_memmap_dataset.py::MemmapDownscalingDatasetWithLead_Time`: lee con `np.memmap` los `.npy`
  de `scripts/block2/step1_to_memmap.py` (`slurm/swaither_memmap_step1.slurm`; entradas por plazo y objetivo una sola
  vez; 6.9 GB por temporada, 161 GiB en `data/swaither_mx/step1_memmap/`). Misma interfaz, mismo orden de muestras y
  misma partición por años que la clase en memoria. Prueba de equivalencia (`scripts/block2/test_memmap_dataset.py`,
  2021, 200 muestras): diferencia 0 en los 11 canales y en el objetivo. Lectura en frío de 82 ms por muestra,
  compensada con 8 lectores (1.02 lotes/s, igual que en memoria). El dominio completo queda como opción con la misma
  clase.
- **D33 (propuesta). Predictores.** Los 11 del artículo: lluvia total y convectiva, nubosidad total, u10, v10, y q, t
  y z en 500 y 850 hPa. Después, como prueba aislada, u y v en 1000/850/500/300 hPa (T850 ya está entre los 11).
- **D34 (propuesta). 2025 como prueba con MSWEP NRT.** Past V3.16 llega al 30 jun 2025; las horas de 2025 son NRT.
  Se documenta en la evaluación, coherente con D18.
- **O9 (actualización).** Altitud fuera de México (ERA5 o GMTED2010) y máscara tierra–mar, pendientes; la clase de
  disco todavía no admite variables invariantes.
- **O22 (abierta). Paso 1 de SwAIther, primeras corridas.** Modelo mini, 12 plazos, sin altitud, `lambda_time=0`,
  lote efectivo 64 (32 × 2 rondas de acumulación por la memoria de la A100 de 40 GB). Sin `srun`, physicsnemo no
  encuentra `MASTER_ADDR`: se exportan `RANK`, `WORLD_SIZE`, `LOCAL_RANK`, `MASTER_ADDR` y `MASTER_PORT` en el
  `.slurm`. Partición por años (`train_yearly.py`: validación con las dos últimas temporadas); el artículo usa la
  partición semanal (`train_weekly.py`), así que las métricas no son comparables con las suyas.
  Prueba corta (job 21352051; 2021–2022 entrena, 2023–2024 valida; 54 min): validación mínima 134.9 en la época 3,
  después sube a 157.9 mientras el entrenamiento baja de 160 a 95 (sobreajuste). Corrida 2000–2022 (job 21366725;
  único cambio, el volumen de datos; estadísticas `stats_step1_2000_2022.json`): validación 125.8 en la primera época;
  el tope del objetivo es 3.566 contra 3.590 en log(1 + mm), así que las escalas son comparables. Pendiente: métricas
  en mm/6 h contra AIFS crudo en 2023–2024 con el mejor checkpoint.
