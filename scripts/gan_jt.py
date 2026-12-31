"""GaN C_N, 31% HSE. Compare neutral endpoints only within a cell and k mesh."""
import re
from itertools import product

import numpy as np

from literature import four_points, minimum_images, structure
from tuned_hse import displacements, gan_host, tuned_runs
from verify_logs import require

PREFIX = 'gan_hse31_jt_'
# Relaxation names and the prefixes of the two independent single points at R0.
GROUPS = {
    'A': {'A_zero_2L2S': 'A_from2', 'A_zero_basal1': 'A', 'A_zero_axial1': 'A_axial'},
    'B_222': {'B_222_2L2S': 'B_222_from2', 'B_222_basal1': 'B_222'},
    'B_gamma': {'B_gamma_basal1': 'B_gamma'},
}


def check_run(run, group, spin, calculation):
    row, inp, meta, log = run.row, run.inp, run.meta, run.log
    n = 96 if group == 'A' else 72
    m = 1 if group == 'B_gamma' else 2
    require(row['atoms'] == n and row['mesh'] == 'x'.join([str(m)]*3) and
            row['nelec'] == 9*n+1-spin and row['nspin'] == spin and row['calculation'] == calculation and
            inp['exx_real_number'] == str(int(m == 1)) and inp['symmetry'] == inp['gamma_only'] == '0' and
            inp['kpar'] == inp['bndpar'] == '1' and inp['ecutwfc'] == '100' and
            inp['basis_type'] == 'lcao' and inp['smearing_method'] == 'gaussian' and
            inp['smearing_sigma'] == '0.002' and 'init_chg = atomic' in log, run.path)
    points = log.split('DIRECT_Z  WEIGHT\n')[1].splitlines()[:m**3]
    coords = np.array([line.split()[1:] for line in points], float)
    require(f'nkstot now = {m**3}\n' in log and f'nks={spin*m**3} ' in log and
            set(map(tuple, coords)) == {(*k, 1/m**3) for k in product(np.arange(m)/m, repeat=3)}, run.path)
    atoms = [l.split()[3:] for l in (run.path/'STRU').read_text().splitlines() if ' m ' in l]
    free = ['m', '1', '1', '1']
    require(atoms == [free]*(n-1) + [free + (['mag', '1.0'] if spin == 2 else [])], run.path)
    if calculation == 'relax':
        final = (run.path/'STRU_FINAL').read_text()
        energy = re.search(r'\(FINAL\), Energy: (\S+)', final)[1]
        require(abs(float(energy)-float(run.energy)) < 5.1e-9 and inp['force_thr_ev'] == '0.015' and
                np.allclose(run.start.cell, run.geom.cell, atol=1e-9, rtol=0), run.path)
        row['relax_method'] = inp['relax_method']
        row['largest_force_eV_A'] = run.steps[-1]['largest_force_eV_A']
    outer = group == 'B_gamma' and spin == 2 and calculation == 'scf'
    require(meta['wall_s'] <= meta['allocation_s'] and meta['reserved_gpus'] == 8 and
            row['separate_loop'] == outer and meta['threads'] == (4 if outer else 1), run.path)
    row.update(allocation_s=meta['allocation_s'], allocated_gpu_s=meta['reserved_gpus']*meta['allocation_s'])

    # Keep the printed scientific notation. Rounding DRHO to eight decimals loses the threshold test.
    for step, block in zip(run.steps, log.split('#SCF IS CONVERGED#')):
        cycles = re.findall(r'^ +CU(\d+) +(.+)$', block, re.M)
        drho = [s.split()[-2] for _, s in cycles]
        require(len(cycles) == step['nonzero_EXX_records']+1 and
                all(0 <= float(x) <= float(inp['scf_thr']) for x in drho), run.path)
        step.update(n_diags=sum(int(n) for n, _ in cycles), DRHO=drho[-1])
    if row['separate_loop']:
        require(inp['exx_mixing_beta'] == '0.65' and inp['exx_hybrid_step'] == '2500' and
                int(cycles[-1][0]) == 1, run.path)
    else:
        require(row['max_nonzero_EXX_records'] == 1, run.path)
    row.update(n_diags=sum(s['n_diags'] for s in run.steps), final_DRHO=run.steps[-1]['DRHO'])


