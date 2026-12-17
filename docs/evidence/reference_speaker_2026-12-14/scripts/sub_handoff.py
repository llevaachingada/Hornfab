"""80 Hz subwoofer handoff, complex summation (owner direction item 5). Analog models, CPU only, no driver data beyond alignment class.
Main low end = vented-box natural response modelled as a 4th-order Butterworth (B4) high-pass at its F3 (40-110 Hz) [model class, not a driver].
Sub = sealed box, 2nd-order HP Q 0.707 at 28 Hz (well below the handoff). DSP: LR4 at 80 Hz on both, optional sub delay and polarity.
Two main-channel strategies: (a) LR4 electrical HP on top of the box ('stacked'); (b) acoustic target: electrical filter = LR4_80 / box (Linkwitz-transform),
which makes the acoustic HP an exact LR4 when the box allows it, at the cost of EQ boost (reported) and cone excursion (not modelled here).
Reported: incremental LR4 group delay at DC (cf. owner's 5.625 ms), best sub delay and polarity, sum deviation 40-200 Hz vs flat, worst dip, boost needed."""
import numpy as np; from scipy import signal
f = np.geomspace(20, 400, 2000); w = 2*np.pi*f
def resp(b, a): return signal.freqs(b, a, worN=w)[1]
def bw(n, fc, kind): b, a = signal.butter(n, 2*np.pi*fc, kind, analog=True); return resp(b, a)
lr4 = lambda fc, kind: bw(2, fc, kind)**2
gd0 = 2*np.sqrt(2)/(2*np.pi*80)*1e3
ph = np.unwrap(np.angle(lr4(80, "low"))); gd = -np.gradient(ph, w)*1e3
print(f"LR4 80 Hz low-pass group delay: DC {gd0:.3f} ms (analytic 2*sqrt2/(2 pi fc)); at 40 Hz {np.interp(40, f, gd):.2f}; at 80 Hz {np.interp(80, f, gd):.2f} ms")
sub_nat = bw(2, 28, "high"); m = (f >= 40) & (f <= 200)
print("\nmain box F3 | strategy | sub delay ms | polarity | sum dev RMS dB | worst dip dB | max boost dB (40-200)")
for f3 in (40, 50, 60, 70, 80, 90, 100, 110):
    box = bw(4, f3, "high")
    for name, main in (("stacked", box*lr4(80, "high")), ("acoustic-LR4", lr4(80, "high"))):
        boost = 0.0 if name == "stacked" else float(np.max(20*np.log10(np.abs(lr4(80, "high")/box)[f >= 20])))   # peak of the electrical filter LR4/box, 20-400 Hz
        best = None
        for pol in (1, -1):
            for d in np.arange(-10, 10.01, 0.05):
                s = main + pol*sub_nat*lr4(80, "low")*np.exp(-1j*w*d*1e-3); e = 20*np.log10(np.abs(s[m]))
                k = (np.sqrt(np.mean(e**2)), d, pol, e.min())
                if best is None or k[0] < best[0]: best = k
        print(f"{f3:5d} Hz | {name:12s} | {best[1]:+6.2f} | {'+' if best[2] > 0 else '-'} | {best[0]:.2f} | {best[3]:+.2f} | {boost:.1f}")
