"""Gate table, budgets A and B, rows saved as they finish."""
import gate220 as g; import pandas as pd; from concurrent.futures import ProcessPoolExecutor, as_completed
if __name__ == "__main__":
    T = ("X04 220/+80", "X08 220/+80"); J = [(n, fc, b, None) for b in "AB" for n in T for fc in (850, 875, 900, 910, 925, 950, 1000)]+[(n, fc, "A", g.CB) for n in T for fc in (850, 875, 900, 950, 1000)]; rows = []
    with ProcessPoolExecutor(12) as ex:
        for k in as_completed([ex.submit(g.job, j) for j in J]): rows.append(k.result()); pd.DataFrame(rows).sort_values(["budget", "window", "case", "fc"]).to_csv(g.OUT/"gate_table.csv", index=False)
    print("DONE")
