"""Read numerical excerpts from ABACUS, preserving atom and spin indices."""
import json
import re
from decimal import Decimal
from itertools import product
from typing import NamedTuple

import numpy as np

from verify_logs import options, require

IMAGES = np.array(list(product((-1, 0, 1), repeat=3)))
BOHR = 0.529177210903


def minimum_images(delta, cell):
    images = ((delta - np.rint(delta))[:, None, :] + IMAGES) @ cell
    return images[np.arange(len(delta)), np.linalg.norm(images, axis=2).argmin(axis=1)]


class Structure(NamedTuple):
    cell: np.ndarray
    species: list
    mass: np.ndarray
    frac: np.ndarray

    def neighbours(self, center, species, count):
        indices = np.flatnonzero(np.array(self.species) == species)
        vectors = (self.frac[indices, None, :] - self.frac[center] + IMAGES) @ self.cell
        lengths = np.linalg.norm(vectors, axis=2)
        pairs = [(lengths[i, j], int(indices[i]), vectors[i, j])
                 for i, j in zip(*np.where((lengths > 1e-5) & (lengths < 6)))]
        require(len(pairs) >= count, 'Incomplete neighbour shell')
        return sorted(pairs, key=lambda r: r[:2])[:count]

    def displacements(self, other):
        require(self.species == other.species and np.array_equal(self.mass, other.mass) and
                np.allclose(self.cell, other.cell, rtol=0, atol=1e-5), 'Different cells or atom order')
        # Restarted cells can differ in the last printed digits. Subtract in
        # Cartesian space and take periodic images in the reference cell.
        delta = self.frac @ self.cell - other.frac @ other.cell
        vectors = minimum_images(delta @ np.linalg.inv(other.cell), other.cell)
        shift = np.average(vectors, axis=0, weights=self.mass)
        return vectors, shift

    def displacement(self, other):
        vectors, shift = self.displacements(other)
        return [np.sqrt(self.mass @ (dr * dr).sum(axis=1)) for dr in (vectors, vectors - shift)]


def structure(path, *, angstrom_vectors=False):
    raw = path.read_text()
    lines = [s for line in raw.splitlines() if (s := line.split('#')[0].strip())]
    start = lines.index('ATOMIC_SPECIES') + 1
    masses = {s.split()[0]: float(s.split()[1]) for s in lines[start:lines.index('NUMERICAL_ORBITAL')]}
    scale = float(lines[lines.index('LATTICE_CONSTANT') + 1]) * BOHR
    # Rutile and tuned HSE use the printed Angstrom vectors directly. Older
    # defect series include the rounding of the numerical lattice constant.
    if angstrom_vectors:
        require(lines[lines.index('LATTICE_CONSTANT')+1] == '1.8897268778', path)
    if angstrom_vectors or ('lattice vectors below are in Angstrom' in raw and 'Ti' in masses):
        scale = 1.
    start = lines.index('LATTICE_VECTORS') + 1
    cell = np.array([s.split()[:3] for s in lines[start:start+3]], float) * scale
    i = lines.index('ATOMIC_POSITIONS') + 1
    mode = lines[i]
    i += 1
    species, positions = [], []
    while i < len(lines) and lines[i] in masses:
        n = int(lines[i+2])
        species.extend([lines[i]] * n)
        positions.extend(line.split()[:3] for line in lines[i+3:i+3+n])
        i += n + 3
    frac = np.array(positions, float)
    if mode == 'Cartesian_angstrom':
        frac = frac @ np.linalg.inv(cell)
    else:
        require(mode == 'Direct', f'{path}: unexpected coordinate units')
    return Structure(cell, species, np.array([masses[s] for s in species]), frac % 1)


