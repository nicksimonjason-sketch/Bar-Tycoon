"""O que a equipe faz sozinha (bartender e gestor)."""
from catalog import (DRINK_NAME, DRINK_COST, DRINK_CRAFT, DRINKS, PRICE_STEPS, ING_NAME, ING_COST, ST_BARTENDER, ST_MANAGER, UP_COUNTER, R)
from part import Part


class Team(Part):
    def staff_work(self, dt):
        bartenders = self.S["staffCount"][ST_BARTENDER]
        if bartenders <= 0:
            return
        self.game.staff_timer -= dt
        if self.game.staff_timer > 0:
            return
        interval = 6.0 / (bartenders * (0.7 + 0.3 * self.S["staffLevel"][ST_BARTENDER]))
        interval /= 1 + self.S["upgradeLevel"][UP_COUNTER] * 0.15
        self.game.staff_timer = interval
        c = self.game.crowd.next_servable()
        if c:
            self.game.crowd.serve(c, by_player=False)

    # ---------- Gestor ----------
    def manager_work(self, dt):
        S = self.S
        managers = S["staffCount"][ST_MANAGER]
        if managers <= 0:
            return
        self.game.manager_timer -= dt
        if self.game.manager_timer > 0:
            return
        level = S["staffLevel"][ST_MANAGER]
        self.game.manager_timer = max(4, 14 - level * 2 - managers)
        reserve = max(150, 600 - level * 90)
        max_step = min(len(PRICE_STEPS) - 1, 8 + level)
        price_notes, bought = [], []
        for d in range(DRINKS):
            if not self.game.economy.unlocked(d) or DRINK_CRAFT[d]:
                continue
            waiting = sum(1 for c in self.game.customers
                          if c.state in ("waiting", "nostock") and c.drink == d)
            demand = S["drinkDemand"][d] + waiting * 2
            if demand >= 4 and S["priceStep"][d] < max_step:
                S["priceStep"][d] += 1
                price_notes.append(f"{DRINK_NAME[d]} ↑ {R(self.game.economy.price(d))}")
            elif demand <= 1 and S["priceStep"][d] > 3 and S["stock"][d] > 15:
                S["priceStep"][d] -= 1
                price_notes.append(f"{DRINK_NAME[d]} ↓ {R(self.game.economy.price(d))}")
            target = round((45 if d == 2 else 30 if d == 3 else 22)
                           * (1 + S["barLevel"] * 0.35) * (1.4 if demand >= 4 else 1))
            if S["stock"][d] < target * 0.45:
                qty = 50 if S["stock"][d] < target * 0.2 else 10
                cost = DRINK_COST[d] * qty * (0.9 if qty >= 50 else 1)
                if S["money"] - cost >= reserve:
                    S["money"] -= cost
                    S["stock"][d] += qty
                    self.game.economy.log_stock("compra (Gestor)", DRINK_NAME[d], qty, drink=d)
                    bought.append(f"+{qty} {DRINK_NAME[d]}")
            S["drinkDemand"][d] = int(S["drinkDemand"][d] * 0.66)
        for i in range(len(ING_NAME)):
            if S["ingStock"][i] < 6:
                cost = ING_COST[i] * 10
                if S["money"] - cost >= reserve:
                    S["money"] -= cost
                    S["ingStock"][i] += 10
                    self.game.economy.log_stock("compra (Gestor)", ING_NAME[i], 10)
                    bought.append(f"+10 {ING_NAME[i]}")
        if bought:
            self.game.toast("🧑‍💼 Gestor repôs o estoque: " + ", ".join(bought) + ".")
        if price_notes:
            self.game.toast("🧑‍💼 Gestor ajustou preços pela demanda: " + " · ".join(price_notes) + ".")
        if bought or price_notes:
            note = "🧑‍💼 Gestor · " + self.game.clock_text() + " — " + " | ".join(
                x for x in [("repôs " + ", ".join(bought)) if bought else "",
                            ("preços: " + " · ".join(price_notes)) if price_notes else ""] if x)
            self.game.events.append({"type": "manager_note", "text": note})
            self.game.panel_dirty = True
