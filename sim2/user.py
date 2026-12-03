from enum import Enum, auto
from distributions import bernoulli, lognormal
import numpy as np
from typing import TYPE_CHECKING
if TYPE_CHECKING:            # serve solo per il type hint, evita l'import circolare
    from Simulation import Config


class ShoppingCenterArea(Enum):
    RESTAURANT = auto()
    SHOPS_GALLERY = auto()
    SUPERMARKET = auto()
    PARKING = auto()


class User:

    _incrementalID = 0

    def __init__(self, rng: np.random.Generator, cfg: "Config"):

        User._incrementalID += 1
        self.ID = User._incrementalID
        self.rng = rng
        self.cfg = cfg
        sizes = list(cfg.group_size_probs.keys())
        probs = list(cfg.group_size_probs.values())
        self.n = int(rng.choice(sizes, p=probs))

        self.probabilityOfPurchase = rng.uniform(cfg.user_minPurchaseProb, cfg.user_maxPurchaseProb)
        self.p0 = cfg.user_p0
        self.loss_visited = cfg.user_lossVisited
        self.loss_full = cfg.user_lossFull
        self.hurryFactor = rng.uniform(cfg.user_minHurryFactor, cfg.user_maxHurryFactor)

        self.visitedShopCounter = 0
        self.visitedShops: list[int] = []
        self.fullShopCounter = 0
        self.fullShops: list[int] = []    # solo gli ultimi MAX_REMEMBERED_FULL_SHOPS

        self.tParked: float | None = None       # istante in cui ottiene il posto auto
        self.tWaitTable: float | None = None    # istante in cui inizia ad aspettare un tavolo



    @classmethod
    def resetIDs(cls) -> None:
        # da chiamare all'inizio di ogni replica
        cls._incrementalID = 0


    def getID(self) -> int:
        return self.ID


    def getHurryFactor(self) -> float:
        return self.hurryFactor


    def getN(self) -> int:
        return self.n


    # --- functions for shopping gallery --- #

    def updateVisited(self, shopID: int) -> None:
        self.visitedShopCounter += 1
        self.visitedShops.append(shopID)


    def updateFullShop(self, shopID: int) -> None:
        self.fullShopCounter += 1
        self.fullShops.append(shopID)
        if len(self.fullShops) > self.cfg.max_remembered_full_shops:
            self.fullShops.pop(0)


    def _isCandidate(self, shopID: int) -> bool:
        # a shop can be chosen if it has not been visited and was not recently found full
        return shopID not in self.visitedShops and shopID not in self.fullShops


    def keepShopping(self, shopsID: list[int]) -> bool:
        # a function to determine if the user will continue shopping or will leave the mall
        if not any(self._isCandidate(s) for s in shopsID):
            return False
        p = (self.p0
             * (1 - self.loss_visited) ** self.visitedShopCounter
             * (1 - self.loss_full) ** self.fullShopCounter)
        return bernoulli(self.rng, p)


    def purchase(self) -> bool:
        return bernoulli(self.rng, self.probabilityOfPurchase)


    def maxQueueTime(self, area: ShoppingCenterArea) -> float:
        mean, std = self.cfg.patience_params[area]
        return lognormal(self.rng, mean, std) * self.hurryFactor


    def chooseShop(self, shopsID: list[int], attractiveness: list[float]) -> int | None:
        # attractiveness[i] is the weight of shopsID[i]
        pairs = [(s, a) for s, a in zip(shopsID, attractiveness) if self._isCandidate(s)]
        if not pairs:
            return None                      # niente da visitare: il cliente va via

        candidates, weights = zip(*pairs)
        weights = np.array(weights, dtype=float)
        idx = self.rng.choice(len(candidates), p=weights / weights.sum())
        return candidates[idx]
    
    
    def chooseArea(self) -> ShoppingCenterArea:
        areas = list(self.cfg.area_probs.keys())
        probs = list(self.cfg.area_probs.values())
        idx = self.rng.choice(len(areas), p=probs)
        return areas[idx]
        