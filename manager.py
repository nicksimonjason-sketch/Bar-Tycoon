"""O Gestor toca o bar sozinho: atende, limpa, repõe, produz, ajusta preços,
resgata prêmios, investe, abre o bar — e conta tudo o que fez."""
from catalog import (DRINK_NAME, DRINK_COST, DRINK_CRAFT, DRINKS, PRICE_STEPS, ING_NAME, ING_COST,
                     CRAFT_DRINK, CRAFT_ING, CRAFT_ING_QTY, STAFF_NAME, UP_NAME, UP_COST, LEVEL_NAME,
                     LEVEL_COST, LEVEL_RENT, ST_BARTENDER, ST_WAITER, ST_CASHIER, ST_CLEANER,
                     ST_BREWER, ST_MANAGER, R)
from part import Part

PRICE_CAP = PRICE_STEPS.index(1.5)   # acima disso o preço começa a espantar cliente
REOPEN_AFTER = 3.0                   # segundos reais para ler o fechamento


class Manager(Part):
    def __init__(self, game):
        super().__init__(game)
        self.closed_for = 0.0
        self.serve_timer = 0.0

    def active(self):
        return self.S["staffCount"][ST_MANAGER] > 0

    # ---------- relatório ----------
    def report(self, done):
        if not done:
            return
        S = self.S
        text = " | ".join(done)
        log = S.setdefault("managerLog", [])
        log.append({"day": S["day"], "clock": self.game.clock_text(), "text": text})
        del log[:-30]
        self.game.toast("🧑‍💼 Gestor: " + text)
        self.game.events.append({"type": "manager_note",
                                 "text": f"🧑‍💼 Gestor · {self.game.clock_text()} — {text}"})
        self.game.panel_dirty = True

    # ---------- abrir o bar ----------
    def open_bar(self):
        self.closed_for = 0.0
        self.game.next_day()
        self.report([f"o Gestor abriu o bar (dia {self.S['day']}) ☀️"])
        self.game.toasts[-1]["msg"] = f"🧑‍💼 Gestor abriu o bar! Começou o dia {self.S['day']}."

    def while_closed(self, dt_real):
        if not self.active():
            return
        self.closed_for += dt_real
        if self.closed_for >= REOPEN_AFTER:
            self.open_bar()

    # ---------- rotina ----------
    def work(self, dt):
        if not self.active():
            return
        S = self.S
        # sem bartender, o próprio Gestor atende no balcão
        if S["staffCount"][ST_BARTENDER] <= 0:
            self.serve_timer -= dt
            if self.serve_timer <= 0 and self.game.crowd.next_servable():
                self.serve_timer = 6.0 / (0.7 + 0.3 * S["staffLevel"][ST_MANAGER])
                self.game.crowd.serve(self.game.crowd.next_servable(), by_player=False)
        self.game.manager_timer -= dt
        if self.game.manager_timer > 0:
            return
        self.game.manager_timer = max(4, 14 - S["staffLevel"][ST_MANAGER] * 2 - S["staffCount"][ST_MANAGER])
        done = []
        for task in (self.claim, self.clean, self.restock, self.produce, self.adjust_prices,
                     self.happy_hour, self.invest):
            done += task()
        self.report(done)

    def claim(self):
        goals, contests = self.game.progress.prizes_ready()
        if not goals and not contests:
            return []
        total = self.game.progress.claim_all_prizes()
        return [f"resgatou {len(goals) + len(contests)} prêmio(s): +{R(total)}"]

    def clean(self):
        if self.S["cleanliness"] >= 60:
            return []
        self.S["cleanliness"] = min(100, self.S["cleanliness"] + 35)
        return ["limpou o bar"]

    def buy_drink(self, d, qty, floor):
        """Compra sem deixar o caixa abaixo de `floor`."""
        S = self.S
        cost = DRINK_COST[d] * qty * (0.9 if qty >= 50 else 1)
        if S["money"] - cost < floor:
            return False
        S["money"] -= cost
        S["stock"][d] += qty
        self.game.economy.log_stock("compra (Gestor)", DRINK_NAME[d], qty, drink=d)
        return True

    def restock(self):
        S, bought, short = self.S, [], False
        floor = self.game.economy.rent_today()
        for d in sorted(range(DRINKS), key=lambda x: S["stock"][x]):
            if not self.game.economy.unlocked(d) or DRINK_CRAFT[d]:
                continue
            target = round((45 if d == 2 else 30 if d == 3 else 22) * (1 + S["barLevel"] * 0.35))
            if S["stock"][d] >= target * 0.6:
                continue
            qty = 50 if target - S["stock"][d] >= 30 else 10
            total = 0
            while S["stock"][d] < target * 0.9 and self.buy_drink(d, qty, floor):
                total += qty
            if not total and self.buy_drink(d, 10, 0 if S["stock"][d] == 0 else floor):
                total = 10
            if total:
                bought.append(f"+{total} {DRINK_NAME[d]}")
            elif S["stock"][d] == 0:
                short = True
        done = ["comprou " + ", ".join(bought)] if bought else []
        if short and S["loanDay"] != S["day"]:
            self.game.economy.emergency_loan()
            done.append("pegou o crédito do fornecedor")
        return done

    def produce(self):
        S = self.S
        if S["craftActive"] >= 0:
            return []
        k = min(range(len(CRAFT_DRINK)), key=lambda x: S["stock"][CRAFT_DRINK[x]])
        if S["stock"][CRAFT_DRINK[k]] >= 30:
            return []
        ing, need, done = CRAFT_ING[k], CRAFT_ING_QTY[k], []
        if S["ingStock"][ing] < need:
            cost = ING_COST[ing] * 10
            if S["money"] - cost < self.game.economy.rent_today():
                return []
            S["money"] -= cost
            S["ingStock"][ing] += 10
            self.game.economy.log_stock("compra (Gestor)", ING_NAME[ing], 10)
            done.append(f"comprou +10 {ING_NAME[ing]}")
        S["ingStock"][ing] -= need
        self.game.economy.log_stock("produção (insumo)", ING_NAME[ing], -need)
        S["craftActive"], S["craftProgress"] = k, 0
        return done + [f"colocou {DRINK_NAME[CRAFT_DRINK[k]]} para produzir"]

    def adjust_prices(self):
        """Só sobe preço (do que tem procura). Nunca baixa o que você definiu."""
        S, notes = self.S, []
        for d in range(DRINKS):
            if not self.game.economy.unlocked(d):
                continue
            waiting = sum(1 for c in self.game.customers
                          if c.state in ("waiting", "nostock") and c.drink == d)
            if S["drinkDemand"][d] + waiting * 2 >= 4 and S["priceStep"][d] < PRICE_CAP:
                S["priceStep"][d] += 1
                notes.append(f"{DRINK_NAME[d]} ↑ {R(self.game.economy.price(d))}")
            S["drinkDemand"][d] = int(S["drinkDemand"][d] * 0.66)
        return ["preços: " + ", ".join(notes)] if notes else []

    def happy_hour(self):
        S, flow = self.S, self.game.flow
        quiet = len(self.game.customers) < self.game.economy.capacity() * 0.5
        if (S.get("happyDay") == S["day"] or not 17 * 60 <= S["clockMin"] < 21 * 60
                or not quiet or S["money"] < 80 + self.reserve()):
            return []
        flow.start_happy_hour()
        return ["lançou o happy hour"]

    # ---------- investimentos ----------
    def reserve(self):
        """Caixa que o Gestor não gasta: dois dias de salários e aluguel."""
        return max(500, 2 * (self.game.economy.daily_salaries() + self.game.economy.rent_today()))

    def invest(self):
        """Um investimento por ronda, sempre guardando a reserva."""
        S = self.S
        spare = S["money"] - self.reserve()
        level = S["barLevel"]
        if level < len(LEVEL_NAME) - 1 and spare >= LEVEL_COST[level + 1] + 2 * LEVEL_RENT[level + 1]:
            S["money"] -= LEVEL_COST[level + 1]
            S["barLevel"] += 1
            return [f"expandiu o bar: agora é {LEVEL_NAME[S['barLevel']]}"]
        team = self.game.economy
        # cliente desistindo: primeiro reforça o balcão
        if S["dayLost"] > 5:
            i = ST_BARTENDER
            if S["staffCount"][i] and S["staffLevel"][i] < 5 and team.train_cost(i) <= spare:
                S["money"] -= team.train_cost(i)
                S["staffLevel"][i] += 1
                return [f"treinou {STAFF_NAME[i]} (casa cheia)"]
            if S["staffCount"][i] < 8 and team.hire_cost(i) <= spare:
                S["money"] -= team.hire_cost(i)
                S["staffCount"][i] += 1
                return [f"contratou mais um {STAFF_NAME[i]} (casa cheia)"]
        options = []     # (custo, ação, texto)
        for i in (ST_BARTENDER, ST_CLEANER, ST_WAITER, ST_CASHIER, ST_BREWER):
            if S["staffCount"][i] == 0:
                options.append((team.hire_cost(i), ("staffCount", i), f"contratou {STAFF_NAME[i]}"))
        for i in range(len(STAFF_NAME)):
            if S["staffCount"][i] and S["staffLevel"][i] < 5:
                options.append((team.train_cost(i), ("staffLevel", i), f"treinou {STAFF_NAME[i]}"))
        for i in range(len(UP_COST)):
            if S["upgradeLevel"][i] < 10:
                options.append((self.game.economy.upgrade_cost(i), ("upgradeLevel", i), f"melhorou {UP_NAME[i]}"))
        if not options:
            return []
        cost, (key, i), text = min(options, key=lambda o: o[0])
        saving = level < len(LEVEL_NAME) - 1 and cost > 0.15 * LEVEL_COST[level + 1]
        if cost > spare or saving:      # junta dinheiro para expandir
            return []
        S["money"] -= cost
        S[key][i] += 1
        return [text]
