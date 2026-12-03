"""Analisi dei risultati salvati da main.py: tabella riassuntiva e grafici (nessuna simulazione qui)."""
import argparse
import csv
import os
from collections import defaultdict

import numpy as np

from plots import plotKPIs, confidenceHalfWidth


def readCsv(path: str) -> list[dict]:
    with open(path, newline='') as f:
        return [{k: float(v) for k, v in row.items()} for row in csv.DictReader(f)]


def main(inDir: str, outDir: str, window: bool = False) -> None:
    os.makedirs(outDir, exist_ok=True)

    # --- tabella riassuntiva: media e IC 95% delle KPI finali tra repliche ---
    # (solo con KPI cumulative: a finestre non esiste una KPI finale)
    if not window:
        final = readCsv(os.path.join(inDir, 'final.csv'))
        kpiNames = [k for k in final[0] if k not in ('rep', 'time')]
        lines = []
        for name in kpiNames:
            values = [row[name] for row in final]
            valid = [v for v in values if not np.isnan(v)]
            mean = float(np.mean(valid)) if valid else float('nan')
            lines.append({'kpi': name, 'mean': mean, 'ci95_halfwidth': confidenceHalfWidth(values),
                          'nReps': len(valid)})
        with open(os.path.join(outDir, 'summary.csv'), 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=['kpi', 'mean', 'ci95_halfwidth', 'nReps'])
            writer.writeheader()
            writer.writerows(lines)
        print(f"{'KPI':34s}{'media':>10s}{'+-IC95':>10s}{'n':>4s}")
        for r in lines:
            print(f"{r['kpi']:34s}{r['mean']:10.3f}{r['ci95_halfwidth']:10.3f}{r['nReps']:4d}")

    # --- grafici: evoluzione temporale delle KPI, una linea per replica + media e IC ---
    byRep = defaultdict(list)
    historyName = 'history_window.csv' if window else 'history.csv'
    for row in readCsv(os.path.join(inDir, historyName)):
        byRep[int(row['rep'])].append((row['time'], {k: v for k, v in row.items() if k not in ('rep', 'time')}))
    plotKPIs({f"rep{r}": h for r, h in byRep.items()}, os.path.join(outDir, 'plots_window' if window else 'plots'))
    print(f"tabella e grafici salvati in {outDir}/")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--in', dest='inDir', default='results')
    parser.add_argument('--out', default='analysis')
    parser.add_argument('--window', action='store_true', help="grafici delle KPI per intervallo")
    args = parser.parse_args()
    main(args.inDir, args.out, args.window)
