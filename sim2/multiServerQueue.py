from collections import OrderedDict
from user import User


class MultiServerQueue:

    def __init__(self, nServers: int):
        self.q: OrderedDict[int, tuple[User, float]] = OrderedDict()
        self.nServers = nServers
        self.freeServers = nServers
        self.resetStats()


    def resetStats(self, time: float = 0.0) -> None:
        # Le statistiche contano solo gli utenti ARRIVATI dopo `time`: chi era gia' in coda
        # al momento del reset viene ignorato anche quando sara' servito o abbandonera',
        # cosi' nArrivals, nStarted e nAbandons sono sempre coerenti tra loro.
        self.statsStart = time
        self.nArrivals = 0
        self.nStarted = 0                # arrivi (dopo il reset) che hanno ottenuto un server
        self.nAbandons = 0
        self.waits: list[float] = []     # attese di chi viene servito (0 se servito subito)
        self.abandonWaits: list[float] = []   # attese di chi abbandona la coda (tempo in coda)
        self.busyArea = 0.0              # integrale nel tempo dei server occupati


    def clientArrival(self, user: User, time: float) -> bool:
        # returns True if there is at least one idle server
        # returns False if no servers is idle and the user is put in the queue
        self.nArrivals += 1

        if self.freeServers > 0:
            self.freeServers -= 1
            self.nStarted += 1
            self.waits.append(0.0)
            return True

        else:
            self.q[user.getID()] = (user, time)
            return False


    def clientDeparture(self, time: float) -> None|User:
        # return None if there is no other user waiting in queue
        # return the user that is going to be served if there is someone waiting in queue
            # so I can put the event for the service's ending in the FES


        if len(self.q) > 0:
            _, (nextUser, tQueue) = self.q.popitem(last=False)
            if tQueue >= self.statsStart:
                self.nStarted += 1
                self.waits.append(time - tQueue)
            return nextUser

        else:
            self.freeServers += 1
            return None


    def clientLeftQueue(self, clientID: int, time: float) -> bool:
        # return True if the client was still in queue
        # return False if the client has already been served
        if clientID in self.q:
            _, tQueue = self.q.pop(clientID)
            if tQueue >= self.statsStart:
                self.nAbandons += 1
                self.abandonWaits.append(time - tQueue)
            return True
        return False


    def getLenQueue(self) -> int:
        return len(self.q)


    def getFreeServers(self) -> int:
        return self.freeServers

