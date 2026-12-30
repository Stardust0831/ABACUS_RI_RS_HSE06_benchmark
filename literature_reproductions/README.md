# Five HSE06 Literature Reproductions in ABACUS

English | [中文](README_zh.md) · [Back to repository overview](../README.md)

This directory documents five classic HSE06 solid-state physics case studies reproduced in ABACUS: excess-electron self-trapping in rutile TiO₂, deep-acceptor hole localization in β-Ga₂O₃ and GaN, oxygen-octahedra breathing distortion in BaBiO₃, and the insulating M1 phase of VO₂.

Throughout this archive, **LibRI** is ABACUS's general-purpose default exact-exchange engine, while atom-centred **RI-RS** (`exx_method rirs`) is a complementary lightweight real-space option for collinear short-range hybrid functionals. Every table below explicitly distinguishes fixed-geometry single-point comparisons from independent structural relaxations.

| Study | Main results | Inputs and output excerpts |
| --- | --- | --- |
| Rutile TiO₂ | [Self-trapping](TiO2/polaron.csv), [energy and force differences](TiO2/differences.csv), [Ti–O bonds](TiO2/bonds.csv), [steps](TiO2/steps.csv) | [72 atoms](TiO2/B-outer/), [216 atoms](TiO2/C-outer/), [all runs](TiO2/summary.csv) |
| Mg on Ga in β-Ga₂O₃ | [Relaxation energies](Ga2O3/relaxation.csv), [site spins and bonds](Ga2O3/bonds_mag.csv), [trajectory](Ga2O3/trajectory.csv) | [Neutral](Ga2O3/go_hse_zero_outer/), [negative](Ga2O3/go_hse_minus/), [all runs](Ga2O3/summary.csv) |
| C on N in GaN | [Relaxation energies](GaN/relaxation.csv), [C–Ga bonds](GaN/gan_bonds.csv) | [Neutral](GaN/C0-rirs/), [negative](GaN/Cm-rirs/), [main series](GaN/gan_cn.csv) |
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

