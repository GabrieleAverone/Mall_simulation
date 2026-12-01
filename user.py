class User:
    
    _incrementalID = 0
    
    def __init__(self):
        
        User._incrementalID += 1
        self.ID = User._incrementalID
        self.n = 1
        self.patience = 0.2
        self.hurryFactor = 0.5
        self.peopleAcceptance = 0
        self.queueAcceptance = 0
        self.probabilityOfPurchase = 0.5
        
    _counter = None
    
    
    def getID(self) -> int:
        return self.ID
    
    
    def getHurryFactor(self) -> float:
        return self.hurryFactor
    
    
    def getTimeInShop(self) -> float:
        
        raise NotImplementedError
    
    
    def getPeopeleAcceptance(self) -> int:
        return self.peopleAcceptance
    
    
    def getN(self) -> int:
        return self.n
    
    
    def maxQueueTime(self) -> float:
        
        raise NotImplementedError
    
    
    def getDestination(self) -> str:
         raise NotImplementedError
     
    
    def purchase(self) -> bool:
        raise NotImplementedError
    