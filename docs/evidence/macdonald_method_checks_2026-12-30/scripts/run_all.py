"""Runs every check of this folder, 4 at a time, and writes results/. About 5 minutes on 4 cores.   run_all.py [EVIDENCE_DIR]"""
import subprocess, sys, os, concurrent.futures as cf
H = os.path.dirname(os.path.abspath(__file__)); O = os.path.join(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(H), 'results'); py = sys.executable
A = '40 95 85 25 .22 2.4 -2.5 0'; B = '40 95 85 0 .21 14.6 7.5 0'; jobs = []
J = lambda out, script, *a: jobs.append((out, script, ' '.join(map(str, a)).split()))
for c in ('half_sine', 's_bend', 'channel_wedge', 'circle_to_square', 'annular_arc'): J('his_shapes.txt', 'his_cases.py', c, O)
for a in ('1 28 1.176', '2 14 1.176', '3 14 1.176', '3 20 1.176', '3 28 1.176', '4 20 1.176', '4 28 1.176', '5.4 20 1.176', '5.4 28 1.176', '5.4 40 1.176', '8 28 1.176', '8 40 1.176', '6 65 1.2'): J('thick_ripple.txt', 'thick_ripple.py', a)
for a in ('0 1.5 0', '10 1.5 1', '10 1.5 0'): J('his_part_in_3d.txt', 'thick_part.py', 'his_ring_to_slot 80 120 100 0 1 0 0 20', a, '1 0 fine')
for a in ('0 4 0 1 0', '3 5.4 1 1 0', '4 3 1 1 0', '4 4 1 1 0', '4 5.4 1 1 0', '5 3 1 1 0', '6 3 1 1 0', '5 4 1 1.1 0', '5 4 1 1 .3', '5 4 1 1 -.3'): J('our_waveshaper_3d.txt', 'thick_part.py', 'curved_slot', A, a, 'fine')
J('our_waveshaper_3d.txt', 'thick_part.py', 'curved_slot', A, '5 4 1 1 0', 'fine121')
for a in ('bend 6', 'ours 4 5', 'ours 5 5', 'ours 6 5', 'ours 8 5', 'ours 6 5 10', 'ours 8 5 20'): J('repeat_loop.txt', 'loop.py', a)
for a in ('0 4 0 1 0', '4 4 1 1 0', '5 4 1 1 0'): J('our_waveshaper_3d.txt', 'thick_part.py', 'flat_slot', B, a, 'fine')
for a in ('10 12.5 0', '12 12.5 0', '15 12.5 0 4', '15 25 0 4', '20 12.5 0 4 6', '20 25 0 4 6', '30 25 0 4 6', '36 25 0 6'): J('plate_channel.txt', 'plate_channel.py', a)
J('', 'plate_channel.py', 'csv', os.path.join(O, 'plate_channel_beam.csv'))
for c in ('40 95 85 25', '60.5 95 85 25', '40 95 85 0', '60.5 95 85 0', '30 95 85 25', '50 95 85 25', '40 165 90 0', '105 165 90 0'): J('waveshaper_start_shapes.txt', 'start_shape.py', c)


def go(j): r = subprocess.run([py, '-W', 'ignore', os.path.join(H, j[1])] + j[2], capture_output=True, text=True, timeout=300); return j, (r.stdout or '').strip() or ('done' if r.returncode == 0 else 'FAILED: ' + r.stderr.strip()[-300:])


with cf.ThreadPoolExecutor(4) as ex: res = list(ex.map(go, jobs))
head = {'thick_ripple.txt': 'share delivered and reflection at 2, 4, 8, 12.7, 16, 20 kHz', 'his_part_in_3d.txt': 'over 40 frequencies from 2 to 20 kHz', 'our_waveshaper_3d.txt': '40 frequencies from 2 to 20 kHz, 121 where it says so. n: ripples, warp: uneven spacing',
        'repeat_loop.txt': '60 frequencies from 2 to 20 kHz, thin sheet. Stretch error against round 1, averaged over one ripple', 'plate_channel.txt': 'dB, mm and beam in degrees at 4, 8, 10, 12.7, 16, 18, 20 kHz', 'waveshaper_start_shapes.txt': 'dB and mm at 2, 4, 6, 8, 10, 12.7, 16, 20 kHz, no ripples'}
for f in dict.fromkeys(j[0] for j in jobs if j[0]):
    with open(os.path.join(O, f), 'w') as h: h.write(head.get(f, '') + '\n' if f in head else ''); h.write('\n'.join(t for j, t in res if j[0] == f) + '\n')
bad = [j for j, t in res if 'FAILED' in t or 'folded' in t]; print(len(jobs), 'runs,', len(bad), 'failed', bad)
