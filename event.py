from typing import Optional
from dataclasses import dataclass, field
import itertools
from enum import Enum, auto

from user import User


class EventType(Enum):
    CLIENT_SPAWN = auto()
    LEAVE_PARKING_QUEUE = auto()
    ARRIVAL_TO_PARKING = auto()
    BACK_TO_PARKING = auto()
    
    SUPERMARKET_ARRIVAL = auto()
    SUPERMARKET_ARRIVAL_TO_CHECKOUTS = auto()
    SUPERMARKET_LEAVE = auto()
    SUPERMARKET_LEAVE_CHECKOUTS = auto()
    SUPERMARKET_LEAVE_QUEUE = auto()
    SUPERMARKET_CHECKOUTS = auto()
    ...


_ids = itertools.count()

@dataclass(eq=False)
class Event:
    time: float
    eventType: EventType
    ID: int = field(default_factory=lambda: next(_ids), init=False)
    user: Optional[User] = None
    info: Optional[dict] = None
    

    
    def __lt__(self, other: "Event") -> bool:
        return (self.time, self.ID) < (other.time, other.ID)

    