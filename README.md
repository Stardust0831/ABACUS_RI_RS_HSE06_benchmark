# ABACUS RI-RS HSE06 benchmarks

This archive covers 15 LCAO systems for the atom-centred RI-RS implementation in [ABACUS](https://github.com/deepmodeling/abacus-develop), commit `22ffed3f3629e0c61e9e122ce3e1a746ec8646a5` on `af5755db9`. It contains inputs, measurements and reference tables. Calculations ran on the [Open-SAI](https://www.open-sai.com/?lang=en-US) 16V100 cluster with 16 GiB V100 GPUs.

## Audit the archive

```sh
python3 scripts/verify_logs.py
```

Python 3.9 or newer is sufficient. The verifier reads the archived inputs, SCF logs, stdout excerpts, launcher metadata, GPU samples, reference tables and validation logs. It compares every result cell exactly at the stored precision and checks the [asset manifest](pseudopotentials_orbitals/SHA256SUMS). An audit pass means the tables match the evidence, including failed runs.

| Directory | Contents |
| --- | --- |
| [cases](cases/) | `INPUT.*` variants with shared `STRU` and `KPT`. Variant-specific files are selected in the input. |
| [pseudopotentials_orbitals](pseudopotentials_orbitals/) | UPF potentials and NAOs deduplicated by content. The water and oxide oxygen orbitals with the same original name differ. |
| [outputs](outputs/) | One directory per attempt. Each includes `running_*.log`, `stdout.txt` timing excerpts, `run.json` and `gpu.csv`. |
| [references](references/) | Direct four-centre tables, BTO-135 force reference, displacement metadata and build/test excerpts. |
| [results](results/) | [Run inventory](results/runs.csv), [ionic steps](results/frames.csv), [force and stress components](results/force_stress.csv) and derived comparisons. |

## Reproduce a run

Use a checkout containing the specified ABACUS revision. Follow its [build guide](https://github.com/deepmodeling/abacus-develop/tree/develop/docs/quick_start) for dependencies. The archived configuration used MPI, OpenMP, CUDA, GPU LibXC, cuSOLVERMp and cuBLASMp. With the packages discoverable, a V100 build without LibRI can be configured from the ABACUS source directory as follows.

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DCMAKE_CUDA_ARCHITECTURES=70 \
  -DENABLE_MPI=ON -DENABLE_OPENMP=ON -DENABLE_LCAO=ON -DUSE_CUDA=ON \
  -DENABLE_LIBXC=ON -DENABLE_LIBXC_CUDA=ON -DENABLE_LIBRI=OFF -DENABLE_ELPA=OFF \
  -DENABLE_CUSOLVERMP=ON -DENABLE_CUBLASMP=ON -DBUILD_TESTING=ON
cmake --build build --target abacus_basic_gpu
export ABACUS="$PWD/build/abacus_basic_gpu"
"$ABACUS" --version
```

For the timing configuration and native LibRI baselines, use a separate build with `-DENABLE_LIBRI=ON -DENABLE_LIBRI_GPU=ON`, a GPU-enabled LibRI and LibComm, and target `abacus_std_gpu`. Set `ABACUS` to that executable. The RI-RS code runs with either build. The earlier `62dc5b93f` timing control used this [timer-only patch](references/baseline-timers.patch).

Run the following from the benchmark root in a GPU allocation. Use one rank per GPU and the `ranks` and `omp` values in the selected [run](outputs/SiC_4x4x4/normal16/run.json). The example uses Open MPI with four physical cores and eight hardware threads per rank.

```sh
cd cases/SiC_4x4x4
cp INPUT.normal16 INPUT
export OMP_NUM_THREADS=8 OMP_PLACES=threads OMP_PROC_BIND=close OMP_DYNAMIC=false
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 BLIS_NUM_THREADS=1
"$ABACUS" --check-input
mpirun -np 4 --map-by ppr:4:node:pe=4 --bind-to core "$ABACUS" > stdout.txt
```

Use a fresh case copy at the same depth for each variant to keep `OUT.ABACUS` separate. `INPUT.relax` and `INPUT.cell_relax` select ionic runs. The two slab inputs end in `32.00` and `55.12`. Decks preserve computational settings, with relative asset paths, explicit geometry selectors and unused descriptor entries removed. `normal16` and `tight16` use `exx_rirs_alpha 16` and a 128 MiB per-GPU interaction cache. Additional blocks stream from host memory. The slab uses a separate exchange loop. All other final RI-RS runs update exchange each hybrid iteration.

## Accuracy against direct exchange

Values are **normal16 / tight16**. Signed differences are RI-RS minus the direct reference. ΔE is in meV/atom, Δgap in meV, the largest absolute error over referenced force components in meV/Å, and Δσxx in kbar. A dash indicates no reference.

| System | ΔE | Δgap | Max abs. ΔF | Δσxx |
| --- | ---: | ---: | ---: | ---: |
| SiC | 0.2675 / 0.0916 | 2.1568 / 2.4932 | 0.0443 / 0.5085 | 0.0029 / -0.1485 |
| AlAs | -0.1321 / -0.1041 | 3.1791 / 1.0202 | 5.2510 / 5.1815 | -0.1208 / 0.0626 |
| AlP | -0.1098 / -0.1591 | 3.1990 / 1.6833 | 3.4269 / 5.0418 | -0.0591 / 0.0040 |
| Si8 | 7.2275 / 7.1291 | 0.6886 / 1.4484 | 7.5419 / 7.4550 | -1.5909 / -1.5283 |
| H₂O | 0.3170 / 0.7496 | -0.9737 / -0.7359 | 11.2636 / 6.4436 | 0.0028 / 0.0022 |
| BTO-5 | 2.0904 / 1.0441 | -0.4876 / -1.0663 | 1.1602 / 2.3951 | -0.5068 / -0.1529 |
| Ag-32 | -0.0406 / 0.1256 | — | — | — |

[All 98 comparisons](results/four_center_verdict_22ffed3f3.csv) use direct screened four-centre exchange without an RI fit. The references have different scopes.

- [H₂O](references/five_systems.csv) and [Ag-32](references/Ag/four_center.csv) use self-consistent direct exchange. Ag uses only the `g32tight` total energy on the 80 grid.
- AlAs, AlP, Si8 and BTO-5 use converged tight LibRI orbitals at each geometry, with direct exchange and a first-order diagonal gap correction. [SiC](references/SiC/) uses the `w6` corrected energy, diagonal gap and corrected derivatives on the 64 grid. Frozen-orbital comparisons include orbital relaxation differences.
- The H₂O normal16 force error is the largest in the table. Tightening the fit does not improve every observable. The archived direct references are fixed inputs to this audit. Recomputing them requires a separate direct-exchange implementation.

## End-to-end time and memory

Each cell gives **seconds / sampled peak MiB per GPU**. These single runs used the same hardware class in separate allocations on different nodes. GPU counts are active ranks. PBE provides a semilocal cost comparison. The [method table](results/libri_pbe_comparison.csv) also lists energies, gaps, magnetism, force and stress differences and pairing flags.

| System | GPU | PBE | LibRI default | LibRI tight | RI-RS normal16 |
| --- | ---: | ---: | ---: | ---: | ---: |
| SiC | 4 | 15.57 / 458 | 137.03 / 5920 | 167.84 / 6176 | 36.05 / 914 |
| AlAs | 4 | 16.93 / 466 | 294.50 / 6664 | 422.05 / 7466 | 36.96 / 1010 |
| AlP | 4 | 18.24 / 466 | 352.33 / 6856 | 513.86 / 7722 | 48.42 / 1038 |
| Si8 | 4 | 31.20 / 456 | 227.72 / 2686 | 266.28 / 6814 | 61.96 / 790 |
| H₂O | 1 | 70.95 / 490 | 263.29 / 542 | 318.69 / 542 | 113.10 / 536 |
| BTO-5 | 4 | 12.91 / 510 | 212.50 / 6238 | — | 89.82 / 1420 |
| BTO-135 | 8 | 97.29 / 1502 | OOM | — | 524.62 / 2692 |
| ZnO | 4 | 9.04 / 466 | 162.95 / 6216 | 307.23 / 6728 | 39.53 / 1158 |
| bcc-Fe | 4 | 26.87 / 458 | 304.49 / 6016 | 589.30 / 6368 | 179.57 / 1446 |
| O₂ | 2 | 47.04 / 462 | 101.79 / 510 | 102.99 / 512 | 85.71 / 486 |
| MoS₂ | 4 | 7.78 / 464 | 45.32 / 776 | 58.17 / 840 | 31.51 / 972 |
| Graphene | 4 | 29.65 / 456 | 193.95 / 1982 | 153.80 / 5726 | 76.55 / 826 |
| h-BN | 4 | 17.24 / 458 | 71.10 / 1708 | 87.26 / 4492 | 43.10 / 800 |

The seven-system HSE archive (`ab4a1c89c`) supplied AlAs, AlP, Si8, SiC, water, graphene and h-BN baselines. Its native LibRI uses the outer loop. The spin and materials archive (`62dc5b93f`) supplied the other baselines, with single-loop LibRI. `suite_revision` identifies the archived source series. The launch records do not embed an individual Git hash. Loop choice and convergence history contribute to wall time. MoS₂ used more GPU memory with RI-RS than with default LibRI.

- BTO-5 uses `fd_center` here to match the baseline threshold. The reference comparison above uses `normal16`. AlP has a separate FD basis and Si8 uses 4×4×4 for FD versus 8×8×8 above.
- BTO-135 shows node A. RI-RS computed forces only, while PBE also computed stress. Native LibRI ran out of host memory on 8 and 16 GPUs, including a force-only attempt on 8. The two-node attempts returned no converged result. Failed attempts retain elapsed time and partial peak samples only in the inventory. No failed time enters a speed ratio.
- AlAs and AlP tight LibRI ran out of host memory at 4, 8 and 16 ranks. The completed entries used four compute ranks with a full-node reservation. The 16-rank attempts also had a full node.

## Paired CUDA timings

Each row compares `62dc5b93f` → `22ffed3f3` with identical files, devices, node and allocation. Times in seconds give **before → after (before / after)**. Fit and adjoint are rank-zero timers around `fit` and `compute_force_stress`. Changes include quadrature, support and memory scheduling alongside CUDA kernels.

| Pair | Fit | Adjoint | Wall | MiB/GPU | Mean GPU % |
| --- | ---: | ---: | ---: | ---: | ---: |
| SiC | 8.36 → 3.85 (2.17×) | 12.38 → 4.72 (2.62×) | 46.78 → 36.05 (1.30×) | 990 → 914 | 21.1 → 27.1 |
| AlAs | 9.30 → 3.97 (2.35×) | 14.02 → 4.09 (3.43×) | 50.86 → 36.96 (1.38×) | 1058 → 1010 | 17.7 → 21.7 |
| BTO-135 node-A | 97.06 → 68.08 (1.43×) | 153.83 → 123.30 (1.25×) | 603.08 → 524.62 (1.15×) | 2736 → 2692 | 45.2 → 67.8 |
| BTO-135 node-B | 73.03 → 87.01 (0.84×) | 134.64 → 141.00 (0.95×) | 560.50 → 682.80 (0.82×) | 2890 → 2848 | 43.2 → 57.2 |
| bcc-Fe | 5.98 → 5.38 (1.11×) | 11.42 → 9.51 (1.20×) | 199.00 → 179.57 (1.11×) | 1546 → 1446 | 11.7 → 12.6 |
| ZnO | 4.99 → 3.66 (1.36×) | 9.14 → 6.25 (1.46×) | 40.86 → 39.53 (1.03×) | 1248 → 1158 | 30.3 → 30.7 |

BTO-135 ran old first on node A, away from the concurrent full-suite tests. On node B it ran new first and shared the node with that workload. The two wall-time results go in opposite directions. [Pair data](results/gpu_speedup_22ffed3f3.csv) includes sample counts and utilization percentiles.

Launcher wall time covers `mpirun` through exit and excludes queueing. `gpu.csv` aggregates sampled rank memory per timestamp and anonymized GPU, with device-wide utilization when available. Peak memory is the largest such sum. Utilization includes communication, startup and teardown. Sampling can miss short peaks. Node and allocation aliases are consistent across runs. GPU indices are local to each run.

## Forces, spin and geometry

Against a separate historical bare-exchange reference, the largest error among 405 BTO-135 force components was 4.776875 meV/Å on node A and 4.776865 meV/Å on node B. Independent SCF central differences for one force and one stress component per system across five systems gave maximum residuals of 2.654734 meV/Å and 0.080811 kbar.

| SCF | Force (meV/Å) | Stress (kbar) |
| --- | ---: | ---: |
| Si8 | Si1.x · 0.115513 | xx · 0.035196 |
| SiC | Si1.x · 0.289492 | xx · 0.021596 |
| AlP | Al1.x · 2.654734 | xx · 0.061156 |
| O₂ | O2.z · 2.138770 | zz · 0.000092 |
| BTO-5 | Ti1.z · 2.567046 | zz · 0.080811 |

The [finite differences](results/smooth_fd_22ffed3f3.csv) start each displaced SCF from atomic densities. Forces use −(E+ − E−)/(2h) with h = 0.001 Å, converted to meV/Å. Stress uses −(E+ − E−) × 1602.176634/(2hV) with strain h = 0.0002 and volume V in Å³. The analytic derivatives hold the density metric and support fixed in the rotating frame. Displacements rebuild both. The [BTO-135 comparison](results/bto135_forces405.csv) is separate from the seven four-centre references.

| Check | Result |
| --- | ---: |
| `nspin=2` · O₂ / bcc-Fe | 2.00000 / 2.73157 μB/cell |
| O₂ relax · SiC relax · SiC cell-relax | 3 converged SCFs and 3 grid builds each |
| MgO96+Ag8 · 32.00 → 55.12 bohr | 1,552,016 → 1,552,016 fine-grid points |

[Step records](results/magnetic_relax_vacuum_22ffed3f3.csv) cover short paths only. Neither ionic convergence nor equal slab energies is implied. Gaps in the CSVs follow the final ABACUS `E_gap(k)` or spin-resolved lines, including finite-mesh values for metals. Blank cells denote unavailable quantities. `energy_eV` uses `!FINAL_ETOT_IS` where available and `printed_total_eV` retains the shorter SCF printout.

## Build and test record

All four builds succeeded. Focused CTest passed 3/3, 3/3, 1/1 for CUDA with LibRI, CUDA without LibRI and CPU + MPI, respectively. OpenMP-only had build and version checks. CPU + ELPA recorded 656 results with 651 passes, 4 failures and 1 skip. The failures reproduced on `af5755db9` (binstream, a Mulliken timeout and both XC kernel tests). The skipped PDOS check passed separately with NumPy. Of 9 separate integration suites, 5 still failed. Their upstream status is unknown.

See [test counts and names](results/build_and_ctest.csv) and [CTest excerpts](references/validation/). Build the registered test targets before using `ctest --test-dir build --output-on-failure -V -R '^(MODULE_RI_RS_.*|08_RI_rirs)$'`.
