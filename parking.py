from user import User
from multiServerQueue import MultiServerQueue


class Parking:
    
    def __init__(self, capacity: int) -> None:
        
        self.capacity = capacity
        self.spots = MultiServerQueue(capacity)

    
    def park(self, user: User) -> bool:
        # returns True if there is at least one free parking spot 
        # returns False if no parking spot is free and the user is put in the queue
        
        parked = self.spots.clientArrival(user)
        
        return parked
    
    
    def timeToPark(self) -> float:
        return 10 + 10 * ( (self.capacity - self.spots.getFreeServers()) / self.capacity)
    
    
    def leave(self) -> None|User:
        nextUser = self.spots.clientDeparture() 
        return nextUser
    
    
    def leaveQueue(self, userID: int) -> bool:
        return self.spots.clientLeftQueue(userID)
    
    
    def getCarInQueue(self) -> int:
        return self.spots.getLenQueue()
    
    
    def getFreeSpots(self) -> int:
        return self.spots.getFreeServers()