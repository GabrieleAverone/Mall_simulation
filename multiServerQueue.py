from collections import OrderedDict
from user import User


class MultiServerQueue:
    
    _incrementalID = 0
    
    def __init__(self, nServers: int):
        self.ID = MultiServerQueue._incrementalID
        MultiServerQueue._incrementalID += 1
        self.q: OrderedDict[int, User] = OrderedDict()
        self.freeServers = nServers
        
        
    def clientArrival(self, user: User) -> bool: 
        # returns True if there is at least one idle server 
        # returns False if no servers is idle and the user is put in the queue
        
        if self.freeServers > 0:
            self.freeServers -= 1
            return True
        
        else:
            self.q[user.getID()] = user
            return False


    def clientDeparture(self) -> None|User:
        # return None if there is no other user waiting in queue
        # return the user that is going to be served if there is someone waiting in queue
            # so I can put the event for the service's ending in the FES
        
        
        if len(self.q) > 0:
            _, nextUser = self.q.popitem(last=False)
            
            return nextUser
        
        else:
            self.freeServers += 1
            return None
        
        
    def clientLeftQueue(self, clientID: int) -> bool:
    # return True if the client was still in queue
    # return False if the client has already been served
        if clientID in self.q:
            del self.q[clientID]
            return True
        return False
    
    
    def getLenQueue(self) -> int:
        return len(self.q)
    
    
    def getFreeServers(self) -> int:
        return self.freeServers
    