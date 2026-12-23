"""Caixa, estoque, preços, compras, produção e custos."""
from catalog import (DRINK_NAME, DRINK_PRICE, DRINK_COST, DRINK_EXOTIC, DRINK_UNLOCK, DRINK_CRAFT, DRINKS, PRICE_STEPS, CRAFT_DRINK, CRAFT_YIELD, CRAFT_TIME, STAFF_HIRE, STAFF_SALARY, ST_BREWER, UP_COST, UP_SEATS, LEVEL_CAPACITY, LEVEL_RENT, LOW_STOCK, R)
from part import Part


class Economy(Part):
    # ---------- derivados ----------
    def capacity(self):
        return LEVEL_CAPACITY[self.S["barLevel"]] + self.S["upgradeLevel"][UP_SEATS] * 4

    def price(self, d):
        return DRINK_PRICE[d] * PRICE_STEPS[self.S["priceStep"][d]]

    def unlocked(self, d):
        return bool(DRINK_CRAFT[d]) or self.S["barLevel"] >= DRINK_UNLOCK[d]

    def staff_total(self):
        return sum(self.S["staffCount"])

    def daily_salaries(self):
        return sum(c * STAFF_SALARY[i] * (1 + 0.6 * (self.S["staffLevel"][i] - 1))
                   for i, c in enumerate(self.S["staffCount"]))

    def rent_today(self):
        """Aluguel de estreia: metade nos 3 primeiros dias (anti-quebra)."""
        r = LEVEL_RENT[self.S["barLevel"]]
        return r / 2 if self.S["day"] <= 3 else r

    def exotic_in_stock(self):
        return sum(1 for i in range(DRINKS)
                   if DRINK_EXOTIC[i] and self.S["stock"][i] > 0 and self.unlocked(i))

    # ---------- movimentação de estoque ----------
    def log_stock(self, kind, name, qty, drink=None, note=""):
        """Registra entrada (+) ou saída (-) de estoque p/ a gestão."""
        S = self.S
        if drink is not None and 0 <= drink < DRINKS:
            if qty > 0:
                S["stockInDay"][drink] += qty
            elif qty < 0:
                S["stockOutDay"][drink] += -qty
        S["stockLog"].append({
            "day": S["day"], "clock": self.game.clock_text(), "kind": kind,
            "name": name, "qty": qty, "note": note})
        S["stockLog"] = S["stockLog"][-40:]

    # ---------- ações do jogador ----------
    def hire_cost(self, i):
        return STAFF_HIRE[i] * (1 + self.S["staffCount"][i] * 0.8)

    def train_cost(self, i):
        return STAFF_HIRE[i] * 0.9 * self.S["staffLevel"][i]

    def upgrade_cost(self, i):
        return UP_COST[i] * (1.9 ** self.S["upgradeLevel"][i])

    def buy_stock(self, d, qty, quiet=False):
        cost = DRINK_COST[d] * qty
        if qty >= 50:
            cost *= 0.9
        elif qty >= 20:
            cost *= 0.95
        if self.S["money"] < cost:
            if not quiet:
                self.game.toast(f"Dinheiro insuficiente para comprar {DRINK_NAME[d]}. "
                           "Veja o crédito de emergência no topo da aba Estoque.")
            return False
        self.S["money"] -= cost
        self.S["stock"][d] += qty
        self.log_stock("compra", DRINK_NAME[d], qty, drink=d, note=R(cost))
        if not quiet:
            self.game.toast(f"+{qty} {DRINK_NAME[d]} no estoque.")
        return True

    def low_stock_drinks(self):
        """Bebidas desbloqueadas, compráveis, com estoque baixo ou zerado."""
        return [d for d in range(DRINKS)
                if self.unlocked(d) and not DRINK_CRAFT[d] and self.S["stock"][d] <= LOW_STOCK]

    def restock_missing(self):
        """Botão do aviso: repõe 10 de cada bebida em falta, sem zerar o caixa
        (guarda o aluguel de hoje)."""
        reserve = self.rent_today()
        bought = []
        for d in sorted(self.low_stock_drinks(), key=lambda x: self.S["stock"][x]):
            cost = DRINK_COST[d] * 10
            if self.S["money"] - cost >= reserve and self.buy_stock(d, 10, quiet=True):
                bought.append(f"+10 {DRINK_NAME[d]}")
        if bought:
            self.game.toast("📦 Reposição feita: " + ", ".join(bought) + ".")
        else:
            self.game.toast("Sem caixa para repor guardando o aluguel. "
                       "Use o crédito de emergência ou venda um pouco antes.")

    def emergency_loan(self):
        S = self.S
        if S["loanDay"] == S["day"]:
            self.game.toast("O fornecedor já adiantou hoje. Amanhã ele libera de novo.")
            return
        S["loanDay"] = S["day"]
        S["money"] += 300
        S["loanDue"] += 330
        self.game.toast("💳 Crédito de emergência: +R$ 300 agora, R$ 330 descontados no fechamento de hoje.")

    def production(self, dt):
        S = self.S
        if S["craftActive"] < 0:
            return
        rate = 1 + S["staffCount"][ST_BREWER] * (0.35 + 0.15 * S["staffLevel"][ST_BREWER])
        S["craftProgress"] += dt * rate
        if S["craftProgress"] >= CRAFT_TIME[S["craftActive"]]:
            drink = CRAFT_DRINK[S["craftActive"]]
            qty = CRAFT_YIELD[S["craftActive"]]
            if S["staffCount"][ST_BREWER] > 0:
                qty += S["staffLevel"][ST_BREWER]
            S["stock"][drink] += qty
            self.log_stock("produção", DRINK_NAME[drink], qty, drink=drink)
            S["totalCrafted"] += qty
            self.game.toast(f"Produção pronta: +{qty} {DRINK_NAME[drink]}!")
            S["craftActive"] = -1
            S["craftProgress"] = 0
            self.game.panel_dirty = True