def moments(path, geom, step):
    text = path.read_text()
    require(int(re.search(r'Ionic_Step (\d+)', text)[1]) == step, path)
    data = []
    for number, symbol, block in re.findall(r'Atom (\d+) is (\w+)(.*?)(?=Atom \d+ is|\Z)', text, re.S):
        m = re.search(r'total magnetism on atom\s+(\d+)\s+(\S+)', block)
        require(number == m[1] and int(number) == len(data)+1 and
                symbol == geom.species[len(data)], f'{path}: site {number}')
        p = sum(float(line.split()[-1]) for line in block.splitlines() if re.match(r'\s*p[xyz]\s+\d+', line))
        data.append((float(m[2]), round(p, 6)))
    require(len(data) == len(geom.species), path)
    return np.array(data)


def spectrum(path, step, nelec, spin, *, locate_edges=False, expected_nk=None):
    text = path.read_text()
    require(int(re.search(r'Ionic_Step (\d+)', text)[1]) == step, path)
    bands = {}
    for line in text.splitlines():
        header = re.match(r'\s*spin=(\d+) k-point=(\d+)/(\d+)', line)
        if header:
            s, k, nk = map(int, header.groups())
            require((s, k) not in bands and (expected_nk is None or nk == expected_nk), path)
            bands[s, k] = []
        elif re.match(r'\s*\d+\s', line):
            index, energy, occupation = line.split()[:3]
            edge = (nelec+1)//2 if s == 1 else nelec//2
            require(int(index) == edge+len(bands[s, k]), f'{path}: band index')
            bands[s, k].append((float(energy), float(occupation)))
    require(set(bands) == set(product(range(1, spin+1), range(1, nk+1))) and
            all(len(row) == 2 for row in bands.values()), f'{path}: incomplete band edges')
    vb, cb = np.array(list(bands.values()))[:, :, 0].T
    signed = min(cb) - max(vb)
    result = dict(gap_eV=max(0., signed), signed_gap_eV=signed, direct_eV=min(cb-vb))
    if spin == 1:
        result['first_k_gap_eV'] = cb[0]-vb[0]
        if locate_edges:
            occ = np.array([bands[1, k] for k in range(1, nk+1)])[:, :, 1]
            require((occ[:, 0] > 0).all() and (occ[:, 1] < 1e-8).all(), path)
            result.update(n_irred_k=nk, VBM_k=max(bands, key=lambda k: bands[k][0][0])[1],
                          CBM_k=min(bands, key=lambda k: bands[k][1][0])[1])
    elif nelec % 2:
        # These spin-resolved levels refer to the first k point of each spin.
        extra, empty = bands[1, 1]
        result.update(extra_up_eV=extra[0], extra_up_occ=extra[1],
                      empty_up_eV=empty[0], empty_down_eV=bands[2, 1][1][0])
    return result


