import os
import warnings
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# quantili t di Student a due code, 95%, per df = 1..30 (oltre: ~ normale)
_T95 = [12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228,
        2.201, 2.179, 2.160, 2.145, 2.131, 2.120, 2.110, 2.101, 2.093, 2.086,
        2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045, 2.042]


def confidenceHalfWidth(values) -> float:
    """Semi-ampiezza dell'intervallo di confidenza al 95% della media (ignora i NaN)."""
    x = np.asarray(values, dtype=float)
    x = x[~np.isnan(x)]
    n = len(x)
    if n < 2:
        return float('nan')
    t = _T95[n - 2] if n - 1 <= 30 else 1.96
    return float(t * x.std(ddof=1) / np.sqrt(n))


def plotKPIs(histories: dict, outDir: str = "plots", keys: list[str] | None = None) -> None:
    """
    histories: {etichetta: sim.history}, una voce per replica; tutte le repliche devono
    avere gli stessi istanti di campionamento.
    Salva in outDir un grafico per KPI: linee sottili = singole repliche,
    linea spessa = media tra repliche, banda = intervallo di confidenza al 95% (>= 2 repliche).
    """
    os.makedirs(outDir, exist_ok=True)
    firstHistory = next(iter(histories.values()))
    keys = keys or list(firstHistory[0][1].keys())
    times = [t for t, _ in firstHistory]

    for key in keys:
        data = np.array([[kpi[key] for _, kpi in h] for h in histories.values()], dtype=float)
        fig, ax = plt.subplots(figsize=(7, 4))
        for row in data:
            ax.plot(times, row, color='tab:blue', alpha=0.3, linewidth=0.8)
        if np.isnan(data).all():
            ax.text(0.5, 0.5, "nessun dato (evento mai avvenuto)", ha='center',
                    va='center', transform=ax.transAxes)
        else:
            with warnings.catch_warnings():
                warnings.simplefilter('ignore', RuntimeWarning)    # colonne tutte NaN
                mean = np.nanmean(data, axis=0)
            ax.plot(times, mean, color='tab:blue', linewidth=2, label='media repliche')
            if len(data) > 1:
                half = np.array([confidenceHalfWidth(data[:, i]) for i in range(data.shape[1])])
                ax.fill_between(times, mean - half, mean + half, color='tab:blue', alpha=0.2,
                                label='IC 95%')
                ax.legend(fontsize=8)
        ax.set_title(key)
        ax.set_xlabel("tempo simulato [min]")
        ax.grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(os.path.join(outDir, f"{key}.png"), dpi=120)
        plt.close(fig)


def welchSmooth(y, w: int) -> np.ndarray:
    """
    Media mobile di Welch di una serie y (media tra repliche di ogni intervallo), finestra w.
    Per l'elemento i (da 0) usa gli elementi da i-h a i+h con h = min(i, w):
    all'inizio la finestra e' piu' stretta, poi e' di 2w+1 elementi centrati su i.
    Restituisce solo i primi len(y)-w elementi (oltre, la finestra uscirebbe dai dati).
    """
    y = np.asarray(y, dtype=float)
    return np.array([y[i - min(i, w): i + min(i, w) + 1].mean() for i in range(len(y) - w)])


def plotWelch(times: list[float], data: np.ndarray, key: str, windowSizes: list[int],
              outDir: str = "welch") -> None:
    """
    data: matrice (repliche x intervalli) della KPI a finestre, ottenuta con warm-up = 0.
    Salva in outDir un grafico: media tra repliche (grigio) e la sua media mobile di Welch
    per ogni w in windowSizes. Il warm-up si sceglie dove le curve lisce diventano piatte.
    """
    os.makedirs(outDir, exist_ok=True)
    mean = data.mean(axis=0)
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(times, mean, color='gray', alpha=0.4, linewidth=0.8, label='media repliche')
    for w in windowSizes:
        ax.plot(times[:len(mean) - w], welchSmooth(mean, w), linewidth=1.6, label=f'Welch w={w}')
    ax.set_title(f"{key} (Welch, {len(data)} repliche)")
    ax.set_xlabel("tempo simulato [min]")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(outDir, f"{key}.png"), dpi=120)
    plt.close(fig)
