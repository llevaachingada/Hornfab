"""C4 lane/cancellation invariants and C5 bounded GUI/dry-run behaviour."""
from __future__ import annotations

import json
import os
import subprocess
import threading
import time
from pathlib import Path

import numpy as np
import pytest

from b8_fake_study import (CanonicalJournal, CoupledEvaluator, SNAPSHOT, canonical,
                           seeded_package)
from hornlab_search.dataset.store import DatasetStore
from hornlab_search.gui import data_studies
from hornlab_search.gui.server import App
from hornlab_search.gui.study_jobs import (
    StudyJobError,
    StudySolveDesignJobs,
    read_solve_ledger,
)
from hornlab_search.studies import cli
from hornlab_search.studies.lanes import StudyLane
from hornlab_search.studies.runner import run_package
from hornlab_search.studies.service import StudyService

ROOT = Path(__file__).resolve().parents[1]
STUDY_MODULES = [
    Path('hornlab_search/studies/schema.py'),
    Path('hornlab_search/studies/store.py'),
    Path('hornlab_search/studies/service.py'),
    Path('hornlab_search/studies/runner.py'),
    Path('hornlab_search/studies/lanes.py'),
    Path('hornlab_search/studies/reconcile.py'),
    Path('hornlab_search/studies/package.py'),
    Path('hornlab_search/studies/cli.py'),
    Path('hornlab_search/gui/study_jobs.py'),
]
FORBIDDEN_CLEANUP = ('gpu-clean', 'clear_stale_hosts', 'taskkill',
                     'subprocess.Popen', 'subprocess.run', 'os.kill',
                     '.terminate(', '.kill(')
#: The trusted executor adapter for ``solve_design`` is deliberately NOT study code: it owns the
#: one bounded child launch, and the guard below proves it can do nothing else to the host.
STUDY_EXEC_ADAPTER = Path('hornlab_search/gui/study_verify_exec.py')
DESIGN = 'abc12345'


def _lane(tmp_path):
    return StudyLane(
        runs_root=tmp_path / 'runs',
        cpu_cache=tmp_path / 'cache' / 'cpu',
        gpu_cache=tmp_path / 'cache' / 'gpu',
        cpu_dataset=tmp_path / 'dataset' / 'cpu',
        gpu_dataset=tmp_path / 'dataset' / 'gpu',
    )


def test_cpu_lane_lock_ownership_and_env_restore(tmp_path):
    lane = _lane(tmp_path)
    package = {'study_id': 'study-cpu', 'lane': 'cpu'}
    before = {key: os.environ.get(key) for key in
              ('HORNLAB_BEAT_WORKER_DIR', 'JULIA_NUM_THREADS',
               'HORNLAB_CPU_LANE_LOCK_OWNER')}
    with lane.owned('cpu', package):
        assert lane.runtime['lane'] == 'cpu'
        assert lane.runtime['cache_dir'] == (tmp_path / 'cache' / 'cpu').resolve()
        assert lane.runtime['dataset_dir'] == (tmp_path / 'dataset' / 'cpu').resolve()
        assert (tmp_path / 'runs' / '.cpu.lane.lock').is_file()
        assert not (tmp_path / 'runs' / '.gpu.lock').exists()
        assert os.environ['HORNLAB_BEAT_WORKER_DIR'] == str(
            (tmp_path / 'runs' / 'lanes' / 'cpu' / 'workers').resolve())
        assert os.environ['JULIA_NUM_THREADS'] == '12'
        assert os.environ['HORNLAB_CPU_LANE_LOCK_OWNER'] == str(os.getpid())
    assert not (tmp_path / 'runs' / '.cpu.lane.lock').exists()
    for key, value in before.items():
        assert os.environ.get(key) == value


