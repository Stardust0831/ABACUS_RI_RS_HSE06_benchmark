"""Checks specific to the complementary short-range HSE parameter series."""
import json
import re

import numpy as np

from literature import Run, four_points, structure
from verify_logs import options, require

PROBES = ('probe25', 'probe31', 'probe32', 'paired31', 'paired32')
SERIES = {
    'Ga2O3': ('go_hse32_', '0.32', ('go_hse_bulk', 'go_hse_minus', 'go_hse_zero_outer')),
    'GaN': ('gan_hse31_', '0.31', ('GaN-rirs', 'Cm-rirs', 'C0-rirs')),
}


def check_input(path, inp, meta, alpha, paired=True):
    require(meta['revision'] == '60f42c7550ee6189edb8594a724669c902c6a572' and
            meta['state'] == 'COMPLETED' and meta['exit_code'] == 0, path)
    require(inp['exx_erfc_alpha'] == alpha and inp['exx_erfc_omega'] == '0.11' and
            inp.get('xc_exch_ext') == (f'428 {alpha} 0.11 0.11' if paired else None) and
            inp['dft_functional'] == 'hse' and inp['exx_method'] == 'rirs' and
            inp['exx_rirs_alpha'] == '16' and inp['exx_rirs_precision'] == 'normal', path)
    # INPUT.info records the parameters resolved by ABACUS, including output strides.
    resolved = options(path/'INPUT.info')
    require(resolved.keys() == inp.keys() - {'suffix', 'orbital_dir', 'pseudo_dir'}, path)
    for key, value in resolved.items():
        if key in ('out_chg', 'out_stru', 'out_band'):
            value = value.split()[0]
        if key in ('scf_thr', 'mixing_beta', 'mixing_beta_mag', 'exx_mixing_beta'):
            require(float(value) == float(inp[key]), f'{path}: {key}')
        else:
            require(value == inp[key], f'{path}: {key}')


def probes(folder):
    results = []
    for name in PROBES:
        path = folder/name
        inp = options(path/'INPUT')
        meta = json.loads((path/'run.json').read_text())
        paired = name.startswith('paired')
        check_input(path, inp, meta, '0.'+name[-2:], paired)
        alpha = float(inp['exx_erfc_alpha'])
        require(inp['calculation'] == 'scf' and inp['exx_separate_loop'] == '1' and
                (inp['exx_hybrid_step'] == '1') == paired and
                (path/'KPT').read_text().split() == 'K_POINTS 0 Gamma 1 1 1 0 0 0'.split() and
                (path/'STRU').read_bytes() == (folder/'gan_hse31_bulk/STRU').read_bytes(), path)
        lines = (path/'xc_probe.log').read_text().splitlines()
        require(lines and (not paired or len(lines) % 2 == 0), path)
        for i, line in enumerate(lines):
            beta = inp['exx_erfc_alpha'] if paired and i % 2 else '0.25'
            require(line.split() == (f'HSE06 params {beta} 0.11 0.11 cam_w_lr_sr 0.11 0 {beta} '
                                     f'id_524 1 id_524 -{beta} id_130 1').split(), path)
        cam = float(lines[-1].split()[8])
        log = (path/'running_scf.log').read_text()
        pre_xc, xc = re.findall(r'E_xc\s+\S+\s+(\S+)', log)
        pre_exx, exx = re.findall(r'E_exx\s+\S+\s+(\S+)', log)
        require('TOTAL ATOM NUMBER = 4' in log and float(pre_exx) == 0 and float(exx) < 0, path)
        scaled = float(exx)/alpha
        if results:
            require(pre_xc == results[0]['pre_XC_eV'] and
                    abs(scaled-results[0]['EXX_div_alpha_eV']) < 1e-7, path)
        else:
            reference = float(exx)
        results.append(dict(case=name, alpha_RIRS=alpha, xc_exch_ext=inp.get('xc_exch_ext'),
                            setter_calls=len(lines), cam_beta=cam, omega_bohr_inv=float(lines[-1].split()[6]),
                            SR_semilocal=1-cam, SR_total=alpha+1-cam, pre_XC_eV=pre_xc,
                            first_HSE_XC_eV=xc, first_HSE_EXX_eV=exx, EXX_div_alpha_eV=scaled,
                            initial_ratio=float(exx)/reference, role='one outer step' if paired else 'control'))
    return results