[Wickramaratne and Lyons, Phys. Rev. B 109, 245201 (2024)](https://doi.org/10.1103/PhysRevB.109.245201) report both acceptors in [Fig. 3](https://arxiv.org/abs/2311.03634). They used plane waves and PAW, a (¼, ¼, ¼) supercell point and HSE exchange fractions of 32% for β-Ga₂O₃ and 31% for GaN. Here each functional has its own equilibrium lattice. The defect cells use Γ, SG15 numerical atomic orbitals and a 25% exchange fraction for HSE06.

Let R⁰ and R⁻ denote the neutral and negative relaxed geometries. The two relaxation energies are E⁻(R⁰) − E⁻(R⁻) and E⁰(R⁻) − E⁰(R⁰). Each subtraction keeps charge and cell fixed. The table gives the first of these energies in eV.

| Acceptor | PBE | SCAN | RI-RS HSE06 | Published SCAN | Published tuned HSE |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mg<sub>Ga</sub>, 120 atoms | 0.06476 | 0.11855 | 1.05102 | 0.05 | 1.10 |
| C<sub>N</sub>, 96 atoms | 0.18354 | 0.23654 | 0.35725 | 0.30 | 0.46 |

**β-Ga₂O₃.** Mg replaces octahedral Ga(II) in a 1×3×2 cell. The largest neutral-state oxygen spin rises from 0.1538 μB with PBE and 0.2233 μB with SCAN to 0.6182 μB with HSE06. The [Mulliken projection](Ga2O3/go_hse_zero_outer/mulliken.txt) places the hole on O39 (atom 86), distinct from the seeded site. Its Mg–O distance increases from 2.01162 to 2.10516 Å. Projection values depend on the basis. The bulk HSE06 mesh gap is 3.658 eV, below the published tuned value of 4.86 eV.

The [negative-state cross point](Ga2O3/go_hse_minus_at_zero/running_scf.log) and [equilibrium point](Ga2O3/go_hse_minus_at_minus/running_scf.log) give −116208.80967461 − (−116209.86069697) = 1.05102236 eV. For the neutral-state difference, E⁰(R⁰) comes from the converged 38th ionic step at a density threshold of 10⁻⁷. The other three HSE06 points use independent SCFs at 10⁻⁸. This series has no LibRI measurement.

**GaN.** The 96-atom cell contains 48 Ga, 47 N and one C. SCAN gives a relaxation energy 100 × (1 − 0.23653728/0.35724736) = 33.8% below HSE06. The published difference is 34.8%. The neutral HSE06 geometry has two longer basal bonds, while the paper reports one. The [supplementary PBE control](GaN/control_summary.csv) uses a different supercell and a 7 bohr Ga basis. Its [0.16790 eV result](GaN/control_relaxation.csv) is kept separate from the main series with an 8 bohr Ga basis.

On each RI-RS geometry, PBE, RI-RS and LibRI were evaluated at identical coordinates with forces disabled. The [neutral RI-RS](GaN/C0-rirs-scfonly/) and [neutral LibRI](GaN/C0-libri-scfonly/) C moments are 0.5220 and 0.5224 μB. The RI-RS minus LibRI gap differences are +4.82 meV (neutral) and +14.87 meV (negative). These two single points do not establish a LibRI relaxation energy.

The defect tables give ΔQ = √(Σᵢ mᵢ|Δrᵢ|²) in √amu·Å using periodic displacements, both before and after removing the mass-weighted translation. `E_m_z` denotes the negative charge at the neutral geometry. The other energy columns follow the same charge-then-geometry order.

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

The calculations used ABACUS v3.11.0-beta16, source revision `821056cb82c4fb82217b35c90e96bf5749f49b11`, with MPI, GPU support, LCAO and a 100 Ry mesh cutoff. HSE06 uses 25% short-range exchange and ω = 0.11 bohr⁻¹. RI-RS uses `normal` precision and `exx_rirs_alpha 16`. The band gap is the minimum conduction edge minus the maximum valence edge over the sampled mesh, clipped at zero. Negative signed gaps denote overlap. The direct gap uses the two edges at the same k point and spin. All runs used the Open-SAI cluster (16 GiB V100 GPUs, https://www.open-sai.com/?lang=en-US).

The [shared asset directory](../pseudopotentials_orbitals/) contains the SG15 v1.0 ONCV PBE pseudopotentials and matching 100 Ry numerical orbitals. The [USTC ABACUS library](https://abacus.ustc.edu.cn/pseudo/list.htm) distributes the [pseudopotentials](https://abacus.ustc.edu.cn/_upload/tpl/0c/d8/3288/template3288/download/Libs/SG15-Version1p0_Pseudopotential.zip), [StandardOrbitals v2.0](https://abacus.ustc.edu.cn/_upload/tpl/0c/d8/3288/template3288/download/Libs/SG15-Version1p0__StandardOrbitals-Version2p0.zip) and [AllOrbitals v2.0](https://abacus.ustc.edu.cn/_upload/tpl/0c/d8/3288/template3288/download/Libs/SG15-Version1p0__AllOrbitals-Version2p0.zip). The latter supplies the 7 bohr Ga and Mg bases. Filenames in each `STRU` identify the basis and cutoff radius. For SG15 see [Schlipf and Gygi (2015)](https://doi.org/10.1016/j.cpc.2015.05.011) and [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

| Selected measurement | Active / reserved GPUs | Host allocation (GiB) | Peak (MiB/GPU) | Elapsed (s) |
| --- | ---: | ---: | ---: | ---: |
| TiO₂ 72 RI-RS, 24 complete steps | 8 / 8 | 120 | 1,352 | 12,996.68 |
| TiO₂ 216 RI-RS, 8 complete steps | 8 / 8 | 120 | 3,610 | 13,245.11 |
| Mg<sub>Ga</sub> neutral RI-RS, 38 steps | 8 / 8 | 120 | 1,966 | 12,398.72 |
| C<sub>N</sub> neutral RI-RS, energy only | 4 / 16 | 240 | 1,150 | 125.7 |
| C<sub>N</sub> neutral LibRI, energy only | 4 / 16 | 240 | 11,370 | 801.8 |
| BaBiO₃ RI-RS, 14 steps | 4 / 4 | 60 | 1,358 | 678.67 |
| BaBiO₃ LibRI, 12 steps | 8 / 8 | 120 | 6,996 | 1,965.79 |
| M1 closed-shell RI-RS, 14 steps | 4 / 4 | 60 | 1,520 | 1,128.45 |
| M1 closed-shell LibRI, 7-step continuation | 8 / 16 | 240 | 7,594 | 3,137.85 |

The run tables give all allocations. One MPI rank used each active GPU. Peaks come from process memory sampled every 0.5–1 s and can miss brief spikes. Elapsed time covers the MPI launch through exit, including I/O. For the two sampled TiO₂ relaxations, the table uses the time through the last complete step. Starting geometries, exchange loops, resources and workloads vary between rows.

Five LibRI segments recorded **OOM at 120 GiB host RAM allocation**. These were the two charged perfect TiO₂ cells, the two GaN defect force evaluations and the first closed-shell M1 relaxation. Their rows retain inputs and resource measurements only. A sampled GPU peak before exit covers only that segment. In GaN, several single points shared one reservation. `status` describes each calculation and `allocation_state` describes the whole reservation.

## Using the archive

Each case directory contains `INPUT`, `STRU`, `KPT` and a compact `run.json` with launcher and allocation data. The [build notes](../README.md) describe the GPU targets. Use the revision above and the LibRI-enabled target for both engines. Run from a copy at the same directory depth so that the asset paths resolve. Use the rank and thread counts from the selected case. Cross points and continuations include their own starting coordinates.

The numerical evidence consists of excerpts. `running_*.log` retains the last Kohn–Sham energy for each force evaluation, force blocks and convergence markers. `STRU_FINAL` or `STRU_NOW` gives the analyzed structure. `eig_occ.txt` keeps the two band edges per spin and k point. `mulliken.txt` keeps atomic moments and p projections. Selected `stdout.txt` records retain iteration or timing markers. TiO₂ step times use successive ionic-step boundaries, including startup in step one. The oxide acceptor trajectory uses successive SCF initialization times through exit. The stored precision supports differencing and does not imply equivalent physical accuracy.

From the repository root, run the following offline audit with Python 3.9+ and NumPy. It checks shared assets, reconstructs every CSV cell, verifies paired geometries and scans the data for identifying information.

```sh
python3 scripts/verify_literature.py
```