def test_no_nested_lane_lock_and_unknown_lane_refused(tmp_path):
    first = _lane(tmp_path / 'a')
    second = _lane(tmp_path / 'b')
    with first.owned('cpu', {'study_id': 's1', 'lane': 'cpu'}):
        with pytest.raises(RuntimeError, match='another study lane'):
            with second.owned('gpu', {'study_id': 's2', 'lane': 'gpu'}):
                pass
        with pytest.raises(RuntimeError, match='another study lane'):
            with first.owned('cpu', {'study_id': 's3', 'lane': 'cpu'}):
                pass
        assert not (tmp_path / 'a' / 'runs' / '.gpu.lock').exists()
    with pytest.raises(ValueError, match='explicit matching lane'):
        with first.owned('gpu', {'study_id': 's4', 'lane': 'cpu'}):
            pass


def test_cancellation_never_calls_gpu_clean_or_kills_processes(tmp_path, monkeypatch):
    service, sid, _, package = seeded_package(tmp_path / 'registry')
    journal = CanonicalJournal(service)
    evaluator = CoupledEvaluator()

    def cancel_after_evaluate(candidate, result):
        journal.cancel(package['package_id'], 'cancel-after-evaluate')
    evaluator.on_evaluate = cancel_after_evaluate

    spawned = []
    def forbidden(*args, **kwargs):
        spawned.append((args, kwargs))
        raise AssertionError('cancellation must not spawn or kill processes')
    monkeypatch.setattr(subprocess, 'Popen', forbidden)
    monkeypatch.setattr(subprocess, 'run', forbidden)
    monkeypatch.setattr(os, 'kill', forbidden)

    result = run_package(package, evaluator, _lane(tmp_path), journal)
    # The safety invariant is that cancellation stops work without host/process
    # cleanup, no extra attempt, and no respawn.  The exact stop label is covered
    # separately in test_b8_regressions.py (currently reported as "stale").
    assert result['status'] in {'cancelled', 'stale'}
    assert journal.cancelled(package['package_id']) is True
    assert evaluator.evaluate_calls == 1
    assert spawned == []


def test_study_modules_have_no_host_cleanup_or_process_kill_paths():
    root = Path(__file__).resolve().parents[1]
    hits = []
    for relative in STUDY_MODULES:
        text = (root / relative).read_text(encoding='utf-8')
        for token in FORBIDDEN_CLEANUP:
            if token in text:
                hits.append((relative.as_posix(), token))
    assert hits == [], f'study path can touch hosts/processes: {hits}'


#: The executor adapter is allowed exactly one bounded child launch, so ``subprocess.Popen`` is
#: counted rather than banned; everything that could touch ANOTHER process stays forbidden.
FORBIDDEN_HOST_SIGNALS = ('gpu-clean', 'clear_stale_hosts', 'taskkill',
                          'subprocess.run', 'os.kill', '.terminate(', '.kill(')


def test_study_executor_adapter_has_no_host_cleanup_or_kill_paths():
    """Moving the launch out of the study module must not smuggle in host cleanup."""
    text = (ROOT / STUDY_EXEC_ADAPTER).read_text(encoding='utf-8')
    hits = [token for token in FORBIDDEN_HOST_SIGNALS if token in text]
    assert hits == [], f'executor adapter can touch hosts/processes: {hits}'
    # Exactly ONE reviewed child launch: the ordinary CLI verify body, never a shell string.
    assert text.count('subprocess.Popen') == 1
    assert '"verify"' in text
    assert 'CREATE_NO_WINDOW' in text


def test_solve_design_cancel_is_ledger_only_with_no_process_signal_path():
    """The owner rule: a cancelled solve is a ledger transition, never a terminated child.

    The verify child holds the GPU lane; the GUI must let it finish and release.  This pins
    the cancellation method (and the lookup the server routes through) against acquiring any
    signal/kill/cleanup path, and keeps the whole study-jobs module free of them.
    """
    import inspect
    cancel_src = inspect.getsource(StudySolveDesignJobs.cancel)
    assert [t for t in FORBIDDEN_HOST_SIGNALS if t in cancel_src] == []
    owns_src = inspect.getsource(StudySolveDesignJobs.owns_job)
    assert [t for t in FORBIDDEN_HOST_SIGNALS if t in owns_src] == []
    text = (ROOT / 'hornlab_search/gui/study_jobs.py').read_text(encoding='utf-8')
    assert [t for t in FORBIDDEN_CLEANUP if t in text] == []


