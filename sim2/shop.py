from user import User
from multiServerQueue import MultiServerQueue
from distributions import lognormal


class Shop:
    
    def __init__(self, shopID: int, nServers: int, capacity: int, meanTime: float, stdTime: float, 
                 meanServiceTime: float, stdServiceTime: float, crowdEffect: float, rng) -> None:
        self.ID = shopID
        self.checkOuts = MultiServerQueue(nServers=nServers)
        self.capacity = capacity
        self.nCustomerInside = 0
        self.meanTime = meanTime
        self.stdTime = stdTime
        self.rng = rng
        self.crowdEffect = crowdEffect
        
        self.meanServiceTime = meanServiceTime
        self.stdServiceTime = stdServiceTime
    
    def getPeopleInQueue(self) -> int:
        return self.checkOuts.getLenQueue()
    
    
    def getCapacity(self) -> int:
        return self.capacity
        
        
    def userEntrance(self, user: User) -> float:
        # returns the time that the client will spend inside the shop
        # that time is the combination of: 
        #           - a user specified parameter
        #           - a shop specified parameter
        #           - number of people inside the shop
        
        self.nCustomerInside += user.getN()
        userHurry = user.getHurryFactor()
        crowdFactor = 1 + self.crowdEffect * (self.nCustomerInside/self.capacity)
        shopTime = lognormal(self.rng, self.meanTime, self.stdTime) * crowdFactor
        totalTime = shopTime * userHurry
        return totalTime
    
    
    def userExit(self, user: User) -> None:
        self.nCustomerInside -= user.getN()
        
        
    def userArrivalCheckOut(self, user: User, time: float) -> bool:
        # returns True if there is at least one idle server 
        # returns False if no servers is idle and the user is put in the queue
        return self.checkOuts.clientArrival(user, time)
    
    
    def userEndCheckOut(self, time: float) -> User|None:
        # return None if there is no other user waiting in queue
        # return the user that is going to be served if there is someone waiting in queue
            # so I can put the event for the service's ending in the FES
        return self.checkOuts.clientDeparture(time)
    
    
    def leaveQueue(self, userID: int, time: float) -> bool:
        """
        return True if the client was still in queue
        return False if the client has already been served
        """
        return self.checkOuts.clientLeftQueue(userID, time)
    
    
    def isFull(self) -> bool:
        return self.nCustomerInside >= self.capacity
    
    def getID(self) -> int:
        return self.ID
    
    
    def getServiceTime(self) -> float:
        return lognormal(self.rng, self.meanServiceTime, self.stdServiceTime)

    