def read_steps(path, log, meta, opt, nat, outer):
    # The total in the SCF footer has fewer printed digits than E_KohnSham.
    totals = re.findall(r'#TOTAL ENERGY#\s+(\S+)', log)
    precise = [float(x) for x in re.findall(r'E_KohnSham\s+\S+\s+(\S+)', log)]
    groups = log.split('#TOTAL-FORCE (eV/Angstrom)#')
    require(len(totals) == len(precise) == max(1, len(groups)-1), f'{path}: energy count')
    for value, short in zip(precise, totals):
        digits = len(short.partition('.')[2])
        require(abs(value-float(short)) <= .5*10**(-digits) + 1e-9, f'{path}: SCF energy')
    forces, steps = [], []
    for i, (before, after) in enumerate(zip(groups, groups[1:]), 1):
        atoms = re.findall(r'(?m)^\s*([A-Z][a-z]?\d+)\s+(\S+)\s+(\S+)\s+(\S+)$', after)
        require(len(atoms) == nat and '#SCF IS CONVERGED#' in before, f'{path}: force block {i}')
        force = np.array([r[1:] for r in atoms], float)
        forces.append(force)
        if opt:
            largest = float(re.search(r'Largest force is (\S+)', after)[1])
            require(abs(largest-np.abs(force).max()) < 5.1e-7, f'{path}: force at step {i}')
        steps.append(dict(case=path.name, step=i, E_eV=precise[i-1], Fmax_component_eV_A=np.abs(force).max(),
                          Fmax_norm_eV_A=np.linalg.norm(force, axis=1).max()))
    require(steps or not opt, f'{path}: missing ionic steps')
    stdout = path/'stdout.txt'
    cycles = []
    if stdout.exists():
        text = stdout.read_text()
        blocks = re.split(r'Ionic_Step:\s*\d+', text)[1:] if opt else [text]
        if outer and 'ITER ' in text:
            cycles = [len(re.findall(r'(?m)^\s*ITER\s', b))-1 for b in blocks]
        if opt and 'step_end_s' not in meta and 'INIT SCF' in text:
            starts = [float(x) for x in re.findall(r'DONE\(\s*(\S+)\s+SEC\).*INIT SCF', text)]
            require(len(starts) == len(steps), f'{path}: timing markers')
            for row, elapsed in zip(steps, np.diff(starts+[meta['wall_s']])):
                row['elapsed_s'] = elapsed
        if 'step_end_s' in meta:
            stops = meta['step_end_s']
            require(len(steps) == len(blocks) == len(stops) == len(meta['step_peak_MiB']), path)
            for i, (row, block) in enumerate(zip(steps, blocks)):
                scf = re.findall(r'(?m)^\s*(?:CU|CM)\d+\s+(.+)$', block)
                row.update(elapsed_s=stops[i]-(stops[i-1] if i else 0), end_s=stops[i],
                           peak_MiB=meta['step_peak_MiB'][i], scf_iters=len(scf),
                           final_density=scf[-1].split()[-2])
                if outer:
                    row['exx_outer'] = cycles[i]
                for timer, value in re.findall(r'RI-RS (setup|adjoint) (\S+)', block):
                    row[timer+'_s'] = float(value)
    return steps, forces, max(cycles, default=None), precise[-1]