def _study_registry(tmp_path):
    """A real study registry with one measured physical observation for DESIGN."""
    service = StudyService(tmp_path / 'registry')
    config = ROOT / 'examples' / 'osse_baseline.yaml'
    created = service.create_study({
        'protocol': 'bo-study-v1.1', 'question': 'b8 solve guard',
        'policy': {'proposal_policy': 'scalar'},
        'task': {'config': str(config)}}, 'create')
    sid = created['id']
    payloads = {
        'snapshot': {'task': {'config': str(config)}},
        'results': {'status': 'pool_exhausted', 'observations': [{
            'candidate': {'design_hash': DESIGN, 'kind': 'screen',
                          'params': {'L_mm': 120.0}},
            'result': {'design_hash': DESIGN, 'kind': 'screen', 'observed_j': 2.5,
                       'physical_measurement': True, 'params': {'L_mm': 120.0}}}]},
    }
    for kind, payload in payloads.items():
        service.attach_artifact(sid, 1, kind, json.dumps(payload).encode(), {}, kind)
    return service, sid


def _solve_request(key='k1'):
    return {'kind': 'solve_design', 'expected_revision': 1,
            'idempotency_key': key, 'design_hash': DESIGN}


def _solve_jobs(service, tmp_path, **kw):
    return StudySolveDesignJobs(service, runs_root=tmp_path / 'runs', root=tmp_path,
                                gpu_busy=lambda: None, **kw)


def _complete_executor(calls, gate=None):
    """A fake verify worker: counts launches, optionally parks, then leaves a measured design."""
    def executor(run_dir, design_hash, env):
        calls.append(design_hash)
        if gate is not None:
            assert gate.wait(5), 'test gate was never released'
        design = run_dir / 'designs' / design_hash
        design.mkdir(parents=True, exist_ok=True)
        (design / 'metrics.json').write_text(json.dumps({'freqs_hz': [100.0]}), encoding='utf-8')
        with (run_dir / 'search.ndjson').open('a', encoding='utf-8') as handle:
            handle.write(json.dumps({'ok': True, 'design_hash': design_hash,
                                     'mode': 'verify', 'objective': 2.4}) + '\n')
        return 0
    return executor


def _wait_until(predicate, timeout=5.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.01)
    return predicate()


def _run_status(bridge, job_id):
    job = (read_solve_ledger(bridge.store_root)['jobs'] or {}).get(job_id) or {}
    return job.get('status')


def test_solve_design_duplicate_submissions_launch_one_worker(tmp_path):
    service, sid = _study_registry(tmp_path)
    calls = []
    bridge = _solve_jobs(service, tmp_path, synchronous=True,
                         runner=_complete_executor(calls))

    first = bridge.submit(sid, _solve_request())
    second = bridge.submit(sid, _solve_request())

    assert first['job_id'] == second['job_id']
    assert second['status'] == 'complete'
    assert calls == [DESIGN]
    assert len(list((tmp_path / 'runs').glob('*'))) == 1
    assert len(read_solve_ledger(service.store.root)['jobs']) == 1


