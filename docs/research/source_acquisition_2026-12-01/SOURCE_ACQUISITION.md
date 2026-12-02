# Primary-source acquisition and review — 2026-12-01 (research-basis completion tranche)

Parent-integrator lane. No paid access, no restricted-redistribution copy, no git mutation.
Binaries and extracted text are stored in the ignored `sources/` directory and are **not** part of
the repository. This file is the committed provenance and review record.

## 1. Acquisition ledger (one row per manifestation)

| id | URL / endpoint | identity | local ignored file | hash | rights evidence | availability | access / review |
|---|---|---|---|---|---|---|---|
| SRC-ACQ-MORGANS-2007-ICSV14 | `https://www.acoustics.asn.au/conference_proceedings/ICSV14/papers/p125.pdf` | Morgans, Zander, Hansen, Murphy, *Boundary Element Models of Horn Loaded Loudspeakers*, ICSV14, Cairns, 9–12 Jul 2007 | `sources/Morgans_2007_ICSV14_BEM_Horn_Loudspeakers.{pdf,txt}` | SHA256 `E1EB34762A483224817DB5718B2715331D1827A69DFFBB6023792BEC9A731D18` (258 760 B) | public author conference proceedings, no paywall or licence notice on document | public direct PDF, fetched 2026-12-01 | **full text available; relevant sections read** (abstract, §1, §4.1, results, §3 Conclusions) |
| SRC-ACQ-MORGANS-2005-CH1-4 | item `https://digital.library.adelaide.edu.au/items/df85ba4b-b3b4-420b-8dc5-e7167e9428be`; bitstream `https://digital.library.adelaide.edu.au/server/api/core/bitstreams/3df0e40f-5bf0-4631-8aa2-d9f4c844d5cc/content` | Morgans, *Optimisation techniques for horn loaded loudspeakers*, PhD thesis, University of Adelaide, 2005, handle 2440/41350; file `02chapters1-4.pdf` | `sources/Morgans_2005_Thesis_ch1-4.{pdf,txt}` | SHA256 `F5626B3AE828420F2AFE133881EFA3196B847995213934F2B8970303A5C0F5D2`; DSpace MD5 `28fbd7ff33cd247a0708ebd4cca92303` **verified equal** (2 603 861 B) | repository `dc.provenance`: "made publicly available ... in accordance with its open access policy for student theses. Copyright in this thesis remains with the author" | open access, DSpace REST API, fetched 2026-12-01 | **full text available; relevant sections read** (§2.1 cut-on, §3 modal experiment, §4 numerical methods) |
| SRC-ACQ-MORGANS-2005-CH5-8 | same item; bitstream `https://digital.library.adelaide.edu.au/server/api/core/bitstreams/00520fe9-7423-47a1-9828-a200a9f97dd4/content` | same thesis, `03chapters5-8.pdf` (chapters 5–8 + bibliography) | `sources/Morgans_2005_Thesis_ch5-8.{pdf,txt}` | SHA256 `56A56DFC55814392DA84FAFB13601D0C2393DF1437BCC319D126070694D5A216`; DSpace MD5 `ed0c395c04fbb83cc13a467b3ce45676` **verified equal** (1 438 385 B) | as above | open access, fetched 2026-12-01 | **full text available; sections located, not fully read** (CBT/optimisation chapters surveyed by heading and abstract-level grep) |
| SRC-ACQ-GP-US11626098B2 | `https://patents.google.com/patent/US11626098B2/en` | Oclee-Brown & Dodd, GP Acoustics, *Acoustic waveguides*, US11626098B2, priority 2019-10-09, granted 2023-04-11, also US20210110808A1 | not stored (public HTML read only) | no local manifestation; page identity pinned by publication number + URLs | public patent publication; **construction disclosure only, never performance evidence** | public Google Patents text, fetched 2026-12-01 | **landing/full text available; relevant definitions read** (thin primary surfaces, corrugation path-length correction, area adjustment) |

## 1a. Primary metadata verification (Adelaide DSpace REST API, 2026-12-01)

Three more Morgans items were resolved at the **item-metadata** level (not full text):

| item | primary metadata | consequence |
|---|---|---|
| `297012cf-65e8-4cb0-84a8-7ed4b08962be` (handle 2440/51648) | *EGO shape optimization of horn-loaded loudspeakers*; citation `Optimization and Engineering, 2008; 9(4 Sp. Iss.):361-374`; DOI `10.1007/s11081-007-9029-8`; publisher Springer Netherlands; © Springer 2008 | **Confirms** the prior audit's venue correction: the venue is *Optimization and Engineering*, not *Engineering Optimization*. The owning lane must apply this to its record with this URL as evidence; the parent has not edited `sources.yaml`. |
| `6cae5c94-8f4e-49b7-9afe-1edb33aa2a22` (handle 2440/36492) | *The sound field at the mouth of a horn*, ICSV12, Lisbon, 11–14 Jul 2005, paper 261 | Abstract states source superposition is more efficient than direct BEM **but provides only approximate solutions in the near field**. This is a scope limit on any source-superposition mouth-field claim; it does not affect far-field beamwidth agreement. |
| `eedd8c4e-4b26-470f-947b-890928b07e7c` (handle 2440/44988) | *Boundary element models of horn loaded loudspeakers*, ICSV14 2007, paper 125, pp. www1–www8 | Confirms that the directly fetched `p125.pdf` is the repository's own ICSV14 item (same title/authors/abstract/paper number). Identifies one work, not two independent studies. |

