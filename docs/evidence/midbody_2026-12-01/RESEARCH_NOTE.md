# Does the H mid-body region control the 1.37 kHz dip? Research check before solves (2026-12-01)

Owner request 08:05: research (local + external) before further solves. Stage 1 paused after C1 (control) and M1 (+4 deg).

## What the dip is (dense 1/12-oct grid, v04 + z22/e50/r17.5 waist, rear 4)

H = 82 / 74 / 67 / 65 / 65 / 70 / 76 deg at 1.0 / 1.12 / 1.26 / 1.42 / 1.59 / 1.78 / 2.0 kHz: a broad ~half-octave dip, minimum
65.7 deg at 1.50 kHz. Keele's pattern-control limit for this mouth: f = 25 400 / (80 deg x 0.371 m) ~ 856 Hz; the dip sits at
~1.6x that, where the mouth is ~1.5 wavelengths wide - the classic waistband location.

## Literature (verified-read items are from the repo's 2026-11-25 web report; others abstract/summary level)

- Keele 1975 (AES 1038; verified read in RETURNED_LIP_CD_BACKBONE_WEB_REPORT_2026-11-25.md l.87-112): waistbanding is the
  mid-band narrowing at the transition where the mouth is comparable to the wavelength; his fix is a **secondary mouth flare -
  the last ~1/3 of the conical section moved outward to ~double the included angle**, which "decreases the acoustic source
  size in the frequency range of midrange narrowing". Narrowing can reach 40-50 % of nominal (Kolbrek 2008, verified).
- Henricksen & Ureda 1978 (Manta-Ray, JAES 26(9), abstract): non-radial walls + tall mouth + quadric bell (mouth flare) to
  avoid waistbanding.
- Kolbrek 2008 (verified): reversed-flare/rollback horns (R-OSSE family) are "soft diffraction" horns, unlike hard-diffraction
  CD designs - the R-OSSE rollback already is a mouth flare; its timing is the lever.
- Geddes (OS waveguides, forum + patent US7068805): coverage narrows around 1-2 kHz where the mouth can no longer control it;
  mouth termination sets reflections/HOMs.
- Hughes (Voice Coil 2010 / audioXpress): Keele relation d = K/(theta f), K = 2.54e4 m deg Hz (units: metres).
- Keele's scanned PDF and Kolbrek's 2885 PDF could not be text-extracted in this pass (image scan / no pypdf); no new
  numbers taken from them.

## Local measured precedent (same mechanism class)

`docs/research/typologies/ROLLED_CD_WALL_ANGLE_RESEARCH_2026-11-20.md` sec 3/13: a zero-mean, C2-windowed wall-angle
increment before the roll-on (mouth fixed, neutral bit-exact) on the rolled-CD family. +/-10 deg moved H at 1.07 kHz by
-7/+8 deg. **Back-load (shallower first, steeper later = our negative sign) widened H at 1-2 kHz**; front-load narrowed it.
Cross-band cost: back-load narrowed H 4.3 kHz (69 -> 59 deg) and V 8 kHz. Its conclusion: the mid-body shear cannot change
the roll-on angle; next step a terminal (pre-roll) mouth-angle law.

## Today's data agrees

M1 (+4 deg, steeper-front = the predicted wrong sign): no change at the dip (65-67 deg), slightly narrower at 1.7-2.1 kHz
(68-73 vs 70-76). Mechanism has some authority; the sign matters.

## Consequences for the study

1. Sign: negative (steeper toward the end of the body), per Keele and the precedent.
2. Strength: the dip needs ~+10 deg over half an octave; the precedent's 10 deg moved ~8 deg -> -8 to -12 deg, not +/-4.
3. Position: Keele's lever is the last third of the body before the mouth flare - for the v04 H meridian ~z 100-145 mm.
   The current guard ends support 20 mm before the lip apex (z <= ~127 mm), which refuses that window: the research lever
   overlaps what was declared the protected rolled termination (in R-OSSE the rollback onset is where the wall steepens).
4. Risk to watch: 4-8 kHz H (precedent: -10 deg at 4.3 kHz) and V 8 kHz - the 6.3/8 kHz preservation targets.
