import heapq
from event import Event

class FES:
    def __init__(self) -> None:
        self.heap: list[Event] = []


    def insertEvent(self, event: Event):
        heapq.heappush(self.heap, event)
        
        
    def getEvent(self) -> Event:
        
        return heapq.heappop(self.heap)
    
    
    def __len__(self) -> int:
        return len(self.heap)
        