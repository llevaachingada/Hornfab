import sys, json, numpy as np
rows = {'4086':'runs/20261211T144842Z-screen-f95f7c/verify/designs/4086770a3c43',
        '5f97':'runs/20261211T144842Z-screen-f95f7c/verify/designs/5f97d52b0b2d',
        '7b8c':'runs/20261211T144842Z-screen-f95f7c/verify/designs/7b8c0a55d1f3',
        'd186':'runs/20261211T022459Z-screen-c0ec91/verify/designs/d18619ed243c',
        'c0c6':'runs/20261211T011003Z-screen-24eb2d/verify/designs/c0c68e441525',
        '31fa':'runs/20261211T003653Z-screen-b5551e/verify/designs/31fa70323106'}
print('measured/predicted -6 dB width below the knee (width >= plateau+10 deg and < 170 deg), K=25e6 vs patent A=0.9B (K/0.9)')
for k, D in rows.items():
    m = json.load(open(D+'/metrics.json')); kn = json.load(open(D+'/design.json'))['params']['grid']['knobs']
    f = np.array(m['freqs_hz'])
    s=[k]
    for plane, x in (('V', kn['g_height_mm']), ('H', kn['g_width_mm'])):
        bw = np.array(m[f'bw_{plane.lower()}_deg'])
        band = (f >= 1600) & (f <= 8000) if plane == 'V' else (f >= 900) & (f <= 8000)
        plateau = np.median(bw[band])
        sel = (bw >= plateau + 10) & (bw < 170) & (f < 2000)
        for K, lab in ((25e6, 'K25'), (25e6/0.9, 'A.9B')):
            r = bw[sel] / (K / (x * f[sel]))
            s.append('%s %s med %.3f range %.2f-%.2f (n=%d, %d-%d Hz)' % (plane, lab, np.median(r), r.min(), r.max(), sel.sum(), f[sel].min(), f[sel].max()))
    print(' | '.join(s))
print('height for 50/55 deg V at 900 Hz: K25 %.0f/%.0f mm; A=0.9B %.0f/%.0f mm' % (25e6/(50*900), 25e6/(55*900), 25e6/0.9/(50*900), 25e6/0.9/(55*900)))
