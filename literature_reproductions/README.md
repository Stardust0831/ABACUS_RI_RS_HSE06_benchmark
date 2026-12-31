# Five HSE06 Literature Reproductions in ABACUS

English | [中文](README_zh.md) · [Back to repository overview](../README.md)

This directory documents five classic HSE06 solid-state physics case studies reproduced in ABACUS: excess-electron self-trapping in rutile TiO₂, deep-acceptor hole localization in β-Ga₂O₃ and GaN, oxygen-octahedra breathing distortion in BaBiO₃, and the insulating M1 phase of VO₂.

Throughout this archive, **LibRI** is ABACUS's general-purpose default exact-exchange engine, while atom-centred **RI-RS** (`exx_method rirs`) is a complementary lightweight real-space option for collinear short-range hybrid functionals. Every table below explicitly distinguishes fixed-geometry single-point comparisons from independent structural relaxations.

| Study | Main results | Inputs and output excerpts |
| --- | --- | --- |
| Rutile TiO₂ | [Self-trapping](TiO2/polaron.csv), [energy and force differences](TiO2/differences.csv), [Ti–O bonds](TiO2/bonds.csv), [steps](TiO2/steps.csv) | [72 atoms](TiO2/B-outer/), [216 atoms](TiO2/C-outer/), [all runs](TiO2/summary.csv) |
| Mg on Ga in β-Ga₂O₃ | Standard 25%: [relaxation](Ga2O3/relaxation.csv), [bonds & spins](Ga2O3/bonds_mag.csv), [trajectory](Ga2O3/trajectory.csv); tuned 32%: [summary](Ga2O3/hse32_summary.csv), [relaxation](Ga2O3/hse32_relaxation.csv), [bonds & spins](Ga2O3/hse32_bonds_mag.csv), [displacements](Ga2O3/hse32_displacements.csv), [trajectory](Ga2O3/hse32_trajectory.csv) | 25%: [neutral](Ga2O3/go_hse_zero_outer/), [negative](Ga2O3/go_hse_minus/), [all runs](Ga2O3/summary.csv); 32%: [bulk](Ga2O3/go_hse32_bulk/), [neutral](Ga2O3/go_hse32_zero/), [negative](Ga2O3/go_hse32_minus/) |
| C on N in GaN | Standard 25%: [relaxation](GaN/relaxation.csv), [C–Ga bonds](GaN/gan_bonds.csv); tuned 31% Γ: [summary](GaN/hse31_summary.csv), [relaxation](GaN/hse31_relaxation.csv), [bonds & spins](GaN/hse31_bonds_mag.csv), [displacements](GaN/hse31_displacements.csv), [trajectory](GaN/hse31_trajectory.csv), [probes](GaN/probe.csv); tuned 31% `2×2×2` & 72-atom JT: [summary](GaN/hse31_jt_summary.csv), [relaxation](GaN/hse31_jt_relaxation.csv), [branches](GaN/hse31_jt_branches.csv), [bonds & spins](GaN/hse31_jt_bonds_mag.csv), [displacements](GaN/hse31_jt_displacements.csv), [trajectory](GaN/hse31_jt_trajectory.csv) | 25%: [neutral](GaN/C0-rirs/), [negative](GaN/Cm-rirs/), [main series](GaN/gan_cn.csv); 31% Γ: [bulk](GaN/gan_hse31_bulk/), [neutral](GaN/gan_hse31_zero/), [single-bond seed](GaN/gan_hse31_basal/), [negative](GaN/gan_hse31_minus/); 31% JT: [96-atom `2×2×2`](GaN/gan_hse31_jt_A_zero_2L2S/), [72-atom `2×2×2`](GaN/gan_hse31_jt_B_222_2L2S/), [72-atom Γ](GaN/gan_hse31_jt_B_gamma_basal1/) |
| BaBiO₃ | [Bi–O distances and gaps](BaBiO3/babio3.csv) | [PBE](BaBiO3/BBO-pbe/), [RI-RS](BaBiO3/BBO-rirs/), [LibRI](BaBiO3/BBO-libri/) |
| VO₂ | [Pairing, gaps and relative energies](VO2/vo2.csv) | [Rutile](VO2/R-rirs-energy/), [initial M1](VO2/M1-rirs-initial-outer/), [relaxed M1](VO2/M1-rirs-outer/) |