def check_hexagon(geom):
    """Test the periodic threefold rotation about C before the initial distortion."""
    a, c = 3*3.17536, 2*5.17676
    cell = np.array([[a, 0, 0], [-a/2, a*np.sqrt(3)/2, 0], [0, 0, c]])
    require(np.allclose(geom.cell, cell, atol=1e-10, rtol=0), 'Hexagonal cell')
    rotation = np.array([[-.5, np.sqrt(3)/2, 0], [-np.sqrt(3)/2, -.5, 0], [0, 0, 1]])
    pos = geom.frac-geom.frac[-1]
    delta = (pos @ cell @ rotation @ np.linalg.inv(cell))[:, None, :] - pos
    distance = np.linalg.norm((delta-np.rint(delta)) @ cell, axis=2)
    order = distance.argmin(axis=1)
    basal = [18, 30, 34]
    require(distance.min(axis=1).max() < 1e-10 and len(set(order)) == len(order) and
            [geom.species[i] for i in order] == geom.species and set(order[basal]) == set(basal) and
            all(order[basal] != basal), 'C3 symmetry of unstrained parent')


def check_seed(geom, parent, sites=(), distance=0.):
    dr, _ = geom.displacements(parent)
    vectors = {i+1: v/d for d, i, v in parent.neighbours(-1, 'Ga', 4)}
    for site in sites:
        dr[site-1] -= distance*vectors[site]
    require(abs(dr).max() < 1e-9, f'Initial displacements on Ga sites {sites}')


def bond_rows(run, host):
    shell = run.geom.neighbours(-1, 'Ga', 4)
    matched = set()
    for d, i, v in sorted(shell, key=lambda pair: (abs(pair[2][2]) > 1, pair[1])):
        j = min(range(4), key=lambda k: np.linalg.norm(host[k][2]-v))
        matched.add(j)
        ref = host[j][0]
        yield dict(case=run.path.name, site=f'Ga{i+1}', orientation='axial' if abs(v[2]) > 1 else 'basal',
                   host_A=ref, bond_A=d, percent_vs_host=100*(d/ref-1),
                   Ga_muB=run.mag[i, 0] if run.row['nspin'] == 2 else 0.,
                   C_muB=run.row.get('central_muB', 0.), sum_muB=run.row.get('sum_muB', 0.))
    require(len(matched) == 4, f'{run.path}: host directions')


def trace(log, steps, start, end, spin):
    """Reconstruct the same four bonds at every step, including the pre-restart segment."""
    ids = sorted(i for _, i, _ in start.neighbours(-1, 'Ga', 4)) + [len(start.species)-1]
    require(set(ids[:-1]) == {i for _, i, _ in end.neighbours(-1, 'Ga', 4)}, 'Ga neighbours changed')
    frames = log.split('# Cartesian coordinates (Angstrom), global atom indices\n')[1:]
    require(len(frames) == len(steps), 'Missing ionic coordinates')
    cell = start.cell
    inv = np.linalg.inv(cell)
    for step, frame in zip(steps, frames):
        lines = [line.split() for line in frame.splitlines()[:5]]
        require([(int(l[0])-1, l[1]) for l in lines] == [(i, start.species[i]) for i in ids], step)
        frac = np.array([l[2:] for l in lines], float) @ inv
        if step is steps[0] or step is steps[-1]:
            diff = frac - (start if step is steps[0] else end).frac[ids]
            require(abs((diff-np.rint(diff)) @ cell).max() < 1e-8, step)
        moment = re.search(rf'total magnetism on atom\s+{ids[-1]+1}\s+(\S+)', frame)
        step['C_muB'] = float(moment[1]) if spin == 2 else 0.
        for i, v in zip(ids[:-1], minimum_images(frac[:-1]-frac[-1], cell)):
            step[f'Ga{i+1}_A'] = np.linalg.norm(v)


def cg_history(run, parent):
    path = run.path
    seed, now = [structure(path/f, angstrom_vectors=True) for f in ('STRU_SEED', 'STRU_NOW')]
    check_seed(seed, parent, (31, 35), .10)
    check_seed(run.start, now)
    log = (path/'cg.log').read_text()
    steps = []
    elapsed = 0.
    for block in log.split(' Ionic_Step:')[1:]:
        t = float(re.search(r'End time \(s\) (\S+)', block)[1])
        require(int(block.split()[0]) == len(steps)+1 and t > elapsed, path)
        steps.append(dict(case=path.name, step=len(steps)+1,
                          printed_total_eV=re.search(r'#TOTAL ENERGY#\s+(\S+)', block)[1],
                          largest_force_eV_A=re.search(r'Largest force is (\S+)', block)[1], elapsed_s=t-elapsed))
        elapsed = t
    count, energy = re.search(r'Ionic_Step (\d+), Energy: (\S+)', (path/'STRU_NOW').read_text()).groups()
    require(int(count) == len(steps) == 53 and run.inp['relax_method'] == 'bfgs' and
            float(steps[-1]['largest_force_eV_A']) > float(run.inp['force_thr_ev']) and
            abs(float(steps[-1]['printed_total_eV'])-float(energy)) < 1e-6, path)
    trace(log, steps, seed, now, 2)
    return steps


