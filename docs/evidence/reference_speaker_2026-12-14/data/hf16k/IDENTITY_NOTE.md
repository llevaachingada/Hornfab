# Identity note (2026-12-14 23:35 ET)
`2e92fec2ee09` is one design hash for the 7432 Crowe-X body knobs stored under several driver exits: runs `20261214T174608Z-screen-e27674` (36 mm / 2 deg, S00),
`20261214T174926Z-screen-64a9fb` (36 mm / 14.5 deg, S11) and `20261214T175112Z-screen-310ddd` (25.4 mm / 2 deg). The HF inventory (`hf_inventory*.csv`) keys
observations by path, so these stay separate there, but `hf_inventory_by_hash.csv` aggregates by hash and must not be read as one physical horn for this hash.
Any ledger use keys on (run, hash, exit).
