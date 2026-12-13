# SPDX-License-Identifier: AGPL-3.0-or-later
"""Integrate the directional derivative between saved NASA settings without refitting."""
import ctypes
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

from . import flight_height as height, ilvis0_shape as shape
from .flight_review import DOC, stage
from .studies import recoverable

measured, size = height.measured, height.size
INPUTS = dict(height.INPUTS, height=DOC+'height-results.json')
TESTS = ['test_directional_kernel', 'test_known_path', 'test_order', 'test_steps_inventory',
         'test_reboot_resume_skips_sealed_and_preserves_charges']
STEPS = 8
CALLS = 2*(STEPS+3)


def directional_source(source):
    """Specialize the existing measured kernel to a single forward-mode derivative."""
    changes = [
        ('std::array<double,30> d;', 'std::array<double,1> d;', 1),
        ('for(int i=0;i<30;i++)r.d[i]', 'for(int i=0;i<1;i++)r.d[i]', 9),
        ('static Dual SIZE', 'static double direction[30];\n'
         'extern "C" void set_direction(const double* s){for(int i=0;i<30;i++) direction[i]=s[i];}\n'
         'static Dual SIZE', 1),
        ('p[i].d[i]=limits[i]', 'p[i].d[0]=limits[i]*direction[i]', 1),
        ('jacobian[(3*j+i)*30+h]=value.d[h]', 'jacobian[(3*j+i)*30+h]=(h==0?value.d[0]:0.)', 1),
    ]
    for i in range(3):
        changes.append((f'.d[{27+i}]=seed[{i}]', f'.d[0]=seed[{i}]*direction[{27+i}]', 1))
    for old, new, count in changes:
        if source.count(old) != count:
            raise ValueError('unexpected measured kernel')
        source = source.replace(old, new)
    return source


def load_directional(directory):
    fn, setter, parent = measured.load_measured(directory)
    original = measured.measured_source(Path(__file__).with_name('ilvis0_tangent.cpp').read_text())
    code = directional_source(original).encode()
    digest = hashlib.sha256(code).hexdigest()
    path = Path(directory)/('direction-'+digest+'.cpp')
    so = path.with_suffix('.so')
    flags = ['-O3', '-std=c++17', '-fPIC', '-shared']
    if not so.exists():
        path.write_bytes(code)
        tmp = so.with_suffix('.partial.so')
        subprocess.run(['c++', *flags, str(path), '-o', str(tmp)], check=True, capture_output=True)
        tmp.replace(so)
    lib = ctypes.CDLL(str(so))
    lib.ilvis0_tangent.argtypes, lib.ilvis0_tangent.restype = fn.argtypes, fn.restype
    lib.ilvis0_set_measured.argtypes, lib.ilvis0_set_measured.restype = setter.argtypes, None
    lib.set_direction.argtypes = [np.ctypeslib.ndpointer(dtype=np.float64, shape=(30,), flags='C_CONTIGUOUS')]
    lib.set_direction.restype = None
    return lib, dict(parent=parent['source_sha256'], compiler=parent['compiler'], flags=flags,
                     source_sha256=digest, binary_sha256=hashlib.sha256(so.read_bytes()).hexdigest())


def sweep(problem, lib, point, delta):
    if tuple(problem.base.bounds.active) != shape.PARAMETERS[:-1] or delta.shape != (29,):
        raise ValueError('unexpected derivative columns')
    lib.set_direction(np.r_[delta[:-3], 0., delta[-3:]])
    path, raw, _ = problem.prediction_tangent(point, size.MODEL)
    residual = problem.whiten(path-problem.gps)
    rate = problem.base.whiten_stacked(raw[:, 0].copy())
    return residual, rate


