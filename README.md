# ABACUS RI-RS HSE06 Benchmarks

English | [中文](README_zh.md)

This repository archives reproducible inputs, output excerpts, reference data, and automated audit scripts for LCAO HSE06 calculations in ABACUS, covering [five published literature case studies](literature_reproductions/README.md) and a [15-system GPU benchmark suite](results/benchmarks.csv).

In ABACUS, **LibRI** serves as the general-purpose default exact-exchange engine supporting broad functional families and workflows, while atom-centred **RI-RS** (`exx_method rirs`, PR [#8714](https://github.com/deepmodeling/abacus-develop/pull/8714)) provides a complementary, lightweight real-space option for collinear short-range hybrid functionals (HSE06) without auxiliary basis sets.

## Literature reproductions

The [five case studies](literature_reproductions/README.md) ([中文详述](literature_reproductions/README_zh.md)) test whether atom-centred RI-RS reproduces classic HSE physical phenomena where semilocal functionals fail: excess-electron self-trapping, deep-acceptor polaron relaxation, octahedral breathing distortion, and metal-insulator gap opening. The standard 25% HSE06 series uses revision `821056cb8`, and the follow-up tuned-exchange branches (32% for β-Ga₂O₃ and 31% for GaN) use revision `60f42c755`.

| System | Key physical outcome in this archive |
| --- | --- |
| [Rutile TiO₂](literature_reproductions/TiO2/polaron.csv) | Excess electron self-traps on a single Ti site under RI-RS HSE06, yielding self-trapping energies of **−0.088 eV** (72 atoms) and **−0.110 eV** (216 atoms), whereas PBE delocalizes (`+0.0003 eV`). Sampled structures retain maximum forces of `0.029` and `0.046 eV/Å`. |
| [Mg<sub>Ga</sub> in β-Ga₂O₃](literature_reproductions/Ga2O3/hse32_relaxation.csv) | In a 120-atom supercell, RI-RS captures hole localization on neighbouring oxygen O39 and yields negative-state relaxation energies of **1.051 eV** (`0.618 μB`, standard 25% [HSE06](literature_reproductions/Ga2O3/relaxation.csv)) and **1.091 eV** (`0.782 μB`, tuned 32% [HSE](literature_reproductions/Ga2O3/hse32_relaxation.csv), within **−0.85%** of the published `1.10 eV`), compared with `0.065 eV` (PBE) and `0.119 eV` (SCAN). |
| [C<sub>N</sub> in GaN](literature_reproductions/GaN/hse31_jt_relaxation.csv) | In the 96-atom Γ-only supercell, negative-state relaxation energy rises from `0.184 eV` (PBE) and `0.237 eV` (SCAN) to **0.357 eV** (25% [HSE06](literature_reproductions/GaN/relaxation.csv)) and **0.385 eV** (31% [HSE](literature_reproductions/GaN/hse31_relaxation.csv), two-long/two-short; SCAN lies `33.8%` / `38.6%` lower). Moving to the Γ-centred `2×2×2` mesh reproduces the basal one-long, three-short Jahn–Teller ground state from both single-bond and two-long starting guesses: **0.513 eV** (96 atoms) and **0.488 eV** (72-atom hexagonal cell; **0.414 eV** at Γ, vs published `0.46 eV`). |
| [BaBiO₃](literature_reproductions/BaBiO3/babio3.csv) | RI-RS HSE06 restores octahedral breathing (`b = 0.0798 Å`) and opens a `0.409 eV` indirect gap, whereas PBE suppresses the distortion (`0.0233 Å`) and remains metallic. |
| [VO₂](literature_reproductions/VO2/vo2.csv) | Rutile VO₂ stays metallic, while RI-RS HSE06 opens a **1.143 eV** gap on the experimental-type M1 geometry (vs `0 eV` with PBE). Full internal relaxation further strengthens V–V dimerization and widens the gap. |

**Cross-engine consistency with LibRI.** At matched 72-atom TiO₂ geometries, RI-RS and LibRI agree within **1.67 meV** on self-trapping energy, **0.0018 μB** on central Ti spin, and **0.03 meV** on polaronic level depth. After independent relaxations of BaBiO₃, the breathing amplitudes agree within **0.00010 Å** and indirect gaps within **2.92 meV**. For closed-shell VO₂, the M1−R energy differences agree within **0.28 meV/VO₂**.

Full citations, sampling details, complementary `exx_erfc_alpha` / `xc_exch_ext` verification probes, residual forces, and resource measurements are documented in [literature_reproductions/README.md](literature_reproductions/README.md). The standard acceptor series and tuned β-Ga₂O₃ branch use Γ-only supercells with SG15 numerical atomic orbitals, while the follow-up tuned 31% GaN Jahn–Teller study adds Γ-centred `2×2×2` meshes (matching the reference PAW cross-check) and a 72-atom hexagonal supercell; no LibRI runs were performed for the tuned-exchange branches.

## Original benchmark

The 15-system series compares RI-RS at [`d6beba26b`](https://github.com/deepmodeling/abacus-develop/commit/d6beba26be8fb0590ee21a681e7dedab98096582) with GPU LibRI. Each system links to its input files and each method to its measured output.

![Total runtime and peak GPU memory across 12 common LCAO HSE06 systems](figures/gpu_time_memory_overview.svg)

- Across the 12 common GPU systems (`SiC`, `Si8`, `AlP`, `AlAs`, `BTO-5`, `ZnO`, `bcc-Fe`, `Graphene`, `h-BN`, `MoS₂`, `H₂O`, `O₂`), the figure above summarizes the archived total runtimes and sampled per-GPU peak memory for default GPU LibRI and `normal16` GPU RI-RS.
- For SiC, AlP, AlAs, H₂O and Ag-32, absolute RI-RS energy differences from direct four-centre exchange were **0.04–0.26 meV/atom**. On Si8, moving from normal to tight reduced the maximum force error from 8.49 to 3.23 meV/Å and increased the energy difference from 2.18 to 2.64 meV/atom.
- BTO-135 completed a force calculation in **583.71 s** at **2,964 MiB/GPU**. Extending the 104-atom slab from 32.00 to 55.12 bohr left its fine grid and sampled peak unchanged at **1,509,584 points** and **1,786 MiB/GPU**.

## Audit the archive

```sh
python3 scripts/verify_logs.py
python3 scripts/verify_literature.py
```

Both checks use Python 3.9+ and run offline. The first uses the standard library to check all 49 shared [asset digests](pseudopotentials_orbitals/SHA256SUMS), read the input decks, run logs, launcher metadata, GPU samples and [reference data](references), and recompute every cell in [results](results). It also verifies the two timing tables and their relative links. The second uses NumPy to reconstruct all 37 [literature tables](literature_reproductions/) (including the tuned 32%/31% HSE branches, GaN `2×2×2` Jahn–Teller series, and exchange-weight probes), check the paired geometries and scan the public data for identifying information.

[Benchmark rows](results/benchmarks.csv) include the paths, exact differences and `tight16` results. The [run inventory](results/runs.csv) covers all 125 attempts, including failures and historical controls. [Ionic steps](results/frames.csv) and [force and stress components](results/force_stress.csv) retain the quantities used in the comparisons.

## GPU timings and accuracy

RI-RS uses `normal16` unless stated otherwise. Differences are method minus reference. The last column gives energy in **meV/atom**, the largest absolute error among referenced force components in **meV/Å**, and signed xx stress in **kbar**. A dash means no comparison is available. Effective k counts exclude spin duplication.

### Direct four-centre exchange

| System · atoms / mesh / effective k / GPUs | Method | SCF (EXX) | EXX setup (s) | SCF (s) | Force/stress (s) | Other (s) | Total (s) | Peak MiB/GPU | ΔE / max abs. ΔF / Δσxx |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [SiC · 8 / 4×4×4 / 36 / 4](cases/SiC_4x4x4) | [LibRI](outputs/SiC_4x4x4/libri_default) | 64 (8) | 23.37 | 58.44 | 49.19 | 2.07 | 133.07 | 5920 | +10.836 / 0.224 / +1.899 |
| [SiC · 8 / 4×4×4 / 36 / 4](cases/SiC_4x4x4) | [RI-RS](outputs/SiC_4x4x4/normal16) | 40 (23) | 4.62 | 23.04 | 7.26 | 1.40 | 36.32 | 940 | +0.258 / 0.059 / +0.034 |
| [Si8 · 8 / 8×8×8 / 260 / 4](cases/Si8_8x8x8) | [LibRI](outputs/Si8_8x8x8/libri_default) | 51 (9) | 6.97 | 189.08 | 25.00 | 3.28 | 224.33 | 2686 | +8.256 / 0.864 / +0.476 |
| [Si8 · 8 / 8×8×8 / 260 / 4](cases/Si8_8x8x8) | [RI-RS](outputs/Si8_8x8x8/normal16) | 26 (15) | 2.68 | 57.13 | 3.21 | 1.07 | 64.09 | 802 | +2.181 / 8.492 / +0.059 |
| [H₂O · 3 / Γ / 1 / 1](cases/H2O_Gamma) | [LibRI](outputs/H2O_Gamma/libri_default) | 146 (9) | 3.92 | 250.43 | 3.50 | 3.99 | 261.84 | 542 | +0.720 / 6.914 / +0.001 |
| [H₂O · 3 / Γ / 1 / 1](cases/H2O_Gamma) | [RI-RS](outputs/H2O_Gamma/normal16) | 69 (36) | 0.60 | 129.64 | 3.34 | 3.33 | 136.91 | 552 | +0.179 / 5.847 / +0.002 |
| [AlP · 8 / 4×4×4 / 36 / 4](cases/AlP_4x4x4) | [LibRI](outputs/AlP_4x4x4/libri_default) | 90 (10) | 56.76 | 141.51 | 147.50 | 2.57 | 348.34 | 6856 | +4.475 / 0.460 / +0.217 |
| [AlP · 8 / 4×4×4 / 36 / 4](cases/AlP_4x4x4) | [RI-RS](outputs/AlP_4x4x4/normal16) | 54 (34) | 5.65 | 43.66 | 8.10 | 1.54 | 58.95 | 1096 | +0.083 / 3.546 / -0.037 |
| [AlAs · 8 / 4×4×4 / 36 / 4](cases/AlAs_4x4x4) | [LibRI](outputs/AlAs_4x4x4/libri_default) | 89 (10) | 49.52 | 126.00 | 112.88 | 2.32 | 290.72 | 6664 | +3.780 / 0.516 / +0.136 |
| [AlAs · 8 / 4×4×4 / 36 / 4](cases/AlAs_4x4x4) | [RI-RS](outputs/AlAs_4x4x4/normal16) | 56 (38) | 5.09 | 33.99 | 7.32 | 1.29 | 47.69 | 1060 | +0.043 / 4.874 / -0.062 |
| [BTO-5 · 5 / 3×3×3 / 14 / 4](cases/BTO5_3x3x3) | [LibRI](outputs/BTO5_3x3x3/libri_default) | 37 (17) | 55.07 | 82.66 | 69.85 | 2.40 | 209.98 | 6238 | +3.458 / 1.794 / +0.622 |
| [BTO-5 · 5 / 3×3×3 / 14 / 4](cases/BTO5_3x3x3) | [RI-RS](outputs/BTO5_3x3x3/normal16) | 69 (48) | 7.41 | 42.25 | 17.18 | 2.94 | 69.78 | 1534 | +1.992 / 0.895 / -0.458 |
| [Ag-32 · 32 / Γ / 1 / 4](cases/Ag32_Gamma) | [RI-RS](outputs/Ag32_Gamma/normal16) | 43 (29) | 29.41 | 23.65 | 0.00 | 1.62 | 54.68 | 1022 | -0.040 / – / – |

For H₂O the table gives raw forces. Removing the mean force difference along each axis gives maxima of 2.259 meV/Å for LibRI, 3.102 for RI-RS and 1.792 for [tight RI-RS](outputs/H2O_Gamma/tight16). The [tight Si8 run](outputs/Si8_8x8x8/tight16) uses the same 8×8×8 mesh. Ag-32 is energy-only and has no default LibRI run here.

[All four-centre comparisons](results/four_center_verdict.csv) use screened exchange without an RI fit. [H₂O](references/five_systems.csv) and [Ag-32](references/Ag/four_center.csv) use self-consistent direct exchange. Ag-32 uses the `g32tight` energy on the 80 grid. AlAs, AlP, Si8 and BTO-5 use tight LibRI orbitals at each geometry with direct exchange and a diagonal gap correction. [SiC](references/SiC) uses the `w6` corrected energy, gap and derivatives on the 64 grid. Frozen-orbital differences include orbital relaxation. BTO-5 uses the same geometry with SCF thresholds of `1e-9` for LibRI and `1e-10` for RI-RS.

### Low-dimensional, magnetic and large systems

For the first six systems the reference is the corresponding tight GPU LibRI run. BTO-135 uses a separate [bare-exchange force reference](references/BTO135_bare). The two slab rows compare cell heights.

| System · atoms / mesh / effective k / GPUs | Method | SCF (EXX) | EXX setup (s) | SCF (s) | Force/stress (s) | Other (s) | Total (s) | Peak MiB/GPU | ΔE / max abs. ΔF / Δσxx |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [h-BN · 8 / 6×6×1 / 20 / 4](cases/hBN_6x6x1) | [LibRI](outputs/hBN_6x6x1/libri_default) | 132 (11) | 10.80 | 46.52 | 11.05 | 0.85 | 69.22 | 1708 | +1.782 / 0.278 / +0.028 |
| [h-BN · 8 / 6×6×1 / 20 / 4](cases/hBN_6x6x1) | [RI-RS](outputs/hBN_6x6x1/normal16) | 65 (37) | 3.04 | 23.42 | 6.25 | 2.21 | 34.92 | 858 | -4.171 / 0.906 / -0.043 |
| [Graphene · 8 / 12×12×1 / 74 / 4](cases/Graphene_12x12x1) | [LibRI](outputs/Graphene_12x12x1/libri_default) | 126 (12) | 10.15 | 157.76 | 20.07 | 1.98 | 189.96 | 1982 | +1.378 / 0.412 / +0.089 |
| [Graphene · 8 / 12×12×1 / 74 / 4](cases/Graphene_12x12x1) | [RI-RS](outputs/Graphene_12x12x1/normal16) | 73 (46) | 4.43 | 57.74 | 9.24 | 1.72 | 73.13 | 896 | -3.953 / 1.389 / +0.043 |
| [ZnO · 4 / 4×4×3 / 26 / 4](cases/ZnO_4x4x3) | [LibRI](outputs/ZnO_4x4x3/libri_default) | 29 (13) | 35.53 | 56.84 | 65.61 | 1.74 | 159.72 | 6216 | +3.494 / 0.273 / +1.393 |
| [ZnO · 4 / 4×4×3 / 26 / 4](cases/ZnO_4x4x3) | [RI-RS](outputs/ZnO_4x4x3/normal16) | 67 (51) | 3.84 | 25.10 | 6.92 | 1.80 | 37.66 | 1158 | +1.385 / 4.845 / +2.952 |
| [MoS₂ · 3 / 3×3×1 / 5 / 4](cases/MoS2_3x3x1) | [LibRI](outputs/MoS2_3x3x1/libri_default) | 36 (15) | 12.81 | 20.11 | 8.23 | 1.26 | 42.41 | 776 | +50.472 / 0.458 / +6.608 |
| [MoS₂ · 3 / 3×3×1 / 5 / 4](cases/MoS2_3x3x1) | [RI-RS](outputs/MoS2_3x3x1/normal16) | 74 (53) | 2.85 | 12.99 | 5.62 | 2.65 | 24.11 | 972 | -4.371 / 10.435 / -0.269 |
| [O₂ · 2 / Γ / 1 / 2](cases/O2_triplet_nspin2) | [LibRI](outputs/O2_triplet_nspin2/libri_default) | 44 (14) | 6.76 | 81.84 | 7.65 | 2.74 | 98.99 | 510 | +3.001 / 6.363 / +0.022 |
| [O₂ · 2 / Γ / 1 / 2](cases/O2_triplet_nspin2) | [RI-RS](outputs/O2_triplet_nspin2/normal16) | 51 (21) | 0.52 | 92.66 | 3.39 | 2.78 | 99.35 | 542 | -1.246 / 3.524 / +0.000 |
| [bcc-Fe · 1 / 6×6×6 / 112 / 4](cases/bcc_Fe_6x6x6_nspin2) | [LibRI](outputs/bcc_Fe_6x6x6_nspin2/libri_default) | 39 (22) | 29.39 | 167.81 | 104.05 | 1.19 | 302.44 | 6016 | +4.327 / 0.000 / +0.599 |
| [bcc-Fe · 1 / 6×6×6 / 112 / 4](cases/bcc_Fe_6x6x6_nspin2) | [RI-RS](outputs/bcc_Fe_6x6x6_nspin2/normal16) | 92 (75) | 5.57 | 178.06 | 9.84 | 2.17 | 195.64 | 1446 | -3.875 / 0.000 / +1.009 |
| [BTO-135 · 135 / Γ / 1 / 8](cases/BTO135_Gamma) | [RI-RS](outputs/BTO135_Gamma/normal16) | 65 (44) | 93.71 | 315.02 | 169.53 | 5.45 | 583.71 | 2964 | – / 4.842 / – |
| [MgO96+Ag8 (32.00) · 104 / Γ / 1 / 8](cases/MgO96_Ag8_slab) | [RI-RS](outputs/MgO96_Ag8_slab/normal16_32.00) | 94 (8) | 45.35 | 182.92 | 0.00 | 6.27 | 234.54 | 1786 | – / – / – |
| [MgO96+Ag8 (55.12) · 104 / Γ / 1 / 8](cases/MgO96_Ag8_slab) | [RI-RS](outputs/MgO96_Ag8_slab/normal16_55.12) | 98 (8) | 45.18 | 253.37 | 0.00 | 9.56 | 308.11 | 1786 | – / – / – |

- The tight references for [h-BN](outputs/hBN_6x6x1/libri_tight), [graphene](outputs/Graphene_12x12x1/libri_tight), [ZnO](outputs/ZnO_4x4x3/libri_tight), [MoS₂](outputs/MoS2_3x3x1/libri_tight), [O₂](outputs/O2_triplet_nspin2/libri_tight) and [bcc-Fe](outputs/bcc_Fe_6x6x6_nspin2/libri_tight) are independent approximations. O₂ and unstrained bcc-Fe use `nspin=2`. Their RI-RS moments are 2.00000 and 2.73157 μB/cell. MoS₂, O₂ and H₂O used more GPU memory with RI-RS than with default LibRI.
- BTO-135 used eight GPUs for forces only. Across [405 components](results/bto135_forces405.csv), the RMS error was 1.551 meV/Å. LibRI ran out of host memory on [8 GPUs](outputs/BTO135_Gamma/libri_default), [8 with forces only](outputs/BTO135_Gamma/libri_force) and [16 GPUs](outputs/BTO135_Gamma/libri_16). On 32 GPUs [one attempt](outputs/BTO135_Gamma/libri_32) produced no converged result and [the retry](outputs/BTO135_Gamma/libri_retry) was cancelled.
- Both MgO96+Ag8 runs are energy-only. No slab LibRI baseline is archived. The [step records](results/magnetic_relax_vacuum.csv) also show three converged SCFs and three grid builds each for [O₂ relaxation](outputs/O2_triplet_nspin2/relax), [SiC relaxation](outputs/SiC_4x4x4/relax) and [SiC cell relaxation](outputs/SiC_4x4x4/cell_relax).

### Reading the measurements

- **Time** comes from `TIME STATISTICS` in `running_scf.log`. LibRI setup sums the printed `Exx_LRI::init` and `cal_exx_ions` timers. Only `init` appears for H₂O and only `cal_exx_ions` for Si8. Unprinted setup stays in Other. RI-RS setup comes from `stdout.txt` and is subtracted once from `ESolver_KS::scf_loop`. Force/stress uses `ESolver_KS_LCAO::cal_force`, including the RI-RS adjoint. A zero means derivatives were disabled. Other is the residual from `total` at 0.01 s precision. Launcher elapsed time is recorded separately in `run.json`.
- **SCF (EXX)** gives total electronic iterations and exchange updates. The initial semilocal stage precedes the first restart of `#ELEC ITER#`. Each subsequent iteration updates exchange in single-loop runs. Outer-loop runs update once per hybrid cycle. The seven-system LibRI series (`ab4a1c89c`) and RI-RS slab use the outer loop. The other LibRI series (`62dc5b93f`) and remaining RI-RS rows use the single loop. Convergence and loop choice both affect timings.
- **Peak memory** is the largest sum of sampled rank memory on one GPU at one timestamp in `gpu.csv`. Sampling can miss brief peaks. GPU indices are local to each run. Node and allocation aliases are consistent across runs. Revision labels come from the source archives because the binaries print `Commit: unknown`.
- **Additional comparisons** with PBE and tight LibRI are in [libri_pbe_comparison.csv](results/libri_pbe_comparison.csv). AlAs and AlP tight LibRI exhausted host memory at 4, 8 and 16 ranks. The successful runs used four compute ranks with a full-node reservation.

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

For the timing configuration and native LibRI baselines, use a separate build with `-DENABLE_LIBRI=ON -DENABLE_LIBRI_GPU=ON`, a GPU-enabled LibRI and LibComm, and target `abacus_std_gpu`. Set `ABACUS` to that executable. The RI-RS code runs with either build.

Run the following from the benchmark root in a GPU allocation. Use one rank per GPU and the `ranks` and `omp` values in the selected [run](outputs/SiC_4x4x4/normal16/run.json). The example uses Open MPI with four physical cores and eight hardware threads per rank.

```sh
cd cases/SiC_4x4x4
cp INPUT.normal16 INPUT
export OMP_NUM_THREADS=8 OMP_PLACES=threads OMP_PROC_BIND=close OMP_DYNAMIC=false
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 BLIS_NUM_THREADS=1
"$ABACUS" --check-input
mpirun -np 4 --map-by ppr:4:node:pe=4 --bind-to core "$ABACUS" > stdout.txt
```

Use a fresh case copy at the same depth for each variant to keep `OUT.ABACUS` separate. `INPUT.relax` and `INPUT.cell_relax` select ionic runs. The two slab inputs end in `32.00` and `55.12`. Decks preserve computational settings, with relative asset paths, explicit geometry selectors and unused descriptor entries removed. `normal16` and `tight16` use `exx_rirs_alpha 16` and a 128 MiB per-GPU interaction cache. Additional blocks stream from host memory. The slab uses a separate exchange loop. The other RI-RS runs at `d6beba26b` update exchange each hybrid iteration.

## Historical checks

The following controls retain their original revisions. They are separate from the `d6beba26b` measurements above.

- [Paired timings](results/gpu_speedup_22ffed3f3.csv) compare `62dc5b93f` with a [timer-only patch](references/baseline-timers.patch) against `22ffed3f3` on the same node and allocation. The [finite differences](results/smooth_fd_22ffed3f3.csv) use `22ffed3f3` for both the centre and each displacement. The historical O₂ centre and four paired controls carry the suffix `_22ffed3f3`. BTO-135 retains both node A and node B pairs.
- [Build and test counts](results/build_and_ctest.csv) come from the archived [validation logs](references/validation). At `22ffed3f3`, focused CTest passed 3/3 with CUDA and LibRI, 3/3 with CUDA without LibRI and 1/1 with CPU and MPI. CPU + ELPA recorded 651 passes, 4 failures also seen on `af5755db9`, and 1 skip. The skipped PDOS test passed separately with NumPy. Five of nine integration suites failed, with upstream status unknown.
