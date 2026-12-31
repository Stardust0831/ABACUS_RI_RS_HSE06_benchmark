# ABACUS RI-RS HSE06 基准与文献复现归档

[English](README.md) | 中文

本仓库收录了 ABACUS 数值原子轨道（LCAO）下 HSE06 杂化泛函计算的完整可复现输入、脱敏输出摘要、参考真值以及离线自动校验脚本，包含两大部分：[五套经典文献复现算例](literature_reproductions/README_zh.md)与 [15 体系 GPU 性能与精度基准集](results/benchmarks.csv)。

在 ABACUS 中，**LibRI** 是功能全面、适用面广的默认精确交换引擎，支持丰富的泛函家族与计算场景。原子中心实空间分辨率恒等引擎 **RI-RS**（`exx_method rirs`，见上游 PR [#8714](https://github.com/deepmodeling/abacus-develop/pull/8714)）则面向共线自旋短程杂化泛函（HSE06）提供一种免辅助基组（ABFs）、轻显存的互补实空间方案。

## 五套经典文献复现

[五套文献算例](literature_reproductions/README_zh.md)检验 RI-RS 能否在大超胞结构优化与电子结构层面复现半局域泛函难以准确描述的典型物理现象，包括多余电子自陷极化子、深能级受主空穴定域与大弛豫能、氧八面体呼吸畸变，以及金属-绝缘体相变开隙。其中标准 25% HSE06 主系列基于提交 `821056cb8`，新增的调参短程交换分支（β-Ga₂O₃ 32% 与 GaN 31%）基于提交 `60f42c755`。

| 文献体系 | 本归档核心实测结论 |
| --- | --- |
| [金红石 TiO₂ 电子小极化子](literature_reproductions/TiO2/polaron.csv) | RI-RS HSE06 下多余电子自发定域于单颗 Ti 位点，72 原子与 216 原子超胞自陷能分别为 **−0.088 eV** 与 **−0.110 eV**（PBE 下完全离域，自陷能 `+0.0003 eV`）。取样构型末步最大力分量分别为 `0.029` 与 `0.046 eV/Å`。 |
| [β-Ga₂O₃ 120 原子 Mg<sub>Ga</sub> 受主](literature_reproductions/Ga2O3/hse32_relaxation.csv) | RI-RS 捕捉到空穴定域于近邻氧 O39，负电支弛豫能在标准 25% [HSE06](literature_reproductions/Ga2O3/relaxation.csv) 下为 **1.051 eV**（`0.618 μB`），在调参 32% [HSE](literature_reproductions/Ga2O3/hse32_relaxation.csv) 下进一步升至 **1.091 eV**（`0.782 μB`，距文献值 `1.10 eV` 仅 **−0.85%**），较 PBE（`0.065 eV`）与 SCAN（`0.119 eV`）高出一个数量级。 |
| [GaN 96 / 72 原子 C<sub>N</sub> 深缺陷](literature_reproductions/GaN/hse31_jt_relaxation.csv) | 96 原子 Γ 单点下负电支弛豫能由 PBE（`0.184 eV`）与 SCAN（`0.237 eV`）升至 25% [HSE06](literature_reproductions/GaN/relaxation.csv) 的 **0.357 eV** 与 31% [HSE](literature_reproductions/GaN/hse31_relaxation.csv) 的 **0.385 eV**（两长两短；SCAN 低估 `33.8%` / `38.6%`）。切至 Γ 中心 `2×2×2` 网格后，无论单长键还是双长键初猜均收敛至基面一长三短基态：**0.513 eV**（96 原子）与 **0.488 eV**（72 原子六方超胞；单 Γ 为 **0.414 eV**，文献调参 HSE 为 `0.46 eV`）。 |
| [BaBiO₃ 氧八面体呼吸畸变](literature_reproductions/BaBiO3/babio3.csv) | PBE 显著抑制呼吸畸变（`b = 0.0233 Å`）且呈金属性，RI-RS HSE06 恢复呼吸畸变至 **0.0798 Å** 并打开 **0.409 eV** 间接带隙。 |
| [VO₂ 金属-绝缘体相变](literature_reproductions/VO2/vo2.csv) | 金红石 R 相保持金属性，实验型 M1 构型下 RI-RS HSE06 打开 **1.143 eV** 绝缘带隙（PBE 为 `0 eV`）。放开内坐标优化后，V–V 二聚化与带隙进一步增强。 |

**与原生 LibRI 的交叉精度互验（标准 25% HSE06 分支）：**
- **72 原子 TiO₂ 同构型单点**：RI-RS 与 LibRI 的自陷能仅差 **1.67 meV**，中心 Ti 自旋磁矩仅差 **0.0018 μB**，隙中极化子占据能级深度仅差 **0.03 meV**。
- **BaBiO₃ 各自独立结构优化**：两者呼吸畸变振幅 `b` 仅差 **0.00010 Å**，间接带隙仅差 **2.92 meV**。
- **VO₂ 闭壳层 M1 相对 R 相能量**：两者仅差 **0.28 meV/VO₂**。

详细文献出处、采样设置、互补交换权重核验探针、残余力与资源记录请见 [文献复现中文详述](literature_reproductions/README_zh.md)（英文版见 [literature_reproductions/README.md](literature_reproductions/README.md)）。标准受主系列与调参 β-Ga₂O₃ 采用 Γ 单点与 SG15 数值原子轨道，新增的 31% GaN Jahn–Teller 分支进一步扩展至与参考 PAW 复核口径一致的 Γ 中心 `2×2×2` 网格及 72 原子六方超胞；所有调参分支均未额外运行 LibRI 对照。

## 15 体系 GPU 基准总览

15 体系基准集对比了提交 [`d6beba26b`](https://github.com/deepmodeling/abacus-develop/commit/d6beba26be8fb0590ee21a681e7dedab98096582) 的 RI-RS 与原生 GPU LibRI。完整逐行数据与路径索引见 [benchmarks.csv](results/benchmarks.csv)，全部 125 次运行记录（含失败尝试与历史对照）见 [runs.csv](results/runs.csv)，离子步与力/应力逐分量数据分别存放在 [frames.csv](results/frames.csv) 与 [force_stress.csv](results/force_stress.csv)。

![12 个共测 LCAO HSE06 体系总耗时与单卡峰值显存实测图](figures/gpu_time_memory_overview.svg)

- **12 个共测体系耗时与显存总览**：上图汇总了默认 GPU LibRI 与 `normal16` GPU RI-RS 在三维晶体、二维体系、小分子与磁性体系上的单次归档总耗时与单卡峰值显存实测值（均在独立资源分配下运行）。
- **无 RI 直接四中心交换精度对照**：在 SiC、AlP、AlAs、H₂O 与 Ag-32 上，RI-RS 与直接四中心交换的绝对能量差为 **0.04–0.26 meV/atom**。在 Si8 上，从 `normal` 切换至 `tight` 可将最大力误差从 `8.49` 降至 `3.23 meV/Å`（能量差由 `2.18` 变为 `2.64 meV/atom`）。
- **大超胞与真空层扩展性**：135 原子 `BTO-135` 算力任务在 8 张 V100 上耗时 **583.71 s**，单卡峰值显存 **2,964 MiB**，405 个力分量相对裸交换参考 RMS 为 **1.551 meV/Å**。将 104 原子 `MgO(96)+Ag(8)` 表面模型的胞高从 `32.00` 扩至 `55.12 bohr` 后，细网格点数（**1,509,584**）与峰值显存（**1,786 MiB/GPU**）保持严格不变。

## 离线一键核验

在仓库根目录执行以下两条离线校验命令（需 Python 3.9+，第二条依赖 NumPy）：

```sh
python3 scripts/verify_logs.py
python3 scripts/verify_literature.py
```

- `verify_logs.py` 仅使用标准库，逐一校验全部 49 个共享赝势与轨道的 [SHA-256 摘要](pseudopotentials_orbitals/SHA256SUMS)，重读全部输入、日志、启动元数据、显存采样与 [参考数据](references)，重新核算 [results](results) 中的每个单元格以及英文主文档中的两张基准表。
- `verify_literature.py` 基于原始输入与脱敏日志摘要重建 [literature_reproductions](literature_reproductions/) 下的全部 37 张文献统计表（含 32%/31% 调参 HSE 分支、GaN `2×2×2` Jahn–Teller 扩展系列与交换权重探针表），校验配对几何关系，并对全仓公开文件执行隐私信息零命中扫描。

## GPU 耗时与精度明细（15 体系基准）

除特别说明外，RI-RS 均采用 `normal16` 配置。误差口径统一为「计算值 − 参考值」，末列依次为总能量差（**meV/atom**）、有参考力分量的最大绝对误差（**meV/Å**）及有符号 xx 应力差（**kbar**），短横线表示无对应参考。有效 k 点数不含自旋翻倍。

### 1. 无 RI 直接四中心交换对照

| 体系 · 原子数 / k 网格 / 有效 k / 卡数 | 方法 | SCF（EXX 步） | EXX 准备 (s) | SCF (s) | 力/应力 (s) | 其余 (s) | 总计 (s) | 峰值 MiB/卡 | ΔE / 最大力差 / Δσxx |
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

上表 H₂O 为未扣平动漂移的原始力误差。若沿各笛卡尔轴减去三原子平均误差，最大力差依次为 LibRI `2.259`、RI-RS `3.102`、`tight` RI-RS `1.792 meV/Å`。全部四中心参考明细与构建口径见 [four_center_verdict.csv](results/four_center_verdict.csv)。

### 2. 低维、磁性与大体系

前六个体系以对应紧致阈值 GPU LibRI 作为对照参考，BTO-135 使用独立的 [裸交换力参考](references/BTO135_bare)，两行表面模型用于验证真空层厚度不变性。

| 体系 · 原子数 / k 网格 / 有效 k / 卡数 | 方法 | SCF（EXX 步） | EXX 准备 (s) | SCF (s) | 力/应力 (s) | 其余 (s) | 总计 (s) | 峰值 MiB/卡 | ΔE / 最大力差 / Δσxx |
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

- 在 MoS₂、O₂ 与 H₂O 等小体系上，RI-RS 的显存占用略高于默认 LibRI，且 LibRI 的辅助基近似在部分常规小体系上表现出了很低的力残差。
- O₂ 与未应变 bcc-Fe 均开启共线自旋极化（`nspin=2`），RI-RS 磁矩分别为 `2.00000` 与 `2.73157 μB/cell`。
- 关于 BTO-135 的 405 个逐分量力对照及主机内存配额记录、计时拆解口径与历史版本对照，详见英文主文档 [README.md](README.md) 与 [results/](results/) 下的完整 CSV。

## 编译与复现方式

在包含对应提交的 ABACUS 源码目录中，可按 [官方快速构建指南](https://github.com/deepmodeling/abacus-develop/tree/develop/docs/quick_start) 配置依赖。以下为 V100 上不依赖 LibRI 的独立 RI-RS GPU 构建示例（若需同时运行原生 LibRI 对照，请改为 `-DENABLE_LIBRI=ON -DENABLE_LIBRI_GPU=ON` 并构建 `abacus_std_gpu`）：

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DCMAKE_CUDA_ARCHITECTURES=70 \
  -DENABLE_MPI=ON -DENABLE_OPENMP=ON -DENABLE_LCAO=ON -DUSE_CUDA=ON \
  -DENABLE_LIBXC=ON -DENABLE_LIBXC_CUDA=ON -DENABLE_LIBRI=OFF -DENABLE_ELPA=OFF \
  -DENABLE_CUSOLVERMP=ON -DENABLE_CUBLASMP=ON -DBUILD_TESTING=ON
cmake --build build --target abacus_basic_gpu
export ABACUS="$PWD/build/abacus_basic_gpu"
"$ABACUS" --version
```

在 GPU 节点上按每卡 1 个 MPI 进程运行示例（以 `SiC` 为例）：

```sh
cd cases/SiC_4x4x4
cp INPUT.normal16 INPUT
export OMP_NUM_THREADS=8 OMP_PLACES=threads OMP_PROC_BIND=close OMP_DYNAMIC=false
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 BLIS_NUM_THREADS=1
"$ABACUS" --check-input
mpirun -np 4 --map-by ppr:4:node:pe=4 --bind-to core "$ABACUS" > stdout.txt
```

建议将算例目录复制到同级深度后分别运行不同变体，以保持 `OUT.ABACUS` 互不覆盖。