def integrate(rates, n):
    """Composite Simpson rule along the unit segment, using nested grids."""
    if n not in (2, 4, 8) or len(rates) != STEPS+1:
        raise ValueError('incomplete grid')
    weights = np.ones(n+1)
    weights[1:-1:2] = 4
    weights[2:-1:2] = 2
    return weights @ rates[::STEPS//n]/(3*n)


def order(start, end, globe, other, cost):
    """Signed reductions relative to the same standard whole-path cost."""
    a, b, g, o = [float(x@x/cost) for x in (start, end, globe, other)]
    return dict(total=a-b, globe_first=a-g, globe_last=o-b, other_first=a-o,
                other_last=g-b, interaction=g+o-a-b)


def trace(point, target, evaluate):
    delta = target-point
    rows = [evaluate((1-t)*point+t*target, delta) for t in np.linspace(0., 1., STEPS+1)]
    slow = np.array([height.slow(r[2::3]) for r, _ in rows])
    rates = np.array([height.slow(d[2::3]) for _, d in rows])
    costs = [float(r@r) for r, _ in rows]
    corners = []
    for first in (True, False):
        x = point.copy()
        part = slice(-3, None) if first else slice(None, -3)
        x[part] = target[part]
        corners.append(height.slow(evaluate(x, delta)[0][2::3]))
    matches = {'linear':height.match(slow[0], slow[-1], rates[0])}
    for n in (2, 4, 8):
        matches[str(n)] = height.match(slow[0], slow[-1], integrate(rates, n))
    departures = [height.match(slow[0], slow[i], rates[0]*i/STEPS) for i in range(1, STEPS+1)]
    return dict(matches=matches, departures=departures, costs=costs,
                order=order(slow[0], slow[-1], *corners, costs[0]),
                slow_energy=[float(x@x) for x in slow]), rows


def _evaluate(task, context):
    recoverable.project_root(context.root)
    key = task['identity']
    def read(label):
        return json.loads(context.input_path(label).read_bytes())
    case, = [c for c in read('cases')['cases'] if c['segment_id'] == key]
    prior = read('prior')['results'][key]['data']
    reference = read('height')['results'][key]['data']['height']
    endpoints = read('endpoints')
    values, times, gps, source = size.known.load_stretch(task, context)
    if (source != prior['provenance'] or len(times) != prior['epochs'] or
            not np.allclose(np.diff(times), 1, atol=1e-8, rtol=0)):
        raise ValueError('changed flight evidence')
    lib, build = load_directional(context.root/'shards'/f'{context.shard:03d}'/'kernels')
    if build['parent'] != prior['measured']['source_sha256']:
        raise ValueError('changed parent')
    kernel = height.replay.phases.kernels(context)['kernel']
    problem, _ = measured.build_measured(values, times, gps, 3., measured.STANDARD, kernel=kernel,
        function=lib.ilvis0_tangent, setter=lib.ilvis0_set_measured, reserve=context.charge)
    point = problem.point(case['saved']['normalized_parameters'], measured.STANDARD)
    names = list(problem.bounds.active)
    context.charge(bound_calls=1, bound_steps=1)
    starts = {}
    for item in size.tasks(dict(cases=[case])):
        record, label = endpoints[item['identity']], item['start']
        if names != record['active_parameters'] or names != case['saved']['active_parameters']+list(size.NAMES):
            raise ValueError('changed columns')
        result, rows = trace(point, np.array(record['normalized_parameters']),
                             lambda x, d: sweep(problem, lib, x, d))
        for i, anchor in [(0, 'standard'), (-1, label)]:
            if (not np.isclose(result['costs'][i], prior['endpoints'][anchor]['cost'], rtol=1e-6, atol=0)
                    or not np.allclose(rows[i][0][2::3], reference['weighted_height'][anchor],
                                       rtol=1e-6, atol=1e-8)):
                raise ValueError('changed saved endpoint')
        expected = reference['starts'][label]['components']['total']
        if not np.allclose(height.slow(rows[0][1][2::3]), expected, rtol=1e-6, atol=1e-8):
            raise ValueError('changed initial tangent')
        starts[label] = result
    if set(starts) != {'low', 'high'}:
        raise ValueError('missing endpoint')
    context.save('diagnosis.json', dict(date=case['date'], starts=starts, build=build))
    return dict(passed=True, scientific_decision='abstain', observed_fit_starts=0, date=case['date'])


evaluate = recoverable.guarded(_evaluate)


def tasks():
    rows = height.tasks()
    for row in rows:
        row['limits'].update(native_calls=CALLS, packet_visits=CALLS*row['native_packets'])
    return rows


if __name__ == '__main__':
    if sys.argv[1] not in ('request', 'prepare', 'report'):
        raise SystemExit('Run the native stage through lll.studies as a user service.')
    print(stage(sys.argv[1], 'steps', 'analysis/lll/flight_steps.py', TESTS,
          'Quadrature and order of slow height changes on saved 27-date paths', INPUTS, tasks(),
          workers=2, wall=2400, seeds=('analysis/lll/ilvis0_tangent.cpp', 'analysis/lll/ilvis0_native.c',
          'analysis/tests/test_task_resume.py', 'analysis/tests/test_ilvis0_measured_globe.py')))