## Electron self-trapping in rutile TiO₂

[Deák et al., Phys. Rev. B 86, 195206 (2012)](https://doi.org/10.1103/PhysRevB.86.195206) discuss self-trapping in bulk rutile. The quantitative reference for the intact 216-atom cell with one added electron is [Janotti et al., Phys. Status Solidi RRL 7, 199 (2013)](https://doi.org/10.1002/pssr.201206464), [Figs. 1–2](https://arxiv.org/abs/1212.5949). Vacancy transition energies and surface polarons lie outside this comparison.

The [PBE](TiO2/A-pbe/) and [HSE06](TiO2/A-r2/) primitive-cell relaxations used a 4×4×6 mesh. The corresponding Γ gaps are 1.825 and 3.296 eV. The supercells use the symmetrized HSE06 cell, Γ sampling and a compensating background. A 1 μB starting spin on Ti1 and a radial displacement of 0.08 Å on six O neighbours seed the localized state. The total spin imbalance is one electron.

| Method and atoms | Ti1 spin (μB) | Occupied level depth (eV) | ΔE<sub>ST</sub> (eV) | Lattice cost (eV) | Vertical energy (eV) | Max force component (eV/Å) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| PBE 72, both starts relaxed | 0.0537 | — | +0.00028 | — | — | 0.01886 |
| RI-RS 72, step 24 | 0.7566 | 0.90789 | −0.08823 | 0.42924 | 0.51746 | 0.02888 |
| LibRI 72, fixed geometries | 0.7548 | 0.90792 | −0.08656 | — | — | — |
| RI-RS 216, step 8 | 0.8335 | 0.87902 | −0.10986 | 0.60160 | 0.71147 | 0.04604 |
| Janotti et al., 216 | — | 0.77 | −0.15 | 0.46 | 0.61 | — |

For each hybrid engine, ΔE<sub>ST</sub> = E⁻(distorted) − E⁻(perfect). The lattice cost is the corresponding neutral-cell difference. Subtracting ΔE<sub>ST</sub> from that cost gives the vertical energy. The single-particle depth is the separation from the occupied excess-electron level to the lowest empty level in the same charged calculation. PBE relaxes back to a distributed spin from both starting structures.

At the matched [distorted](TiO2/B-lp/) and [perfect](TiO2/B-ld16/) 72-atom geometries, the RI-RS minus LibRI differences are −1.666 meV in self-trapping energy, +0.0018 μB in the central spin and −0.030 meV in level depth. The maximum force-component difference at the perfect geometry is 0.00252 eV/Å. The distorted LibRI single point omitted forces.

The 216-atom RI-RS geometry has four equatorial Ti–O bonds elongated by 4.07% and two axial bonds by 0.70%, compared with approximately 4% and 1% in the paper. Bond labels follow oxygen identity in the perfect lattice. **Both RI-RS polaron structures are samples above the 0.019 eV/Å target.** The 216-atom run reached the 80-update exchange limit on steps 6–8. The last inner density residual was 4.72 × 10⁻⁸. Residual forces, finite-size effects and Γ sampling limit extrapolation.

## Acceptor relaxation in β-Ga₂O₃ and GaN

[Wickramaratne and Lyons, Phys. Rev. B 109, 245201 (2024)](https://doi.org/10.1103/PhysRevB.109.245201) report both acceptors in [Fig. 3](https://arxiv.org/abs/2311.03634) (with bulk exchange fractions, lattice parameters and gaps in Appendix A and Table I, and localized hole densities in Fig. 2(f)). They used VASP PAW (500 eV), a `(¼, ¼, ¼)` special k point (cross-checked with Γ-centred `2×2×2`), and tuned HSE short-range exact-exchange fractions of 32% for β-Ga₂O₃ and 31% for GaN. Here each functional and exchange fraction has its own relaxed bulk lattice and SG15 numerical atomic orbitals (100 Ry mesh). The baseline acceptor comparison below uses fixed-lattice Γ-only supercells across both **standard 25% HSE06** (`821056cb8`) and **tuned HSE** with 32%/31% short-range exact exchange (`60f42c755`); an extended tuned 31% GaN Jahn–Teller study (`60f42c755`) then adds Γ-centred `2×2×2` sampling and a 72-atom hexagonal supercell.

Let R⁰ and R⁻ denote the neutral and negative relaxed geometries. The two Franck–Condon relaxation energies are E⁻(R⁰) − E⁻(R⁻) and E⁰(R⁻) − E⁰(R⁰), each evaluated at fixed charge, cell, and k sampling. The table lists negative-state relaxation energies in eV alongside the published reference values (external literature values are shown for context rather than recomputed from ABACUS logs).

| Acceptor | PBE | SCAN | Standard 25% RI-RS HSE06 | Tuned RI-RS HSE (32% / 31%) | Published SCAN | Published tuned HSE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mg<sub>Ga</sub>, 120 atoms | 0.06476 | 0.11855 | 1.05102 | **1.09062** | 0.05 | 1.10 |
| C<sub>N</sub>, 96 atoms | 0.18354 | 0.23654 | 0.35725 | **0.38490** | 0.30 | 0.46 |

**β-Ga₂O₃ (120 atoms, 1×3×2 supercell).** Mg substitutes on octahedral Ga(II) (`7 bohr` orbitals for Ga, Mg, and O). Under standard 25% HSE06, the largest neutral-state oxygen spin rises from `0.1538 μB` (PBE) and `0.2233 μB` (SCAN) to `0.6182 μB` on O39 (atom 86), distinct from the originally seeded site, with Mg–O39 elongating from `2.01162` to `2.10516 Å` (`+0.09354 Å`) and E<sub>rel</sub>⁻ = `1.05102 eV` (E<sub>rel</sub>⁰ = `0.44950 eV`, raw / COM-removed ΔQ = `2.132` / `2.129 √amu·Å`; E⁰(R⁰) comes from the converged 38th ionic step at `10⁻⁷`, while the other three energies are independent `10⁻⁸` SCFs).

Raising short-range exact exchange to **32%** (bulk 20-atom cell on `1×4×2`: `a = 12.244`, `b = 3.050`, `c = 5.800 Å`, `β = 103.78°`, Γ gap `4.240 eV` vs `3.658 eV` at 25% and `4.86 eV` in the paper; published lattice `12.21 / 3.03 / 5.80 Å`) strengthens hole localization on O39 to **`0.7818 μB`** and increases Mg–O39 from `2.00568` to `2.11588 Å` (`+0.11021 Å`, `+5.49%`, while the other five Mg–O bonds contract by `0.019–0.061 Å`). Across four independent `10⁻⁸` single-point SCFs ([`hse32_relaxation.csv`](Ga2O3/hse32_relaxation.csv)), E<sub>rel</sub>⁻ reaches **`1.09062 eV`** (−0.85%, or `−0.00938 eV`, relative to the published `1.10 eV`), with E<sub>rel</sub>⁰ = **`0.64120 eV`** and raw / COM-removed ΔQ = `2.286` / `2.283 √amu·Å`. Mulliken projections depend on basis choice and compare qualitatively with the published spin density. Neither β-Ga₂O₃ branch includes LibRI runs.

**GaN (96 atoms, 48 Ga + 47 N + 1 C).** The supercell uses `8 bohr` Ga and `7 bohr` N/C orbitals (an auxiliary `7 bohr` Ga PBE control at `0.16790 eV` in [control_summary.csv](GaN/control_summary.csv) is kept separate). Under standard 25% HSE06, SCAN (`0.23654 eV`) lies **33.8%** below RI-RS (`0.35725 eV`, E<sub>rel</sub>⁰ = `0.29673 eV`, C moment `0.5220 μB`). Fixed-geometry single points without forces on those 25% RI-RS endpoints confirm tight cross-engine agreement between [RI-RS](GaN/C0-rirs-scfonly/) and [LibRI](GaN/C0-libri-scfonly/): neutral C moments are `0.5220` vs `0.5224 μB`, and band-gap differences are `+4.82 meV` (neutral) and `+14.87 meV` (negative).

Raising short-range exact exchange to **31%** brings the 4-atom bulk cell (`4×4×3` mesh, symmetry unconstrained) to `a = 3.175`, `c = 5.177 Å` (published `3.19`, `5.17 Å`) and opens the Γ gap from `3.160` to **`3.532 eV`** (published `3.49 eV`). In the Γ-only 96-atom supercell, two independent neutral starting guesses—warm-starting from the 25% neutral geometry ([`gan_hse31_zero`](GaN/gan_hse31_zero/)) and displacing a single basal Ga12 outward by `+0.15 Å` from the scaled negative structure ([`gan_hse31_basal`](GaN/gan_hse31_basal/))—both relax to the same two-long, two-short basal distortion (energies differ by `0.50 meV` and corresponding C–Ga lengths by at most `0.00167 Å`: `2.008` and `2.006 Å` vs `1.932` and `1.937 Å`, `+3.38% / +3.28%` and `−0.52% / −0.60%` relative to bulk Ga–N). Using the lower-energy neutral endpoint and four independent `10⁻⁸` single points ([`hse31_relaxation.csv`](GaN/hse31_relaxation.csv)), E<sub>rel</sub>⁻ rises to **`0.38490 eV`** (−16.33% below `0.46 eV`), E<sub>rel</sub>⁰ = **`0.33426 eV`**, raw / COM-removed ΔQ = `1.381` / `1.378 √amu·Å`, and C spin = `0.5473 μB`; our archived 96-atom Γ-only SCAN result lies **38.6%** below this 31% value (published SCAN vs HSE: `34.8%`).

**GaN C<sub>N</sub>⁰ Jahn–Teller branch under Γ-centred `2×2×2` and 72-atom hexagonal supercell (31% HSE).** Because this RI-RS implementation requires a Γ-centred mesh ([`exchange.cpp:27-40`](https://github.com/deepmodeling/abacus-develop/blob/60f42c7550ee6189edb8594a724669c902c6a572/source/source_lcao/module_ri_rs/exchange.cpp#L27-L40), rejecting an explicit `(¼, ¼, ¼)` point), we adopt the paper's Γ-centred `2×2×2` cross-check mesh on both the 96-atom near-orthorhombic cell (`A`) and a symmetrized `3×3×2` 72-atom hexagonal cell (`B_222`, plus a Γ-only `B_gamma` control), archiving 9 converged relaxations and 17 independent `10⁻⁸` single points ([`hse31_jt_relaxation.csv`](GaN/hse31_jt_relaxation.csv), [`hse31_jt_branches.csv`](GaN/hse31_jt_branches.csv), [`hse31_jt_bonds_mag.csv`](GaN/hse31_jt_bonds_mag.csv)). Under `2×2×2`, **even the two-long, two-short starting guesses spontaneously collapse into the basal one-long, three-short Jahn–Teller ground state** in both supercells (no converged `2×2×2` two-long endpoint was found), while the axial single-long-bond branch in the 96-atom cell sits **`+55.30 meV`** higher. The 72-atom hexagonal cell also sustains a basal one-long, three-short distortion at Γ alone (`+6.15%` long bond, `E_rel⁻ = 0.41408 eV`; its auxiliary `E⁰(R⁻)` single point did not reach `10⁻⁸`, reaching `1.0468×10⁻⁸` before cancellation, so `E_z_m` and `E_rel⁰` are left blank in the public table).

| GaN 31% supercell & k sampling | Neutral endpoint & long bond | C–Ga bond changes vs bulk (%) | E<sub>rel</sub>⁻ (eV) | E<sub>rel</sub>⁰ (eV) | COM-removed ΔQ (√amu·Å) | C spin (μB) | ΔE vs lowest neutral (meV) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 96-atom Γ-only (prior series) | Two-long (`Ga12`, `Ga20`) | `+3.38 / +3.28 / −0.52 / −0.60` | 0.38490 | 0.33426 | 1.378 | 0.5473 | — |
| 96-atom `2×2×2` ([`A_zero_2L2S`](GaN/gan_hse31_jt_A_zero_2L2S/)) | Basal 1-long (`Ga12`, `2.098 Å`) | **`+8.01`** `/ +0.08 / +0.35 / −0.28` | **0.51310** | 0.35264 | 1.584 | 0.6087 | `0` |
| 96-atom `2×2×2` ([`A_zero_basal1`](GaN/gan_hse31_jt_A_zero_basal1/)) | Basal 1-long (`Ga12`, `2.096 Å`) | `+7.92 / +0.08 / +0.42 / −0.32` | 0.51515 | 0.35219 | 1.565 | 0.6085 | `+0.45` |
| 96-atom `2×2×2` ([`A_zero_axial1`](GaN/gan_hse31_jt_A_zero_axial1/)) | Axial 1-long (`Ga45`, `2.122 Å`) | `−0.26 / −0.34 / +0.45 / +8.94` | 0.55689 | 0.29734 | 1.705 | 0.6260 | `+55.30` |
| 72-atom `2×2×2` ([`B_222_2L2S`](GaN/gan_hse31_jt_B_222_2L2S/)) | Basal 1-long (`Ga31`, `2.094 Å`) | `+0.04 /` **`+7.81`** `/ +0.01 / −0.18` | **0.48844** | 0.27599 | 1.575 | 0.6122 | `0` |
| 72-atom `2×2×2` ([`B_222_basal1`](GaN/gan_hse31_jt_B_222_basal1/)) | Basal 1-long (`Ga19`, `2.095 Å`) | `+7.89 / −0.00 / +0.03 / −0.19` | 0.49466 | 0.27449 | 1.462 | 0.6118 | `+1.50` |
| 72-atom Γ-only ([`B_gamma_basal1`](GaN/gan_hse31_jt_B_gamma_basal1/)) | Basal 1-long (`Ga19`, `2.061 Å`) | `+6.15 / +0.14 / +0.15 / −0.59` | **0.41408** | — | 1.360 | 0.5633 | — |

Relative to the published PAW `E_rel⁻ = 0.46 eV` (basal bond `~+6%`, other three `~+1%`), the lowest-energy `2×2×2` basal endpoints give `0.51310 eV` (+11.54%, 96 atoms) and `0.48844 eV` (+6.18%, 72 atoms), with `~+8%` single-bond elongation and near-bulk short bonds. Note that `B_222_2L2S` resumed with BFGS for 14 steps from a 53-step CG checkpoint ([`hse31_jt_trajectory_cg.csv`](GaN/hse31_jt_trajectory_cg.csv)), and the `1.50 meV` difference between rotationally equivalent `Ga31` and `Ga19` endpoints lies within residual-force and numerical tolerances. Because supercell size, cell shape, defect concentration, and k-mesh still differ from the PAW study, remaining quantitative offsets cannot be attributed to the exchange engine alone. No LibRI runs were performed for any 31% branch.

**Complementary short-range weights for tuned HSE (`ENABLE_LIBRI=OFF`).** In this `abacus_basic_gpu` build (`60f42c755`), changing `exx_erfc_alpha` alone scales RI-RS exact exchange while leaving LibXC at its default 75% semilocal short-range weight (giving 106% or 107% total short-range exchange). Pairing `exx_erfc_alpha α` with `xc_exch_ext 428 α 0.11 0.11` restores strict complementarity (`32% + 68%` and `31% + 69%`), as verified on the 4-atom GaN probes archived in [`GaN/probe.csv`](GaN/probe.csv) (`probe25/31/32` vs `paired31/32`). All 41 tuned-HSE production calculations use this paired input.

The defect tables give ΔQ = √(Σᵢ mᵢ|Δrᵢ|²) in √amu·Å using minimum-image periodic displacements, both before and after removing the mass-weighted translation. `E_m_z` denotes the negative charge at the neutral geometry; other energy columns follow the same charge-then-geometry order.

## Breathing and gap opening in BaBiO₃

[Franchini et al., Phys. Rev. B 81, 085213 (2010)](https://doi.org/10.1103/PhysRevB.81.085213), [Table I](https://arxiv.org/abs/0803.0619), give PBE and HSE breathing amplitudes of 0.070 and 0.090 Å and indirect gaps of 0 and 0.84 eV. Their lattice and internal coordinates were both optimized. The 10-atom cell here retains a volume of 82.21 Å³ per formula unit and uses a 4×4×4 mesh.

| Method | Short mean (Å) | Long mean (Å) | Breathing b (Å) | Mesh gap (eV) | Minimum direct gap (eV) |
| --- | ---: | ---: | ---: | ---: | ---: |
| PBE | 2.19888 | 2.24544 | 0.02328 | 0 | 0.256 |
| RI-RS HSE06 | 2.13830 | 2.29792 | 0.07981 | 0.409 | 1.500 |
| LibRI HSE06 | 2.13815 | 2.29796 | 0.07991 | 0.412 | 1.500 |

Each mean uses the six nearest periodic oxygen neighbours of one Bi. Half the difference is b. PBE retains a band overlap of 0.565 eV. Both HSE06 optimizations increase the breathing amplitude and open a gap smaller than the published HSE gap. The independently relaxed endpoints differ by 0.000096 Å in b and 2.92 meV in gap.

## Rutile and monoclinic VO₂

[Eyert, Phys. Rev. Lett. 107, 016401 (2011)](https://doi.org/10.1103/PhysRevLett.107.016401), [Figs. 1–3](https://arxiv.org/abs/1104.2214), used experimental structures and found metallic rutile (R) and an M1 HSE gap of about 1.1 eV. At the same initial M1 coordinates here, [PBE](VO2/M1-pbe-initial/) gives overlapping bands and [RI-RS HSE06](VO2/M1-rirs-initial-outer/) gives 1.143 eV. R remains metallic after internal relaxation with all three methods.

| Relaxed closed-shell M1 | Short V–V (Å) | Long V–V (Å) | Gap (eV) | M1 − R (meV/VO₂) |
| --- | ---: | ---: | ---: | ---: |
| PBE | 2.518 | 3.276 | 0.324 | −16.60 |
| RI-RS HSE06 | 2.468 | 3.339 | 1.728 | −400.11 |
| LibRI HSE06 | 2.467 | 3.340 | 1.733 | −399.83 |

The fixed-cell relaxations overestimate dimerization relative to the initial 2.619 and 3.166 Å pair. Both relaxed HSE06 gaps exceed the experimental range of about 0.6–0.7 eV. The closed-shell relative energies differ by 0.28 meV per formula unit, using 1000 × [E(M1)/4 − E(R)/2] for energies in eV. This static difference depends on spin, sampling and smearing. Doubling each mesh dimension reduces the PBE M1 gap to 0.184 eV at fixed geometry.

The closed-shell [LibRI continuation](VO2/M1-libri-full/) starts at the sixth geometry of the preceding segment with a fresh optimizer. The spin-polarized M1 tests extend the comparison beyond the paper. [LibRI](VO2/M1s-libri-full/) starts at the [RI-RS spin-polarized endpoint](VO2/M1s-rirs/) and meets the force threshold at the first evaluation. This checks the residual force there. It gives no independent search from the initial M1 structure.

## Computational details and resources

The calculations used ABACUS v3.11.0-beta16 with MPI, GPU support, LCAO and a 100 Ry mesh cutoff: the standard 25% HSE06 series used revision `821056cb82c4fb82217b35c90e96bf5749f49b11`, while the tuned 32%/31% HSE series and exchange-weight probes used revision `60f42c7550ee6189edb8594a724669c902c6a572` (`ENABLE_LIBRI=OFF`, LibXC 7.2.1). Standard HSE06 uses 25% short-range exchange and ω = 0.11 bohr⁻¹; tuned HSE sets `exx_erfc_alpha` and `xc_exch_ext 428 α 0.11 0.11` together (α = 0.32 for β-Ga₂O₃, 0.31 for GaN). RI-RS uses `normal` precision and `exx_rirs_alpha 16`. The band gap is the minimum conduction edge minus the maximum valence edge over the sampled mesh, clipped at zero. Negative signed gaps denote overlap. The direct gap uses the two edges at the same k point and spin. All runs used the Open-SAI cluster (16 GiB V100 GPUs, https://www.open-sai.com/?lang=en-US).

The [shared asset directory](../pseudopotentials_orbitals/) contains the SG15 v1.0 ONCV PBE pseudopotentials and matching 100 Ry numerical orbitals. The [USTC ABACUS library](https://abacus.ustc.edu.cn/pseudo/list.htm) distributes the [pseudopotentials](https://abacus.ustc.edu.cn/_upload/tpl/0c/d8/3288/template3288/download/Libs/SG15-Version1p0_Pseudopotential.zip), [StandardOrbitals v2.0](https://abacus.ustc.edu.cn/_upload/tpl/0c/d8/3288/template3288/download/Libs/SG15-Version1p0__StandardOrbitals-Version2p0.zip) and [AllOrbitals v2.0](https://abacus.ustc.edu.cn/_upload/tpl/0c/d8/3288/template3288/download/Libs/SG15-Version1p0__AllOrbitals-Version2p0.zip). The latter supplies the 7 bohr Ga and Mg bases. Filenames in each `STRU` identify the basis and cutoff radius. For SG15 see [Schlipf and Gygi (2015)](https://doi.org/10.1016/j.cpc.2015.05.011) and [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

| Selected measurement | Active / reserved GPUs | Host allocation (GiB) | Peak (MiB/GPU) | Elapsed (s) |
| --- | ---: | ---: | ---: | ---: |
| TiO₂ 72 RI-RS, 24 complete steps | 8 / 8 | 120 | 1,352 | 12,996.68 |
| TiO₂ 216 RI-RS, 8 complete steps | 8 / 8 | 120 | 3,610 | 13,245.11 |
| Mg<sub>Ga</sub> neutral 25% RI-RS, 38 steps | 8 / 8 | 120 | 1,966 | 12,398.72 |
| Mg<sub>Ga</sub> neutral 32% RI-RS, 23 steps (BFGS) | 8 / 8 | 120 | 2,108 | 7,386.77 |
| C<sub>N</sub> neutral 25% RI-RS, energy only | 4 / 16 | 240 | 1,150 | 125.7 |
| C<sub>N</sub> neutral 25% LibRI, energy only | 4 / 16 | 240 | 11,370 | 801.8 |
| C<sub>N</sub> neutral 31% RI-RS, 96-atom Γ (4 steps) | 8 / 8 | 120 | 1,404 | 578.89 |
| C<sub>N</sub> neutral 31% RI-RS, 96-atom `2×2×2` (18 steps) | 8 / 8 | 120 | 2,224 | 6,794.47 |
| C<sub>N</sub> neutral 31% RI-RS, 72-atom `2×2×2` (15 steps) | 8 / 8 | 120 | 1,836 | 3,290.14 |
| BaBiO₃ RI-RS, 14 steps | 4 / 4 | 60 | 1,358 | 678.67 |
| BaBiO₃ LibRI, 12 steps | 8 / 8 | 120 | 6,996 | 1,965.79 |
| M1 closed-shell RI-RS, 14 steps | 4 / 4 | 60 | 1,520 | 1,128.45 |
| M1 closed-shell LibRI, 7-step continuation | 8 / 16 | 240 | 7,594 | 3,137.85 |

The run tables give all allocations. One MPI rank used each active GPU. Peaks come from process memory sampled every 0.5–1 s and can miss brief spikes. Elapsed time covers the MPI launch through exit, including I/O. For the two sampled TiO₂ relaxations, the table uses the time through the last complete step. Starting geometries, exchange loops, resources and workloads vary between rows.

Five LibRI segments recorded **OOM at 120 GiB host RAM allocation**. These were the two charged perfect TiO₂ cells, the two GaN defect force evaluations and the first closed-shell M1 relaxation. Their rows retain inputs and resource measurements only. A sampled GPU peak before exit covers only that segment. In GaN, several single points shared one reservation. `status` describes each calculation and `allocation_state` describes the whole reservation.

## Using the archive

Each case directory contains `INPUT`, `STRU`, `KPT` and a compact `run.json` with launcher and allocation data. The [build notes](../README.md) describe the GPU targets. Use the revision above and the LibRI-enabled target for both engines. Run from a copy at the same directory depth so that the asset paths resolve. Use the rank and thread counts from the selected case. Cross points and continuations include their own starting coordinates.

The numerical evidence consists of excerpts. `running_*.log` retains the last Kohn–Sham energy for each force evaluation, force blocks and convergence markers. `STRU_FINAL` or `STRU_NOW` gives the analyzed structure. `eig_occ.txt` keeps the two band edges per spin and k point. `mulliken.txt` keeps atomic moments and p projections. Selected `stdout.txt` records retain iteration or timing markers. TiO₂ step times use successive ionic-step boundaries, including startup in step one. The oxide acceptor trajectory uses successive SCF initialization times through exit. The stored precision supports differencing and does not imply equivalent physical accuracy.

From the repository root, run the following offline audit with Python 3.9+ and NumPy. It checks shared assets, reconstructs every cell across all 37 CSV tables (54,830 cells across 138 archived case and probe directories, including 5 OOM records and 2 incomplete relaxations in the original series), verifies paired geometries and scans the data for identifying information.

```sh
python3 scripts/verify_literature.py
```
