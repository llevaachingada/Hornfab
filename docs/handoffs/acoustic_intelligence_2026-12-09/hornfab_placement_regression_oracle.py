#!/usr/bin/env python3
"""Proposed HornFab system-placement regression contract checker (stdlib only).

NOT a production optimizer or an installed CI test. Use --fixtures to emit
synthetic inputs for an adapter invoking the REAL production generator,
measurement, eligibility and ranker. Run --check OUTPUT.json on results.
--self-test checks the oracle using constructed outputs and intentional
mutations; it does not establish HornFab conformance.

The adapter must not calculate results from the oracle's expectations. Geometry
flags in these fixtures are controlled inputs to the selector; complementary
production tests must compute them from actual synthetic/stored meshes (P06/07),
verify phase conventions, and check stage/solver/view identity (P11).
"""
import argparse
import copy
import json
import math
from pathlib import Path

FREQS = list(range(700, 1251, 25))
# Convention exp(+jωt): horn transfer leads woofer by tau, so adding a
# signed horn delay tau aligns these equal-magnitude synthetic channels.

def make_row(name, horn_y, woofer_y, dz, tau, *, clear=True, support=True,
             acoustic=True, polarity=1):
    phase = None if tau is None else [
        [polarity * math.cos(2 * math.pi * f * tau / 1000),
         polarity * math.sin(2 * math.pi * f * tau / 1000)] for f in FREQS
    ]
    return dict(id=name, horn_axis_y_mm=horn_y, woofer_axis_y_mm=woofer_y,
                horn_dz_mm=dz, exact_clearance_pass=clear,
                mechanical_support_verified=support,
                acoustic_quality_pass=acoustic, frequencies_hz=FREQS,
                horn_complex=phase,
                woofer_complex=[[1.0, 0.0] for _ in FREQS],
                filter_scenario='synthetic_equal_magnitude_branches',
                source_scenario='analytic_reference',
                # These are explicit fixtures, not real measured speaker data.
                )

# Expected values are deliberately independent of any future production metric.
# expected=(eligibility, relative vertical spacing mm, signed required delay ms).
# The expected Pareto sets below are enumerated, not computed by the ranker.
CASES = {
    'spacing': (
        [make_row('close', 350, 150, -30, .10),
         make_row('far', 350, 50, -30, .10)],
        {'close': (True, 200, .10), 'far': (True, 300, .10)}, ['close']),
    'delay_and_signed_depth': (
        [make_row('rear', 350, 150, -100, .05),
         make_row('flush', 350, 150, 0, .30),
         make_row('forward', 350, 150, 25, -.20)],
        {'rear': (True, 200, .05), 'flush': (True, 200, .30),
         'forward': (True, 200, -.20)}, ['rear']),
    'tradeoff_and_dominance': (
        [make_row('close', 350, 150, -20, .30),
         make_row('aligned', 450, 150, -90, .05),
         make_row('dominated', 500, 150, 15, -.40)],
        {'close': (True, 200, .30), 'aligned': (True, 300, .05),
         'dominated': (True, 350, -.40)}, ['close', 'aligned']),
    'admission': (
        [make_row('valid', 350, 100, -25, .10),
         make_row('collision', 250, 150, 0, 0, clear=False),
         make_row('cantilever', 250, 150, 25, 0, support=False),
         make_row('unknown_phase', 250, 150, -25, None),
         make_row('unsafe_acoustic', 250, 150, -30, 0, acoustic=False)],
        {'valid': (True, 250, .10), 'collision': (False, 100, 0),
         'cantilever': (False, 100, 0), 'unknown_phase': (False, 100, None),
         'unsafe_acoustic': (False, 100, 0)}, ['valid']),
    'coordinate_origin': (
        [make_row('origin_a', 350, 150, -20, .10),
         make_row('origin_b', 1050, 850, -20, .10)],
        {'origin_a': (True, 200, .10), 'origin_b': (True, 200, .10)},
        ['origin_a', 'origin_b']),
    'phase_polarity': (
        [make_row('zero', 350, 150, -60, 0),
         make_row('positive', 350, 150, -30, .20),
         make_row('negative_inverted', 350, 150, 30, -.20, polarity=-1)],
        {'zero': (True, 200, 0), 'positive': (True, 200, .20),
         'negative_inverted': (True, 200, -.20)}, ['zero']),
    'all_refused': (
        [make_row('unknown_phase', 350, 150, -20, None),
         make_row('collision', 350, 150, 0, 0, clear=False)],
        {'unknown_phase': (False, 200, None), 'collision': (False, 200, 0)}, []),
}


def fixtures():
    return {'schema': 'proposed_geometry_first_regression_inputs_v1',
            'phase_convention': 'exp(+jωt); positive relative delay on horn',
            'cases': {name: {'candidates': data[0]} for name, data in CASES.items()}}


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def near(got, want, tol, where):
    require(isinstance(got, (int, float)) and not isinstance(got, bool)
            and math.isfinite(got) and abs(got - want) <= tol,
            f'{where}: expected {want} ± {tol}; got {got!r}')


