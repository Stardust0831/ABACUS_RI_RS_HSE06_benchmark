#!/usr/bin/env python3
"""Audit all published CSV cells from the run directories. Python 3.9+, no packages."""
import csv
import hashlib
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

from benchmark import benchmark_rows, check_readme, timing

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / 'references'
OUT = ROOT / 'outputs'
ASSETS = ROOT / 'pseudopotentials_orbitals'
LITERATURE = ROOT / 'literature_reproductions'
BTO = 'BTO135_Gamma'
O2 = 'O2_triplet_nspin2'
FE = 'bcc_Fe_6x6x6_nspin2'
SLAB = 'MgO96_Ag8_slab'
SIC = 'SiC_4x4x4'
REVISION = 'd6beba26b'
HISTORICAL = 'normal16_22ffed3f3'
QUADS = {'SiC': SIC, 'AlAs': 'AlAs_4x4x4', 'AlP': 'AlP_4x4x4', 'H2O': 'H2O_Gamma',
         'Si8': 'Si8_8x8x8', 'BTO': 'BTO5_3x3x3', 'Ag': 'Ag32_Gamma'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def rows(path):
    with path.open(encoding='utf-8', newline='') as file:
        return list(csv.DictReader(file, strict=True))


def files_in_use():
    used = set()
    decks = list((ROOT / 'cases').glob('*/INPUT.*')) + list(LITERATURE.glob('*/*/INPUT'))
    for inp in decks:
        settings = options(inp)
        for key, default in [('stru_file', 'STRU'), ('kpoint_file', 'KPT')]:
            geometry = inp.parent / settings.get(key, default)
            require(geometry.is_file(), geometry)
            used.add(geometry)
        structure = (inp.parent / settings.get('stru_file', 'STRU')).read_text()
        for name in re.findall(r'(?i)[\w./+-]+\.(?:orb|upf)\b', structure):
            key = 'orbital_dir' if name.endswith('.orb') else 'pseudo_dir'
            asset = (inp.parent / settings[key] / name).resolve()
            require(asset.is_file() and asset.parent == ASSETS, f'{inp} references {asset}')
            used.add(asset)
    return used


def options(inp):
    return dict(line.split(None, 1) for line in inp.read_text().splitlines()[1:] if line.strip())


def check_assets():
    used = files_in_use()
    manifest = (ASSETS / 'SHA256SUMS').read_text().splitlines()
    digests = set()
    for line in manifest:
        digest, name = line.split()
        file = ASSETS / name
        require(file in used and digest not in digests, f'Unused or repeated asset {name}')
        require(hashlib.sha256(file.read_bytes()).hexdigest() == digest, name)
        digests.add(digest)
    inventory = set(ASSETS.iterdir()) - {ASSETS / 'SHA256SUMS'}
    require(inventory == {p for p in used if p.parent == ASSETS}
            and len(digests) == len(inventory) == 49, 'Asset coverage')
    systems = {folder.name for folder in (ROOT/'cases').iterdir() if folder.is_dir()}
    require(len(systems) == 15, 'Case inventory')
    require({p for p in (ROOT/'cases').glob('*/[SK]*')} <= used, 'Unused structure or mesh')


def last(text, pattern):
    matches = re.findall(pattern, text)
    return float(matches[-1]) if matches else None


def components(block):
    force = {}
    stress = {}
    if '#TOTAL-FORCE' in block:
        for line in block.rsplit('#TOTAL-FORCE', 1)[1].splitlines()[4:]:
            fields = line.split()
            if len(fields) != 4 or not re.fullmatch('[A-Za-z]+[0-9]+', fields[0]):
                break
            for axis, x in zip('xyz', fields[1:]):
                force[fields[0] + '.' + axis] = float(x) * 1000
    if '#TOTAL-STRESS' in block:
        for axis, line in zip('xyz', block.rsplit('#TOTAL-STRESS', 1)[1].splitlines()[4:7]):
            for direction, x in zip('xyz', line.split()[-3:]):
                stress[axis + direction] = float(x)
    return force, stress


def percentile(values, pct):
    offset = (len(values) - 1) * (pct / 100)
    i = int(offset)
    return values[i] + (offset - i) * (values[math.ceil(offset)] - values[i])


def samples(path):
    readings = rows(path / 'gpu.csv')
    util = sorted(int(r['util_pct']) for r in readings if r['util_pct'])
    peak = max(int(r['MiB']) for r in readings if r['MiB'])
    return dict(peak_MiB=peak, samples=len(util), mean_pct=sum(util)/len(util) if util else None,
                **{f'p{p}_pct': percentile(util, p) if util else None for p in (10, 50, 90)})


def parse(path):
    meta = json.loads((path / 'run.json').read_text())
    system = path.parent.name
    case = ROOT / 'cases' / system
    opt = options(case / meta['input'])
    mesh = (case / opt.get('kpoint_file', 'KPT')).read_text().splitlines()[3].split()[:3]
    stru = (case / opt.get('stru_file', 'STRU')).read_text()
    lattice = stru.split('LATTICE_VECTORS')[1].strip().splitlines()[:3]
    atoms = sum(int(n) for n in re.findall(r'(?m)^\s*(\d+)\s*$', stru.split('ATOMIC_POSITIONS')[1]))
    length = float(lattice[2].split()[2]) if system == SLAB else None
    calc = opt['calculation']
    log = (path / f'running_{calc}.log').read_text()
    stdout = (path / 'stdout.txt').read_text()
    blocks = log.split('#SCF IS CONVERGED#')
    steps = len(blocks)-1
    grids = list(map(int, re.findall(r'ATOMIC_GRID points=(\d+)', stdout)))
    setup = re.findall(r'RI-RS setup ([\d.]+)', stdout)
    adjoint = re.findall(r'RI-RS adjoint ([\d.]+)', stdout)
    method = 'PBE' if opt['dft_functional'] == 'pbe' else opt.get('exx_method', 'libri')
    current = meta['suite'] in ('shell', 'coverage')
    require(current == (meta['suite_revision'] == REVISION), f'Revision in {path}')
    require((method == 'rirs') == (current or meta['suite'] in ('final', 'paired')), path)
    if current:
        require(meta['input'] == 'INPUT.' + path.name, f'Input name in {path}')
    if method == 'rirs':
        require(opt['exx_rirs_alpha'] == '16' and opt['exx_rirs_gpu_cache_mb'] == '128', path)
        require(opt['exx_rirs_precision'] == ('tight' if path.name == 'tight16' else 'normal'), path)
    if method == 'libri':
        require(opt['device_exx'] == 'gpu', path)
    status = meta['state']
    if status == 'COMPLETED':
        if path.name == 'libri_32' and system == BTO and not steps:
            status = 'NO_CONVERGENCE'
        else:
            require(meta['exit_code'] == 0 and 'SCF IS NOT CONVERGED' not in log, path)
            require(steps == (1 if calc == 'scf' else 3), f'SCF steps {steps} in {path}')
            require(len(grids) == (steps if method == 'rirs' else 0), f'grid count in {path}')
            require(len(setup) == len(grids), f'setup count in {path}')
            derivatives = opt['cal_force'] == '1' or opt['cal_stress'] == '1'
            require(len(adjoint) == len(grids)*derivatives, f'adjoint count in {path}')
            require('TIME STATISTICS' in log, f'Missing timers in {path}')
    if status != 'COMPLETED':
        require(not steps and method == 'libri', f'Partial result in {path}')
    details = []
    for step, block in enumerate(blocks[1:]):
        before = blocks[step]
        force, stress = components(block)
        require(len(force) == 3*atoms*int(opt['cal_force']), f'Forces ({atoms}) in {path}')
        require(len(stress) == 9*int(opt['cal_stress']), f'Stress in {path}')
        energy = last(block, r'!FINAL_ETOT_IS\s+(\S+)')
        if energy is None and calc != 'scf':
            energy = last(block, r'#TOTAL ENERGY#\s+(\S+)')
        require(energy is not None and math.isfinite(energy), f'Energy in {path}')
        frame = dict(system=system, run=path.name, step=step+1, energy_eV=energy,
                     printed_total_eV=last(block, r'#TOTAL ENERGY#\s+(\S+)'),
                     gap_eV=last(before, r'E_gap\(k\)\s+\S+\s+(\S+)'),
                     gap_up_eV=last(before, r'E_gap_up\(k\)\s+\S+\s+(\S+)'),
                     gap_down_eV=last(before, r'E_gap_dw\(k\)\s+\S+\s+(\S+)'),
                     mag_muB=last(before, r'Total magnetism \(Bohr mag/cell\)\s+=\s+(\S+)'),
                     fine_grid=grids[step] if grids else None,
                     setup_s=float(setup[step]) if setup else None,
                     adjoint_s=float(adjoint[step]) if adjoint else None,
                     max_abs_F_meV_A=max(map(abs, force.values()), default=None),
                     max_abs_S_kbar=max(map(abs, stress.values()), default=None))
        details.append((frame, force, stress))
    info = dict(system=system, run=path.name, **meta, method=method, status=status, calculation=calc,
                atoms=atoms, mesh='x'.join(mesh), structure=opt.get('stru_file', 'STRU'),
                kpoints=opt.get('kpoint_file', 'KPT'), nspin=opt['nspin'], cutoff_Ry=opt['ecutwfc'],
                solver=opt['ks_solver'], alpha=opt.get('exx_rirs_alpha'), cache_MiB=opt.get('exx_rirs_gpu_cache_mb'),
                precision=opt.get('exx_rirs_precision'), scf_thr=opt['scf_thr'], loop=opt.get('exx_separate_loop'),
                cal_force=opt['cal_force'], cal_stress=opt['cal_stress'], steps=steps,
                rebuilds=len(grids), box_bohr=length, wall_s=meta['elapsed_s'] if steps else None,
                **samples(path))
    if status == 'COMPLETED' and calc == 'scf' and (current or path.name == 'libri_default'):
        info.update(timing(log, info, setup))
    return info, details


def run_tables():
    runs = {}
    frames = []
    vectors = {}
    inputs = set()
    for file in sorted(OUT.glob('*/*/run.json')):
        info, details = parse(file.parent)
        key = info['system'], info['run']
        inputs.add(key[0] + '/' + info['input'])
        for frame, force, stress in details:
            frames.append(frame)
            vectors[key + (frame['step'],)] = (force, stress)
        if details:
            info.update(details[-1][0])
        runs[key] = info
    require(len(runs) == 125, 'Run inventory')
    require(Counter(r['suite'] for r in runs.values()) ==
            {'shell': 17, 'coverage': 13, 'final': 31, 'paired': 6, 'HSE': 27, 'spin': 31},
            'Suite inventory')
    require(inputs == {p.parent.name+'/'+p.name for p in (ROOT/'cases').glob('*/INPUT.*')},
            'INPUT inventory')
    return runs, frames, vectors


def paired(runs):
    for (system, name), old in runs.items():
        if old['suite'] != 'paired':
            continue
        new = runs[system, HISTORICAL if name == 'before_normal16' else name[7:]]
        common = ('system', 'input', 'node', 'allocation', 'ranks', 'omp')
        require(all(new[k] == old[k] for k in common), 'Unpaired run '+name)
        require({old['pair_order'], new['pair_order']} == {1, 2}, name)
        row = {k: new[k] for k in common}
        row.update(before=old['run'], after=new['run'], first='before' if old['pair_order']==1 else 'after')
        for key in ['setup_s', 'adjoint_s', 'wall_s', 'peak_MiB', 'mean_pct', 'p10_pct',
                    'p50_pct', 'p90_pct', 'samples']:
            row['before_'+key] = old[key]
            row['after_'+key] = new[key]
            if key.endswith('_s'):
                row[key[:-2]+'_speedup'] = old[key]/new[key]
        yield row


def four_center(runs, vectors):
    ref = rows(REF/'five_systems.csv')
    w6, = [r for r in rows(REF/'SiC/four_center.csv') if r['case']=='w6' and r['n']=='64']
    derivative, = [r for r in rows(REF/'SiC/direct_derivatives.csv')
                   if r['quantity']=='corrected' and r['fft']=='64']
    ag, = {r['E'] for r in rows(REF/'Ag/four_center.csv') if r['case']=='g32tight' and r['n']=='80'}
    for name, what, loc, val, unit, error in [
            ('SiC', 'energy', 'fixed_w6', w6['corrected'], 'eV/cell', 'meV/atom'),
            ('SiC', 'gap', 'diagonal_w6', w6['gap_diag_meV'], 'meV', 'meV'),
            ('SiC', 'Si1.x', 'fixed_w6', derivative['F_h'], 'meV/Ang', 'meV/Ang'),
            ('SiC', 'xx', 'fixed_w6', derivative['stress_xx'], 'kbar', 'kbar'),
            ('Ag', 'energy', 'SCF', ag, 'eV/cell', 'meV/atom')]:
        ref.append(dict(system=name, observable=what, reference=loc, ref_value=val,
                        ref_unit=unit, error_unit=error))
    for label in ['normal16', 'tight16', 'libri_default']:
        for item in ref:
            system = QUADS[item['system']]
            if item['system'] == 'Ag' and label == 'libri_default':
                continue
            what = item['observable']
            info = runs[system, label]
            if what == 'energy':
                value = info['energy_eV']
            elif what == 'gap':
                value = info['gap_eV'] * 1000
            else:
                force, stress = vectors[system, label, 1]
                value = (force if '.' in what else stress)[what]
            difference = (value - float(item['ref_value'])) * (1000/info['atoms'] if what == 'energy' else 1)
            yield dict(item, system=system, run=label, value=value, error=difference)


def bto_forces(vectors):
    reference, _ = components((REF/'BTO135_bare/running_scf.log').read_text())
    require(len(reference) == 405, 'BTO-135 component count')
    current, _ = vectors[BTO, 'normal16', 1]
    for component, ref in reference.items():
        row = dict(component=component, reference_meV_A=ref, normal16_meV_A=current[component],
                   normal16_error_meV_A=current[component]-ref)
        for node in ['A', 'B']:
            for prefix, tag in [('before_', 'before'), ('', 'after')]:
                force, _ = vectors[BTO, prefix+'normal16_'+node, 1]
                value = force[component]
                row[f'{node}_{tag}_meV_A'] = value
                row[f'{node}_{tag}_error_meV_A'] = value-ref
        yield row


def differences(runs, vectors):
    for ref in rows(REF/'displacements.csv'):
        system, mode = ref['system'], ref['mode']
        center = HISTORICAL if system == O2 else 'fd_center'
        require(all(runs[system, name]['suite_revision'] == '22ffed3f3'
                    for name in (center, 'fd_'+mode+'p', 'fd_'+mode+'m')), 'FD revisions')
        force, stress = vectors[system, center, 1]
        value = (force if mode == 'F' else stress)[ref['component']]
        plus, minus = [runs[system, 'fd_'+mode+sign]['energy_eV'] for sign in 'pm']
        derivative = -(plus-minus)/(2*float(ref['h']))
        derivative *= 1000 if mode == 'F' else 1602.176634/float(ref['volume_A3'])
        yield dict(ref, center=center, unit='meV/Ang' if mode == 'F' else 'kbar',
                   Eplus_eV=plus, Eminus_eV=minus, analytic=value, numerical=derivative,
                   error=value-derivative, abs_error=abs(value-derivative))


def max_diff(a, b):
    if not a or not b:
        return None
    require(a.keys()==b.keys(), 'Component labels differ')
    return max(abs(x-b[k]) for k, x in a.items())


def compare(runs, vectors):
    for (system, name), ref in runs.items():
        if ref['suite'] not in ('HSE', 'spin'):
            continue
        if system == BTO:
            candidates = ['normal16', 'normal16_A', 'normal16_B']
        elif ref['calculation'] != 'scf':
            candidates = [ref['calculation'].replace('-', '_')]
        elif name.startswith('fd_'):
            candidates = ['fd_center']
        elif system == QUADS['BTO']:
            candidates = ['fd_center', 'normal16', 'tight16']
        else:
            candidates = ['normal16', 'tight16']
        for variant in candidates:
            if (system, variant) not in runs:
                continue
            rirs = runs[system, variant]
            fields = ('mesh', 'atoms', 'calculation', 'nspin', 'solver', 'cutoff_Ry')
            require(all(rirs[k]==ref[k] for k in fields), (system, name, variant))
            same_thr = rirs['scf_thr'] == ref['scf_thr']
            if not same_thr:
                require(system == QUADS['BTO'] and variant in ('normal16', 'tight16') and
                        (rirs['scf_thr'], ref['scf_thr']) == ('1e-10', '1e-9'), 'SCF thresholds')
            status = ref['status']
            same = rirs['node'] == ref['node']
            complete = status == 'COMPLETED'
            matched = all(rirs[k]==ref[k] for k in ('cal_force', 'cal_stress', 'ranks', 'allocated_gpus', 'omp', 'host_memory'))
            entry = dict(system=system, rirs=variant, baseline=name, baseline_suite=ref['suite'],
                         suite_revision=ref['suite_revision'], rirs_revision=rirs['suite_revision'],
                         rirs_scf_thr=rirs['scf_thr'], baseline_scf_thr=ref['scf_thr'], status=status,
                         pairing='same_node' if same else 'same_hardware',
                         allocation='shared' if rirs['allocation']==ref['allocation'] else 'separate',
                         same_resources_and_outputs=matched)
            for field in ('node', 'ranks', 'allocated_gpus', 'loop', 'wall_s', 'peak_MiB',
                          'energy_eV', 'gap_eV', 'gap_up_eV', 'gap_down_eV', 'mag_muB',
                          'max_abs_F_meV_A', 'max_abs_S_kbar'):
                entry['rirs_'+field] = rirs.get(field)
                entry['baseline_'+field] = ref.get(field) if complete or field!='peak_MiB' else None
            scf = complete and ref['steps'] == 1
            ratio = ref['wall_s']/rirs['wall_s'] if complete and matched and same_thr else None
            energy = (rirs['energy_eV']-ref['energy_eV'])*1000/ref['atoms'] if scf else None
            gap = None
            if scf and ref['gap_eV'] is not None and rirs['gap_eV'] is not None:
                gap = (rirs['gap_eV']-ref['gap_eV'])*1000
            f, s = vectors[system, variant, rirs['steps']]
            f0, s0 = vectors.get((system, name, 1), ({}, {})) if scf else ({}, {})
            yield dict(entry, baseline_over_rirs_wall=ratio, dE_meV_atom=energy, dgap_meV=gap,
                       max_abs_dF_meV_A=max_diff(f, f0), max_abs_dS_kbar=max_diff(s, s0))


def validation():
    failures = {}
    for log in sorted((REF/'validation').glob('*.log')):
        text = log.read_text()
        target = re.findall(r'Built target (\w+)', text)
        version = re.findall(r'ABACUS version (\S+)', text)
        tests = re.findall(r'(?m)^\s*\d+/\d+ Test\s+#\d+: (\S+) \.+(.*?)\s+[\d.]+ sec\s*$', text)
        status = {k:v.split('***')[-1].strip().rstrip(':') for k, v in tests}
        count = Counter(status.values())
        failed = sorted(k for k,v in status.items() if v not in ('Passed', 'Skipped'))
        failures[log.stem] = failed
        pdos = log.stem == 'pdos_retry'
        if pdos:
            require('[  PASSED  ] 1 test.' in text, log)
        revision = 'af5755db9' if log.stem == 'upstream' else '22ffed3f3'
        yield dict(scope=log.stem, revision=revision, target=target[0] if target else None,
                   version=version[0] if version else None, ctest_count=len(tests),
                   help_entries=text.count('Parameter: exx_'), valid_inputs=text.count('successfully checked!'),
                   expected_rejections=text.count('exit 1'),
                   passed=count['Passed'], failed=len(failed), timeouts=count['Timeout'],
                   skipped=count['Skipped'], failures=' '.join(failed),
                   skips=' '.join(k for k,v in status.items() if v=='Skipped'),
                   pdos_direct='passed' if pdos else None)
    require(failures['upstream'] == failures['cpu_elpa'] and len(failures['upstream']) == 4,
            'CPU + ELPA failure set differs from upstream reproductions')


def tables():
    check_assets()
    runs, frames, vectors = run_tables()
    yield 'runs', list(runs.values())
    yield 'frames', frames
    yield 'force_stress', [
        dict(system=system, run=name, step=step, component=key,
             value=value, unit='meV/Ang' if '.' in key else 'kbar')
        for (system, name, step), arrays in vectors.items()
        for comp in arrays for key, value in comp.items()]
    yield 'gpu_speedup_22ffed3f3', list(paired(runs))
    direct = list(four_center(runs, vectors))
    yield 'four_center_verdict', direct
    yield 'libri_pbe_comparison', list(compare(runs, vectors))
    bare = list(bto_forces(vectors))
    yield 'bto135_forces405', bare
    yield 'benchmarks', list(benchmark_rows(runs, vectors, direct, bare))
    yield 'smooth_fd_22ffed3f3', list(differences(runs, vectors))
    yield 'magnetic_relax_vacuum', [
        dict(frame, box_bohr=info['box_bohr'], rebuilds=info['rebuilds'],
             wall_s=info['wall_s'], peak_MiB=info['peak_MiB'])
        for frame in frames for info in [runs[frame['system'], frame['run']]]
        if info['suite_revision']==REVISION and (info['run'] in ('relax', 'cell_relax') or
           info['system']==SLAB or (info['system'] in (O2, FE) and info['run']=='normal16'))]
    yield 'build_and_ctest', list(validation())


def verify(name, expected):
    path = ROOT/'results'/(name+'.csv')
    records = rows(path)
    columns = list(dict.fromkeys(k for row in expected for k in row))
    require(len(expected)==len(records)>0, f'{path.name} row count')
    for i, (record, target) in enumerate(zip(records, expected), 2):
        require(list(record)==columns, f'{path.name} line {i} columns')
        for column in columns:
            value = target.get(column)
            literal = '' if value is None else str(value)
            require(record[column]==literal,
                    f'{path.name} line {i} {column}: {record[column]!r} != {literal!r}')
    print(f'PASS  {path.name:<43} {len(records):>5} rows')


def main():
    expected = set()
    for name, records in tables():
        verify(name, records)
        if name == 'benchmarks':
            check_readme(ROOT, records)
        expected.add(name)
    require({p.stem for p in (ROOT/'results').glob('*.csv')}==expected, 'Unknown results file')
    print('PASS  All result cells match the archive.')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError, IndexError, csv.Error) as error:
        sys.exit(f'FAIL  {error}')
