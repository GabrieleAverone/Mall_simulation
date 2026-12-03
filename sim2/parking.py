from user import User
from multiServerQueue import MultiServerQueue
from distributions import lognormal


class Parking:
    
    def __init__(self, capacity: int, meanTime: float, stdTime: float, rng) -> None:
        
        self.capacity = capacity
        self.spots = MultiServerQueue(capacity)
        self.rng = rng
        self.meanTime = meanTime
        self.stdTime = stdTime

    
    def park(self, user: User, time: float) -> bool:
        # returns True if there is at least one free parking spot 
        # returns False if no parking spot is free and the user is put in the queue
        
        parked = self.spots.clientArrival(user, time)
        
        return parked
    
    
    def timeToPark(self) -> float:
        nCars = self.capacity - self.spots.getFreeServers()
        occupancy = nCars / self.capacity
        search = lognormal(self.rng, self.meanTime, self.stdTime) * (0.1 + occupancy)
        return 3 + search
    
    
    def leave(self, time: float) -> None|User:
        nextUser = self.spots.clientDeparture(time) 
        return nextUser
    
    
    def leaveQueue(self, userID: int, time: float) -> bool:
        return self.spots.clientLeftQueue(userID, time)
    
    
    def getCarInQueue(self) -> int:
        return self.spots.getLenQueue()
    
    
    def getFreeSpots(self) -> int:
        return self.spots.getFreeServers()
