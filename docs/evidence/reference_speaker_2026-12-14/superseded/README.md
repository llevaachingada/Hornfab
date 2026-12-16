Superseded 2026-12-14 22:15 ET. `directivity_returns.py` v1 computed the listening window as ONE scalar (np.mean over frequency, line 49), so its
`erdi_rough` was detrended negative ER, not an ER DI, and `lw_rough_vs_on` was not LW vs on-axis. Its rear-wall group (90-180 deg) was also
non-standard and only +-90 existed in the polars. `directivity_ab.py` compared W1 worst RMS against a proxy sum, not production fitness.
Kept unchanged for audit; do not cite. Replacement: `scripts/directivity_returns.py` (v2) and `data/directivity_returns_v2.*`.
