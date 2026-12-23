"""Um cliente sentado (ou chegando) no bar."""
from dataclasses import dataclass


@dataclass(eq=False)
class Customer:
    id: int
    seat: int
    type: int          # 0 comum, 1 VIP, 2 crítico, 3 turista
    drink: int
    patience: float
    patienceMax: float
    shirt: str
    pants: str
    state: str = "entering"   # entering, waiting, nostock, drinking, leaving
    stateTime: float = 0
    waitNoStock: float = 0
    drinksHad: int = 0
    drunk: float = 0