These are `metadata_only` access with a primary landing record; no chapter/bitstream was fetched for
them in this tranche, so no equation or table is claimed from them.

Not acquired / blocked: Salford Worktribe (HTTP 403 Cloudflare browser challenge on both the thesis
and article landings); RWTH record 61507 landing is JavaScript-only through this client and the
guessed direct PDF filename did not resolve. The three Makarski PDFs already in
`docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/sources/` are a separate, HF16k-lane-owned
manifest and are not re-copied here. No paywalled PDF or standard text was requested, acquired or shared.

## 2. What was actually read, and the decided scope

Line locators refer to the ignored extracted-text files; printed page numbers are given where the
extraction shows them. An available PDF is **not** a claim that its equations were verified.

1. **Higher-order-mode cut-on in a rigid circular duct** — `Morgans_2005_Thesis_ch1-4.txt:1091-1121`
   (printed p. 28–29): `fc = 1.84 c / (2 pi a)` for the first higher-order mode; with `c = 343 m/s`,
   throat radius `a = 0.025 m` gives 4020 Hz and mouth radius `a = 0.165 m` gives 610 Hz (Table 2.1).
   Evanescent modes decay below cut-on but still create cross-section pressure variation; the thesis
   quotes Hudde (1989) that HOMs must be considered "even when they cannot propagate". **Scope:**
   rigid-wall circular ducts and the two *axisymmetric* experimental horns. This is a bounded
   theoretical + measured result, **not** a universal driver law and **not** a license to ignore
   circumferential modes in a directional/asymmetric horn. Note the radius convention: 36 mm is a
   *diameter* (a = 18 mm) in the HF16k bracket, which is why its (1,0)/(0,1) cut-ons are ~5.58/11.62 kHz;
   do not mix the two conventions.
2. **Measured modal content** — same file `:3391-3418` (chapter conclusions): ~3500 microphone points
   per horn face; nearly all modal energy in `m = 0` (no circumferential variation) for those
   *axisymmetric* horns; plane-wave propagation ceased above a limiting frequency. This **supports**
   a radial-dominant model only under the tested axisymmetric source and geometry. It does **not**
   support "angular modes are irrelevant" for rectangular/directional geometries where a `cos(2 phi)`
   term can be quarter-even.
3. **Numerical method choice** — `Morgans_2007_ICSV14_BEM_Horn_Loudspeakers.txt:328-359`:
   beamwidth 300–5000 Hz in 50 Hz steps on two axisymmetric horns; direct BEM vs source superposition
   both agreed with experiment; source superposition 15–20× faster (222 s vs 10 s per frequency on an
   Intel P4 1500 MHz); preliminary result of acceptable beamwidth at 3 elements/wavelength vs the
   usual 6. Thesis `ch1-4.txt:3505-3516` records the same 3-vs-6 finding for far-field cases.
   **Scope:** beamwidth of axisymmetric horns in that band; the 3-element result is explicitly
   preliminary and must not be promoted to a general mesh gate. This is a construction/method
   analogue for the repository's `acoustic_method_choice` route, not a validation of HornFab's solver.
4. **Optimisation scope** — thesis abstract and `ch5-8.txt:1113-1188, 1682-1710`: CBT velocity-profile
   concept, least-squares vs constrained-smoothness objectives, surrogate modelling to reduce
   objective evaluations, and a design chart. Robust/constrained optimisation was found preferable;
   spline parameterisation gave better constancy but did not hold the nominal beamwidth. **Scope:**
   velocity-profile and axisymmetric horn optimisation; it does not prove any property of a
   specific HornFab objective version or of a non-axisymmetric family.
5. **GP patent (construction only)** — US11626098B2 defines a thin primary-surface waveguide, local
   path-length corrections (corrugations) to equalise low-frequency wave speed, and independent
   adjustment of wavefront area via primary-surface spacing. Useful as a **prior-art construction
   identity** for thin-channel/corrugation work. No performance figure from the patent is carried
   into any claim.

## 3. Consequence for the knowledge layer

- These manifestations resolve the previously recorded "absent from checkout" state for the Morgans
  thesis, Morgans BEM 2007 paper and GP US11626098B2/US20210110808A1 *at the landing and local-copy
  level*. `docs/knowledge/sources.yaml` is owned by the HF16k lane; the parent has **not** edited it.
  Its owning lane must promote access levels only with these hashes and the section locators above.
- The cut-on arithmetic and modal-scope limits in §2 are the primary basis for reconciling KH-017
  and KH-018. Correcting claim prose is a scoped HF16k-lane change, not a parent overwrite.
- No new database, embeddings, GUI or production scoring change was introduced.
