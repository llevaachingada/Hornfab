# Outside research report (one Sonnet agent, web only, 2026-12-29)

Verbatim result of the one outside-research agent the owner allowed. Labels are the agent's own. "Page summary" means it read the page through a summarizer, so check exact numbers before use. The parent session's own checks are in [../FINDINGS.md](../FINDINGS.md) and win where they differ.

## Conclusion

1. Field-first wall synthesis has worked in hardware for gyrotron launchers and optical waveguides. These are iterative correct-the-wall loops, not "find the no-flux surface". The gyrotron case is heavily oversized and single frequency.
2. Kirsch-Kress-type decomposition works numerically on small 2D obstacles, including sound-hard ones. Sound-hard is harder and sometimes fails, and Kress's own survey says decomposition is less accurate than Newton iteration.
3. No one was found using it as a design tool, and no horn or acoustic use of Monge-Ampere or flow lines. "Not found in my searches", not proof it does not exist.
4. Most likely killer (agent's inference): a generic field has no surface with zero complex normal velocity. Zero mean energy flux is not enough.
5. Second killer: one wall from 0.9 to 12.7 kHz, with a throat of 0.09 to 1.3 wavelengths across.
6. Most promising: use the chosen field as a soft target, leave its far-field phase free, fit a wall by least squares, and finish with BEM search.

## Existence (agent's inference, not sourced)

- A rigid wall needs v.n = 0 with v complex and n real, so both Re v and Im v must be tangent to the wall.
- In 2D and round symmetry Re v and Im v must be parallel. That holds only on particular curves, and those curves must also be tangent to v. Generically they are not.
- In 3D the planes spanned by Re v and Im v must join into a surface (Frobenius condition). Generically they do not.
- A mean-energy streamline gives only zero net energy crossing. A wall there would have to be springy (reactive), not rigid.
- Exact exceptions are one-parameter fields (planes, cylinders, spheres), consistent with Putland.

## A. Decomposition and inverse obstacle scattering

| Source | Read level | What it shows | Bearing |
|---|---|---|---|
| Serranho, thesis on the hybrid method, https://d-nb.info/988952734/34 | selected pages | verified: sound-hard, 2D, one plane wave, k=3, exact and 5 % noise; 10 to 15 iterations; "the initial guess is also more important than in the Dirichlet case ... more local minimums" (p.92); the kite fails, "tending to a parallel surface" | Neumann works but is fragile |
| Colton and Kress, Looking Back on Inverse Scattering Theory, https://num.math.uni-goettingen.de/kress/looking-back.pdf | pp.1-13 | verified: stable only as a joint minimization (p.9-10); "the domain of definition of the scattered wave is not known" (p.9); decomposition methods "are less popular than the iterative methods ... since the latter in general yield more accurate reconstructions" (p.10) | The owner's plan is this structure. Use the joint form |
| Borges and Greengard 2014, https://arxiv.org/pdf/1408.5436 | pp.1-10 | verified: sound-soft only; converge at low frequency, then step up; shape detail grows with frequency | Template for one wall at many frequencies |
| Kress and Serranho 2007, sound-hard hybrid | snippet | accuracy comparable to Newton when the start is close | Same message |

## B. Field-first walls built in hardware

| Source | Read level | What it shows | Bearing |
|---|---|---|---|
| Jin et al. 2019, smoothed gyrotron launcher, https://publikationen.bibliothek.kit.edu/1000092676/24865289 | full | verified: 170 GHz, radius 32.5 mm, wall ripple about +-0.2 mm, 96.26 % Gaussian content; smoothing raised the smallest curvature radius from 1.5 to 29 mm with 96 % kept | Real success on a small ripple of a known, very oversized guide |
| Jin, KIT dissertation, https://publikationen.bibliothek.kit.edu/270067871/3814966 | print pp.24-31 | verified: walls are small periodic perturbations | A flare is not a small perturbation |
| Wavefront matching, broadband silicon mode converter, https://opg.optica.org/oe/fulltext.cfm?uri=oe-28-25-38196&id=444179 | snippet | designed at seven wavelengths at once, fabricated and measured | Best evidence for one shape at many frequencies |

Update rules were not verified in a source by the agent.

## C. Ray, optimal transport, flow lines

| Source | Read level | What it shows | Bearing |
|---|---|---|---|
| de Castro, Merigot, Thibert, https://arxiv.org/pdf/1403.0062 | pp.1-3 | verified: point source to any far-field light pattern with one reflector, up to 15,000 paraboloids | One bounce and a point source. A horn has neither |
| Winston and Welford 1979, https://opg.optica.org/josa/abstract.cfm?uri=josa-69-4-536 | snippet | a mirror along a flux flow line leaves the field undisturbed | Ray version of the owner's idea, for incoherent light |
| Winston and O'Gallagher DOE report 2005, https://www.osti.gov/servlets/purl/838024 | pp.i-5 | verified: "placing reflectors along the flow lines of the vector flux" | Theory basis |
| US7460985 | snippet | non-round 3D flow-line designs had not led to practical devices | Against an 80 x 50 flow-line horn, unverified |

No source gave a wavelength-to-size ratio where flow-line design fails. No acoustic use of Monge-Ampere or flow lines was found.

## D. Constant-beam fields and fixed walls

| Source | Read level | What it shows | Bearing |
|---|---|---|---|
| Rogers and Van Buren 1978; Keele CBT | snippet | Legendre-shaded spherical cap gives a frequency-independent beam above a cutoff | Ready target field, round coverage only |
| Putland 1993, https://www.aes.org/e-lib/browse.cfm?elib=6999 | snippet | only planar, cylindrical and spherical coordinates give exact one-parameter waves | No new exact wall shapes |
| US6059069, https://patents.google.com/patent/US6059069A/en | page summary | keeps "the wavefront ... normal to the waveguide boundary"; separate H and V half angles from a common apex | A wavefront-first construction already in print |

No elliptical or rectangular constant-beam cap was found.

## E. Acoustic precedents and the competing approach

| Source | Read level | What it shows | Bearing |
|---|---|---|---|
| Hipperson, Hargreaves, Cox 2026, JAX-BEM, https://arxiv.org/html/2604.21431 | page summary | gradient horn design, 70 x 50, 4 to 18 kHz, 948 elements, about 100 GB per iteration for 20 frequencies; not measured | Nearest competitor |
| US8494815 (Krix), https://patents.google.com/patent/US8494815B2/en | page summary | boundary solver plus surrogate optimizer, round | Forward optimization |
| Kasolis, Wadbro, Berggren 2012, https://people.cs.umu.se/martinb/downloads/Papers/KaWaBe12M.pdf | pp.1-3 | verified: free point-by-point shapes turn ragged, curvature control prevents it | Any synthesized wall needs a smoothness rule |
| Berggren et al. 2024, https://arxiv.org/pdf/2403.17963 | pp.1-3 | verified: equal path length "still does not prevent internal resonances" | Ray rules are not enough near the throat |

## F. Limits

| Source | Read level | What it shows | Bearing |
|---|---|---|---|
| Barnett and Betcke 2008, https://arxiv.org/pdf/0708.3533 | pp.1-4 | verified: "growth in norm of the coefficient vector ... limits the achievable error" (p.2) | Watch the size of the wave coefficients |
| Khankhoje and Shah 2015, https://arxiv.org/pdf/1505.00886 | pp.1-2 | verified, 2D: about 2ka degrees of freedom | 400 mm mouth: about 7 at 0.9 kHz, 93 at 12.7 kHz. 36 mm throat: under 1 and about 8 (agent's estimate) |

## Code found

- https://github.com/jrhip/jax-bem (MIT), differentiable BEM on bempp-cl
- https://github.com/sd-ot/pysdot, semi-discrete optimal transport
- https://github.com/BrunoLevy/geogram (BSD 3-clause, from a snippet)