def production(run, alpha):
    path, inp, meta = run.path, run.inp, run.meta
    log, row = run.log, run.row
    check_input(path, inp, meta, alpha)
    mesh = row['mesh'].replace('x', ' ')
    require((path/'KPT').read_text().split() == f'K_POINTS 0 Gamma {mesh} 0 0 0'.split(), path)
    opt = row['calculation'] != 'scf'
    outer = inp['exx_separate_loop'] == '1'
    peaks, sweep = meta['gpu_peaks_MiB'], meta['peak_sweep_MiB']
    require(len(sweep) == len(peaks) == meta['reserved_gpus'] and
            all(0 < m <= p for m, p in zip(sweep, peaks)), path)
    blocks = log.split('#SCF IS CONVERGED#')
    require(len(blocks)-1 == len(run.steps) == max(row['ionic_steps'], 1), path)
    require(float(inp['scf_thr']) == (1e-7 if row['calculation'] == 'relax' else 1e-8), path)
    if opt:
        stops = meta['step_end_s']
        require(len(stops) == len(run.steps) and stops[-1] == row['wall_s'] and
                re.findall(r'Ionic_Step:\s*(\d+)', log) == [str(s['step']) for s in run.steps], path)
    for i, step in enumerate(run.steps):
        exchange = [float(v) for v in re.findall(r'E_exx\s+\S+\s+(\S+)', blocks[i])]
        require(len(exchange) >= 2 and exchange[0] == 0 and max(exchange[1:]) < 0, path)
        step['nonzero_EXX_records'] = len(exchange)-1
        if opt:
            step['elapsed_s'] = stops[i]-(stops[i-1] if i else 0)
            require(step['elapsed_s'] > 0, path)
            step['printed_total_eV'] = re.search(r'#TOTAL ENERGY#\s+(\S+)', blocks[i+1])[1]
            step['largest_force_eV_A'] = re.search(r'Largest force is (\S+)', blocks[i+1])[1]
        if row['calculation'] == 'cell-relax':
            stress = float(re.search(r'Largest stress is (\S+)', blocks[i+1])[1])
            tensor = blocks[i+1].split('#TOTAL-STRESS (kbar)#')[1].splitlines()[4:7]
            require(abs(np.abs(np.array([s.split() for s in tensor], float)).max()-stress) < 5.1e-7, path)
            step['stress_kbar'] = stress
    updates = max(s['nonzero_EXX_records'] for s in run.steps)
    if outer:
        require(updates < int(inp['exx_hybrid_step']), f'{path}: outer loop limit')
        row['max_outer_cycles'] = updates
    if row['calculation'] == 'cell-relax':
        require(row['stress_kbar'] <= float(inp['stress_thr']), path)
        x, _, z = run.geom.cell
        row.update(beta_deg=np.degrees(np.arccos(x@z/row['a_A']/row['c_A'])),
                   volume_A3=abs(np.linalg.det(run.geom.cell)))
    if row['nspin'] == 2:
        require(inp['nupdown'] == '1' and abs(row['sum_muB']-1) < .01, path)
        peak = np.argmax(abs(run.mag[:, 0]))
        row.update(peak_atom=peak+1, peak_spin_muB=run.mag[peak, 0], central_muB=run.mag[-1, 0])
    row.update(alpha=alpha, xc_exch_ext=inp['xc_exch_ext'], separate_loop=int(outer),
               converged_SCFs=len(run.steps), max_nonzero_EXX_records=updates,
               peak_sweep_MiB=sum(sweep), sum_per_gpu_peaks_MiB=sum(peaks), peaks_MiB=' '.join(map(str, peaks)))


def check_geometry(runs, baseline, oxide):
    bulk, minus, neutral = (runs[k] for k in ('bulk', 'minus', 'zero'))
    nat, ne, mesh = (120, 1054, '1x4x2') if oxide else (96, 864, '4x4x3')
    transform = np.diag([1, 3, 2]) if oxide else np.array([[3, 0, 0], [2, 4, 0], [0, 0, 2]])
    cell = transform @ bulk.geom.cell
    require(bulk.row['calculation'] == 'cell-relax' and bulk.row['mesh'] == mesh and
            bulk.row['atoms'] == (20 if oxide else 4), bulk.path)
    for key, run in runs.items():
        if key == 'bulk':
            continue
        spin = 1 if key.startswith('minus') else 2
        require(run.row['atoms'] == nat and run.row['nspin'] == spin and
                run.row['nelec'] == ne+1-spin and run.row['mesh'] == '1x1x1' and
                np.allclose(run.start.cell, cell, rtol=0, atol=1e-9) and
                np.allclose(run.geom.cell, cell, rtol=0, atol=1e-9), run.path)
        require(run.inp['calculation'] == ('scf' if '_at_' in key else 'relax'), run.path)
        coords = [s.split() for s in (run.path/'STRU').read_text().splitlines() if ' m ' in s]
        seeds = [(i+1, float(s[s.index('mag')+1])) for i, s in enumerate(coords) if 'mag' in s]
        require(len(coords) == nat and seeds == ([(86 if oxide else 96, 1.)] if spin == 2 else []), run.path)
        if '_at_' in key:
            seed = runs[key.split('_at_')[1]]
            require(run.geom.displacement(seed.geom)[0] < 1e-8, run.path)
    for key in ('minus', 'zero'):
        left, right = (runs[key+'_at_'+k].path for k in ('minus', 'zero'))
        for f in ('INPUT', 'KPT'):
            require((left/f).read_bytes() == (right/f).read_bytes(), f'{left}: {f}')
    for run, ref in zip((bulk, minus, neutral), baseline):
        rescaled = ref._replace(cell=run.start.cell)
        require(run.start.displacement(rescaled)[0] < 1e-7, run.path)
    if not oxide:
        basal = runs['basal']
        shifts, _ = basal.start.displacements(minus.start)
        direction, = [v for _, i, v in minus.start.neighbours(-1, 'Ga', 4) if i == 11]
        shifts[11] -= .15*direction/np.linalg.norm(direction)
        require(abs(shifts).max() < 1e-8 and neutral.energy < basal.energy, basal.path)


