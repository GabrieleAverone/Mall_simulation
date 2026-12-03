from dataclasses import dataclass, replace
from typing import Optional

from shop import Shop
from user import User, ShoppingCenterArea
from FES import FES
from event import Event, EventType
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

        self.handlers = {
            EventType.CLIENT_SPAWN:                     self.clientSpawn,

            EventType.PARKING_ARRIVAL:                  self.arrivalToParking,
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


    def run(self, simTime: float) -> None:
        self.initializeSimulator()

        while len(self.FES) > 0:
            ev = self.FES.getEvent()

            if ev.time > simTime:
                break
            self.time = ev.time

            # qui andrà l'aggiornamento delle KPI pesate sul tempo

            handler = self.handlers[ev.eventType]
            handler(ev.time, ev.user, ev.info)
    
    
    def scheduleSpawn(self, time: float) -> None:
        currentTime = time
        nextSpawnTime = currentTime + exponential(self.rng, self.cfg.spawn_rate)
        newEvent = Event(nextSpawnTime, EventType.CLIENT_SPAWN, User(self.rng, self.cfg))
        self.FES.insertEvent(newEvent)
        
    
    def _park(self, time: float, user: User, info: Optional[dict] = None):
        timeToEntrance = self.parking.timeToPark()
        totalTime = time + timeToEntrance
        dest = user.chooseArea()
        if dest == ShoppingCenterArea.SUPERMARKET:
            newEvent = Event(totalTime, EventType.SUPERMARKET_ARRIVAL, user)
            self.FES.insertEvent(newEvent)
        elif dest == ShoppingCenterArea.SHOPS_GALLERY:
            newEvent = Event(totalTime, EventType.SHOP_GALLERY_ARRIVAL, user)
            self.FES.insertEvent(newEvent)
        else:
            newEvent = Event(totalTime, EventType.RESTAURANT_ARRIVAL, user)
            self.FES.insertEvent(newEvent)
            
            
    def _backToParcking(self, time: float, user: User, start: ShoppingCenterArea):
        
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
                newEvent = Event(totalTime, EventType.SHOP_LEAVE_QUEUE, user, {'shopID': shopID})
            elif place == ShoppingCenterArea.SUPERMARKET:
                newEvent = Event(totalTime, EventType.SUPERMARKET_LEAVE_QUEUE, user)
            else:
                newEvent = Event(totalTime, EventType.PARKING_LEAVE_QUEUE, user)
            self.FES.insertEvent(newEvent)
        
        
    def arrivalToParking(self, time: float, user: User, info: dict):
        
        parked = self.parking.park(user)
        
        if parked:
            self._park(time, user)
            
        else:
            self._scheduleLeaveQueue(time, user, ShoppingCenterArea.PARKING, None)
            
            
    def leaveParking(self, time: float, user: User, info: dict):
        
        nextUser = self.parking.leave()
        
        if nextUser is not None:
            self._park(time, nextUser)
            
            
    def leaveQueueParking(self, time: float, user: User, info: dict):
        
        left = self.parking.leaveQueue(user.getID())
        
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
        
        served = self.superMarket.userArrivalCheckOut(user)
        
        if not served:
            self._scheduleLeaveQueue(time, user, ShoppingCenterArea.SUPERMARKET, None)
            
        else:
            serviceTime = self.superMarket.getServiceTime()
            totalTime = time + serviceTime
            newEvent = Event(totalTime, EventType.SUPERMARKET_LEAVE_CHECKOUTS, user)
            self.FES.insertEvent(newEvent)
            
            
    def leaveSuperMarketCheckOuts(self, time: float, user: User, info: dict):
        
        nextUser = self.superMarket.userEndCheckOut()
        self.superMarket.userExit(user)
        self._backToParcking(time, user, ShoppingCenterArea.SUPERMARKET)
        
        if nextUser is not None:
            serviceTime = self.superMarket.getServiceTime()
            totalTime = time + serviceTime
            newEvent = Event(totalTime, EventType.SUPERMARKET_LEAVE_CHECKOUTS, nextUser)
            self.FES.insertEvent(newEvent)
            
            
    def leaveSuperMarketQueue(self, time: float, user: User, info: dict):
        left = self.superMarket.leaveQueue(user.getID())
        
        if left:
            self.superMarket.userExit(user)
            self._backToParcking(time, user, ShoppingCenterArea.SUPERMARKET)
        
        
    def leaveSuperMarket(self, time: float, user: User, info: dict):
        self.superMarket.userExit(user)
        self._backToParcking(time, user, ShoppingCenterArea.SUPERMARKET)
        
    #  ------------------------------------------------------------------------------------------------ #    
        
    def arrivalToRestaurant(self, time: float, user: User, info: dict):
        
        served = self.restaurant.userArrival(user)
        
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
            tableCap = self.restaurant.userSit(user.getN())
            mealTime = self.restaurant.getMealTime()
            totalTime = time + mealTime
            newEvent = Event(totalTime, EventType.RESTAURANT_LEAVE_TABLE, user, {'tableCap': tableCap})
            self.FES.insertEvent(newEvent)
            
            nextUser = self.restaurant.userLeaveCheckOut()
            if nextUser is not None:
                serviceTime = self.restaurant.getServiceTime(nextUser.getN())
                totalTime = time + serviceTime
                newEvent = Event(totalTime, EventType.RESTAURANT_END_SERVICE, nextUser)
                self.FES.insertEvent(newEvent)
                
        else:
            self.restaurant.insertWaitingToSit(user)
                
                
    def leaveRestaurantTable(self, time: float, user: User, info: dict):
        
        self._backToParcking(time, user, ShoppingCenterArea.RESTAURANT)
        
        nextUser = self.restaurant.userExit(info['tableCap'])
        if nextUser is not None:
            nextTableCap = self.restaurant.userSit(nextUser.getN())
            mealTime = self.restaurant.getMealTime()
            totalTime = time + mealTime
            newEvent = Event(totalTime, EventType.RESTAURANT_LEAVE_TABLE, nextUser, {'tableCap': nextTableCap})
            self.FES.insertEvent(newEvent)
            
            nextServedUser = self.restaurant.userLeaveCheckOut()
            if nextServedUser is not None:
                serviceTime = self.restaurant.getServiceTime(nextServedUser.getN())
                totalTime = time + serviceTime
                newEvent = Event(totalTime, EventType.RESTAURANT_END_SERVICE, nextServedUser)
                self.FES.insertEvent(newEvent)
                
                
    def leaveRestaurantQueue(self, time: float, user: User, info: dict):
        
        left = self.restaurant.leaveQueue(user.getID())
        
        if left:
            self._backToParcking(time, user, ShoppingCenterArea.RESTAURANT)
            
    # ------------------------------------------------------------------------------------------------- #
    
    
    def _goToShop(self, time: float, user: User, start: int):
        dest = user.chooseShop(list(self.shops.keys()), self.shopsAttractivness)
        if dest is not None:
            timeToShop = self.timeToShop(start, dest) # i parametri da passare saranno la partenza e la destinazione
            totalTime = time + timeToShop
            newEvent = Event(totalTime, EventType.SHOP_ARRIVAL, user, {"shopID": dest})
            self.FES.insertEvent(newEvent)
        else:
            self._backToParcking(time, user, ShoppingCenterArea.SHOPS_GALLERY)
        
        
    def _shopCheckOuts(self, time: float, user: User, shop: Shop):
        serviceTime = shop.getServiceTime()
        totalTime = time + serviceTime
        newEvent = Event(totalTime, EventType.SHOP_LEAVE_CHECKOUTS, user, {'shopID': shop.getID()})
        self.FES.insertEvent(newEvent)
        
        
    def arrivalToGallery(self, time: float, user: User, info: dict):
        self._goToShop(time, user, 0)
        
        
    def arrivalToShop(self, time: float, user: User, info: dict):
        
        shopID = info['shopID']
        currentShop = self.shops[shopID]
        
        if currentShop.isFull():
            
            user.updateFullShop(shopID)
            if user.keepShopping(list(self.shops.keys())):
                self._goToShop(time, user, currentShop.getID())
            else:
                self._backToParcking(time, user, ShoppingCenterArea.SHOPS_GALLERY)      
        else:
            user.updateVisited(shopID)
            if user.purchase():
                timeInShop = currentShop.userEntrance(user)
                totalTime = time +  timeInShop
                newEvent = Event(totalTime, EventType.SHOP_ARRIVAL_TO_CHECKOUTS, user, {'shopID': shopID})
                self.FES.insertEvent(newEvent)
            else:
                timeInShop = currentShop.userEntrance(user)
                totalTime = time +  timeInShop
                newEvent = Event(totalTime, EventType.SHOP_LEAVE, user, {'shopID': shopID})
                self.FES.insertEvent(newEvent)
            
    
    def arrivalToShopCheckOuts(self, time: float, user: User, info: dict):
        
        shopID = info['shopID']
        currentShop = self.shops[shopID]
        
        served = currentShop.userArrivalCheckOut(user)
        if served:
            self._shopCheckOuts(time, user, currentShop)
        else:
            self._scheduleLeaveQueue(time, user, ShoppingCenterArea.SHOPS_GALLERY, shopID)
            
            
    def leaveShopCheckOuts(self, time: float, user: User, info: dict):
        shopID = info['shopID']
        currentShop = self.shops[shopID]
        
        currentShop.userExit(user)
        nextUser = currentShop.userEndCheckOut()
        
        if user.keepShopping(list(self.shops.keys())):
            self._goToShop(time, user, shopID)
        else:
            self._backToParcking(time, user, ShoppingCenterArea.SHOPS_GALLERY)
            
        if nextUser is not None:
            self._shopCheckOuts(time, nextUser, currentShop)
            
            
    def shopLeave(self, time: float, user: User, info: dict):
        shopID = info['shopID']
        currentShop = self.shops[shopID]
        
        currentShop.userExit(user)
        if user.keepShopping(list(self.shops.keys())):
            self._goToShop(time, user, currentShop.getID())
        else:
            self._backToParcking(time, user, ShoppingCenterArea.SHOPS_GALLERY)
            
            
    def shopLeaveQueue(self, time: float, user: User, info: dict):
        shopID = info['shopID']
        currentShop = self.shops[shopID]    
        
        if currentShop.leaveQueue(user.getID()):
            currentShop.userExit(user)
            if user.keepShopping(list(self.shops.keys())):
                self._goToShop(time, user, currentShop.getID())
            else:
                self._backToParcking(time, user, ShoppingCenterArea.SHOPS_GALLERY)
        
            

            

        
            
                
            