from dataclasses import dataclass
from collections import defaultdict
from typing import Optional

from shop import Shop
from user import User, ShoppingCenterArea
from FES import FES
from event import Event, EventType, SHOP_ID, TABLE_CAP
from restaurant import Restaurant
from parking import Parking
from distributions import *


@dataclass
class Config:
    
    seed: int
    spawn_rate: float
    walk_speed: int
    # Restaurents parameters
    restaurant_nServer: int
    restaurant_tables: dict[int, int]
    restaurant_meanServiceTime: float
    restaurant_stdServiceTime: float
    restaurant_meanMealTime: float
    restaurant_stdMealTime: float
    
    # Parking parameters
    parking_capacity: int
    parking_meanTime: float
    parking_stdTime: float
    
    # Shopping gallery parameters
    shops_n: int
    shops_nServers: list[int]
    shops_capacities: list[int]
    shops_meanTime: list[float]
    shops_stdTime: list[float]
    shops_positions: list[int]
    shops_meanServiceTime: list[float]
    shops_stdServiceTime: list[float]
    shops_crowdEffect: float
    
    # SuperMarket parameters
    superMarket_nServers: int
    superMarket_meanTime: float
    superMarket_std: float
    superMarket_meanServiceTime: float
    superMarket_stdServiceTime: float
    superMarket_crowdEffect: float
    
    # User parameters
    user_maxGroupSize: int
    user_minHurryFactor: float
    user_maxHurryFactor: float
    user_minPurchaseProb: float
    user_maxPurchaseProb: float
    user_p0: float              # probabilità iniziale di continuare a fare shopping
    user_lossVisited: float     # quanto cala p0 per ogni negozio visitato
    user_lossFull: float        # quanto cala p0 per ogni negozio trovato pieno
    
    patience_params: dict[ShoppingCenterArea, tuple[float, float]]   # (media, std) in minuti
    area_probs: dict[ShoppingCenterArea, float]
    group_size_probs: dict[int, float]
    max_remembered_full_shops: int
    
    
    walk_to_parking: dict[ShoppingCenterArea, tuple[float, float]]
    

