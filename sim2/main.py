import argparse
import csv
import dataclasses
import os

from Simulation import Simulation, Config
from user import ShoppingCenterArea


# Configurazione "rilassata" originale: nessuna congestione (abbandoni ~0, code ~0).
# Utile come caso di controllo, non per le KPI di interesse.
base_cfg = Config(
    seed = 42,
    spawn_rate = 1, 
    walk_speed = 60,
     
    # Restaurents parameters
    restaurant_nServer = 10,
    restaurant_tables = {2:10, 3:10, 4:10, 5:10},
    restaurant_meanServiceTime = 5,
    restaurant_stdServiceTime = 5,
    restaurant_meanMealTime = 30,
    restaurant_stdMealTime = 30,
    
    # Parking parameters
    parking_capacity = 100,
    parking_meanTime = 5,
    parking_stdTime = 2,
    
    # Shopping gallery parameters
    shops_n = 5, 
    shops_nServers = [3, 3, 3, 3, 3],
    shops_capacities = [10, 10, 10, 10, 10],
    shops_meanTime = [5, 5, 5, 5, 5],
    shops_stdTime = [1, 1, 1, 1, 1],
    shops_positions = [20, 40, 60, 80, 100],  # metri dall'ingresso, uno per negozio
    shops_meanServiceTime = [4, 4, 4, 4, 4],
    shops_stdServiceTime = [2, 2, 2, 2, 2],
    shops_crowdEffect = 1,
    
    # SuperMarket parameters
    superMarket_nServers = 20,
    superMarket_meanTime = 30,
    superMarket_std = 10,
    superMarket_meanServiceTime = 5,
    superMarket_stdServiceTime = 5,
    superMarket_crowdEffect = 1,
    
    #User parameters
    user_maxGroupSize = 5,
    user_minHurryFactor = 0.5,
    user_maxHurryFactor = 1.5,
    user_minPurchaseProb = 0.2,
    user_maxPurchaseProb = 0.8,
    user_p0 = 0.5,
    user_lossVisited = 0.15,
    user_lossFull = 0.30,
    
    patience_params = {
        ShoppingCenterArea.SUPERMARKET:   (8.0, 4.0),
        ShoppingCenterArea.SHOPS_GALLERY: (5.0, 3.0),
        ShoppingCenterArea.RESTAURANT:    (15.0, 6.0),
        ShoppingCenterArea.PARKING:       (5.0, 2.0),
    },
    area_probs = {
        ShoppingCenterArea.SUPERMARKET:   0.50,
        ShoppingCenterArea.SHOPS_GALLERY: 0.35,
        ShoppingCenterArea.RESTAURANT:    0.15,
    },
    group_size_probs = {1: 0.35, 2: 0.35, 3: 0.15, 4: 0.10, 5: 0.05},
    max_remembered_full_shops = 3,
    walk_to_parking = {
        ShoppingCenterArea.SUPERMARKET:   (3.0, 1.0),
        ShoppingCenterArea.SHOPS_GALLERY: (5.0, 2.0),
        ShoppingCenterArea.RESTAURANT:    (4.0, 1.5),
    }
)


# Configurazione con congestione moderata: parcheggio ~75% occupato, casse e ristorante
# ~60% utilizzati, abbandoni di qualche punto percentuale, negozi piccoli spesso pieni.
sim_cfg = dataclasses.replace(
    base_cfg,
    spawn_rate = 1.5,
    parking_capacity = 80,

    restaurant_nServer = 2,
    restaurant_tables = {2: 4, 4: 3, 5: 2},
    restaurant_meanServiceTime = 2.5,
    restaurant_stdServiceTime = 1.5,

    shops_nServers = [1, 1, 2, 1, 1],
    shops_capacities = [12, 6, 12, 8, 6],
    shops_meanServiceTime = [3, 3, 3, 3, 3],
    shops_stdServiceTime = [1.5, 1.5, 1.5, 1.5, 1.5],

    superMarket_nServers = 3,
    superMarket_meanServiceTime = 5,
    superMarket_stdServiceTime = 3,
)


def runReplications(cfg: Config, nReps: int, simTime: float, warmup: float,
                    sampleEvery: float, outDir: str, window: bool = False) -> None:
    """
    Esegue nReps repliche indipendenti (seed = cfg.seed + i, una nuova Simulation ciascuna)
    e salva i risultati in outDir, senza fare analisi ne' grafici (vedi analysis.py):
      - history.csv: una riga per (replica, istante di campionamento) con tutte le KPI
      - final.csv:   una riga per replica con le KPI a fine simulazione
    Le KPI sono medie cumulative dalla fine del warm-up (window=False).
    Con window=True le KPI sono quelle di ogni intervallo (history_window.csv) e non si
    salva final.csv: a fine run le statistiche sono appena state azzerate.
    """
    os.makedirs(outDir, exist_ok=True)
    historyRows, finalRows = [], []
    for rep in range(nReps):
        sim = Simulation(dataclasses.replace(cfg, seed=cfg.seed + rep))
        sim.run(simTime, warmup=warmup, sampleEvery=sampleEvery, window=window)
        for t, kpi in sim.history:
            historyRows.append({'rep': rep, 'time': t, **kpi})
        if not window:
            finalRows.append({'rep': rep, 'time': sim.time, **sim.getKPIs()})
        print(f"replica {rep + 1}/{nReps} fatta (seed {cfg.seed + rep})")

    historyName = 'history_window.csv' if window else 'history.csv'
    for name, rows in ((historyName, historyRows), ('final.csv', finalRows)):
        if not rows:
            continue
        with open(os.path.join(outDir, name), 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
    print(f"risultati salvati in {outDir}/ (poi: python analysis.py --in {outDir})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Simulazione centro commerciale: repliche")
    parser.add_argument('--reps', type=int, default=10)
    parser.add_argument('--simTime', type=float, default=3000.0, help="durata simulata [min]")
    parser.add_argument('--warmup', type=float, default=500.0, help="transitorio da scartare [min]")
    parser.add_argument('--sampleEvery', type=float, default=100.0, help="passo di campionamento KPI [min]")
    parser.add_argument('--out', default='results')
    parser.add_argument('--window', action='store_true', help="KPI per intervallo invece che cumulative")
    parser.add_argument('--baseline', action='store_true', help="usa base_cfg (senza congestione)")
    args = parser.parse_args()
    runReplications(base_cfg if args.baseline else sim_cfg, args.reps, args.simTime,
                    args.warmup, args.sampleEvery, args.out, args.window)
