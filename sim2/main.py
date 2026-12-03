from Simulation import Simulation, Config
from user import ShoppingCenterArea
from FES import FES


sim_cfg = Config(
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


