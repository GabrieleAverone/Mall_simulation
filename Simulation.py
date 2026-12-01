from dataclasses import dataclass, replace
from typing import Callable

import restaurant
from shop import Shop
from user import User
from FES import FES
from event import Event, EventType
from restaurant import Restaurant
from parking import Parking
from distributions import *


@dataclass
class Config:
    # Restaurents parameters
    restaurant_nServer: int
    restaurant_tables: dict[int, int]
    
    # Parking parameters
    parking_capacity: int
    
    # Shopping gallery parameters
    shops_n: int
    shops_nServers: list[int]
    shops_capacities: list[int]
    
    # SuperMarket parameters
    superMarket_nServers: int
    superMarket_capacity: int
    
    # Parameters for distribution
    userSpawnFunction: Callable[[], float]
    timeToParking: Callable[[], float]
    
    

class Simulation:

    def __init__(self, cfg: Config):
        self.FES = FES()
        self.cfg = cfg
        self.superMarket = Shop(cfg.superMarket_nServers, cfg.superMarket_capacity)
        self.restaurant = Restaurant(cfg.restaurant_nServer, cfg.restaurant_tables)
        self.parking = Parking(cfg.parking_capacity)
        
        self.shops: dict[int, Shop] = {}
        for i in range(cfg.shops_n):
            newShop = Shop(cfg.shops_nServers[i], cfg.shops_capacities[i])
            self.shops[newShop.getID()] = newShop
        
    
    def initializeSimulator(self):
        
        raise NotImplementedError
    
    
    def scheduleSpawn(self, time: float) -> None:
        currentTime = time
        nextSpawnTime = currentTime + self.cfg.userSpawnFunction()
        newEvent = Event(nextSpawnTime, EventType.CLIENT_SPAWN, User(), None)
        self.FES.insertEvent(newEvent)
        
    
    def _park(self, time: float, user: User):
        timeToEntrance = self.parking.timeToPark()
        totalTime = time + timeToEntrance
        dest = user.getDestination()
        if dest == 'superMarket':
            newEvent = Event(totalTime, EventType.SUPERMARKET_ARRIVAL, user)
            self.FES.insertEvent(newEvent)
        
        
    def arrivalToParking(self, time: float, user: User):
        
        parked = self.parking.park(user)
        
        if parked:
            self._park(time, user)
            
        else:
            maxWaitingTime = user.maxQueueTime()
            totalTime = time + maxWaitingTime
            newEvent = Event(totalTime, EventType.LEAVE_PARKING_QUEUE, user)
            self.FES.insertEvent(newEvent)
            
            
    def leaveParking(self, time: float, user: User):
        
        nextUser = self.parking.leave()
        
        if nextUser is not None:
            self._park(time, nextUser)
            
            
    def leaveQueueParking(self, time: float, user: User):
        
        left = self.parking.leaveQueue(user.getID())
        
        if left:
            # aggiornare contatori per statistiche
            pass
    
    
    def arrivalToSuperMarket(self, time: float, user: User):
        
        timeInShops = self.superMarket.userEntrance(user)
        totalTime = time + timeInShops
        
        if user.purchase():
            newEvent = Event(totalTime, EventType.SUPERMARKET_ARRIVAL_TO_CHECKOUTS, user)
            self.FES.insertEvent(newEvent)
            
        else:
            newEvent = Event(totalTime, EventType.SUPERMARKET_LEAVE, user)
            self.FES.insertEvent(newEvent)
                
                
                
    def arrivalToSuperMarketCheckOut(self, time: float, user: User):
        
        waiting = self.superMarket.userArrivalCheckOut(user)
        
        if not waiting:
            maxWaitingTime = user.maxQueueTime()
            totalTime = time + maxWaitingTime
            newEvent = Event(totalTime, EventType.SUPERMARKET_LEAVE_QUEUE, user)
            self.FES.insertEvent(newEvent)
            
        else:
            serviceTime = self.superMarket.getServiceTime()
            totalTime = time + serviceTime
            newEvent = Event(totalTime, EventType.SUPERMARKET_LEAVE_CHECKOUTS, user)
            self.FES.insertEvent(newEvent)
            
            
    def leaveSuperMarketCheckOuts(self, time: float, user: User):
        
        nextUser = self.superMarket.userEndCheckOut()
        self.superMarket.userExit()
        timeToParking = self.cfg.timeToParking()
        totalTime = time + timeToParking
        newEvent = Event(totalTime, EventType.BACK_TO_PARKING, user)
        self.FES.insertEvent(newEvent)
        
        if nextUser is not None:
            serviceTime = self.superMarket.getServiceTime()
            totalTime = time + serviceTime
            newEvent = Event(totalTime, EventType.SUPERMARKET_LEAVE_CHECKOUTS, nextUser)
            self.FES.insertEvent(newEvent)
            
            
    def leaveSuperMarketQueue(self, time: float, user: User):
        left = self.superMarket.leaveQueue(user.getID())
        
        if left:
            self.superMarket.userExit()
            timeToParking = self.cfg.timeToParking()
            totalTime = time + timeToParking
            newEvent = Event(totalTime, EventType.BACK_TO_PARKING, user)
            self.FES.insertEvent(newEvent)
            pass
        
        
    def leaveSuperMarket(self, time: float, user: User):
        self.superMarket.userExit()
        timeToParking = self.cfg.timeToParking()
        totalTime = time + timeToParking
        newEvent = Event(totalTime, EventType.BACK_TO_PARKING, user)
        self.FES.insertEvent(newEvent)
    