class Simulation:
    
    def timeBackToParking(self, start: ShoppingCenterArea) -> float:
        mean, std = self.cfg.walk_to_parking[start]
        return lognormal(self.rng, mean, std)

    def timeToShop(self, start: int, dest: int) -> float:
        # start = 0 è l'ingresso della galleria, i negozi vanno da 1 a n
        pos = [0.0] + self.cfg.shops_positions
        distance = abs(pos[dest] - pos[start])
        return distance / self.cfg.walk_speed * self.rng.uniform(0.8, 1.2)

    def __init__(self, cfg: Config):
        User.resetIDs()          # gli ID utente ripartono da 1 a ogni replica
        self.FES = FES()
        self.cfg = cfg
        self.rng = np.random.default_rng(seed=cfg.seed)
        self.superMarket = Shop(0, cfg.superMarket_nServers, cfg.parking_capacity*cfg.user_maxGroupSize,
                                cfg.superMarket_meanTime, cfg.superMarket_std, 
                                cfg.superMarket_meanServiceTime, cfg.superMarket_stdServiceTime, 
                                cfg.superMarket_crowdEffect, self.rng)
        self.restaurant = Restaurant(cfg.restaurant_nServer, cfg.restaurant_tables, 
                                     cfg.restaurant_meanMealTime, cfg.restaurant_stdMealTime,
                                     cfg.restaurant_meanServiceTime, cfg.restaurant_stdServiceTime, self.rng)
        self.parking = Parking(cfg.parking_capacity, cfg.parking_meanTime, cfg.parking_stdTime, self.rng)
        
        self.shops: dict[int, Shop] = {}
        self.shopsAttractivness = zipfAttractiveness(self.rng, cfg.shops_n)
        for i in range(cfg.shops_n):
            shopID = i + 1
            newShop = Shop(shopID, cfg.shops_nServers[i], cfg.shops_capacities[i],
                           cfg.shops_meanTime[i], cfg.shops_stdTime[i], 
                           cfg.shops_meanServiceTime[i], cfg.shops_stdServiceTime[i], cfg.shops_crowdEffect, self.rng)
            self.shops[shopID] = newShop
        
        self.time = 0.0

        # --- statistiche --- #
        self.queues = {'parking': self.parking.spots,
                       'supermarket': self.superMarket.checkOuts,
                       'restaurant': self.restaurant.checkOuts}
        for shopID, shop in self.shops.items():
            self.queues[f'shop{shopID}'] = shop.checkOuts
        self.resetStats()

        self.handlers = {
            EventType.CLIENT_SPAWN:                     self.clientSpawn,

            EventType.PARKING_LEAVE_QUEUE:              self.leaveQueueParking,
            EventType.BACK_TO_PARKING:                  self.leaveParking,

            EventType.SUPERMARKET_ARRIVAL:              self.arrivalToSuperMarket,
            EventType.SUPERMARKET_ARRIVAL_TO_CHECKOUTS: self.arrivalToSuperMarketCheckOut,
            EventType.SUPERMARKET_LEAVE_CHECKOUTS:      self.leaveSuperMarketCheckOuts,
            EventType.SUPERMARKET_LEAVE_QUEUE:          self.leaveSuperMarketQueue,
            EventType.SUPERMARKET_LEAVE:                self.leaveSuperMarket,

            EventType.RESTAURANT_ARRIVAL:               self.arrivalToRestaurant,
            EventType.RESTAURANT_END_SERVICE:           self.leaveRestaurantCheckOuts,
            EventType.RESTAURANT_LEAVE_TABLE:           self.leaveRestaurantTable,
            EventType.RESTAURANT_LEAVE_QUEUE:           self.leaveRestaurantQueue,

            EventType.SHOP_GALLERY_ARRIVAL:             self.arrivalToGallery,
            EventType.SHOP_ARRIVAL:                     self.arrivalToShop,
            EventType.SHOP_ARRIVAL_TO_CHECKOUTS:        self.arrivalToShopCheckOuts,
            EventType.SHOP_LEAVE_CHECKOUTS:             self.leaveShopCheckOuts,
            EventType.SHOP_LEAVE:                       self.shopLeave,
            EventType.SHOP_LEAVE_QUEUE:                 self.shopLeaveQueue,
        }

        # controllo all'avvio: ogni tipo di evento deve avere un handler
        missing = [et.name for et in EventType if et not in self.handlers]
        if missing:
            raise RuntimeError(f"event types without handler: {missing}")


    def initializeSimulator(self) -> None:
        # schedula il primo arrivo: da lì ogni CLIENT_SPAWN schedula il successivo
        self.scheduleSpawn(0.0)


    def clientSpawn(self, time: float, user: User, info: dict):
        self.arrivalToParking(time, user, info)    # il cliente arriva al parcheggio adesso
        self.scheduleSpawn(time)                   # e programma il prossimo arrivo


    def run(self, simTime: float, warmup: float = 0.0,
            sampleEvery: float | None = None, window: bool = False) -> None:
        # sampleEvery: ogni quanti minuti salvare le KPI in self.history
        # window=False -> medie cumulative dalla fine del warm-up
        # window=True  -> KPI di ogni intervallo (le statistiche ripartono a ogni campione)
        self.initializeSimulator()
        statsOn = False
        self.history = []                      # lista di (tempo, dizionario KPI)
        nextSample = warmup + sampleEvery if sampleEvery else float('inf')

        while len(self.FES) > 0:
            ev = self.FES.getEvent()

            if not statsOn and ev.time >= warmup:     # fine del transitorio: azzero le statistiche
                self.resetStats()
                self.statsStart = self.time
                statsOn = True

            while nextSample <= min(ev.time, simTime):      # campioni che cadono prima di questo evento
                self.updateTimeStats(nextSample - self.time)
                self.time = nextSample
                self.history.append((self.time, self.getKPIs()))
                if window:
                    self.resetStats()
                nextSample += sampleEvery

            self.updateTimeStats(min(ev.time, simTime) - self.time)

            if ev.time > simTime:
                self.time = simTime            # gli integrali sono arrivati fino a simTime
                break
            self.time = ev.time
            self.eventCount[ev.eventType] += 1

            handler = self.handlers[ev.eventType]
            handler(ev.time, ev.user, ev.info)
    
    
    def resetStats(self) -> None:
        for q in self.queues.values():
            q.resetStats(self.time)
        self.samples = defaultdict(list)       # campioni per utente
        self.eventCount = defaultdict(int)
        self.fullArea = {shopID: 0.0 for shopID in self.shops}
        self.seatsArea = 0.0                   # integrale dei posti dei tavoli occupati
        self.peopleArea = 0.0                  # integrale delle persone sedute
        self.statsStart = self.time


    def updateTimeStats(self, dt: float) -> None:
        for q in self.queues.values():
            q.busyArea += (q.nServers - q.freeServers) * dt
        for shopID, shop in self.shops.items():
            self.fullArea[shopID] += shop.isFull() * dt
        self.seatsArea += self.restaurant.occupiedSeats * dt
        self.peopleArea += self.restaurant.seatedPeople * dt


    def getKPIs(self) -> dict:
        T = self.time - self.statsStart
        mean = lambda x: sum(x) / len(x) if x else float('nan')
        k = {}
        for name, q in self.queues.items():
            k[f'{name}_abandonProb'] = q.nAbandons / q.nArrivals if q.nArrivals else float('nan')
            k[f'{name}_meanWait'] = mean(q.waits)
            k[f'{name}_meanAbandonWait'] = mean(q.abandonWaits)
            k[f'{name}_utilization'] = q.busyArea / (q.nServers * T)
        k['parking_meanTimeInside'] = mean(self.samples['parking_timeInside'])
        k['restaurant_meanTableWait'] = mean(self.samples['restaurant_tableWait'])
        k['restaurant_seatWaste'] = 1 - self.peopleArea / self.seatsArea if self.seatsArea else float('nan')
        for shopID in self.shops:
            k[f'shop{shopID}_fullFraction'] = self.fullArea[shopID] / T
        k['gallery_meanVisited'] = mean(self.samples['gallery_visited'])
        k['gallery_meanFound_full'] = mean(self.samples['gallery_full'])
        marketEntries = self.eventCount[EventType.SUPERMARKET_LEAVE] + self.eventCount[EventType.SUPERMARKET_ARRIVAL_TO_CHECKOUTS]
        k['supermarket_conversion'] = self.superMarket.checkOuts.nStarted / max(1, marketEntries)
        shopEntries = self.eventCount[EventType.SHOP_LEAVE] + self.eventCount[EventType.SHOP_ARRIVAL_TO_CHECKOUTS]
        k['gallery_conversion'] = sum(s.checkOuts.nStarted for s in self.shops.values()) / max(1, shopEntries)
        return k


    def scheduleSpawn(self, time: float) -> None:
        currentTime = time
        nextSpawnTime = currentTime + exponential(self.rng, self.cfg.spawn_rate)
        newEvent = Event(nextSpawnTime, EventType.CLIENT_SPAWN, User(self.rng, self.cfg))
        self.FES.insertEvent(newEvent)
        
    
    def _park(self, time: float, user: User, info: Optional[dict] = None):
        user.tParked = time
        timeToEntrance = self.parking.timeToPark()
        totalTime = time + timeToEntrance
        dest = user.chooseArea()
        if dest == ShoppingCenterArea.SUPERMARKET:
            newEvent = Event(totalTime, EventType.SUPERMARKET_ARRIVAL, user)
            self.FES.insertEvent(newEvent)
        elif dest == ShoppingCenterArea.SHOPS_GALLERY:
            newEvent = Event(totalTime, EventType.SHOP_GALLERY_ARRIVAL, user)
            self.FES.insertEvent(newEvent)
        elif dest == ShoppingCenterArea.RESTAURANT:
            newEvent = Event(totalTime, EventType.RESTAURANT_ARRIVAL, user)
            self.FES.insertEvent(newEvent)
        else:
            raise ValueError(f"area di destinazione non valida: {dest}")
            
            
    def _backToParking(self, time: float, user: User, start: ShoppingCenterArea):
        if start == ShoppingCenterArea.SHOPS_GALLERY:
            self.samples['gallery_visited'].append(user.visitedShopCounter)
            self.samples['gallery_full'].append(user.fullShopCounter)

        timeToParking = self.timeBackToParking(start)
        totalTime = time + timeToParking
        newEvent = Event(totalTime, EventType.BACK_TO_PARKING, user)
        self.FES.insertEvent(newEvent)
        
        
    def _scheduleLeaveQueue(self, time: float, user: User, place: ShoppingCenterArea, shopID: int|None):
            maxWaitingTime = user.maxQueueTime(place)
            totalTime = time + maxWaitingTime
            if place == ShoppingCenterArea.RESTAURANT:
                newEvent = Event(totalTime, EventType.RESTAURANT_LEAVE_QUEUE, user)
            elif place == ShoppingCenterArea.SHOPS_GALLERY:
                newEvent = Event(totalTime, EventType.SHOP_LEAVE_QUEUE, user, {SHOP_ID: shopID})
            elif place == ShoppingCenterArea.SUPERMARKET:
                newEvent = Event(totalTime, EventType.SUPERMARKET_LEAVE_QUEUE, user)
            elif place == ShoppingCenterArea.PARKING:
                newEvent = Event(totalTime, EventType.PARKING_LEAVE_QUEUE, user)
            else:
                raise ValueError(f"area non valida per la coda: {place}")
            self.FES.insertEvent(newEvent)
        
        
    def arrivalToParking(self, time: float, user: User, info: dict):
        
        parked = self.parking.park(user, time)
        
        if parked:
            self._park(time, user)
            
        else:
            self._scheduleLeaveQueue(time, user, ShoppingCenterArea.PARKING, None)
            
            
    def leaveParking(self, time: float, user: User, info: dict):
        
        self.samples['parking_timeInside'].append(time - user.tParked)
        nextUser = self.parking.leave(time)
        
        if nextUser is not None:
            self._park(time, nextUser)
            
            
    def leaveQueueParking(self, time: float, user: User, info: dict):
        
        left = self.parking.leaveQueue(user.getID(), time)
        
        if left:
            # aggiornare contatori per statistiche
            pass
    
    # -------------------------------------------------------------------------------------------- #
    
    def arrivalToSuperMarket(self, time: float, user: User, info: dict):
        
        timeInShops = self.superMarket.userEntrance(user)
        totalTime = time + timeInShops
        
        if user.purchase():
            newEvent = Event(totalTime, EventType.SUPERMARKET_ARRIVAL_TO_CHECKOUTS, user)
            self.FES.insertEvent(newEvent)
            
        else:
            newEvent = Event(totalTime, EventType.SUPERMARKET_LEAVE, user)
            self.FES.insertEvent(newEvent)
                
                
                
    def arrivalToSuperMarketCheckOut(self, time: float, user: User, info: dict):
        
        served = self.superMarket.userArrivalCheckOut(user, time)
        
        if not served:
            self._scheduleLeaveQueue(time, user, ShoppingCenterArea.SUPERMARKET, None)
            
        else:
            serviceTime = self.superMarket.getServiceTime()
            totalTime = time + serviceTime
            newEvent = Event(totalTime, EventType.SUPERMARKET_LEAVE_CHECKOUTS, user)
            self.FES.insertEvent(newEvent)
            
            
    def leaveSuperMarketCheckOuts(self, time: float, user: User, info: dict):
        
        nextUser = self.superMarket.userEndCheckOut(time)
        self.superMarket.userExit(user)
        self._backToParking(time, user, ShoppingCenterArea.SUPERMARKET)
        
        if nextUser is not None:
            serviceTime = self.superMarket.getServiceTime()
            totalTime = time + serviceTime
            newEvent = Event(totalTime, EventType.SUPERMARKET_LEAVE_CHECKOUTS, nextUser)
            self.FES.insertEvent(newEvent)
            
            
    def leaveSuperMarketQueue(self, time: float, user: User, info: dict):
        left = self.superMarket.leaveQueue(user.getID(), time)
        
        if left:
            self.superMarket.userExit(user)
            self._backToParking(time, user, ShoppingCenterArea.SUPERMARKET)
        
        
    def leaveSuperMarket(self, time: float, user: User, info: dict):
        self.superMarket.userExit(user)
        self._backToParking(time, user, ShoppingCenterArea.SUPERMARKET)
        
    #  ------------------------------------------------------------------------------------------------ #    
        
    def arrivalToRestaurant(self, time: float, user: User, info: dict):
        
        served = self.restaurant.userArrival(user, time)
        
        if served:
            serviceTime = self.restaurant.getServiceTime(user.getN())
            totalTime = time + serviceTime 
            newEvent = Event(totalTime, EventType.RESTAURANT_END_SERVICE, user)
            self.FES.insertEvent(newEvent)
        else:
            self._scheduleLeaveQueue(time, user, ShoppingCenterArea.RESTAURANT, None)
            
            
    def leaveRestaurantCheckOuts(self, time: float, user: User, info: dict):
        
        isFree = self.restaurant.getFreeTables(user.getN())
        
        if isFree:
            self.samples['restaurant_tableWait'].append(0.0)
            tableCap = self.restaurant.userSit(user.getN())
            mealTime = self.restaurant.getMealTime()
            totalTime = time + mealTime
            newEvent = Event(totalTime, EventType.RESTAURANT_LEAVE_TABLE, user, {TABLE_CAP: tableCap})
            self.FES.insertEvent(newEvent)
            
            nextUser = self.restaurant.userLeaveCheckOut(time)
            if nextUser is not None:
                serviceTime = self.restaurant.getServiceTime(nextUser.getN())
                totalTime = time + serviceTime
                newEvent = Event(totalTime, EventType.RESTAURANT_END_SERVICE, nextUser)
                self.FES.insertEvent(newEvent)
                
        else:
            user.tWaitTable = time
            self.restaurant.insertWaitingToSit(user)
                
                
    def leaveRestaurantTable(self, time: float, user: User, info: dict):
        
        self._backToParking(time, user, ShoppingCenterArea.RESTAURANT)
        
        nextUser = self.restaurant.userExit(info[TABLE_CAP], user.getN())
        if nextUser is not None:
            self.samples['restaurant_tableWait'].append(time - nextUser.tWaitTable)
            nextTableCap = self.restaurant.userSit(nextUser.getN())
            mealTime = self.restaurant.getMealTime()
            totalTime = time + mealTime
            newEvent = Event(totalTime, EventType.RESTAURANT_LEAVE_TABLE, nextUser, {TABLE_CAP: nextTableCap})
            self.FES.insertEvent(newEvent)
            
            nextServedUser = self.restaurant.userLeaveCheckOut(time)
            if nextServedUser is not None:
                serviceTime = self.restaurant.getServiceTime(nextServedUser.getN())
                totalTime = time + serviceTime
                newEvent = Event(totalTime, EventType.RESTAURANT_END_SERVICE, nextServedUser)
                self.FES.insertEvent(newEvent)
                
                
    def leaveRestaurantQueue(self, time: float, user: User, info: dict):
        
        left = self.restaurant.leaveQueue(user.getID(), time)
        
        if left:
            self._backToParking(time, user, ShoppingCenterArea.RESTAURANT)
            
    # ------------------------------------------------------------------------------------------------- #
    
    
    def _goToShop(self, time: float, user: User, start: int):
        dest = user.chooseShop(list(self.shops.keys()), self.shopsAttractivness)
        if dest is not None:
            timeToShop = self.timeToShop(start, dest) # i parametri da passare saranno la partenza e la destinazione
            totalTime = time + timeToShop
            newEvent = Event(totalTime, EventType.SHOP_ARRIVAL, user, {SHOP_ID: dest})
            self.FES.insertEvent(newEvent)
        else:
            self._backToParking(time, user, ShoppingCenterArea.SHOPS_GALLERY)
        
        
    def _shopCheckOuts(self, time: float, user: User, shop: Shop):
        serviceTime = shop.getServiceTime()
        totalTime = time + serviceTime
        newEvent = Event(totalTime, EventType.SHOP_LEAVE_CHECKOUTS, user, {SHOP_ID: shop.getID()})
        self.FES.insertEvent(newEvent)
        
        
    def arrivalToGallery(self, time: float, user: User, info: dict):
        self._goToShop(time, user, 0)
        
        
    def arrivalToShop(self, time: float, user: User, info: dict):
        
        shopID = info[SHOP_ID]
        currentShop = self.shops[shopID]
        
        if currentShop.isFull():
            
            user.updateFullShop(shopID)
            if user.keepShopping(list(self.shops.keys())):
                self._goToShop(time, user, currentShop.getID())
            else:
                self._backToParking(time, user, ShoppingCenterArea.SHOPS_GALLERY)      
        else:
            user.updateVisited(shopID)
            if user.purchase():
                timeInShop = currentShop.userEntrance(user)
                totalTime = time +  timeInShop
                newEvent = Event(totalTime, EventType.SHOP_ARRIVAL_TO_CHECKOUTS, user, {SHOP_ID: shopID})
                self.FES.insertEvent(newEvent)
            else:
                timeInShop = currentShop.userEntrance(user)
                totalTime = time +  timeInShop
                newEvent = Event(totalTime, EventType.SHOP_LEAVE, user, {SHOP_ID: shopID})
                self.FES.insertEvent(newEvent)
            
    
    def arrivalToShopCheckOuts(self, time: float, user: User, info: dict):
        
        shopID = info[SHOP_ID]
        currentShop = self.shops[shopID]
        
        served = currentShop.userArrivalCheckOut(user, time)
        if served:
            self._shopCheckOuts(time, user, currentShop)
        else:
            self._scheduleLeaveQueue(time, user, ShoppingCenterArea.SHOPS_GALLERY, shopID)
            
            
    def leaveShopCheckOuts(self, time: float, user: User, info: dict):
        shopID = info[SHOP_ID]
        currentShop = self.shops[shopID]
        
        currentShop.userExit(user)
        nextUser = currentShop.userEndCheckOut(time)
        
        if user.keepShopping(list(self.shops.keys())):
            self._goToShop(time, user, shopID)
        else:
            self._backToParking(time, user, ShoppingCenterArea.SHOPS_GALLERY)
            
        if nextUser is not None:
            self._shopCheckOuts(time, nextUser, currentShop)
            
            
    def shopLeave(self, time: float, user: User, info: dict):
        shopID = info[SHOP_ID]
        currentShop = self.shops[shopID]
        
        currentShop.userExit(user)
        if user.keepShopping(list(self.shops.keys())):
            self._goToShop(time, user, currentShop.getID())
        else:
            self._backToParking(time, user, ShoppingCenterArea.SHOPS_GALLERY)
            
            
    def shopLeaveQueue(self, time: float, user: User, info: dict):
        shopID = info[SHOP_ID]
        currentShop = self.shops[shopID]    
        
        if currentShop.leaveQueue(user.getID(), time):
            currentShop.userExit(user)
            if user.keepShopping(list(self.shops.keys())):
                self._goToShop(time, user, currentShop.getID())
            else:
                self._backToParking(time, user, ShoppingCenterArea.SHOPS_GALLERY)
