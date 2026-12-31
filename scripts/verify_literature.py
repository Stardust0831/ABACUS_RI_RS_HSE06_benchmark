#!/usr/bin/env python3
"""Recompute the literature tables from the published excerpts (Python 3.9+, NumPy)."""
import csv
import os
import re
import subprocess
import sys

import numpy as np

from gan_jt import PREFIX as JT_PREFIX, jt_series
from literature import IMAGES, Run, four_points
from tuned_hse import PROBES, SERIES, probes, tuned_runs, tuned_series
from verify_logs import ROOT, LITERATURE, ASSETS, check_assets, require


def rutile(runs):
    bonds = []
    for name, run in runs.items():
        row = run.row
        if row['status'] == 'OOM':
            continue
        n = row['atoms']
        geom = run.geom
        shell = geom.neighbours(0, 'O', 6)
        if n == 6:
            row['u'] = np.mean([abs((geom.frac[i+2, :2]-geom.frac[i//2, :2]+.5) % 1-.5)
                                for i in range(4)])
        else:
            ref = runs['B-douter' if n == 72 else 'C-del'].geom
            reference = ref.neighbours(0, 'O', 6)
            lengths = {i: d for d, i, _ in reference}
            require(set(lengths) == {i for _, i, _ in shell}, f'{name}: Ti coordination')
            equatorial = {i for _, i, _ in reference[:4]}
            shell.sort(key=lambda x: (x[1] not in equatorial, x[1]))
        distances = np.array([x[0] for x in shell])
        row.update(eq_A=distances[:4].mean(), ax_A=distances[4:].mean())
        if row['nspin'] == 2:
            row.update(Ti1_muB=run.mag[0, 0], max_other_Ti_abs_muB=max(abs(run.mag[1:n//3, 0])))
        for j, (d, i, _) in enumerate(shell):
            record = dict(case=name, Ti=1, O_global=i+1, site='eq' if j < 4 else 'ax', d_A=d)
            if n > 6:
                record.update(delta_A=d-lengths[i], delta_percent=100*(d/lengths[i]-1))
            bonds.append(record)
    yield 'bonds', bonds
    pairs = [('B-pbe', 'B-pbed'), ('B-pbe', 'B-pbeu'), ('B-outer', 'B-douter'), ('C-outer', 'C-del'),
             ('B-n1', 'B-n0'), ('C-n1', 'C-n0'), ('B-lp', 'B-ld16'), ('B-outer', 'B-lp'), ('B-douter', 'B-ld16')]
    differences = []
    for x, y in pairs:
        a, b = runs[x], runs[y]
        require(a.row['nelec'] == b.row['nelec'] and a.row['mesh'] == b.row['mesh'], x)
        diff = dict(case_a=x, case_b=y, Ea_minus_Eb_eV=a.energy-b.energy)
        if a.row['method'] != b.row['method']:
            a.same_geometry(b)
            if a.forces and b.forces:
                df = a.forces[-1]-b.forces[-1]
                diff.update(max_abs_comp_eV_A=np.abs(df).max(), max_norm_eV_A=max(np.linalg.norm(df, axis=1)),
                            rms_comp_eV_A=np.sqrt(np.mean(df**2)))
        differences.append(diff)
    yield 'differences', differences
    polarons = []
    for x, y in [pairs[i] for i in (1, 2, 3, 6)]:
        run, ref = runs[x], runs[y]
        row = run.row
        st = run.energy-ref.energy
        data = dict(pol_case=x, reference=y, method=row['method'], atoms=row['atoms'],
                    status=row['status'], steps=row['ionic_steps'], Fmax_eV_A=row.get('Fmax_component_eV_A'),
                    Ti1_muB=row['Ti1_muB'], Ti_other_max_muB=row['max_other_Ti_abs_muB'], delta_E_ST_eV=st)
        if row['method'] != 'pbe':
            data['depth_eV'] = min(row['empty_up_eV'], row['empty_down_eV'])-row['extra_up_eV']
        if row['method'] == 'rirs':
            pol, perfect = runs[x[0]+'-n1'], runs[x[0]+'-n0']
            pol.same_geometry(run)
            perfect.same_geometry(ref)
            strain = pol.energy-perfect.energy
            data.update(E_lat_eV=strain, vertical_eV=strain-st)
        for group in ('eq', 'ax'):
            key = group+'_A'
            baseline = runs['B-douter' if x.startswith('B') else 'C-del'].row[key]
            data[key] = row[key]
            data[group+'_delta_percent'] = 100*(row[key]/baseline-1)
        polarons.append(data)
    yield 'polaron', polarons
    yield 'steps', [step for run in runs.values() for step in run.steps]


def defects(runs, prefix, methods):
    """Four points on two charge surfaces. Keep the supplementary GaN cell distinct."""
    energies, sites = [], []
    for method in methods:
        key = prefix+'_'+method+'_'
        minus = runs[key+'minus']
        neutral = runs[key+('zero_outer' if method == 'hse' else 'zero')]
        mm, mz, zm = [runs[key+s] for s in ('minus_at_minus', 'minus_at_zero', 'zero_at_minus')]
        zz = neutral if method == 'hse' else runs[key+'zero_at_zero']
        energies.append(four_points(method, minus, neutral, mm, mz, zm, zz))
    for name, run in runs.items():
        geom = run.geom
        row = run.row
        if row['calculation'] == 'cell-relax':
            x, _, z = geom.cell
            row['beta_deg'] = np.degrees(np.arccos(x@z/row['a_A']/row['c_A']))
            row['volume_A3'] = np.linalg.det(geom.cell)
            continue
        labels = (run.path/'sites.txt').read_text().splitlines()[1:]
        require(len(labels) == len(geom.species), name)
        target, count = ('O', 6) if prefix == 'go' else ('Ga', 4)
        shell = geom.neighbours(-1, target, count)
        if row['nspin'] == 2:
            i = max((j for j, el in enumerate(geom.species) if el in ('O', 'C')), key=lambda j: abs(run.mag[j, 0]))
            row.update(max_site=i+1, max_spin_muB=run.mag[i, 0], p_on_max_site_muB=run.mag[i, 1])
        lengths = [x[0] for x in shell]
        row.update(bond_min_A=min(lengths), bond_max_A=max(lengths), bond_spread_A=np.ptp(lengths))
        for i, label in enumerate(labels):
            atom, site, seed = label.split()
            delta = geom.frac[i]-geom.frac[-1]
            length = min(np.linalg.norm((delta+IMAGES) @ geom.cell, axis=1))
            spin, p = run.mag[i] if row['nspin'] == 2 else (None, None)
            sites.append(dict(case=name, index=i+1, atom=atom, site=site, seeded_bond=seed,
                              first_shell=int(i in {v[1] for v in shell}), distance_A=length,
                              spin_muB=spin, p_spin_muB=p))
    yield 'relaxation', energies
    yield 'bonds_mag', sites
    yield 'trajectory', [step for run in runs.values() for step in run.steps]


def gan(runs):
    energies, bonds = [], []
    for method in ('pbe', 'scan', 'rirs'):
        neutral, minus, mz, zm = [runs[s+'-'+method] for s in ('C0', 'Cm', 'CmonC0', 'C0onCm')]
        energy = four_points(method, minus, neutral, minus, mz, zm, neutral)
        energies.append(energy)
        for run, key in [(neutral, 'rel_zero_eV'), (minus, 'rel_minus_eV')]:
            run.row.update(dQ_amu05_A=energy['dQ_remove_COM'], Erel_eV=energy[key])
        z, m = [{i: (d, v) for d, i, v in r.geom.neighbours(-1, 'Ga', 4)} for r in (neutral, minus)]
        require(z.keys() == m.keys(), method)
        for i in sorted(z):
            bonds.append(dict(method=method, ga_index=i+1, orientation='axial' if abs(m[i][1][2]) > 1 else 'basal',
                              neutral_A=z[i][0], negative_A=m[i][0], diff_A=z[i][0]-m[i][0]))
    for name, run in runs.items():
        if run.row['atoms'] != 96 or run.row['status'] == 'OOM':
            continue
        run.row['C_muB'] = run.mag[-1, 0] if run.row['nspin'] == 2 else 0.
        for j, (d, _, _) in enumerate(run.geom.neighbours(-1, 'Ga', 4), 1):
            run.row[f'd_{j}_A'] = d
        if name.endswith('-scfonly'):
            ref = runs[name[:2]+'-libri-scfonly']
            run.same_geometry(ref)
            run.same_geometry(runs[name[:2]+'-rirs'])
            run.row.update(dE_meV_atom=1000*(run.energy-ref.energy)/96,
                           dgap_meV=1000*(run.row['gap_eV']-ref.row['gap_eV']))
    yield 'relaxation', energies
    yield 'gan_bonds', bonds


def oxides(runs, system):
    for name, run in runs.items():
        row = run.row
        if row['status'] == 'OOM':
            continue
        geom = run.geom
        if system == 'BaBiO3':
            bonds = [[d for d, _, _ in geom.neighbours(i, 'O', 6)]
                     for i, element in enumerate(geom.species) if element == 'Bi']
            short, long = sorted(np.mean(bonds, axis=1))
            row.update(short_A=short, long_A=long, b_A=(long-short)/2)
            for i, group in enumerate(bonds, 1):
                row.update({f'Bi{i}_O{j}_A': d for j, d in enumerate(group, 1)})
            continue
        bonds = [[d for d, _, _ in geom.neighbours(i, 'V', 2)]
                 for i, element in enumerate(geom.species) if element == 'V']
        short, long = np.mean(bonds, axis=0)
        row.update(short_A=short, long_A=long, split_A=long-short)
        if row['nspin'] == 2:
            row['V_mean_abs_muB'] = np.mean(np.abs(run.mag[:4, 0]))
        if name.startswith('M1') and 'initial' not in name:
            ref = {'pbe': 'R-pbe', 'rirs': 'R-rirs-energy', 'libri': 'R-libri-extended'}[row['method']]
            if name.endswith('-dense'):
                ref += '-dense'
            row.update(R_reference=ref, dE_meV_per_VO2=1000*(run.energy/4-runs[ref].energy/2))


def tables():
    inventory = {'TiO2': (17, 2), 'Ga2O3': (20, 0), 'GaN': (38, 2), 'BaBiO3': (3, 0), 'VO2': (14, 1)}
    require({p.name for p in LITERATURE.iterdir() if p.is_dir()} == set(inventory), 'System inventory')
    for system, (count, oom) in inventory.items():
        folder = LITERATURE/system
        paths = {p.name: p for p in sorted(folder.iterdir()) if p.is_dir()}
        if system == 'GaN':
            for name in PROBES:
                paths.pop(name)
            yield folder/'probe.csv', probes(folder)
            jt = {k.removeprefix(JT_PREFIX): paths.pop(k) for k in list(paths) if k.startswith(JT_PREFIX)}
        if system in SERIES:
            prefix, alpha, ref = SERIES[system]
            tuned = {k.removeprefix(prefix): paths.pop(k) for k in list(paths) if k.startswith(prefix)}
            require(len(tuned) == (7 if system == 'Ga2O3' else 8), prefix)
        runs = {k: Run(p) for k, p in paths.items()}
        require(len(runs) == count and sum(r.row['status'] == 'OOM' for r in runs.values()) == oom, system)
        if system in SERIES:
            tuned = tuned_runs(tuned, alpha)
            for name, rows in tuned_series(tuned, [runs[k] for k in ref], alpha):
                yield folder/f'hse{alpha[-2:]}_{name}.csv', rows
        if system == 'TiO2':
            for name, rows in rutile(runs):
                yield folder/(name+'.csv'), rows
        elif system == 'Ga2O3':
            for name, rows in defects(runs, 'go', ('pbe', 'scan', 'hse')):
                yield folder/(name+'.csv'), rows
        elif system == 'GaN':
            for name, rows in jt_series(jt, tuned, alpha):
                yield folder/f'hse31_jt_{name}.csv', rows
            control = {n: runs.pop(n) for n in list(runs) if n.startswith('gan_')}
            for name, rows in defects(control, 'gan', ('pbe',)):
                yield folder/('control_'+name+'.csv'), rows
            yield folder/'control_summary.csv', [r.row for r in control.values()]
            for name, rows in gan(runs):
                yield folder/(name+'.csv'), rows
        else:
            oxides(runs, system)
        summary = {'GaN': 'gan_cn', 'BaBiO3': 'babio3', 'VO2': 'vo2'}.get(system, 'summary')
        yield folder/(summary+'.csv'), [r.row for r in runs.values()]


def literal(value):
    if value is None:
        return ''
    if isinstance(value, (float, np.floating)):
        require(np.isfinite(value), 'Non-finite measurement')
        return f'{value:.8f}' if abs(value) >= 5e-9 else '0.00000000'
    return str(value)


def verify(path, data):
    columns = list(dict.fromkeys(key for row in data for key in row))
    with path.open(newline='') as stream:
        header, *rows = csv.reader(stream, strict=True)
    require(header == columns and len(rows) == len(data) > 0, f'{path}: table dimensions or header')
    for i, (row, expected) in enumerate(zip(rows, data), 2):
        require(len(row) == len(columns), f'{path}:{i} column count')
        for key, cell in zip(columns, row):
            value = literal(expected.get(key))
            require(cell == value, f'{path}:{i} {key} = {cell}, expected {value}')
    print(f'PASS  {str(path.relative_to(LITERATURE)):<32} {len(rows):>5} rows')
    return len(rows)*len(header)


def public_files():
    if (ROOT/'.git').exists():
        try:
            names = subprocess.check_output(
                ['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard'], cwd=ROOT)
            return {ROOT/os.fsdecode(name) for name in names.split(b'\0') if name}
        except FileNotFoundError:
            pass
    # Also support a downloaded source archive without Git.
    return {p for p in ROOT.rglob('*') if p.is_file() and
            not {'.git', '__pycache__'}.intersection(p.relative_to(ROOT).parts)}


def check_public_files():
    private = re.compile(
        rb'/(?:home|org|opt|scratch|var/tmp|tmp|root|mnt|data)/|'
        rb'\b(?:job[_-]?id|slurm\w*|sbatch|srun)\s*[:= ]+\S+|'
        rb'(?:\d+v\d+n\d+|[a-z0-9]+-ops\d+|\w+user\d+|org-open-[a-z]+|[a-z]+-sai\.ai)|'
        rb'gpu-[a-f\d]{8}-|(?:\d{1,3}\.){3}\d{1,3}\b|[\w.+-]+@[\w.-]+\.\w+|'
        rb'\b(?:[a-f\d]{1,4}:){5,7}[a-f\d]{1,4}\b', re.I)
    # Benchmark logs also contain seven-digit plane-wave and grid counts.
    strict = re.compile(
        r'\b(?:job[_-]?id|slurm\w*|sbatch|srun|[\w.-]+\.(?:sbatch|sh))\b|'
        r'(?<![\w.])\d{7,9}(?![\w.])', re.I)
    files = public_files()
    for path in files:
        require(not path.is_symlink(), path)
        data = os.fsencode(path.relative_to(ROOT))+b'\n'+path.read_bytes()
        require(not private.search(data), f'Private identifier in {path}')
        if LITERATURE in path.parents or ASSETS in path.parents or path == ROOT/'README.md':
            require(not strict.search(data.decode()), f'Private identifier in {path}')
        if path.suffix == '.md':
            for link in re.findall(r'\]\((?!https?://)([^)#]+)', data.decode()):
                require((path.parent/link).exists(), f'{path}: broken link {link}')
    print(f'PASS  Privacy scan of {len(files)} files, 0 matches')


def main():
    check_assets()
    checked = set()
    cells = 0
    for path, rows in tables():
        cells += verify(path, rows)
        checked.add(path)
    require(checked == set(LITERATURE.rglob('*.csv')), 'Unexpected or missing literature table')
    print(f'PASS  {cells} cells in {len(checked)} tables match the archived evidence.')
    check_public_files()


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, IndexError, AttributeError, OSError, csv.Error) as error:
        sys.exit(f'FAIL  {error}')
