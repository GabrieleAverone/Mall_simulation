from user import User
from multiServerQueue import MultiServerQueue


class Shop:
    
    _incrementalID = 0
    
    def __init__(self, nServers: int, capacity: int) -> None:
        self.ID = Shop._incrementalID
        Shop._incrementalID += 1
        self.checkOuts = MultiServerQueue(nServers=nServers)
        self.capacity = capacity
        self.nCustomerInside = 0
        self.standardTime = 10
    
    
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
        
        self.nCustomerInside += 1
        userTime = user.getTimeInShop()
        shopTime = self.standardTime + self.standardTime * (self.nCustomerInside/100)
        totalTime = userTime + shopTime
        
        return totalTime
    
    
    def userExit(self) -> None:
        self.nCustomerInside -= 1
        
        
    def userArrivalCheckOut(self, user: User) -> bool:
        # returns True if there is at least one idle server 
        # returns False if no servers is idle and the user is put in the queue
        return self.checkOuts.clientArrival(user)
    
    
    def userEndCheckOut(self) -> User|None:
        # return None if there is no other user waiting in queue
        # return the user that is going to be served if there is someone waiting in queue
            # so I can put the event for the service's ending in the FES
        return self.checkOuts.clientDeparture()
    
    
    def leaveQueue(self, userID: int) -> bool:
        # return True if the client was still in queue
        # return False if the client has already been served
        return self.checkOuts.clientLeftQueue(userID)
    
    
    def isFull(self) -> bool:
        return self.nCustomerInside == self.capacity
    
    def getID(self) -> int:
        return self.ID
    
    
    def getServiceTime(self) -> float:
        
        raise NotImplementedError
    