def compare(group, endpoints, runs):
    minus = runs[group+'_minus']
    mm = runs[group+'_minus_at_minus']
    zm = None if group == 'B_gamma' else runs[group+'_zero_at_minus']
    lowest = min(endpoints, key=lambda k: runs[endpoints[k]+'_zero_at_zero'].energy)
    ref, ref_zz = runs[lowest], runs[endpoints[lowest]+'_zero_at_zero']
    energies, branches, motions = [], [], []
    for name, series in endpoints.items():
        neutral = runs[name]
        mz, zz = runs[series+'_minus_at_zero'], runs[series+'_zero_at_zero']
        energy = four_points('rirs', minus, neutral, mm, mz, zm, zz)
        for left, right in ((mm, mz), (zm, zz)):
            if left:
                require(left.inp == right.inp, right.path)
        motion, cm = displacements(minus, neutral, zz, series)
        energies.append(dict(series=series, negative=minus.path.name, neutral=neutral.path.name,
                             atoms=neutral.row['atoms'], mesh=neutral.row['mesh'], **energy,
                             E_m_z_source=mz.path.name, E_z_m_source=zm.path.name if zm else None,
                             status='complete' if zm else 'E0(R-) cancelled above SCF threshold',
                             cm_x_A=cm[0], cm_y_A=cm[1], cm_z_A=cm[2], C_muB=zz.row['central_muB']))
        motions.extend(motion)
        dr, shift = neutral.geom.displacements(ref.geom)
        d, i, v = neutral.geom.neighbours(-1, 'Ga', 4)[-1]
        branches.append(dict(case=neutral.path.name, reference=ref.path.name, long_bond=f'Ga{i+1}',
                             orientation='axial' if abs(v[2]) > 1 else 'basal', length_A=d,
                             E_scf_eV=zz.energy, dE_scf_meV=f'{1000*(zz.energy-ref_zz.energy):.8f}',
                             E_relax_eV=neutral.energy, dE_relax_meV=f'{1000*(neutral.energy-ref.energy):.8f}',
                             max_same_site_dr_noCOM_A=np.linalg.norm(dr-shift, axis=1).max(),
                             dQ_same_site_noCOM_sqrtamu_A=neutral.geom.displacement(ref.geom)[1],
                             C_muB=zz.row['central_muB'], largest_force_eV_A=neutral.row['largest_force_eV_A']))
    return energies, branches, motions


def jt_series(paths, reference, alpha):
    runs = tuned_runs(paths, alpha)
    require(len(runs) == 26, 'GaN JT inventory')
    parent = runs['B_222_minus'].start
    check_hexagon(parent)
    check_seed(runs['B_gamma_minus'].start, parent)
    check_seed(runs['A_minus'].start, reference['minus'].geom)
    check_seed(runs['A_zero_2L2S'].start, reference['zero'].geom)
    check_seed(runs['A_zero_basal1'].start, runs['A_minus'].start, (12,), .18)
    check_seed(runs['A_zero_axial1'].start, runs['A_minus'].start, (45,), .18)
    for group in ('B_222', 'B_gamma'):
        check_seed(runs[group+'_basal1'].start, parent, (19,), .18)
    cg = cg_history(runs['B_222_2L2S'], parent)

    energies, branches, motions, bonds, moments = [], [], [], [], []
    for group, endpoints in GROUPS.items():
        host = gan_host(reference['bulk'].geom) if group == 'A' else parent.neighbours(-1, 'Ga', 4)
        for name, run in runs.items():
            if not name.startswith(group+'_'):
                continue
            spin = 1 if name.partition('_at_')[0].endswith('_minus') else 2
            check_run(run, group, spin, 'scf' if '_at_' in name else 'relax')
            if run.row['ionic_steps']:
                trace(run.log, run.steps, run.start, run.geom, spin)
                require(run.steps[-1]['C_muB'] == run.row.get('central_muB', 0.), run.path)
            bonds.extend(bond_rows(run, host))
            moments.extend(dict(case=run.path.name, atom_index=i+1, element=atom,
                                spin_muB=run.mag[i, 0] if spin == 2 else 0.)
                           for i, atom in enumerate(run.geom.species))
        rows, comparisons, vectors = compare(group, endpoints, runs)
        energies.extend(rows)
        branches.extend(comparisons)
        motions.extend(vectors)
    yield 'summary', [run.row for run in runs.values()]
    yield 'relaxation', energies
    yield 'branches', branches
    yield 'bonds_mag', bonds
    yield 'mulliken', moments
    yield 'displacements', motions
    yield 'trajectory', [s for run in runs.values() if run.row['ionic_steps'] for s in run.steps]
    yield 'trajectory_cg', cg
