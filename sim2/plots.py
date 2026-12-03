import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def plotKPIs(histories: dict, outDir: str = "plots", keys: list[str] | None = None) -> None:
    """
    histories: {etichetta: sim.history}, una voce per simulazione/replica.
    Salva in outDir un grafico per KPI, con una linea per ogni simulazione.
    """
    os.makedirs(outDir, exist_ok=True)
    firstHistory = next(iter(histories.values()))
    keys = keys or list(firstHistory[0][1].keys())

    for key in keys:
        fig, ax = plt.subplots(figsize=(7, 4))
        for label, history in histories.items():
            times = [t for t, _ in history]
            values = [kpi[key] for _, kpi in history]
            ax.plot(times, values, label=label, linewidth=1.2)
        ax.set_title(key)
        ax.set_xlabel("tempo simulato [min]")
        ax.grid(alpha=0.3)
        if len(histories) > 1:
            ax.legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(os.path.join(outDir, f"{key}.png"), dpi=120)
        plt.close(fig)
