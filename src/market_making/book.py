"""Small price/time-priority matching engine. Prices are integer ticks."""
from collections import defaultdict, deque
from dataclasses import dataclass


@dataclass
class Order:
    id: int
    owner: str
    side: str
    price: int
    quantity: int


@dataclass(frozen=True)
class Fill:
    maker: str
    taker: str
    maker_side: str
    price: int
    quantity: int


class OrderBook:
    def __init__(self):
        self.levels = {"buy": defaultdict(deque), "sell": defaultdict(deque)}
        self.next_id = 0

    def best(self, side):
        prices = self.levels[side]
        return (max(prices) if side == "buy" else min(prices)) if prices else None

    def cancel_owner(self, owner):
        for levels in self.levels.values():
            for price in list(levels):
                levels[price] = deque(o for o in levels[price] if o.owner != owner)
                if not levels[price]:
                    del levels[price]

    def _match(self, owner, side, quantity, limit=None):
        opposite = "sell" if side == "buy" else "buy"
        fills = []
        while quantity and self.levels[opposite]:
            price = self.best(opposite)
            if limit is not None and ((side == "buy" and price > limit) or
                                      (side == "sell" and price < limit)):
                break
            queue = self.levels[opposite][price]
            order = queue[0]
            size = min(quantity, order.quantity)
            fills.append(Fill(order.owner, owner, opposite, price, size))
            order.quantity -= size
            quantity -= size
            if not order.quantity:
                queue.popleft()
            if not queue:
                del self.levels[opposite][price]
        return fills, quantity

    @staticmethod
    def _validate(side, quantity):
        if side not in ("buy", "sell") or not isinstance(quantity, int) or quantity <= 0:
            raise ValueError("side must be buy/sell; quantity must be a positive integer")

    def limit(self, owner, side, price, quantity):
        self._validate(side, quantity)
        if not isinstance(price, int) or price <= 0:
            raise ValueError("price must be positive integer ticks")
        fills, remaining = self._match(owner, side, quantity, price)
        if remaining:
            order = Order(self.next_id, owner, side, price, remaining)
            self.next_id += 1
            self.levels[side][price].append(order)
        return fills

    def market(self, owner, side, quantity):
        self._validate(side, quantity)
        return self._match(owner, side, quantity)[0]
