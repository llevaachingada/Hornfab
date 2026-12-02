# HF950 V3 research basis (2026-12-01)
Scope: inferred CD feeder/bell, not OEM equations. V1/V2 frozen. Read V2_REVERSE_ENGINEERING and V2_PHOTO_REGISTRATION; local research packet stale, partial and misroutes to thin-channel ESP; do not conflate with driver plugs. Existing CD backbone forbids radial constriction; do not reuse its adapter on this feeder. Reuse its C2 smootherstep; reuse Crowe area/aspect native area-mid window, not its monotone aspect schedule (HF950 aspect has an interior extremum). Existing FREEFORM anchors are the output contract, no new registered keys. No solver/mesher/score changes.

| Source | Evidence and applicability | Status |
|---|---|---|
| https://aes.org/publications/elibrary-page/?id=2394 | Keele 1975 CE and midrange narrowing | author abstract |
| https://patents.google.com/patent/US4071112A/en | exponential/conical/secondary bell | primary patent text |
| https://aes.org/publications/elibrary-page/?id=3249 | Henricksen/Ureda 1978 tall mouth, quadric bell | author abstract |
| https://patents.google.com/patent/US4187926A/en | delayed H expansion, narrow feeder | primary patent text |
| https://patents.google.com/patent/US4308932A/en | y=a+bx+cx^n; A=.9B; W=25000/(A F); W'=W/1.5; n=4..6 | primary patent text |
| https://patents.google.com/patent/US4685532A/en | constant relative pseudo-horn areas; vane termination empirical, before feeder outlet; too long causes rough response | primary patent text |
| https://patents.google.com/patent/US4390078A/en | central vane/exponential two-channel progression | primary patent text |
| https://doi.org/10.1121/1.2023520 | matching-section resonances at diffraction slot; separate impedance correction | author abstract |
| https://patents.google.com/patent/US5285025A/en | tangent matched arc/linear and exponential curves | primary patent text |
| https://patents.google.com/patent/US7044265B2/en | positive matched entrance tangent all azimuths and controllable area law | primary patent text |
| https://patents.google.com/patent/US6059069A/en | QT alternate wavefront transformation; not proof of slot design | primary patent text |
| https://aes.org/publications/elibrary/elibrary-page/?id=12743 | Behler/Makarski source velocity distribution matters | author abstract |
| https://pubmed.ncbi.nlm.nih.gov/33765791/ | smoothness/loading/CD optimization | author abstract |
| https://pubmed.ncbi.nlm.nih.gov/40928147/ | rectangular multimodal optimization | author abstract |
| https://pubmed.ncbi.nlm.nih.gov/38546169/ | mounting changes beamwidth | author abstract |
| https://aes.org/publications/elibrary/elibrary-page/?id=23139 | finite enclosure rectangular optimization 2026 | author abstract |
| https://audioxpress.com/article/Test-Bench-RCF-ND950-Neodymium-Compression-Driver-and-HF950-Horn.html | independent ND950/HF950 measurements, not OEM polar test setup | practitioner measurement |
| https://www.rcf-usa.com/en/products/product-detail/hf950 | nominal targets; reference CAD and measured PDF in reference/rcf_hf950_2026-12-01 | OEM |

Numerical sanity: active W=263.39 mm, H=270 mm; Keele scoped 0.9B estimate pattern break ~1172 Hz H and 2058 Hz V, not loading/crossover limits. 27.6 mm slot reaches wavelength equality at 12.43 kHz; at 16k wavelength 21.4 mm, neither slot nor vanes guarantee full bandwidth. At z=117 mm 13.8 x 65.5 mm rounded-rectangle radii, c=7 mm approximate area=3573 mm2 vs 1018 source. V2 already reports 3541 from mesh. V2 real impedance peak 2.052 at 643 Hz followed by 0.313 at 1065 Hz; wide H ~122 at 3311. Do not optimize by J alone. Published reference case from existing biradial dossier: 80x36, 780x780, 815 mm, 48.8 mm source, gap 18 mm at z516; not a scaled HF950.

V3 proposal: hold source, aperture, shell thickness hypothesis and tip photo station. Use smooth signed H entry to slot, area-derived V matching section; log-area slope at source=2tan(a0)/r0; slope at z117 matches tangent of downstream arc. Exact radial section blend via installed native FREEFORM station functions for area inversion; no new section implementation. Same Crowe C2 area_mid window, bias bracket -0.15,0,+0.15; target A monotonic. Bell H slope uses CD backbone C2 ramp to tan(0.9*90/2); secondary power-law term constrained to meet mouth (not OEM law). V circular arc R500 inspired by DXF exterior arc, independent fit through tip/mouth, not claimed exact interior. Numeric samples emitted as FREEFORM [z,r,angle] points; meshed geometry verified independently. Compare same 20 frequencies to V2 and RCF PDF H/V at 2/4/8, loading and axis/diagonal. No new universal gates. For vanes, compute cumulative section-area quantile matching tip fractions, taper ends, evaluate individual open areas and path lengths; avoid straight parallel full-length partitions as assumed by V2. Three OEM visible fins => four channels, patent EV two vanes => three channels, adaptation is hypothesis. Need STEP adapter contract and thin-vane numerical validation before vaned solve. 
