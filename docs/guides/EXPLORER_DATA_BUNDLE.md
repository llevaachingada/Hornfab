# Explorer data bundle

Git does not carry simulation data, so Horn Explorer and Design Intelligence (DI) are empty on a fresh
clone. This bundle (about 72 MB) fills them.

| Included | Not included |
|---|---|
| The current Explorer snapshot and its curves | The full run archive |
| The matching DI index | Older snapshots |
| Three pilot runs that complete the DI walkthrough, and one CAD run that DI refuses | Run files for every other horn |

Every horn in the snapshot can be browsed, compared and diagnosed. Horns outside the four runs have no local
run files, so knob doses, shape preview, Refine and Verify say the source is missing.

## Use it

Get `hornfab-explorer-20261202.zip` from the repo owner, then from the repo root:

```powershell
.venv\Scripts\python.exe tools\data\explorer_bundle.py unpack C:\path\to\hornfab-explorer-20261202.zip
```

```powershell
.venv\Scripts\hornlab-search.exe gui
```

Unpack checks every file's sha256 before writing, writes only under `runs/`, and stops if a different file is
already there. Running it twice is harmless.

Expected sha256 of the 2026-12-08 zip:
`b8660299c0d981fa002caeb977e2e8b0d93336d3da4ae8b86753132a1bf5f6cc`

## Make a new one

```powershell
.venv\Scripts\python.exe tools\data\explorer_bundle.py pack --out C:\path\to\new-bundle.zip
```

It packs whatever `runs/explorer/CURRENT` points to. Check the contents before sharing: the 2026-12-08 scan
found no keys or email addresses, only the owner's Windows folder name in the DI index.