def test_solve_design_concurrent_duplicate_submits_launch_one_worker(tmp_path):
    """The reservation is atomic, so a double click cannot launch two children."""
    service, sid = _study_registry(tmp_path)
    calls, gate = [], threading.Event()
    bridge = _solve_jobs(service, tmp_path, runner=_complete_executor(calls, gate))
    barrier = threading.Barrier(2)
    results, errors = [], []

    def submit():
        try:
            barrier.wait(5)
            results.append(bridge.submit(sid, _solve_request()))
        except Exception as exc:  # noqa: BLE001 - surfaced below, never swallowed
            errors.append(exc)

    threads = [threading.Thread(target=submit) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(5)

    assert errors == []
    assert len(results) == 2
    assert {row['job_id'] for row in results} == {results[0]['job_id']}
    job_id = results[0]['job_id']
    assert len(read_solve_ledger(service.store.root)['jobs']) == 1
    assert _wait_until(lambda: calls == [DESIGN]), calls
    gate.set()
    assert _wait_until(lambda: _run_status(bridge, job_id) == 'complete'), results


def test_solve_design_ambiguous_launch_is_unknown_and_never_relaunched(tmp_path):
    service, sid = _study_registry(tmp_path)
    calls = []

    def dies_after_spawn(run_dir, design_hash, env):
        calls.append(design_hash)
        raise RuntimeError('executor died between create and exec')

    bridge = _solve_jobs(service, tmp_path, synchronous=True, runner=dies_after_spawn)
    job = bridge.submit(sid, _solve_request())

    assert job['status'] == 'unknown'
    assert 'launch outcome unknown: RuntimeError' in job['reason']
    replay = bridge.submit(sid, _solve_request())
    assert replay['job_id'] == job['job_id'] and replay['status'] == 'unknown'
    assert calls == [DESIGN], 'an ambiguous launch must never be retried automatically'
    ledger = read_solve_ledger(service.store.root)
    assert f'{sid}/{DESIGN}' not in ledger['solves']
    meta = json.loads((tmp_path / 'runs' / job['run_id'] / 'run.json').read_text(encoding='utf-8'))
    assert meta['status'] == 'unknown'


def test_solve_design_unavailable_executor_is_a_typed_capability_gap(tmp_path, monkeypatch):
    from hornlab_search.gui import study_verify_exec

    service, sid = _study_registry(tmp_path)

    def unavailable(root, runs_root):
        raise ImportError('study interpreter adapter is not installed')

    monkeypatch.setattr(study_verify_exec, 'default_verify_executor', unavailable)
    bridge = _solve_jobs(service, tmp_path)
    with pytest.raises(StudyJobError) as exc:
        bridge.submit(sid, _solve_request())
    assert exc.value.http_status == 503
    assert 'executor unavailable' in str(exc.value)
    ledger = read_solve_ledger(service.store.root)
    assert ledger['jobs'] == {} and ledger['keys'] == {}
    assert not (tmp_path / 'runs').exists()


def test_solve_design_cancellation_is_ledger_only_and_discards_the_result(tmp_path):
    service, sid = _study_registry(tmp_path)
    calls, started, gate = [], threading.Event(), threading.Event()

    def parked_executor(run_dir, design_hash, env):
        started.set()
        assert gate.wait(5), 'test gate was never released'
        return _complete_executor(calls)(run_dir, design_hash, env)

    bridge = _solve_jobs(service, tmp_path, runner=parked_executor)
    job = bridge.submit(sid, _solve_request())
    assert started.wait(5), 'the worker never reached the executor'
    job = read_solve_ledger(service.store.root)['jobs'][job['job_id']]
    assert job['run_id'], 'the worker must prepare its run before the child starts'

    cancelled = bridge.cancel(sid, {'job_id': job['job_id'], 'idempotency_key': 'c1'})
    assert cancelled['status'] == 'interrupted'
    # Idempotent: no second transition, no process work.
    assert bridge.cancel(sid, {'job_id': job['job_id'],
                               'idempotency_key': 'c2'})['status'] == 'interrupted'
    assert calls == []

    gate.set()      # the child finishes normally; the GUI never signals it
    run_dir = tmp_path / 'runs' / job['run_id']

    def run_json():
        try:
            return json.loads((run_dir / 'run.json').read_text(encoding='utf-8'))
        except (OSError, ValueError):
            return {}

    assert _wait_until(lambda: run_json().get('status') == 'interrupted'), run_json()
    assert _run_status(bridge, job['job_id']) == 'interrupted'
    assert calls == [DESIGN], 'the child ran to completion and was never killed'
    assert (run_dir / 'designs' / DESIGN / 'metrics.json').is_file(), 'child was not killed'
    assert f'{sid}/{DESIGN}' not in read_solve_ledger(service.store.root)['solves']


def test_solve_design_restart_interrupts_orphans_and_never_relaunches(tmp_path):
    service, sid = _study_registry(tmp_path)
    dead_pid = 0x7FFFFFFF
    ledger = {'version': 1, 'solves': {},
              'keys': {f'{sid}:k1': 'orphan'},
              'jobs': {
                  'orphan': {'job_id': 'orphan', 'study_id': sid, 'design_hash': DESIGN,
                             'status': 'running', 'reason': None, 'run_id': None,
                             'idempotency_key': 'k1', 'pid': dead_pid,
                             'started_utc': '2026-12-02T00:00:00Z', 'finished_utc': None},
                  'live': {'job_id': 'live', 'study_id': sid, 'design_hash': DESIGN,
                           'status': 'running', 'reason': None, 'run_id': None,
                           'idempotency_key': 'k-other', 'pid': os.getpid(),
                           'started_utc': '2026-12-02T00:00:00Z', 'finished_utc': None},
              }}
    (service.store.root / 'study_solve_designs.json').write_text(
        json.dumps(ledger), encoding='utf-8')

    calls = []
    bridge = _solve_jobs(service, tmp_path, runner=_complete_executor(calls))
    jobs = read_solve_ledger(service.store.root)['jobs']
    assert jobs['orphan']['status'] == 'interrupted'
    assert 'GUI process ended' in jobs['orphan']['reason']
    assert jobs['live']['status'] == 'running', 'a live GUI-owned solve must not be reconciled away'

    replay = bridge.submit(sid, _solve_request('k1'))
    assert replay['status'] == 'interrupted' and replay['job_id'] == 'orphan'
    assert calls == [], 'a restart must never relaunch an orphaned solve'
    with pytest.raises(StudyJobError) as exc:
        bridge.submit(sid, _solve_request('k-new'))
    assert exc.value.http_status == 409 and 'already active' in str(exc.value)
    assert calls == []


def test_list_and_detail_endpoints_do_not_read_artifact_bytes(tmp_path, monkeypatch):
    service, sid, _ = seeded_package(tmp_path / 'registry')[:3]
    app = App(tmp_path, runs=tmp_path / 'runs', study_service=service)
    reads = []
    original = service.store.read_artifact

    def counted(sha):
        reads.append(sha)
        return original(sha)

    monkeypatch.setattr(service.store, 'read_artifact', counted)
    listing = app.get('/api/studies', {})
    assert listing['studies'][0]['id'] == sid
    assert set(listing['studies'][0]) <= {
        'id', 'study_id', 'name', 'question', 'revision', 'spec_revision', 'status', 'readiness',
        'root', 'root_label'}
    assert 'spec' not in listing['studies'][0]
    detail = app.get(f'/api/studies/{sid}', {})
    assert detail['id'] == sid and detail['revision'] == 1
    assert reads == [], 'list/detail views must not load snapshot/model/proposal bytes'

    # A direct endpoint-ready summary also refuses to carry arbitrary artifact data.
    summaries = data_studies.study_summaries(
        [{'id': sid, 'name': 'fixture', 'revision': 1, 'readiness': {'stages': {}},
          'data': {'npz': 'must-not-appear'}, 'npz_arrays': [1, 2, 3]}])
    assert summaries == [{'id': sid, 'name': 'fixture', 'revision': 1,
                          'readiness': {'stages': {}}}]


def test_dry_run_spawns_zero_processes_and_writes_zero_acoustic_records(tmp_path, monkeypatch, capsys):
    root = tmp_path / 'run-root'
    root.mkdir()
    package = seeded_package(tmp_path / 'registry')[3]
    (root / 'package.json').write_text(canonical(package), encoding='utf-8')

    spawned = []
    def forbidden(*args, **kwargs):
        spawned.append((args, kwargs))
        raise AssertionError('dry-run must not spawn a solve process')
    monkeypatch.setattr(subprocess, 'Popen', forbidden)
    monkeypatch.setattr(subprocess, 'run', forbidden)
    monkeypatch.setattr(os, 'kill', forbidden)
    monkeypatch.setattr(DatasetStore, 'append', forbidden)
    monkeypatch.setattr(DatasetStore, 'append_traces', forbidden)
    monkeypatch.setattr(np, 'savez', forbidden)
    monkeypatch.setattr(np, 'savez_compressed', forbidden)

    code = cli.main(['run', '--root', str(root), '--package', 'package.json', '--dry-run'])
    captured = capsys.readouterr()
    assert code == 0, captured.out + captured.err
    payload = json.loads(captured.out.strip().splitlines()[-1])
    assert payload['ok'] is True and payload['status'] == 'dry_run'
    assert payload['package_id'] == package['package_id']
    assert spawned == []
    assert not (root / 'studies.sqlite3').exists()
    assert not (root / 'artifacts').exists()

    # The runner dry-run exits before any evaluator/lane capability is consulted.
    evaluator = CoupledEvaluator()
    result = run_package(package, evaluator, None, None, dry_run=True)
    assert result['status'] == 'dry_run'
    assert evaluator.evaluate_calls == 0


def test_study_page_disposal_and_stale_revision_response(tmp_path):
    module = Path(__file__).resolve().parents[1] / 'hornlab_search/gui/static/studies.js'
    script = tmp_path / 'b8_gui.mjs'
    script.write_text(r'''
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
const src = await readFile(process.argv[2], "utf8");
const m = await import("data:text/javascript;base64," + Buffer.from(src).toString("base64"));

// ---- disposal clears both poll intervals (metadata poll + heavy live poll)
let tick = null, cleared = 0, armed = 0;
const realSet = globalThis.setInterval, realClear = globalThis.clearInterval;
globalThis.setInterval = (fn, ms) => { armed++; tick = fn; return 41; };
globalThis.clearInterval = h => { assert.equal(h, 41); cleared++; };
const root = {innerHTML:"", addEventListener(){}, removeEventListener(){}, contains(){return true;}};
const api = {getStudy:async () => ({id:"study1", revision:1}),
             getPanel:async () => ({phase:"overview",status:"ready",revision:1,data:{}})};
const dispose = m.mountStudy(root,{studyId:"study1",phase:"overview",api,pollMs:0.5});
await new Promise(r => setImmediate(r));
assert.equal(armed, 2);   // metaTimer (draft/terminal watch) + the heavy poll
assert.equal(typeof tick, "function");
dispose();
assert.equal(cleared, 2); // dispose() must clear both, not just the heavy poll
globalThis.setInterval = realSet; globalThis.clearInterval = realClear;

// ---- a late stale response cannot overwrite the newer revision
const resolvers = [];
const call = kind => new Promise(resolve => resolvers.push({kind, resolve}));
let tick2 = null;
globalThis.setInterval = fn => { tick2 = fn; return 42; };
globalThis.clearInterval = () => {};
const mountRoot = {innerHTML:"", addEventListener(){}, removeEventListener(){}, contains(){return true;}};
const staleApi = {getStudy:() => call("study"), getPanel:() => call("panel")};
const dispose2 = m.mountStudy(mountRoot,{studyId:"study1",phase:"overview",api:staleApi,pollMs:5000});
await new Promise(r => setImmediate(r));   // refresh #1 pending at resolvers[0..1]
tick2();                                    // a slow refresh is allowed to finish
await new Promise(r => setImmediate(r));
assert.equal(resolvers.length, 2);           // no repeated abort/restart starvation
dispose2();
const newerApi = {getStudy:async () => ({id:"study1", revision:4}),
 getPanel:async () => ({phase:"overview",status:"ready",revision:4,data:{marker:"newer"}})};
const disposeNew = m.mountStudy(mountRoot,{studyId:"study1",phase:"overview",api:newerApi,pollMs:0});
await new Promise(r => setImmediate(r));
resolvers[0].resolve({id:"study1", revision:3});
resolvers[1].resolve({phase:"overview",status:"ready",revision:3,data:{marker:"older"}});
await new Promise(r => setImmediate(r));
assert.ok(mountRoot.innerHTML.includes("Revision 4"), mountRoot.innerHTML);
assert.ok(mountRoot.innerHTML.includes("newer"), mountRoot.innerHTML);
assert.ok(!mountRoot.innerHTML.includes("older"), mountRoot.innerHTML);
disposeNew();
console.log("b8 gui disposal ok");
''', encoding='utf-8')
    result = subprocess.run(['node', str(script), str(module)],
                            capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stdout + result.stderr
    assert 'b8 gui disposal ok' in result.stdout
