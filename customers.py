"""Os clientes: chegada, paciência, humor, pedidos e atendimento."""
from catalog import (DRINK_NAME, DRINK_PRICE, DRINK_EXOTIC, DRINK_CRAFT, DRINKS, PRICE_STEPS, ST_WAITER, ST_CASHIER, UP_SOUND, UP_COUNTER, CLOSE_MIN, SHIRTS, PANTS, clamp, R)
from part import Part
from customer import Customer


class Crowd(Part):
    # ---------- clientes ----------
    def pick_drink(self):
        S, w, total = self.S, [], 0
        for i in range(DRINKS):
            if not self.game.economy.unlocked(i):
                w.append(0)
                continue
            x = 4
            if i == 2:
                x = 16
            elif i == 3:
                x = 11
            elif i in (0, 1):
                x = 6
            if DRINK_EXOTIC[i]:
                x = 3 + S["barLevel"] * 1.6
            if DRINK_CRAFT[i]:
                x = 7 if S["stock"][i] > 0 else 1.2
            if S["stock"][i] <= 0 and not DRINK_CRAFT[i]:
                x *= 0.35
            w.append(x)
            total += x
        r = self.game.rng.random() * total
        for i in range(DRINKS):
            r -= w[i]
            if r <= 0:
                return i
        return 2

    def hour_interval(self):
        return self.game.flow.period_info()[2]

    def spawn(self, dt):
        self.game.spawn_timer -= dt
        if self.game.spawn_timer > 0:
            return
        lo, hi = self.hour_interval()
        self.game.spawn_timer = (lo + self.game.rng.random() * (hi - lo)) / max(0.1, self.game.flow.flow_factor())
        if len(self.game.customers) >= self.game.economy.capacity():
            self.game.queue_count = min(20, self.game.queue_count + 1)
            return
        if self.game.queue_count > 0:
            self.game.queue_count -= 1
        taken = {c.seat for c in self.game.customers}
        seat = 0
        while seat in taken:
            seat += 1
        roll = self.game.rng.randrange(100)
        ctype = 0
        if roll < 6 + self.S["barLevel"] * 2:
            ctype = 1
        elif roll < 11:
            ctype = 2
        elif roll < 21:
            ctype = 3
        drink = self.pick_drink()
        base = 55 + self.game.rng.random() * 45
        if ctype == 1:
            base *= 0.65
        if ctype == 3:
            base *= 1.25
        base *= 1 + self.S["staffCount"][ST_WAITER] * 0.10 + self.S["upgradeLevel"][UP_SOUND] * 0.08
        mult = PRICE_STEPS[self.S["priceStep"][drink]]
        if mult > 1.5:
            base /= 1 + (mult - 1.5) * 0.35
        self.game.customers.append(Customer(
            id=self.game.next_id, seat=seat, type=ctype, drink=drink,
            patience=base, patienceMax=base,
            shirt=self.game.rng.choice(SHIRTS), pants=self.game.rng.choice(PANTS)))
        self.game.next_id += 1

    @staticmethod
    def patience_frac(c):
        return clamp(c.patience / c.patienceMax, 0, 1) if c.patienceMax > 0 else 0

    def mood(self, c):
        if c.state == "drinking":
            return 4 if c.drunk > 0.55 else 0
        if c.state == "leaving":
            return (4 if c.drunk > 0.55 else 0) if c.drinksHad > 0 else 3
        f = self.patience_frac(c)
        return 1 if f > 0.55 else 2 if f > 0.25 else 3

    def mood_name(self, c):
        """Expressão facial do boneco, desenhada em CSS."""
        st = c.state
        if st == "entering":
            return "calm"
        if st == "drinking":
            if c.drunk > 0.55:
                return "drunk"
            return "celebrate" if c.stateTime < 2.2 else "happy"
        if st == "leaving":
            if c.drinksHad == 0:
                return "angry"
            return "drunk" if c.drunk > 0.55 else "happy"
        if st == "nostock":
            return "sad"
        f = self.patience_frac(c)
        return "calm" if f > 0.55 else "impatient" if f > 0.25 else "angry"

    @staticmethod
    def drunk_level(c):
        return 0 if c.drunk < 0.3 else 1 if c.drunk < 0.55 else 2 if c.drunk < 0.85 else 3

    @staticmethod
    def slur(text, c):
        """Fala arrastada de quem já bebeu bastante."""
        if c.drunk <= 0.55:
            return text
        return text + "… hic! 🥴"

    def leave_angry(self, c):
        S = self.S
        S["totalLost"] += 1
        S["dayLost"] += 1
        S["reputation"] = clamp(S["reputation"] - (0.12 if c.type == 2 else 0.025), 0, 5)
        c.state = "leaving"
        c.stateTime = 0
        if c.type == 2:
            self.game.toast("O crítico foi embora sem ser atendido! Reputação caiu.")

    def decide_swap_or_leave(self, c):
        options = [i for i in range(DRINKS)
                   if i != c.drink and self.game.economy.unlocked(i) and self.S["stock"][i] > 0]
        chance = 0.55 + self.S["reputation"] * 0.07
        if c.type == 1:
            chance -= 0.15
        if c.type == 3:
            chance += 0.15
        if options and self.game.rng.random() < chance:
            nd = self.game.rng.choice(options)
            if PRICE_STEPS[self.S["priceStep"][nd]] > 3.2 and self.game.rng.random() < 0.5:
                self.leave_angry(c)
                return
            c.drink = nd
            c.state = "waiting"
            c.stateTime = 0
            c.patience = max(c.patience, c.patienceMax * 0.45)
            self.game.toast(f"Cliente trocou o pedido: agora quer {DRINK_NAME[nd]}.")
        else:
            self.leave_angry(c)

    def update_customers(self, dt):
        S = self.S
        for c in list(self.game.customers):
            c.stateTime += dt
            st = c.state
            if st == "entering":
                if c.stateTime > 1.3:
                    c.state = "waiting" if S["stock"][c.drink] > 0 else "nostock"
                    c.stateTime = 0
                    if c.state == "nostock":
                        c.waitNoStock = 6 + self.game.rng.random() * 6
            elif st == "waiting":
                if S["stock"][c.drink] <= 0:
                    c.state = "nostock"
                    c.stateTime = 0
                    c.waitNoStock = 6 + self.game.rng.random() * 6
                else:
                    c.patience -= dt
                    if c.patience <= 0:
                        self.leave_angry(c)
            elif st == "nostock":
                if S["stock"][c.drink] > 0:
                    c.state = "waiting"
                else:
                    c.waitNoStock -= dt
                    c.patience -= dt * 0.6
                    if c.waitNoStock <= 0 or c.patience <= 0:
                        self.decide_swap_or_leave(c)
            elif st == "drinking":
                if c.stateTime > 14 + self.game.rng.random() * 10:
                    if c.drinksHad < 3 and self.game.rng.random() < 0.45 and S["clockMin"] < CLOSE_MIN - 30:
                        c.drink = self.pick_drink()
                        c.state = "waiting"
                        c.stateTime = 0
                        c.patience = c.patienceMax * 0.8
                    else:
                        c.state = "leaving"
                        c.stateTime = 0
            elif st == "leaving":
                if c.stateTime > 1.6:
                    self.game.customers.remove(c)

    # ---------- servir / prioridade / combo / lote ----------
    def can_serve(self, c):
        return c.state == "waiting" and self.S["stock"][c.drink] > 0

    def priority(self, c):
        """Menor = mais urgente. VIP/crítico pesam mais na fila."""
        w = {1: 0.75, 2: 0.6}.get(c.type, 1.0)
        return c.patience * w

    def servable_sorted(self):
        return sorted([c for c in self.game.customers if self.can_serve(c)], key=self.priority)

    def next_servable(self):
        lst = self.servable_sorted()
        return lst[0] if lst else None

    def serve(self, c, by_player=True):
        if not self.can_serve(c):
            return -1
        S = self.S
        S["stock"][c.drink] -= 1
        self.game.economy.log_stock("venda", DRINK_NAME[c.drink], -1, drink=c.drink)
        p = self.game.economy.price(c.drink)
        if self.game.flow.happy_active():
            p *= 0.8          # desconto do happy hour
        frac = self.patience_frac(c)
        tip_rate = 0.02 + frac * 0.16
        tip_rate += S["staffCount"][ST_WAITER] * 0.015 + S["staffCount"][ST_CASHIER] * 0.02
        tip_rate += S["upgradeLevel"][UP_COUNTER] * 0.02
        if S["cleanliness"] > 80:
            tip_rate += 0.03
        if S["cleanliness"] < 40:
            tip_rate *= 0.4
        mult = PRICE_STEPS[S["priceStep"][c.drink]]
        if mult > 2:
            tip_rate *= max(0.1, 1 - (mult - 2) * 0.18)
        if c.type == 1:
            tip_rate += 0.18
        if c.type == 3:
            tip_rate += 0.12
        if by_player:
            # Combo: servir em sequência rápida (janela de 4s) rende gorjeta extra
            self.game.combo = self.game.combo + 1 if self.game.combo_timer > 0 else 1
            self.game.combo_timer = 4
            if self.game.combo >= 3:
                tip_rate += min(0.15, 0.02 * (self.game.combo - 2))
        tip = p * max(0, tip_rate) * (0.7 + self.game.rng.random() * 0.6)
        gain = p + tip
        S["money"] += gain
        S["totalEarned"] += gain
        S["dayRevenue"] += p
        S["dayTips"] += tip
        S["totalSales"] += 1
        S["drinkDemand"][c.drink] += 1
        if c.drinksHad == 0:
            S["totalServed"] += 1
            S["dayServed"] += 1
        c.drinksHad += 1
        c.drunk = min(1, c.drunk + (0.34 if DRINK_PRICE[c.drink] >= 15 else 0.16))
        c.state = "drinking"
        c.stateTime = 0
        S["cleanliness"] = max(0, S["cleanliness"] - 0.35)
        rep_gain = 0.0012 + frac * 0.002
        if c.type == 2:
            rep_gain = 0.03 + frac * 0.03
        if mult > 2.5:
            rep_gain *= 0.3
        S["reputation"] = clamp(S["reputation"] + rep_gain, 0, 5)
        self.game.events.append({"type": "floater", "text": "+" + R(gain)})
        self.game.events.append({"type": "sound", "name": "coin"})
        self.game.events.append({"type": "bartender"})
        return gain

    def serve_next(self):
        c = self.next_servable()
        if c and self.serve(c) >= 0:
            self.game.selected_id = c.id
            return True
        return False

    def serve_batch(self):
        """Serve até 3 clientes mais urgentes de uma vez (tecla B)."""
        lst = self.servable_sorted()[:3]
        if not lst:
            self.game.toast("Ninguém esperando com estoque agora.")
            return
        total = 0
        for c in lst:
            g = self.serve(c)
            if g > 0:
                total += g
        if len(lst) > 1:
            self.game.toast(f"🍻 Lote servido: {len(lst)} clientes, +{R(total)} no caixa!")
