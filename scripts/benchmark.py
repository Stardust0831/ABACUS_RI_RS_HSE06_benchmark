"""Derive non-overlapping ABACUS timings and the linked tables in README.md."""
import math
import re
from decimal import Decimal

CORE = {'SiC_4x4x4': 'SiC', 'Si8_8x8x8': 'Si8', 'H2O_Gamma': 'H₂O',
        'AlP_4x4x4': 'AlP', 'AlAs_4x4x4': 'AlAs', 'BTO5_3x3x3': 'BTO-5',
        'Ag32_Gamma': 'Ag-32'}
EXTENDED = {'hBN_6x6x1': 'h-BN', 'Graphene_12x12x1': 'Graphene', 'ZnO_4x4x3': 'ZnO',
            'MoS2_3x3x1': 'MoS₂', 'O2_triplet_nspin2': 'O₂', 'bcc_Fe_6x6x6_nspin2': 'bcc-Fe',
            'BTO135_Gamma': 'BTO-135', 'MgO96_Ag8_slab': 'MgO96+Ag8'}
CENTISECOND = Decimal('0.01')


def timing(log, info, setup):
    """Only use printed timers. ABACUS suppresses small contributions."""
    context = f"{info['system']}/{info['run']}"
    body, table = log.split('TIME STATISTICS')
    timers = {}
    for line in table.splitlines():
        fields = line.split()
        if len(fields) == 5 and fields[0] == 'total':
            fields.insert(0, '')
        if len(fields) == 6 and fields[3].isdigit():
            key = tuple(fields[:2])
            if key in timers:
                raise ValueError(f'Duplicate timer {key} in {context}')
            timers[key] = Decimal(fields[2]), int(fields[3])
        if timers and line.startswith('---'):
            break
    total = timers['', 'total'][0]
    scf = timers['ESolver_KS', 'scf_loop'][0]
    force = Decimal('0.00')
    if info['cal_force'] == '1' or info['cal_stress'] == '1':
        force = timers['ESolver_KS_LCAO', 'cal_force'][0]
    iterations = [int(i) for i in re.findall(r'#ELEC ITER#\s+(\d+)', body)]
    if len(iterations) != timers['HSolverLCAO', 'solve'][1]:
        raise ValueError(f'SCF iteration count in {context}')
    hybrid = len(iterations) - iterations.index(1, 1)
    updates = iterations.count(1)-1 if info['loop'] == '1' else hybrid
    if info['method'] == 'rirs':
        fit = Decimal(setup[0]).quantize(CENTISECOND)
        scf -= fit
    else:
        ion = [('Exx_LRI', phase) for phase in ('init', 'cal_exx_ions')]
        visible = [timers[key][0] for key in ion if key in timers]
        if not visible:
            raise ValueError(f'Missing Exx_LRI setup in {context}')
        fit = sum(visible)
        if ('Exx_LRI', 'cal_exx_elec') in timers and timers['Exx_LRI', 'cal_exx_elec'][1] != updates:
            raise ValueError(f'EXX updates in {context}')
    other = total - fit - scf - force
    if min(fit, scf, force, other) < 0 or total != fit + scf + force + other:
        raise ValueError(f'Inconsistent timers in {context}')
    counts = re.findall(r'\bnks=(\d+)', body)
    if len(counts) != 1:
        raise ValueError(f'Expected one k-point count in {context}')
    nks = int(counts[0])
    effective = nks // int(info['nspin'])
    reduced = re.search(r'nkstot now\s*=\s*(\d+)', body)
    if effective * int(info['nspin']) != nks or (reduced and int(reduced[1]) != effective):
        raise ValueError(f'K-point count in {context}')
    return dict(effective_k=effective, spin_k=nks, scf_iterations=len(iterations),
                hybrid_iterations=hybrid, exx_updates=updates, exx_setup_s=fit, scf_s=scf,
                force_stress_s=force, other_s=other, total_s=total)


def direct_errors(errors, water):
    force = {k: v for k, v in errors.items() if '.' in k}
    corrected = None
    if water:
        if len(force) != 9:
            raise ValueError('Need all nine H2O force components')
        drift = {a: sum(v for k, v in force.items() if k.endswith(a))/3 for a in 'xyz'}
        corrected = max(abs(v-drift[k[-1]]) for k, v in force.items())
    return dict(reference='four_center', dE_meV_atom=errors['energy'],
                max_abs_dF_meV_A=max(map(abs, force.values()), default=None),
                dSxx_kbar=errors.get('xx'), drift_removed_max_abs_dF_meV_A=corrected)


