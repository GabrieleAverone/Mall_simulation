from typing import Optional
from dataclasses import dataclass, field
import itertools
from enum import Enum, auto

from user import User


# chiavi del dizionario Event.info (evita typo con stringhe sparse nel codice)
SHOP_ID = 'shopID'
TABLE_CAP = 'tableCap'


class EventType(Enum):
    CLIENT_SPAWN = auto()
    
    PARKING_LEAVE_QUEUE = auto()
    BACK_TO_PARKING = auto()
    
    SUPERMARKET_ARRIVAL = auto()
    SUPERMARKET_ARRIVAL_TO_CHECKOUTS = auto()
    SUPERMARKET_LEAVE_CHECKOUTS = auto()
    SUPERMARKET_LEAVE_QUEUE = auto()
    SUPERMARKET_LEAVE = auto()
    
    RESTAURANT_ARRIVAL = auto()
    RESTAURANT_END_SERVICE = auto()
    RESTAURANT_LEAVE_TABLE = auto()
    RESTAURANT_LEAVE_QUEUE = auto()
    
    SHOP_GALLERY_ARRIVAL= auto()
    SHOP_ARRIVAL = auto()
    SHOP_ARRIVAL_TO_CHECKOUTS = auto()
    SHOP_LEAVE_CHECKOUTS = auto()
    SHOP_LEAVE = auto()
    SHOP_LEAVE_QUEUE = auto()
    


_ids = itertools.count()

@dataclass(eq=False)
class Event:
    time: float
    eventType: EventType
    ID: int = field(default_factory=lambda: next(_ids), init=False)
    user: User
    info: dict = field(default_factory=dict)
    

    
    def __lt__(self, other: "Event") -> bool:
        return (self.time, self.ID) < (other.time, other.ID)

    