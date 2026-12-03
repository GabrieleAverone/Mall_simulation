from multiServerQueue import MultiServerQueue
from distributions import lognormal
from user import User

class Restaurant:
    
    
    def __init__(self, nServer: int, tables: dict, meanMealTime: float, stdMealTime: float, 
                 meanServiceTime: float, stdServiceTime: float, rng) -> None:
        self.checkOuts = MultiServerQueue(nServer)
        self.tables = dict(tables)
        self.capacities = sorted(tables.keys())
        self.maxCapacityTable = max(self.capacities)
        self.meanMealTime = meanMealTime
        self.stdMealTime = stdMealTime
        self.meanServiceTimePerPerson = meanServiceTime
        self.stdServiceTimePerPerson = stdServiceTime
        self.waitingToSit: list[User] = []
        self.rng = rng
        self.occupiedSeats = 0      # capienza totale dei tavoli occupati
        self.seatedPeople = 0       # persone sedute
        
        
    def getFreeTables(self, n: int) -> bool:
        # returns True if there is at least one free table with capacity >= n
        
        if n > self.maxCapacityTable:
            raise ValueError
        
        for cap in self.capacities:
            if cap >= n and self.tables[cap] > 0:
                return True
            
        return False
        
        
    def getServiceTime(self, n: int) -> float:
        return n* lognormal(self.rng, self.meanServiceTimePerPerson, self.stdServiceTimePerPerson)
    
    
    def getMealTime(self, ) -> float:
        return lognormal(self.rng, self.meanMealTime, self.stdMealTime)
    
    
    def userArrival(self, user: User, time: float) -> bool:
        return self.checkOuts.clientArrival(user, time)
    
    
    def userSit(self, n: int) -> int:
        # return the capacity of the table, it is to be put in the event
        if n > self.maxCapacityTable:
            raise ValueError
        
        for cap in self.capacities:
            if cap >= n and self.tables[cap] > 0:
                self.tables[cap] -= 1
                self.occupiedSeats += cap
                self.seatedPeople += n
                return cap
        
        raise ValueError
    
    
    def userLeaveCheckOut(self, time: float) -> None|User:
        # return None if there is no other user waiting in queue
        # return the user that is going to be served if there is someone waiting in queue
            # so I can put the event for the service's ending in the FES
        return self.checkOuts.clientDeparture(time)
    
    
    def insertWaitingToSit(self, user: User) -> None:
        self.waitingToSit.append(user)
    
    
    def userExit(self, tableCapacity: int, n: int) -> None|User:
        # return User and capacity of the table if there is a table for the waiting group
        # return None if there is no one waiting or if there is no table for the capacity the people waiting
        
        self.tables[tableCapacity] += 1
        self.occupiedSeats -= tableCapacity
        self.seatedPeople -= n
        
        if len(self.waitingToSit) > 0:
            for user in self.waitingToSit:
                n = user.getN()
                for cap in self.capacities:
                    if cap >= n and self.tables[cap] > 0:
                        self.waitingToSit.remove(user)
                        return user
                        
    
    def leaveQueue(self, userID: int, time: float) -> bool:
        return self.checkOuts.clientLeftQueue(userID, time)
        
        
    
    
    
