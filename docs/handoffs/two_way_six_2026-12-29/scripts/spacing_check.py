"""Page prediction against solve: tuned W3 with the 12-inch at 220 mm and the 10-inch at 190 mm (docs/evidence/vertical_null_2026-12-29, step 2). CPU only, seconds.

    .venv\\Scripts\\python.exe -B docs/handoffs/two_way_six_2026-12-29/scripts/spacing_check.py        (writes data/spacing_check.json)

Same measure and same ideal filters as vertical_null.py: flat and in phase on axis, 48 dB per octave both ways, interference inside 30 / 40 / 60 degrees, share of the +-60 map losing more than 6 dB."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import crossover40 as X, vertical_null as VN


def main():
    S = X.speakers(); q = {n: X.plane(X.engine(S[n]["case"], S[n]["standalone"], False)) for n in ("tune_w3_2", "tune_w3_2S220", "tune_w3_2T190", "W3_10w")}; out = {}
    def say(k, v): out[k] = v; print(f"{k:70s} {v}")
    for fx in (700, 750, 833):
        say(f"12-inch, {fx} Hz: solved at 250", VN.read(q["tune_w3_2"], VN.ideal(q["tune_w3_2"], fx, 8))); say(f"12-inch, {fx} Hz: page, 250 moved to 220 on paper", VN.read(q["tune_w3_2"], VN.ideal(q["tune_w3_2"], fx, 8, 30))); say(f"12-inch, {fx} Hz: SOLVED at 220", VN.read(q["tune_w3_2S220"], VN.ideal(q["tune_w3_2S220"], fx, 8)))
        say(f"10-inch, {fx} Hz: solved at 220, untuned W3", VN.read(q["W3_10w"], VN.ideal(q["W3_10w"], fx, 8))); say(f"10-inch, {fx} Hz: page, 220 moved to 190 on paper", VN.read(q["W3_10w"], VN.ideal(q["W3_10w"], fx, 8, 30))); say(f"10-inch, {fx} Hz: SOLVED at 190, tuned W3", VN.read(q["tune_w3_2T190"], VN.ideal(q["tune_w3_2T190"], fx, 8)))
    (X.H / "data/spacing_check.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf8", newline="\n")


if __name__ == "__main__": main()