class Run:
    def __init__(self, path, *, tuned=False):
        self.path = path
        self.inp = inp = options(path/'INPUT')
        self.meta = meta = json.loads((path/'run.json').read_text())
        mode = inp['calculation']
        mesh = 'x'.join((path/'KPT').read_text().splitlines()[3].split()[:3])
        self.start = structure(path/'STRU', angstrom_vectors=tuned)
        n = len(self.start.species)
        spin = int(inp['nspin'])
        peaks = meta['gpu_peaks_MiB']
        code = meta['exit_code']
        partial = path.name in ('B-outer', 'C-outer')
        if partial:
            require(code is None and meta['state'] in ('CANCELLED', 'TIMEOUT'), path)
        elif code:
            require(code == 137 and meta['state'] == 'OUT_OF_MEMORY', path)
        method = inp['exx_method'] if inp['dft_functional'] == 'hse' else inp['dft_functional']
        require(len(peaks) == meta['ranks'] <= meta['reserved_gpus'], path)
        self.row = dict(case=path.name, method=method, calculation=mode,
                        status='sampled' if partial else 'OOM' if code else 'complete',
                        atoms=n, nspin=spin, mesh=mesh, scf_thr=inp['scf_thr'],
                        force_thr_eV_A=inp.get('force_thr_ev'), ranks=meta['ranks'],
                        threads=meta['threads'], allocated_gpus=meta['reserved_gpus'],
                        host_GiB=meta['host_GiB'], sampled_gpus=len(peaks), peak_MiB=max(peaks),
                        wall_s=meta['wall_s'], allocation_state=meta['state'])
        self.steps = []
        if code:
            return
        opt = mode != 'scf'
        self.log = log = (path/f'running_{mode}.log').read_text()
        require('#SCF IS CONVERGED#' in log and 'SCF IS NOT CONVERGED' not in log and
                int(re.search(r'TOTAL ATOM NUMBER = (\d+)', log)[1]) == n and
                int(re.search(r'nspin=(\d+)', log)[1]) == spin, path)
        nelec = int(inp.get('nelec') or re.search(r'Autoset the number of electrons\s*=\s*(\d+)', log)[1])
        self.steps, self.forces, cycles, final = read_steps(
            path, log, meta, opt, n, inp.get('exx_separate_loop') == '1')
        count = len(self.steps) if opt else 0
        self.geom = self.start
        if opt:
            output = path/('STRU_NOW' if inp['suffix'] == 'Ti' else 'STRU_FINAL')
            self.geom = structure(output, angstrom_vectors=tuned)
            require(self.geom.species == self.start.species and
                    ('Relaxation is converged!' in log) != partial, path)
            step, energy = re.search(r'Ionic_Step (\d+).*Energy: (\S+)', output.read_text()).groups()
            require(int(step) == count, output)
        if partial:
            require(count == (24 if n == 72 else 8), path)
            self.energy = float(energy)
            self.row['complete_steps_s'] = meta['step_end_s'][-1]
        else:
            value = re.search(r'!FINAL_ETOT_IS\s+(\S+)', log)[1]
            self.energy = Decimal(value) if tuned else float(value)
        wall = self.row.get('complete_steps_s', meta['wall_s'])
        self.row.update(nelec=nelec, ionic_steps=count, mean_step_s=wall/max(count, 1),
                        max_outer_cycles=cycles, E_eV=self.energy)
        require(abs(final - float(self.energy)) < 1e-8, f'{path}: final energy')
        if self.steps:
            last = self.steps[-1]
            self.row.update(Fmax_component_eV_A=last['Fmax_component_eV_A'], Fmax_norm_eV_A=last['Fmax_norm_eV_A'])
            if opt:
                require((self.row['Fmax_component_eV_A'] > float(inp['force_thr_ev'])) == partial, path)
        if mode == 'cell-relax':
            a, b, c = np.linalg.norm(self.geom.cell, axis=1)
            self.row.update(a_A=a, b_A=b, c_A=c, stress_kbar=float(re.findall(r'Largest stress is (\S+)', log)[-1]))
        nks = int(re.search(r'\bnks=(\d+)', log)[1]) if tuned else None
        self.row.update(spectrum(path/'eig_occ.txt', count or 1, nelec, spin,
                                 locate_edges=tuned and mode == 'cell-relax',
                                 expected_nk=nks // spin if tuned else None))
        if spin == 2:
            self.mag = moments(path/'mulliken.txt', self.geom, count or 1)
            self.row['sum_muB'] = self.mag[:, 0].sum()

    def same_geometry(self, other):
        require(self.row['mesh'] == other.row['mesh'] and
                self.geom.displacement(other.geom)[0] < 1e-5, f'{self.path} and {other.path}: geometry or mesh')


def four_points(method, minus, neutral, mm, mz, zm, zz):
    points = [(mm, minus, minus), (mz, neutral, minus), (zz, neutral, neutral)]
    if zm is not None:
        points.append((zm, minus, neutral))
    for point, geom, charge in points:
        point.same_geometry(geom)
        require(all(point.row[k] == charge.row[k] for k in ('method', 'nelec', 'nspin')), point.path)
    require(minus.row['nelec'] == neutral.row['nelec']+1, neutral.path)
    raw, corrected = neutral.geom.displacement(minus.geom)
    return dict(method=method, dQ=raw, dQ_remove_COM=corrected, E_m_m=mm.energy, E_z_z=zz.energy,
                E_m_z=mz.energy, E_z_m=zm.energy if zm else None, rel_minus_eV=mz.energy-mm.energy,
                rel_zero_eV=zm.energy-zz.energy if zm else None,
                E_z_z_source=zz.path.name, E_m_m_source=mm.path.name)