def benchmark_rows(runs, vectors, direct, bare):
    by_run = {}
    for item in direct:
        by_run.setdefault((item['system'], item['run']), {})[item['observable']] = item['error']
    for system, name in {**CORE, **EXTENDED}.items():
        variants = ['libri_default', 'normal16']
        if name == 'MgO96+Ag8':
            variants = ['normal16_32.00', 'normal16_55.12']
        elif name == 'Ag-32':
            variants = ['normal16']
        if (system, 'tight16') in runs:
            variants.append('tight16')
        for variant in variants:
            key = system, variant
            info = runs[key]
            fields = ('system', 'run', 'suite_revision', 'atoms', 'mesh', 'nspin', 'effective_k',
                      'spin_k', 'ranks', 'scf_thr', 'loop', 'status', 'scf_iterations',
                      'hybrid_iterations', 'exx_updates', 'exx_setup_s', 'scf_s', 'force_stress_s',
                      'other_s', 'total_s', 'peak_MiB', 'fine_grid')
            result = {k: info.get(k) for k in fields}
            result.update(case_path='cases/'+system, output_path='outputs/'+system+'/'+variant)
            if info['status'] != 'COMPLETED':
                if (name, variant, info['status']) != ('BTO-135', 'libri_default', 'OUT_OF_MEMORY'):
                    raise ValueError(f'Unexpected failure for {key}')
                result['peak_MiB'] = None
            elif system in CORE:
                result.update(direct_errors(by_run[key], name == 'H₂O'))
            elif name == 'BTO-135':
                delta = [row['normal16_error_meV_A'] for row in bare]
                result.update(reference='BTO135_bare', max_abs_dF_meV_A=max(map(abs, delta)),
                              rms_dF_meV_A=math.sqrt(sum(d*d for d in delta)/len(delta)))
            elif name != 'MgO96+Ag8':
                ref = runs[system, 'libri_tight']
                for k in ('structure', 'kpoints', 'atoms', 'mesh', 'nspin', 'cutoff_Ry', 'scf_thr'):
                    if info[k] != ref[k]:
                        raise ValueError(f'Incompatible {k} for {key} and tight LibRI')
                f, s = vectors[system, variant, 1]
                f0, s0 = vectors[system, 'libri_tight', 1]
                if f.keys() != f0.keys() or s.keys() != s0.keys():
                    raise ValueError(f'Component labels in {key}')
                result.update(reference='outputs/'+system+'/libri_tight',
                              dE_meV_atom=(info['energy_eV']-ref['energy_eV'])*1000/info['atoms'],
                              max_abs_dF_meV_A=max(abs(v-f0[k]) for k, v in f.items()),
                              dSxx_kbar=s['xx']-s0['xx'])
            yield result


def markdown_row(row):
    system = row['system']
    variant = row['run']
    name = (CORE if system in CORE else EXTENDED)[system]
    if variant.startswith('normal16_'):
        name += ' ('+variant.split('_')[-1]+')'
    mesh = row['mesh'].replace('x', '×') if row['mesh'] != '1x1x1' else 'Γ'
    label = f"{name} · {row['atoms']} / {mesh} / {row['effective_k']} / {row['ranks']}"
    method = {'libri_default': 'LibRI', 'tight16': 'RI-RS tight'}.get(variant, 'RI-RS')
    cells = [f"[{label}]({row['case_path']})", f"[{method}]({row['output_path']})",
             f"{row['scf_iterations']} ({row['exx_updates']})"]
    cells.extend(str(row[k]) for k in ('exx_setup_s', 'scf_s', 'force_stress_s', 'other_s',
                                       'total_s', 'peak_MiB'))
    errors = [f"{row[key]:{sign}.3f}" if row.get(key) is not None else '–'
              for key, sign in [('dE_meV_atom', '+'), ('max_abs_dF_meV_A', ''), ('dSxx_kbar', '+')]]
    cells.append(' / '.join(errors))
    return '| ' + ' | '.join(cells) + ' |'


def check_readme(root, records):
    text = (root/'README.md').read_text()
    expected = [markdown_row(row) for row in records
                if row['run'] != 'tight16' and row['status'] == 'COMPLETED']
    actual = [line for line in text.splitlines() if line.startswith('| [') and '](outputs/' in line]
    if actual != expected or len(expected) != 28:
        raise ValueError('README timing and accuracy rows differ from archived runs')
    for path in re.findall(r'\]\((?!https?://)([^)]+)\)', text):
        if not (root/path).exists():
            raise ValueError(f'Missing README link {path}')
    print(f'PASS  README.md timing and accuracy tables          {len(actual)} rows')