def check(output):
    require(output.get('schema') == 'proposed_geometry_first_regression_outputs_v1',
            'Missing or unsupported test-adapter output schema')
    runs = output.get('cases', {})
    require(set(runs) == set(CASES), 'Missing/extra fixture case; no partial green')
    for name, (inputs, expected, frontier) in CASES.items():
        data = runs[name]
        observed = data.get('evaluated', [])
        ids = [r['id'] for r in observed]
        require(len(ids) == len(set(ids)) and set(ids) == set(expected),
                f'{name}: every fixture, including rejected and rearward, must be evaluated')
        for row in observed:
            cid = row['id']; eligible, spacing, delay = expected[cid]
            where = f'{name}/{cid}'
            require(row.get('eligible') is eligible, f'{where}: invalid eligibility')
            # This is the geometry reference; the selector cannot use absolute y.
            near(row.get('vertical_spacing_mm'), spacing, 1e-6, where + '/spacing')
            input_row = next(r for r in inputs if r['id'] == cid)
            near(row.get('evaluated_dz_mm'), input_row['horn_dz_mm'], 1e-6,
                 where + '/depth')
            if delay is None:
                require(row.get('delay_supported') is False
                        and row.get('relative_delay_ms') is None,
                        f'{where}: unsupported delay cannot become zero')
            elif eligible:
                require(row.get('delay_supported') is True, f'{where}: missing supported delay')
                # 0.005 ms = 1.62° at 900 Hz. Fixture tolerance only, not product limit.
                near(row.get('relative_delay_ms'), delay, .005, where + '/delay')
            # A rejected candidate may stop before phase fitting, so don't demand delay there.
        require(set(data.get('pareto_ids', [])) == set(frontier),
                f'{name}: wrong feasible Pareto frontier; expected {frontier}, '
                f'got {data.get("pareto_ids")}')
        selected = data.get('selected_ids')
        require(isinstance(selected, list) and set(selected) <= set(frontier)
                and bool(selected) == bool(frontier),
                f'{name}: selection empty or outside admissible frontier')
    return len(CASES)


def illustrative_output():
    # Only a known-good SELF-TEST output, intentionally not production code.
    data = {}
    for name, (inputs, expected, frontier) in CASES.items():
        data[name] = {'evaluated': [dict(id=r['id'], eligible=expected[r['id']][0],
            vertical_spacing_mm=expected[r['id']][1], evaluated_dz_mm=r['horn_dz_mm'],
            relative_delay_ms=expected[r['id']][2],
            delay_supported=expected[r['id']][2] is not None) for r in inputs],
            'pareto_ids': list(frontier), 'selected_ids': frontier[:1]}
    return {'schema': 'proposed_geometry_first_regression_outputs_v1', 'cases': data}


def self_test():
    good = illustrative_output()
    check(good)
    def wrong_frontier(d, name, chosen):
        d['cases'][name]['pareto_ids'] = chosen
        d['cases'][name]['selected_ids'] = chosen[:1]
    mutations = {
        'ignore_spacing': lambda d: wrong_frontier(d, 'spacing', ['close', 'far']),
        'ignore_delay': lambda d: wrong_frontier(d, 'delay_and_signed_depth', ['rear', 'flush', 'forward']),
        'positive_only_depth': lambda d: d['cases']['delay_and_signed_depth']['evaluated'].pop(0),
        'absolute_y_as_spacing': lambda d: d['cases']['spacing']['evaluated'][0].update(vertical_spacing_mm=350),
        'ignore_collision': lambda d: d['cases']['admission']['evaluated'][1].update(eligible=True),
        'ignore_support': lambda d: d['cases']['admission']['evaluated'][2].update(eligible=True),
        'unknown_delay_as_zero': lambda d: d['cases']['admission']['evaluated'][3].update(delay_supported=True, relative_delay_ms=0),
        'ignore_acoustic_gate': lambda d: d['cases']['admission']['evaluated'][4].update(eligible=True),
        'phase_sign_flip': lambda d: d['cases']['phase_polarity']['evaluated'][2].update(relative_delay_ms=.20),
        'normalize_phase_away': lambda d: d['cases']['phase_polarity']['evaluated'][1].update(relative_delay_ms=0),
        'select_dominated': lambda d: d['cases']['tradeoff_and_dominance'].update(selected_ids=['dominated']),
        'force_winner_when_all_refused': lambda d: d['cases']['all_refused'].update(selected_ids=['collision']),
    }
    for name, mutate in mutations.items():
        bad = copy.deepcopy(good); mutate(bad)
        try:
            check(bad)
        except AssertionError:
            print('REJECTED', name)
        else:
            raise AssertionError('Oracle failed to detect ' + name)
    print(f'ORACLE SELF-TEST PASS: {len(CASES)} fixtures, {len(mutations)} output mutations rejected; NOT production coverage.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--fixtures', action='store_true', help='Print synthetic input JSON for real-path test adapter')
    mode.add_argument('--check', type=Path, help='Check actual adapter result JSON')
    mode.add_argument('--self-test', action='store_true', help='Test the oracle only, not HornFab')
    args = parser.parse_args()
    if args.fixtures:
        print(json.dumps(fixtures(), indent=2))
    elif args.self_test:
        self_test()
    else:
        count = check(json.loads(args.check.read_text(encoding='utf-8')))
        print(f'OUTPUT CONTRACT PASS: {count} cases. Production coverage additionally requires verified real-path adapter and P01–P14 suite.')


if __name__ == '__main__':
    main()