def gan_host(bulk):
    # Match Ga-N vectors on the same N sublattice as the substitutional C.
    n = max((i for i, s in enumerate(bulk.species) if s == 'N'), key=lambda i: bulk.frac[i, 2])
    return bulk.neighbours(n, 'Ga', 4)


def bonds(branch, bulk, minus, neutral, mag, oxide):
    symbol, count = ('O', 6) if oxide else ('Ga', 4)
    before, after = [{i: (d, v) for d, i, v in geom.neighbours(-1, symbol, count)}
                     for geom in (minus, neutral)]
    require(before.keys() == after.keys(), f'{branch}: neighbour identities')
    peak = np.argmax(abs(mag))
    if not oxide:
        host = gan_host(bulk)
    for i in sorted(before):
        length, vector = before[i]
        d = after[i][0]
        number = minus.species[:i+1].count(symbol)
        row = dict(branch=branch, index=i+1, site=symbol+str(number),
                   Rminus_A=length, Rzero_A=d, stretch_A=d-length, spin_muB=mag[i],
                   central_muB=mag[-1], peak_atom_index=peak+1, peak_muB=mag[peak])
        if not oxide:
            ref = min(host, key=lambda h: np.linalg.norm(h[2]-vector))[0]
            row.update(orientation='axial' if abs(vector[2]) > 1.4 else 'basal',
                       host_A=ref, percent_vs_host=100*(d/ref-1))
        yield row


def tuned_runs(paths, alpha):
    runs = {k: Run(p, tuned=True) for k, p in paths.items()}
    for run in runs.values():
        production(run, alpha)
    return runs


def displacements(minus, neutral, zz, series=None):
    dr, cm = neutral.geom.displacements(minus.geom)
    rows = []
    for i, (v, atom) in enumerate(zip(dr, neutral.geom.species)):
        row = {} if series is None else dict(series=series)
        # Keep all ten printed coordinate decimals for the multi-branch series.
        x, y, z = v if series is None else (f'{value:.10f}' for value in v)
        row.update(atom_index=i+1, element=atom, m_amu=neutral.geom.mass[i],
                   dx_A=x, dy_A=y, dz_A=z, r_A=np.linalg.norm(v),
                   r_noCOM_A=np.linalg.norm(v-cm), spin_zero_muB=zz.mag[i, 0])
        rows.append(row)
    return rows, cm


def tuned_series(runs, reference, alpha):
    oxide = runs['bulk'].path.parent.name == 'Ga2O3'
    old = [structure(r.path/'STRU_FINAL', angstrom_vectors=True) for r in reference]
    check_geometry(runs, old, oxide)
    bulk, minus, neutral = (runs[k] for k in ('bulk', 'minus', 'zero'))
    mm, mz, zm, zz = (runs[k] for k in ('minus_at_minus', 'minus_at_zero', 'zero_at_minus', 'zero_at_zero'))
    energy = four_points('rirs', minus, neutral, mm, mz, zm, zz)
    motion, cm = displacements(minus, neutral, zz)
    energy.update(alpha=alpha, neutral=neutral.path.name, E_m_z_source=mz.path.name,
                  E_z_m_source=zm.path.name, cm_x_A=cm[0], cm_y_A=cm[1], cm_z_A=cm[2],
                  peak_atom=zz.row['peak_atom'], peak_spin_muB=zz.row['peak_spin_muB'], sum_muB=zz.row['sum_muB'])
    sites = list(bonds('25pct', *old, reference[-1].mag[:, 0], oxide))
    for r in (neutral, runs.get('basal'), zz):
        if r:
            sites.extend(bonds(r.path.name, bulk.geom, minus.geom, r.geom, r.mag[:, 0], oxide))
    yield 'summary', [r.row for r in runs.values()]
    yield 'relaxation', [energy]
    yield 'bonds_mag', sites
    yield 'displacements', motion
    yield 'trajectory', [s for r in runs.values() if r.row['ionic_steps'] for s in r.steps]
