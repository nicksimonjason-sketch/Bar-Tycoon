#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bar Tycoon — versão em Python (roda no navegador via Pyodide).

TODA a lógica do jogo vive neste arquivo: economia, clientes, equipe
(incluindo o Gestor), produção artesanal, melhorias, 5 níveis, metas,
concursos, fechamento do dia, ganho offline e a geração do HTML da
cena/painéis. O JavaScript (bridge.js) é só a ponte mínima: carrega o
Pyodide, chama tick()/action()/key() aqui e injeta o HTML retornado.

Melhorias de jogabilidade desta versão:
- Fila de prioridade visível: selos 1º/2º/3º nos clientes mais urgentes,
  paciência em segundos na bolha e botão "Servir em lote" (tecla B).
- Combo: servir em sequência rápida aumenta a gorjeta.
- Aviso acionável de estoque baixo com botão "Repor o que falta".
- Tutorial rápido na primeira abertura (botão 🎓 reabre).
- Anti-quebra: caixa inicial maior, aluguel de estreia (metade nos
  3 primeiros dias), crédito de emergência do fornecedor e compras
  que nunca deixam o caixa abaixo de zero sem você confirmar o crédito.
- Velocidade 1x–5x acelera TUDO na mesma proporção, inclusive a
  entrada de clientes (preferência expressa do Salomão).
- Fluxo de clientes prático e transparente: painel de movimento por
  faixa de horário, ritmo atual, fatores que ajudam/atrapalham
  (reputação, preço médio, limpeza, neon/marketing) e Happy Hour
  acionável (tecla H) com custo/benefício mostrado.
- Bonecos vivos: sentam nas cadeiras, sorriem, comemoram, ficam
  impacientes/bravos, tristes ao sair e bêbados progressivamente
  (bochecha vermelha, balanço, olhos semicerrados, fala arrastada).
- Gestão com entrada/saída de estoque: saldo, entradas e saídas do
  dia por bebida e histórico de movimentações recentes.
- Atalhos: V tela cheia, 1/2/3/5 e +/- velocidade, H happy hour,
  N abrir o dia (só disponível após o fechamento).
"""
import json
import math
import random

# ---------------- Catálogos (mesma economia do app/site original) ----------------
DRINK_NAME = ["Água", "Refrigerante", "Cerveja", "Caipirinha", "Vodka", "Rum",
              "Whisky", "Gin Tônica", "Vinho", "Energético",
              "Cerveja Artesanal", "Licor da Casa", "Coquetel Autoral"]
DRINK_EMOJI = ["💧", "🥤", "🍺", "🍋", "🍸", "🥃", "🥃", "🍸", "🍷", "⚡", "🍻", "🍹", "🍹"]
DRINK_PRICE = [4, 7, 9, 18, 20, 20, 32, 26, 24, 15, 22, 28, 42]
DRINK_COST = [1.2, 2.5, 3.5, 6, 8, 8, 14, 10, 10, 6, 0, 0, 0]
DRINK_EXOTIC = [0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 1, 1, 1]
DRINK_UNLOCK = [0, 0, 0, 0, 1, 1, 2, 2, 2, 1, 0, 0, 0]
DRINK_CRAFT = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1]
DRINKS = len(DRINK_NAME)
# Preços de 0,5x até 6,0x do base = até +500%
PRICE_STEPS = [0.5, 0.7, 0.85, 1.0, 1.15, 1.3, 1.5, 1.75, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0]
ING_NAME = ["Malte e lúpulo", "Frutas frescas", "Ervas e especiarias"]
ING_COST = [6, 5, 7]
CRAFT_DRINK = [10, 11, 12]
CRAFT_ING = [0, 1, 2]
CRAFT_ING_QTY = [6, 5, 4]
CRAFT_YIELD = [12, 10, 8]
CRAFT_TIME = [45, 60, 90]
STAFF_NAME = ["Bartender", "Garçom", "Caixa", "Faxineiro", "Mestre Cervejeiro", "Gestor"]
STAFF_EMOJI = ["🍸", "🤵", "🧾", "🧹", "👨‍🍳", "🧑‍💼"]
STAFF_DESC = ["Atende clientes sozinho, sem você tocar",
              "Clientes esperam mais e dão mais gorjeta",
              "Gorjetas maiores e fechamento organizado",
              "Mantém o bar limpo automaticamente",
              "Produção artesanal mais rápida e valiosa",
              "Ajusta os preços conforme a demanda e repõe o estoque automaticamente"]
STAFF_HIRE = [600, 400, 450, 300, 900, 1500]
STAFF_SALARY = [120, 85, 90, 65, 160, 220]
ST_BARTENDER, ST_WAITER, ST_CASHIER, ST_CLEANER, ST_BREWER, ST_MANAGER = range(6)
UP_NAME = ["Mais lugares", "Som ambiente", "Letreiro neon", "Marketing", "Balcão profissional"]
UP_DESC = ["+4 lugares de capacidade", "Clientes mais pacientes e felizes",
           "Atrai mais clientes, principalmente à noite",
           "Mais fluxo de clientes o dia todo",
           "Atendimento mais rápido e gorjetas maiores"]
UP_COST = [500, 700, 900, 1100, 1300]
UP_SEATS, UP_SOUND, UP_NEON, UP_MARKETING, UP_COUNTER = range(5)
LEVEL_NAME = ["Boteco da Esquina", "Bar do Bairro", "Pub da Orla", "Lounge Salvador", "Clube Premium"]
LEVEL_CAPACITY = [6, 10, 16, 24, 36]
LEVEL_RENT = [80, 180, 380, 750, 1400]
LEVEL_COST = [0, 4000, 15000, 45000, 120000]
GOAL_NAME = ["Primeiras vendas", "Bar movimentado", "Cem clientes felizes", "Equipe formada",
             "Subiu de nível", "Boa fama no bairro", "Milhares no caixa", "Produtor artesanal",
             "Bar conhecido na cidade", "Campeão de concursos", "Império da noite"]
GOAL_TYPE = [0, 0, 2, 3, 4, 5, 1, 7, 5, 6, 1]
GOAL_TARGET = [25, 250, 100, 3, 1, 35, 20000, 60, 45, 2, 250000]
GOAL_PRIZE = [200, 800, 600, 1000, 2000, 2500, 5000, 3000, 8000, 10000, 50000]
CONTEST_NAME = ["Boteco Querido do Bairro", "Bar Mais Limpo da Rua", "Equipe dos Sonhos",
                "Carta de Bebidas Exóticas", "Rei da Caipirinha de Salvador", "Bar Revelação do Ano",
                "Concurso dos Bares Locais de Salvador", "Melhor Lounge da Bahia", "Lenda da Noite Baiana"]
CONTEST_PRIZE = [500, 900, 1800, 3000, 6000, 9000, 20000, 45000, 120000]
CONTEST_CRIT_TYPE = [[5, 0], [9, 2], [3, 5], [8, 0], [7, 5], [4, 5, 0], [5, 8, 2], [4, 5, 9], [4, 5, 1, 6]]
CONTEST_CRIT_TARGET = [[25, 30], [90, 150], [4, 30], [3, 400], [80, 38], [2, 40, 1000],
                       [42, 4, 600], [3, 45, 85], [4, 48, 300000, 5]]
TYPE_NAME = ["", "VIP", "Crítico", "Turista"]
OPEN_MIN, CLOSE_MIN = 600, 1560          # abre 10h, fecha 2h
SHIRTS = ["#e74c3c", "#3498db", "#2ecc71", "#f39c12", "#9b59b6",
          "#1abc9c", "#ff6b9d", "#f5f5f5", "#5d7fa3", "#e67e22"]
PANTS = ["#2c3e50", "#1a1a2e", "#5d4037", "#37474f", "#6d4c41", "#283593"]
FACES = ["😀", "😐", "😠", "😢", "🥴"]   # feliz, esperando, impaciente, triste, bêbado
TAB_ORDER = ["estoque", "equipe", "melhorias", "producao", "metas", "concursos"]
LOW_STOCK = 5                            # aviso acionável a partir daqui


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def money(v):
    neg = v < 0
    v = abs(v)
    if v >= 1000000:
        s = f"{v/1000000:.2f}".replace(".", ",") + " mi"
    elif v >= 10000:
        s = f"{v/1000:.1f}".replace(".", ",") + " mil"
    elif v == int(v):
        s = f"{int(v):,}".replace(",", ".")
    else:
        s = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("-" if neg else "") + s


def R(v):
    return "R$ " + money(v)


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def crit_label(t, target):
    if t == 0:
        return f"Vender {target} bebidas"
    if t == 1:
        return f"Ganhar R$ {money(target)} no total"
    if t == 2:
        return f"Atender {target} clientes"
    if t == 3:
        return f"Ter {target} funcionários"
    if t == 4:
        return f"Chegar ao nível {LEVEL_NAME[target]}"
    if t == 5:
        return f"Reputação {target/10:.1f}★".replace(".", ",")
    if t == 6:
        return f"Vencer {target} concursos"
    if t == 7:
        return f"Produzir {target} bebidas artesanais"
    if t == 8:
        return f"Ter {target} bebidas exóticas em estoque"
    if t == 9:
        return f"Limpeza em {target}%"
    return ""


def fresh_state():
    return {
        "money": 500, "day": 1, "clockMin": OPEN_MIN, "barLevel": 0,
        "reputation": 3.0, "cleanliness": 100, "speed": 1, "paused": False,
        "started": False, "tutorialSeen": False,
        "stock": [25, 20, 35, 14, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        "priceStep": [3] * DRINKS, "ingStock": [6, 5, 4],
        "staffCount": [0] * 6, "staffLevel": [1] * 6,
        "upgradeLevel": [0] * 5, "craftActive": -1, "craftProgress": 0,
        "totalSales": 0, "totalServed": 0, "totalLost": 0, "totalCrafted": 0,
        "totalEarned": 0, "dayRevenue": 0, "dayTips": 0, "dayServed": 0, "dayLost": 0,
        "drinkDemand": [0] * DRINKS,
        "goalState": [0] * len(GOAL_NAME), "contestState": [0] * len(CONTEST_NAME),
        "loanDue": 0, "loanDay": 0, "lastSeenMs": 0,
        "happyUntil": 0, "happyDay": 0,
        "stockInDay": [0] * DRINKS, "stockOutDay": [0] * DRINKS,
        "stockLog": [],
    }


class Game:
    def __init__(self):
        self.S = fresh_state()
        self.customers = []
        self.next_id = 1
        self.spawn_timer = 0.8
        self.staff_timer = 0
        self.manager_timer = 8
        self.queue_count = 0
        self.toasts = []            # [{msg, age}]
        self.events = []            # floaters/som/modal p/ a ponte JS
        self.celebration = None
        self.day_closed = None
        self.offline_report = None
        self.active_tab = "estoque"
        self.selected_id = None
        self.combo = 0
        self.combo_timer = 0
        self.save_timer = 0
        self.tab_timer = 0
        self.panel_dirty = True
        self.scene_sig = ""
        self.now_ms = 0
        self.rng = random.Random()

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

    def crit_value(self, t):
        S = self.S
        return {0: S["totalSales"], 1: S["totalEarned"], 2: S["totalServed"],
                3: self.staff_total(), 4: S["barLevel"], 5: S["reputation"] * 10,
                6: sum(1 for s in S["contestState"] if s == 2),
                7: S["totalCrafted"], 8: self.exotic_in_stock(),
                9: S["cleanliness"]}.get(t, 0)

    def clock_text(self):
        m = int(self.S["clockMin"])
        return f"{(m // 60) % 24:02d}:{m % 60:02d}"

    def toast(self, msg):
        self.toasts.append({"msg": msg, "age": 0})
        self.toasts = self.toasts[-4:]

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
            "day": S["day"], "clock": self.clock_text(), "kind": kind,
            "name": name, "qty": qty, "note": note})
        S["stockLog"] = S["stockLog"][-40:]

    # ---------- fluxo de clientes (frequência prática e transparente) ----------
    def period_info(self):
        """Faixa de horário atual: nome, emoji, intervalo-base de chegada
        (segundos de jogo entre clientes) e leitura prática."""
        h = self.S["clockMin"] / 60
        if h < 12:
            return ("Manhã", "🌅", (14, 22), "movimento fraco — bom pra repor estoque e produzir")
        if h < 17:
            return ("Tarde", "☀️", (10, 16), "movimento moderado")
        if h < 19:
            return ("Pré-pico", "🌇", (7, 12), "a casa começa a encher")
        if h < 23.5:
            return ("Pico da noite", "🌙", (2, 6), "hora de ouro — estoque e equipe prontos!")
        return ("Madrugada", "🦉", (5, 10), "movimento caindo até fechar às 2h")

    def happy_active(self):
        return self.S.get("happyDay") == self.S["day"] and self.S["clockMin"] < self.S.get("happyUntil", 0)

    def flow_breakdown(self):
        """Cada fator que multiplica a chegada de clientes, com rótulo
        prático — é isso que o painel de fluxo mostra ao jogador."""
        S = self.S
        steps = [PRICE_STEPS[S["priceStep"][i]] for i in range(DRINKS) if self.unlocked(i)]
        avg = sum(steps) / max(1, len(steps))
        price_f = max(0.35, 1.6 / avg) if avg > 1.6 else 1.0
        clean_f = 0.6 if S["cleanliness"] < 40 else 1.0
        return [
            ("⭐ Reputação", 0.7 + S["reputation"] * 0.14,
             f"{S['reputation']:.1f}★".replace(".", ",")),
            ("🏷 Preço médio", price_f,
             f"{avg:.1f}x o base".replace(".", ",") + (" — caro espanta!" if avg > 1.6 else "")),
            ("🧹 Limpeza", clean_f,
             f"{round(S['cleanliness'])}%" + (" — sujo afasta!" if clean_f < 1 else "")),
            ("✨ Neon + marketing",
             1 + S["upgradeLevel"][UP_NEON] * 0.12 + S["upgradeLevel"][UP_MARKETING] * 0.18,
             f"neon nv.{S['upgradeLevel'][UP_NEON]} · marketing nv.{S['upgradeLevel'][UP_MARKETING]}"),
            ("🏙 Nível do bar", 1 + S["barLevel"] * 0.25, LEVEL_NAME[S["barLevel"]]),
            ("🍻 Happy hour", 1.8 if self.happy_active() else 1.0,
             "ativo!" if self.happy_active() else "inativo (tecla H)"),
        ]

    def flow_factor(self):
        f = 1.0
        for _, v, _ in self.flow_breakdown():
            f *= v
        return f

    def arrival_rate(self):
        """Clientes por minuto real, no ritmo e velocidade atuais."""
        _, _, (lo, hi), _ = self.period_info()
        avg_interval = (lo + hi) / 2 / max(0.1, self.flow_factor())
        return 60 * self.S["speed"] / max(0.1, avg_interval)

    def flow_html(self):
        name, emoji, _, tip = self.period_info()
        rate = self.arrival_rate()
        level = ("🔥 lotando" if rate >= 14 else "🟢 movimentado" if rate >= 7
                 else "🟡 moderado" if rate >= 3.5 else "🔴 fraco")
        bars = []
        for label, v, detail in self.flow_breakdown():
            pct = round(clamp((v - 0.3) / 1.7, 0, 1) * 100)
            cls = "good" if v > 1.05 else "bad" if v < 0.95 else "mid"
            bars.append(
                f'<span class="flow-factor" title="{esc(detail)}">{label} '
                f'<i class="flow-bar"><b class="{cls}" style="width:{pct}%"></b></i>'
                f'<em>{v:.2f}x</em></span>'.replace(".", ",", 1))
        if self.happy_active():
            left = max(0, round(self.S["happyUntil"] - self.S["clockMin"]))
            happy_btn = (f'<button class="small-btn gold" disabled>'
                         f'🍻 Happy hour ativo · faltam {left} min de jogo</button>')
        elif self.S.get("happyDay") == self.S["day"]:
            happy_btn = ('<button class="small-btn" disabled title="Um happy hour por dia">'
                         '🍻 Happy hour já usado hoje</button>')
        else:
            happy_btn = ('<button class="small-btn gold" data-act="happy-hour" '
                         'title="Custa R$ 80 de divulgação, dura 2h de jogo, '
                         'clientes chegam 1,8x mais rápido e as bebidas saem com 20% de desconto">'
                         '🍻 Happy hour · R$ 80 <kbd>H</kbd></button>')
        nxt = "pausado" if self.S["paused"] else f"{max(0, self.spawn_timer):.0f}s"
        return (f'<div class="flow-strip"><span class="flow-main">{emoji} <b>{name}</b> · '
                f'{level} · ≈<b>{rate:.1f} clientes/min</b> · próximo em <b>{nxt}</b>'
                f'<small>{esc(tip)}</small></span>'
                f'<span class="flow-factors">{"".join(bars)}</span>{happy_btn}</div>'
                .replace(f"{rate:.1f}", f"{rate:.1f}".replace(".", ",")))

    def start_happy_hour(self):
        S = self.S
        if self.happy_active():
            self.toast("🍻 Happy hour já está rolando!")
            return
        if S.get("happyDay") == S["day"]:
            self.toast("🍻 Um happy hour por dia — amanhã tem mais.")
            return
        if self.day_closed:
            self.toast("🌙 O dia já fechou — abra o próximo dia (tecla N) primeiro.")
            return
        if S["money"] < 80:
            self.toast("Sem R$ 80 para divulgar o happy hour. Venda um pouco antes!")
            return
        S["money"] -= 80
        S["happyDay"] = S["day"]
        S["happyUntil"] = min(CLOSE_MIN, S["clockMin"] + 120)
        self.toast("🍻 HAPPY HOUR! Divulgação feita: clientes chegando 1,8x mais rápido "
                   "por 2h de jogo, bebidas com 20% de desconto. Encha a casa!")

    # ---------- salvar / carregar / offline ----------
    def init(self, save_json, now_ms):
        self.now_ms = now_ms
        loaded = False
        if save_json:
            try:
                parsed = json.loads(save_json)
                base = fresh_state()
                base.update(parsed)
                self.S = base
                loaded = True
            except Exception:
                self.S = fresh_state()
        # saves antigos: garante os campos novos com tamanho certo
        for k in ("stockInDay", "stockOutDay"):
            if not isinstance(self.S.get(k), list) or len(self.S[k]) != DRINKS:
                self.S[k] = [0] * DRINKS
        if not isinstance(self.S.get("stockLog"), list):
            self.S["stockLog"] = []
        if loaded:
            self._offline_gains(now_ms)
        if not self.S["started"]:
            self.S["started"] = True
            self.toast("Bem-vindo ao seu bar! Toque no balão do pedido para servir. 🍻")
        if not self.S.get("tutorialSeen"):
            self.events.append({"type": "tutorial"})
        if self.offline_report:
            self.events.append({"type": "modal", "title": "💤 Enquanto você estava fora",
                                "body": self.offline_report, "btn": "Continuar", "act": ""})
            self.offline_report = None
        return self.snapshot(force_panel=True, force_scene=True, force_save=True)

    def _offline_gains(self, now_ms):
        S = self.S
        if not S["started"] or not S["lastSeenMs"]:
            return
        elapsed_min = (now_ms - S["lastSeenMs"]) / 60000
        if elapsed_min < 5:
            return
        bartenders = S["staffCount"][ST_BARTENDER]
        if bartenders <= 0:
            self.offline_report = ("Enquanto você estava fora, o bar ficou parado (sem bartender).\n"
                                   "Contrate um bartender para vender offline!")
            return
        hours = min(elapsed_min / 60, 8)
        per_hour = (bartenders * (14 + 6 * S["staffLevel"][ST_BARTENDER])
                    * (0.6 + S["reputation"] * 0.15) * (1 + S["barLevel"] * 0.3))
        gain = per_hour * hours
        for _ in range(int(gain // 12)):
            for d in range(DRINKS):
                if S["stock"][d] > 0 and not DRINK_CRAFT[d]:
                    S["stock"][d] -= 1
                    self.log_stock("venda offline", DRINK_NAME[d], -1, drink=d)
                    break
        S["money"] += gain
        S["totalEarned"] += gain
        self.offline_report = (f"Sua equipe trabalhou enquanto você estava fora!\n"
                               f"Ganho offline: {R(gain)} ({hours:.1f}h de trabalho).".replace(".", ",", 1))

    # ---------- clientes ----------
    def pick_drink(self):
        S, w, total = self.S, [], 0
        for i in range(DRINKS):
            if not self.unlocked(i):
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
        r = self.rng.random() * total
        for i in range(DRINKS):
            r -= w[i]
            if r <= 0:
                return i
        return 2

    def hour_interval(self):
        return self.period_info()[2]

    def spawn(self, dt):
        self.spawn_timer -= dt
        if self.spawn_timer > 0:
            return
        lo, hi = self.hour_interval()
        self.spawn_timer = (lo + self.rng.random() * (hi - lo)) / max(0.1, self.flow_factor())
        if len(self.customers) >= self.capacity():
            self.queue_count = min(20, self.queue_count + 1)
            return
        if self.queue_count > 0:
            self.queue_count -= 1
        taken = {c["seat"] for c in self.customers}
        seat = 0
        while seat in taken:
            seat += 1
        roll = self.rng.randrange(100)
        ctype = 0
        if roll < 6 + self.S["barLevel"] * 2:
            ctype = 1
        elif roll < 11:
            ctype = 2
        elif roll < 21:
            ctype = 3
        drink = self.pick_drink()
        base = 55 + self.rng.random() * 45
        if ctype == 1:
            base *= 0.65
        if ctype == 3:
            base *= 1.25
        base *= 1 + self.S["staffCount"][ST_WAITER] * 0.10 + self.S["upgradeLevel"][UP_SOUND] * 0.08
        mult = PRICE_STEPS[self.S["priceStep"][drink]]
        if mult > 1.5:
            base /= 1 + (mult - 1.5) * 0.35
        self.customers.append({
            "id": self.next_id, "seat": seat, "type": ctype, "drink": drink,
            "state": "entering", "stateTime": 0, "patience": base, "patienceMax": base,
            "waitNoStock": 0, "drinksHad": 0, "drunk": 0,
            "shirt": self.rng.choice(SHIRTS), "pants": self.rng.choice(PANTS)})
        self.next_id += 1

    @staticmethod
    def patience_frac(c):
        return clamp(c["patience"] / c["patienceMax"], 0, 1) if c["patienceMax"] > 0 else 0

    def mood(self, c):
        if c["state"] == "drinking":
            return 4 if c["drunk"] > 0.55 else 0
        if c["state"] == "leaving":
            return (4 if c["drunk"] > 0.55 else 0) if c["drinksHad"] > 0 else 3
        f = self.patience_frac(c)
        return 1 if f > 0.55 else 2 if f > 0.25 else 3

    def mood_name(self, c):
        """Expressão facial do boneco, desenhada em CSS."""
        st = c["state"]
        if st == "entering":
            return "calm"
        if st == "drinking":
            if c["drunk"] > 0.55:
                return "drunk"
            return "celebrate" if c["stateTime"] < 2.2 else "happy"
        if st == "leaving":
            if c["drinksHad"] == 0:
                return "angry"
            return "drunk" if c["drunk"] > 0.55 else "happy"
        if st == "nostock":
            return "sad"
        f = self.patience_frac(c)
        return "calm" if f > 0.55 else "impatient" if f > 0.25 else "angry"

    @staticmethod
    def drunk_level(c):
        return 0 if c["drunk"] < 0.3 else 1 if c["drunk"] < 0.55 else 2 if c["drunk"] < 0.85 else 3

    @staticmethod
    def slur(text, c):
        """Fala arrastada de quem já bebeu bastante."""
        if c["drunk"] <= 0.55:
            return text
        return text + "… hic! 🥴"

    def leave_angry(self, c):
        S = self.S
        S["totalLost"] += 1
        S["dayLost"] += 1
        S["reputation"] = clamp(S["reputation"] - (0.12 if c["type"] == 2 else 0.025), 0, 5)
        c["state"] = "leaving"
        c["stateTime"] = 0
        if c["type"] == 2:
            self.toast("O crítico foi embora sem ser atendido! Reputação caiu.")

    def decide_swap_or_leave(self, c):
        options = [i for i in range(DRINKS)
                   if i != c["drink"] and self.unlocked(i) and self.S["stock"][i] > 0]
        chance = 0.55 + self.S["reputation"] * 0.07
        if c["type"] == 1:
            chance -= 0.15
        if c["type"] == 3:
            chance += 0.15
        if options and self.rng.random() < chance:
            nd = self.rng.choice(options)
            if PRICE_STEPS[self.S["priceStep"][nd]] > 3.2 and self.rng.random() < 0.5:
                self.leave_angry(c)
                return
            c["drink"] = nd
            c["state"] = "waiting"
            c["stateTime"] = 0
            c["patience"] = max(c["patience"], c["patienceMax"] * 0.45)
            self.toast(f"Cliente trocou o pedido: agora quer {DRINK_NAME[nd]}.")
        else:
            self.leave_angry(c)

    def update_customers(self, dt):
        S = self.S
        for c in list(self.customers):
            c["stateTime"] += dt
            st = c["state"]
            if st == "entering":
                if c["stateTime"] > 1.3:
                    c["state"] = "waiting" if S["stock"][c["drink"]] > 0 else "nostock"
                    c["stateTime"] = 0
                    if c["state"] == "nostock":
                        c["waitNoStock"] = 6 + self.rng.random() * 6
            elif st == "waiting":
                if S["stock"][c["drink"]] <= 0:
                    c["state"] = "nostock"
                    c["stateTime"] = 0
                    c["waitNoStock"] = 6 + self.rng.random() * 6
                else:
                    c["patience"] -= dt
                    if c["patience"] <= 0:
                        self.leave_angry(c)
            elif st == "nostock":
                if S["stock"][c["drink"]] > 0:
                    c["state"] = "waiting"
                else:
                    c["waitNoStock"] -= dt
                    c["patience"] -= dt * 0.6
                    if c["waitNoStock"] <= 0 or c["patience"] <= 0:
                        self.decide_swap_or_leave(c)
            elif st == "drinking":
                if c["stateTime"] > 14 + self.rng.random() * 10:
                    if c["drinksHad"] < 3 and self.rng.random() < 0.45 and S["clockMin"] < CLOSE_MIN - 30:
                        c["drink"] = self.pick_drink()
                        c["state"] = "waiting"
                        c["stateTime"] = 0
                        c["patience"] = c["patienceMax"] * 0.8
                    else:
                        c["state"] = "leaving"
                        c["stateTime"] = 0
            elif st == "leaving":
                if c["stateTime"] > 1.6:
                    self.customers.remove(c)

    # ---------- servir / prioridade / combo / lote ----------
    def can_serve(self, c):
        return c["state"] == "waiting" and self.S["stock"][c["drink"]] > 0

    def priority(self, c):
        """Menor = mais urgente. VIP/crítico pesam mais na fila."""
        w = {1: 0.75, 2: 0.6}.get(c["type"], 1.0)
        return c["patience"] * w

    def servable_sorted(self):
        return sorted([c for c in self.customers if self.can_serve(c)], key=self.priority)

    def next_servable(self):
        lst = self.servable_sorted()
        return lst[0] if lst else None

    def serve(self, c, by_player=True):
        if not self.can_serve(c):
            return -1
        S = self.S
        S["stock"][c["drink"]] -= 1
        self.log_stock("venda", DRINK_NAME[c["drink"]], -1, drink=c["drink"])
        p = self.price(c["drink"])
        if self.happy_active():
            p *= 0.8          # desconto do happy hour
        frac = self.patience_frac(c)
        tip_rate = 0.02 + frac * 0.16
        tip_rate += S["staffCount"][ST_WAITER] * 0.015 + S["staffCount"][ST_CASHIER] * 0.02
        tip_rate += S["upgradeLevel"][UP_COUNTER] * 0.02
        if S["cleanliness"] > 80:
            tip_rate += 0.03
        if S["cleanliness"] < 40:
            tip_rate *= 0.4
        mult = PRICE_STEPS[S["priceStep"][c["drink"]]]
        if mult > 2:
            tip_rate *= max(0.1, 1 - (mult - 2) * 0.18)
        if c["type"] == 1:
            tip_rate += 0.18
        if c["type"] == 3:
            tip_rate += 0.12
        if by_player:
            # Combo: servir em sequência rápida (janela de 4s) rende gorjeta extra
            self.combo = self.combo + 1 if self.combo_timer > 0 else 1
            self.combo_timer = 4
            if self.combo >= 3:
                tip_rate += min(0.15, 0.02 * (self.combo - 2))
        tip = p * max(0, tip_rate) * (0.7 + self.rng.random() * 0.6)
        gain = p + tip
        S["money"] += gain
        S["totalEarned"] += gain
        S["dayRevenue"] += p
        S["dayTips"] += tip
        S["totalSales"] += 1
        S["drinkDemand"][c["drink"]] += 1
        if c["drinksHad"] == 0:
            S["totalServed"] += 1
            S["dayServed"] += 1
        c["drinksHad"] += 1
        c["drunk"] = min(1, c["drunk"] + (0.34 if DRINK_PRICE[c["drink"]] >= 15 else 0.16))
        c["state"] = "drinking"
        c["stateTime"] = 0
        S["cleanliness"] = max(0, S["cleanliness"] - 0.35)
        rep_gain = 0.0012 + frac * 0.002
        if c["type"] == 2:
            rep_gain = 0.03 + frac * 0.03
        if mult > 2.5:
            rep_gain *= 0.3
        S["reputation"] = clamp(S["reputation"] + rep_gain, 0, 5)
        self.events.append({"type": "floater", "text": "+" + R(gain)})
        self.events.append({"type": "sound", "name": "coin"})
        self.events.append({"type": "bartender"})
        return gain

    def serve_next(self):
        c = self.next_servable()
        if c and self.serve(c) >= 0:
            self.selected_id = c["id"]
            return True
        return False

    def serve_batch(self):
        """Serve até 3 clientes mais urgentes de uma vez (tecla B)."""
        lst = self.servable_sorted()[:3]
        if not lst:
            self.toast("Ninguém esperando com estoque agora.")
            return
        total = 0
        for c in lst:
            g = self.serve(c)
            if g > 0:
                total += g
        if len(lst) > 1:
            self.toast(f"🍻 Lote servido: {len(lst)} clientes, +{R(total)} no caixa!")

    def staff_work(self, dt):
        bartenders = self.S["staffCount"][ST_BARTENDER]
        if bartenders <= 0:
            return
        self.staff_timer -= dt
        if self.staff_timer > 0:
            return
        interval = 6.0 / (bartenders * (0.7 + 0.3 * self.S["staffLevel"][ST_BARTENDER]))
        interval /= 1 + self.S["upgradeLevel"][UP_COUNTER] * 0.15
        self.staff_timer = interval
        c = self.next_servable()
        if c:
            self.serve(c, by_player=False)

    # ---------- Gestor ----------
    def manager_work(self, dt):
        S = self.S
        managers = S["staffCount"][ST_MANAGER]
        if managers <= 0:
            return
        self.manager_timer -= dt
        if self.manager_timer > 0:
            return
        level = S["staffLevel"][ST_MANAGER]
        self.manager_timer = max(4, 14 - level * 2 - managers)
        reserve = max(150, 600 - level * 90)
        max_step = min(len(PRICE_STEPS) - 1, 8 + level)
        price_notes, bought = [], []
        for d in range(DRINKS):
            if not self.unlocked(d) or DRINK_CRAFT[d]:
                continue
            waiting = sum(1 for c in self.customers
                          if c["state"] in ("waiting", "nostock") and c["drink"] == d)
            demand = S["drinkDemand"][d] + waiting * 2
            if demand >= 4 and S["priceStep"][d] < max_step:
                S["priceStep"][d] += 1
                price_notes.append(f"{DRINK_NAME[d]} ↑ {R(self.price(d))}")
            elif demand <= 1 and S["priceStep"][d] > 3 and S["stock"][d] > 15:
                S["priceStep"][d] -= 1
                price_notes.append(f"{DRINK_NAME[d]} ↓ {R(self.price(d))}")
            target = round((45 if d == 2 else 30 if d == 3 else 22)
                           * (1 + S["barLevel"] * 0.35) * (1.4 if demand >= 4 else 1))
            if S["stock"][d] < target * 0.45:
                qty = 50 if S["stock"][d] < target * 0.2 else 10
                cost = DRINK_COST[d] * qty * (0.9 if qty >= 50 else 1)
                if S["money"] - cost >= reserve:
                    S["money"] -= cost
                    S["stock"][d] += qty
                    self.log_stock("compra (Gestor)", DRINK_NAME[d], qty, drink=d)
                    bought.append(f"+{qty} {DRINK_NAME[d]}")
            S["drinkDemand"][d] = int(S["drinkDemand"][d] * 0.66)
        for i in range(len(ING_NAME)):
            if S["ingStock"][i] < 6:
                cost = ING_COST[i] * 10
                if S["money"] - cost >= reserve:
                    S["money"] -= cost
                    S["ingStock"][i] += 10
                    self.log_stock("compra (Gestor)", ING_NAME[i], 10)
                    bought.append(f"+10 {ING_NAME[i]}")
        if bought:
            self.toast("🧑‍💼 Gestor repôs o estoque: " + ", ".join(bought) + ".")
        if price_notes:
            self.toast("🧑‍💼 Gestor ajustou preços pela demanda: " + " · ".join(price_notes) + ".")
        if bought or price_notes:
            note = "🧑‍💼 Gestor · " + self.clock_text() + " — " + " | ".join(
                x for x in [("repôs " + ", ".join(bought)) if bought else "",
                            ("preços: " + " · ".join(price_notes)) if price_notes else ""] if x)
            self.events.append({"type": "manager_note", "text": note})
            self.panel_dirty = True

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
            self.toast(f"Produção pronta: +{qty} {DRINK_NAME[drink]}!")
            S["craftActive"] = -1
            S["craftProgress"] = 0
            self.panel_dirty = True

    def check_goals_contests(self):
        S = self.S
        for i in range(len(GOAL_NAME)):
            if S["goalState"][i] == 0 and self.crit_value(GOAL_TYPE[i]) >= GOAL_TARGET[i]:
                S["goalState"][i] = 1
                self.events.append({"type": "sound", "name": "goal"})
                self.toast(f"Meta cumprida: {GOAL_NAME[i]} — resgate {R(GOAL_PRIZE[i])} "
                           f"na aba 🎯 Metas (tecla T)!")
        for i in range(len(CONTEST_NAME)):
            if S["contestState"][i] != 0:
                continue
            if all(self.crit_value(CONTEST_CRIT_TYPE[i][j]) >= CONTEST_CRIT_TARGET[i][j]
                   for j in range(len(CONTEST_CRIT_TYPE[i]))):
                S["contestState"][i] = 1
                self.celebration = {"title": f"🏆 Você venceu o concurso:\n{CONTEST_NAME[i]}!",
                                    "prize": CONTEST_PRIZE[i]}

    # ---------- fechamento / novo dia ----------
    def close_day(self):
        S = self.S
        self.customers = []
        salaries = self.daily_salaries()
        rent = self.rent_today()
        loan = S["loanDue"]
        self.day_closed = {
            "revenue": S["dayRevenue"], "tips": S["dayTips"], "salaries": salaries,
            "rent": rent, "loan": loan,
            "profit": S["dayRevenue"] + S["dayTips"] - salaries - rent - loan,
            "served": S["dayServed"], "lost": S["dayLost"]}
        S["money"] -= salaries + rent + loan
        S["loanDue"] = 0
        if S["money"] < 0:
            S["reputation"] = clamp(S["reputation"] - 0.15, 0, 5)
            self.toast("Caixa negativo! Use o crédito de emergência na aba Estoque e venda mais.")
        d = self.day_closed
        body = (f"Vendas: {R(d['revenue'])}\nGorjetas: {R(d['tips'])}\n"
                f"Salários: -{R(d['salaries'])}\nAluguel: -{R(d['rent'])}"
                + ("\nCrédito do fornecedor: -" + R(d["loan"]) if d["loan"] else "")
                + f"\nClientes atendidos: {d['served']} · perdidos: {d['lost']}"
                f"\n\nLucro do dia: {R(d['profit'])}\nCaixa: {R(S['money'])}"
                f"\n\n☀️ O botão/tecla N de abrir o dia só fica disponível agora, "
                f"depois do fechamento.")
        self.events.append({"type": "modal", "title": f"🌙 Fechamento do dia {S['day']}",
                            "body": body, "btn": f"Abrir o dia {S['day'] + 1} (tecla N)", "act": "next-day"})

    def next_day(self):
        S = self.S
        S["day"] += 1
        S["clockMin"] = OPEN_MIN
        S["dayRevenue"] = S["dayTips"] = S["dayServed"] = S["dayLost"] = 0
        S["drinkDemand"] = [0] * DRINKS
        S["stockInDay"] = [0] * DRINKS
        S["stockOutDay"] = [0] * DRINKS
        S["happyUntil"] = 0
        S["cleanliness"] = min(100, S["cleanliness"] + 25)
        self.day_closed = None
        self.spawn_timer = 1.5
        self.panel_dirty = True

    # ---------- relógio principal ----------
    def update(self, dt_real):
        for t in list(self.toasts):
            t["age"] += dt_real
            if t["age"] > 3.5:
                self.toasts.remove(t)
        if self.combo_timer > 0:
            self.combo_timer -= dt_real
            if self.combo_timer <= 0:
                self.combo = 0
        if self.S["paused"] or self.day_closed:
            return
        dt = dt_real * self.S["speed"]   # velocidade acelera tudo, inclusive a entrada
        self.S["clockMin"] += dt
        if self.S["clockMin"] >= CLOSE_MIN:
            self.close_day()
            return
        self.spawn(dt)
        self.update_customers(dt)
        self.staff_work(dt)
        self.manager_work(dt)
        self.production(dt)
        S = self.S
        S["cleanliness"] = max(0, S["cleanliness"] - dt * 0.012 * (1 + len(self.customers) * 0.15))
        if S["staffCount"][ST_CLEANER] > 0:
            rate = S["staffCount"][ST_CLEANER] * (0.55 + 0.25 * S["staffLevel"][ST_CLEANER])
            S["cleanliness"] = min(100, S["cleanliness"] + dt * rate)
        self.check_goals_contests()
        if self.celebration:
            c, self.celebration = self.celebration, None
            self.events.append({
                "type": "modal", "title": c["title"],
                "body": (f"Prêmio de {R(c['prize'])} esperando na aba 🏆 Concursos (tecla C)!"
                         if c["prize"] > 0 else "Parabéns!"),
                "btn": "Continuar", "act": ""})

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
                self.toast(f"Dinheiro insuficiente para comprar {DRINK_NAME[d]}. "
                           "Veja o crédito de emergência no topo da aba Estoque.")
            return False
        self.S["money"] -= cost
        self.S["stock"][d] += qty
        self.log_stock("compra", DRINK_NAME[d], qty, drink=d, note=R(cost))
        if not quiet:
            self.toast(f"+{qty} {DRINK_NAME[d]} no estoque.")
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
            self.toast("📦 Reposição feita: " + ", ".join(bought) + ".")
        else:
            self.toast("Sem caixa para repor guardando o aluguel. "
                       "Use o crédito de emergência ou venda um pouco antes.")

    def emergency_loan(self):
        S = self.S
        if S["loanDay"] == S["day"]:
            self.toast("O fornecedor já adiantou hoje. Amanhã ele libera de novo.")
            return
        S["loanDay"] = S["day"]
        S["money"] += 300
        S["loanDue"] += 330
        self.toast("💳 Crédito de emergência: +R$ 300 agora, R$ 330 descontados no fechamento de hoje.")

    def handle_action(self, act, i):
        S = self.S
        i = int(i) if str(i).lstrip("-").isdigit() else -1
        if act == "price-down":
            S["priceStep"][i] = max(0, S["priceStep"][i] - 1)
        elif act == "price-up":
            S["priceStep"][i] = min(len(PRICE_STEPS) - 1, S["priceStep"][i] + 1)
        elif act == "buy10":
            self.buy_stock(i, 10)
        elif act == "buy50":
            self.buy_stock(i, 50)
        elif act == "restock":
            self.restock_missing()
        elif act == "loan":
            self.emergency_loan()
        elif act == "happy-hour":
            self.start_happy_hour()
        elif act == "open-day":
            if self.day_closed:
                self.next_day()
            else:
                self.toast("☀️ Abrir o dia só depois do fechamento, às 2h. "
                           "O botão acende quando o dia fechar.")
        elif act == "buying":
            cost = ING_COST[i] * 10
            if S["money"] < cost:
                self.toast("Dinheiro insuficiente.")
            else:
                S["money"] -= cost
                S["ingStock"][i] += 10
                self.log_stock("compra", ING_NAME[i], 10, note=R(cost))
                self.toast(f"+10 {ING_NAME[i]} no estoque.")
        elif act == "craft":
            if S["craftActive"] >= 0:
                return self.snapshot(force_panel=True)
            ing = CRAFT_ING[i]
            if S["ingStock"][ing] < CRAFT_ING_QTY[i]:
                self.toast(f"Falta {ING_NAME[ing]}.")
            else:
                S["ingStock"][ing] -= CRAFT_ING_QTY[i]
                self.log_stock("produção (insumo)", ING_NAME[ing], -CRAFT_ING_QTY[i])
                S["craftActive"] = i
                S["craftProgress"] = 0
                self.toast(f"Produção de {DRINK_NAME[CRAFT_DRINK[i]]} iniciada!")
        elif act == "hire":
            cost = self.hire_cost(i)
            if S["money"] < cost:
                self.toast("Dinheiro insuficiente para contratar.")
            else:
                S["money"] -= cost
                S["staffCount"][i] += 1
                self.toast(f"{STAFF_NAME[i]} contratado(a)!")
                # Aviso anti-quebra: folha + aluguel vs caixa
                if self.daily_salaries() + self.rent_today() > S["money"]:
                    self.toast("⚠ Atenção: salários + aluguel de hoje passam do caixa atual. "
                               "Venda bem até as 2h!")
        elif act == "train":
            if S["staffCount"][i] > 0 and S["staffLevel"][i] < 5:
                cost = self.train_cost(i)
                if S["money"] < cost:
                    self.toast("Dinheiro insuficiente para treinar.")
                else:
                    S["money"] -= cost
                    S["staffLevel"][i] += 1
                    self.toast(f"{STAFF_NAME[i]} agora é nível {S['staffLevel'][i]}!")
        elif act == "fire":
            if S["staffCount"][i] > 0:
                S["staffCount"][i] -= 1
                self.toast(f"{STAFF_NAME[i]} demitido(a).")
        elif act == "upgrade":
            if S["upgradeLevel"][i] < 10:
                cost = self.upgrade_cost(i)
                if S["money"] < cost:
                    self.toast("Dinheiro insuficiente.")
                else:
                    S["money"] -= cost
                    S["upgradeLevel"][i] += 1
                    self.toast(f"{UP_NAME[i]} nível {S['upgradeLevel'][i]}!")
        elif act == "expand":
            if S["barLevel"] < len(LEVEL_NAME) - 1:
                cost = LEVEL_COST[S["barLevel"] + 1]
                if S["money"] < cost:
                    self.toast("Dinheiro insuficiente para expandir.")
                else:
                    S["money"] -= cost
                    S["barLevel"] += 1
                    self.celebration = {"title": f"🎉 Seu bar subiu de nível!\nAgora é: {LEVEL_NAME[S['barLevel']]}",
                                        "prize": 0}
        elif act == "claim-goal":
            if S["goalState"][i] == 1:
                S["goalState"][i] = 2
                S["money"] += GOAL_PRIZE[i]
                S["totalEarned"] += GOAL_PRIZE[i]
                self.toast(f"Meta resgatada: +{R(GOAL_PRIZE[i])}!")
        elif act == "claim-all":
            self.claim_all_prizes()
        elif act == "claim-contest":
            if S["contestState"][i] == 1:
                S["contestState"][i] = 2
                S["money"] += CONTEST_PRIZE[i]
                S["totalEarned"] += CONTEST_PRIZE[i]
                self.toast(f"Prêmio do concurso resgatado: +{R(CONTEST_PRIZE[i])}!")
        elif act == "serve-customer":
            c = next((x for x in self.customers if x["id"] == i), None)
            if c:
                self.selected_id = c["id"]
                if self.serve(c) < 0 and c["state"] == "nostock":
                    self.toast(f"Sem {DRINK_NAME[c['drink']]} em estoque! "
                               "Use o botão “Repor o que falta” ou espere o cliente trocar.")
        elif act == "serve-next":
            self.serve_next()
        elif act == "serve-batch":
            self.serve_batch()
        elif act == "clean":
            S["cleanliness"] = min(100, S["cleanliness"] + 35)
            self.toast("Bar limpinho! ✨")
        elif act == "pause":
            S["paused"] = not S["paused"]
        elif act == "speed":
            S["speed"] = i
            S["paused"] = False
            self.toast(f"Velocidade {i}x — o relógio anda {i}x mais rápido e os clientes chegam junto.")
        elif act == "tab":
            self.active_tab = TAB_ORDER[i] if 0 <= i < len(TAB_ORDER) else self.active_tab
        elif act == "next-day":
            if self.day_closed:
                self.next_day()
        elif act == "tutorial-done":
            S["tutorialSeen"] = True
        elif act == "reset":
            keep_tutorial = S.get("tutorialSeen", False)
            self.__init__()
            self.S["started"] = True
            self.S["tutorialSeen"] = keep_tutorial
            self.toast("Bar novo, vida nova! Boa sorte, Salomão. 🍻")
            return self.snapshot(force_panel=True, force_scene=True, force_save=True)
        self.check_goals_contests()
        if self.celebration:
            c, self.celebration = self.celebration, None
            self.events.append({"type": "modal", "title": c["title"],
                                "body": (f"Prêmio de {R(c['prize'])} esperando na aba 🏆 Concursos (tecla C)!"
                                         if c["prize"] > 0 else "Parabéns!"),
                                "btn": "Continuar", "act": ""})
        return self.snapshot(force_panel=True, force_save=True)

    def claim_all_prizes(self):
        """Resgata TODOS os prêmios esperando (metas + concursos).
        Botão nas abas Metas/Concursos e tecla G."""
        S = self.S
        total, n = 0, 0
        for i in range(len(GOAL_NAME)):
            if S["goalState"][i] == 1:
                S["goalState"][i] = 2
                total += GOAL_PRIZE[i]; n += 1
        for i in range(len(CONTEST_NAME)):
            if S["contestState"][i] == 1:
                S["contestState"][i] = 2
                total += CONTEST_PRIZE[i]; n += 1
        if n:
            S["money"] += total
            S["totalEarned"] += total
            self.events.append({"type": "sound", "name": "goal"})
            self.toast(f"🎁 {n} prêmio(s) resgatado(s) de uma vez: +{R(total)} no caixa!")
        else:
            self.toast("🎁 Nenhum prêmio esperando agora — cumpra metas e vença concursos!")
        return total

    def prizes_ready(self):
        S = self.S
        goals = [GOAL_PRIZE[i] for i in range(len(GOAL_NAME)) if S["goalState"][i] == 1]
        contests = [CONTEST_PRIZE[i] for i in range(len(CONTEST_NAME)) if S["contestState"][i] == 1]
        return goals, contests

    def claim_button_html(self, where):
        goals, contests = self.prizes_ready()
        n = len(goals) + len(contests)
        total = sum(goals) + sum(contests)
        if n:
            return (f'<div class="claim-strip ready"><span>🎁 <b>{n} prêmio(s) esperando</b> '
                    f'({len(goals)} de metas · {len(contests)} de concursos) = <b>{R(total)}</b></span>'
                    f'<button class="small-btn gold claim-all-btn" data-act="claim-all" '
                    f'title="Resgata todos os prêmios disponíveis de uma vez (tecla G)">'
                    f'🎁 Resgatar prêmios <kbd>G</kbd></button></div>')
        return (f'<div class="claim-strip"><span>🎁 Nenhum prêmio esperando em {where} agora.</span>'
                f'<button class="small-btn" disabled title="Sem prêmio resgatável no momento">'
                f'🎁 Resgatar prêmios <kbd>G</kbd></button></div>')

    def handle_key(self, k):
        S = self.S
        k = (k or "").lower()
        if k in ("s", " "):
            self.serve_next()
        elif k == "b":
            self.serve_batch()
        elif k in ("a", "d"):
            lst = sorted([c for c in self.customers if c["state"] in ("waiting", "nostock")],
                         key=self.priority)
            if not lst:
                self.toast("Nenhum cliente esperando agora.")
            else:
                idx = next((n for n, c in enumerate(lst) if c["id"] == self.selected_id), -1)
                idx = 0 if idx < 0 else (idx + (1 if k == "d" else -1)) % len(lst)
                self.selected_id = lst[idx]["id"]
                c = lst[idx]
                self.toast(f"Cliente escolhido: quer {DRINK_NAME[c['drink']]}"
                           + (" — Enter para servir." if self.can_serve(c) else " (sem estoque)."))
        elif k == "enter":
            c = next((x for x in self.customers if x["id"] == self.selected_id), None)
            if not (c and self.serve(c) >= 0):
                self.serve_next()
        elif k == "l":
            return self.handle_action("clean", -1)
        elif k == "p":
            S["paused"] = not S["paused"]
        elif k in ("1", "2", "3", "5"):
            S["speed"] = int(k)
            S["paused"] = False
        elif k in ("+", "-", "="):
            speeds = [1, 2, 3, 5]
            cur = speeds.index(S["speed"]) if S["speed"] in speeds else 0
            cur = clamp(cur + (1 if k in ("+", "=") else -1), 0, len(speeds) - 1)
            S["speed"] = speeds[cur]
            S["paused"] = False
            self.toast(f"Velocidade {S['speed']}x (teclas 1/2/3/5 ou +/-).")
        elif k == "v":
            self.events.append({"type": "fullscreen"})
        elif k == "h":
            self.start_happy_hour()
        elif k == "g":
            self.claim_all_prizes()
            return self.snapshot(force_panel=True, force_save=True)
        elif k == "n":
            if self.day_closed:
                self.next_day()
                self.toast(f"☀️ Dia {S['day']} aberto! Bom movimento, Salomão.")
            else:
                self.toast("☀️ Abrir o dia (N) só fica disponível após o fechamento, às 2h.")
        elif k in ("q", "w"):
            cur = TAB_ORDER.index(self.active_tab) if self.active_tab in TAB_ORDER else 0
            self.active_tab = TAB_ORDER[(cur + (1 if k == "w" else -1)) % len(TAB_ORDER)]
            return self.snapshot(force_panel=True)
        elif k in "efmrtc" and len(k) == 1:
            self.active_tab = {"e": "estoque", "f": "equipe", "m": "melhorias",
                               "r": "producao", "t": "metas", "c": "concursos"}[k]
            return self.snapshot(force_panel=True)
        return self.snapshot()

    # ---------- renderização (HTML gerado em Python) ----------
    def scene_html(self):
        S = self.S
        cap = self.capacity()
        prio = {c["id"]: n + 1 for n, c in enumerate(self.servable_sorted()[:3])}
        by_seat = {c["seat"]: c for c in self.customers}
        tables = math.ceil(cap / 2)
        tcols = tables if tables <= 3 else 3 if tables <= 6 else 4 if tables <= 10 else 5
        rows = math.ceil(tables / tcols)
        dense = " dense" if cap > 16 else ""
        out = [f'<div class="bar-customers{dense}" id="barCustomers" '
               f'style="grid-template-columns:repeat({tcols},minmax(0,1fr));'
               f'grid-template-rows:repeat({rows},minmax(0,1fr))">']
        for t in range(tables):
            drink_on_table = ""
            seats = []
            for s in range(2):
                seat_idx = t * 2 + s
                c = by_seat.get(seat_idx) if seat_idx < cap else None
                if c is None:
                    seats.append('<div class="seat">' +
                                 ('<span class="stool" aria-hidden="true"></span>' if seat_idx < cap else "")
                                 + "</div>")
                    continue
                if c["state"] == "drinking":
                    drink_on_table = DRINK_EMOJI[c["drink"]]
                mood = self.mood_name(c)
                drunk = self.drunk_level(c)
                seated = c["state"] in ("waiting", "nostock", "drinking")
                cls = f"customer mood-{mood} drunk-{drunk}"
                if seated:
                    cls += " sitting"
                if c["state"] == "entering":
                    cls += " walking"
                if prio.get(c["id"]) == 1:
                    cls += " urgent"
                if self.can_serve(c):
                    cls += " servable"
                if c["state"] == "leaving":
                    cls += " leaving"
                if c["id"] == self.selected_id:
                    cls += " selected"
                if c["state"] == "entering":
                    bubble = "🚶 Chegando…"
                elif c["state"] == "drinking":
                    bubble = (DRINK_EMOJI[c["drink"]] + " 🎉 Uhuu!" if mood == "celebrate"
                              else DRINK_EMOJI[c["drink"]] + " 😋")
                    bubble = self.slur(bubble, c)
                elif c["state"] == "leaving":
                    bubble = "👋 Obrigado!" if c["drinksHad"] > 0 else "😤 Fui!"
                    bubble = self.slur(bubble, c)
                elif c["state"] == "nostock":
                    bubble = f"{DRINK_EMOJI[c['drink']]} {DRINK_NAME[c['drink']]}? Sem estoque… 😢"
                else:
                    bubble = f"{DRINK_EMOJI[c['drink']]} {DRINK_NAME[c['drink']]}"
                    if mood == "angry":
                        bubble += " 😡 Já!"
                    elif mood == "impatient":
                        bubble += " ⏰"
                    bubble = self.slur(bubble, c)
                badge = ""
                if c["type"]:
                    bcls = " critic" if c["type"] == 2 else " tourist" if c["type"] == 3 else ""
                    badge = f'<span class="type-badge{bcls}">{TYPE_NAME[c["type"]]}</span>'
                prio_badge = (f'<span class="prio">{prio[c["id"]]}º</span>'
                              if c["id"] in prio else "")
                secs = (f'<span class="patience-sec" data-psec="{c["id"]}"></span>'
                        if c["state"] in ("waiting", "nostock") else "")
                head = (f'<span class="head mood-{mood} drunk-{drunk}" aria-hidden="true">'
                        '<i class="brow l"></i><i class="brow r"></i>'
                        '<i class="eye l"></i><i class="eye r"></i>'
                        '<i class="cheek l"></i><i class="cheek r"></i>'
                        '<i class="mouth"></i></span>')
                chair = '<span class="chair" aria-hidden="true"></span>' if seated else ""
                seats.append(
                    f'<div class="seat">{chair}<button class="{cls}" data-act="serve-customer" data-i="{c["id"]}">'
                    f'{prio_badge}<span class="bubble">{esc(bubble)}</span>{secs}'
                    f'{head}{badge}'
                    f'<span class="torso"><span class="arm l" style="background:{c["shirt"]}"></span>'
                    f'<span class="body" style="background:{c["shirt"]}"></span>'
                    f'<span class="arm r" style="background:{c["shirt"]}"></span></span>'
                    f'<span class="legs"><i style="background:{c["pants"]}"></i>'
                    f'<i style="background:{c["pants"]}"></i></span>'
                    f'<span class="patience"><i data-patience="{c["id"]}"></i></span>'
                    f"</button></div>")
            table_drink = (f'<span class="table-drink">{drink_on_table}</span>'
                           if drink_on_table else "")
            out.append('<div class="table-unit">' + "".join(seats) +
                       f'<span class="round-table">{table_drink}</span></div>')
        out.append("</div>")
        return "".join(out)

    def staff_html(self):
        roles = [(ST_WAITER, "🤵", "Garçom", "staff-waiter"),
                 (ST_CASHIER, "🧾", "Caixa", "staff-cashier"),
                 (ST_CLEANER, "🧹", "Faxineiro", "staff-cleaner"),
                 (ST_BREWER, "👨‍🍳", "Mestre", "staff-brewer"),
                 (ST_MANAGER, "🧑‍💼", "Gestor", "staff-manager"),
                 (ST_BARTENDER, "🍸", "Bartender", "staff-bartender")]
        out = []
        for idx, emoji, label, cls in roles:
            for i in range(min(3, self.S["staffCount"][idx])):
                out.append(f'<span class="staff-fig {cls}" style="--i:{i}">{emoji}'
                           f"<small>{label}</small></span>")
        return "".join(out)

    @staticmethod
    def row(info, actions):
        return f'<div class="row"><div class="info">{info}</div><div class="actions">{actions}</div></div>'

    def panel_html(self):
        tab = self.active_tab
        if tab == "estoque":
            return self._panel_estoque()
        if tab == "equipe":
            return self._panel_equipe()
        if tab == "melhorias":
            return self._panel_melhorias()
        if tab == "producao":
            return self._panel_producao()
        if tab == "metas":
            return self._panel_metas()
        return self._panel_concursos()

    def _panel_estoque(self):
        S = self.S
        out = []
        low = self.low_stock_drinks()
        loan_used = S["loanDay"] == S["day"]
        in_day = sum(S["stockInDay"]); out_day = sum(S["stockOutDay"])
        out.append(self.row(
            '<div class="name">📥📤 Entrada e saída de estoque hoje</div>'
            f'<div class="desc">Entraram <b>{in_day}</b> bebidas (compras + produção) · '
            f'saíram <b>{out_day}</b> (vendas) · saldo total em estoque: '
            f'<b>{sum(S["stock"])}</b>. Detalhe por bebida e histórico na '
            'Gestão (clique no título/caixa).</div>', ""))
        out.append(self.row(
            '<div class="name">💳 Crédito de emergência do fornecedor</div>'
            '<div class="desc">+R$ 300 agora, R$ 330 descontados no fechamento de hoje. '
            'Um por dia — para não quebrar por falta de estoque.</div>',
            f'<button class="small-btn gold" data-act="loan"{" disabled" if loan_used else ""}>'
            f'{"Já usado hoje" if loan_used else "Pegar R$ 300"}</button>'))
        if low:
            names = ", ".join(f"{DRINK_NAME[d]} ({S['stock'][d]})" for d in low)
            out.append(self.row(
                f'<div class="name">⚠ Estoque baixo: {esc(names)}</div>'
                '<div class="desc">Reponha 10 de cada uma de uma vez, guardando o aluguel de hoje.</div>',
                '<button class="small-btn gold" data-act="restock">📦 Repor o que falta</button>'))
        for d in range(DRINKS):
            if not self.unlocked(d):
                out.append(self.row(
                    f'<div class="name locked">{DRINK_EMOJI[d]} {DRINK_NAME[d]}</div>'
                    f'<div class="desc">🔒 Desbloqueia no nível {LEVEL_NAME[DRINK_UNLOCK[d]]}</div>', ""))
                continue
            mult = PRICE_STEPS[S["priceStep"][d]]
            pct = round((mult - 1) * 100)
            label = R(self.price(d)) + (" (preço base)" if pct == 0 else f" ({pct:+d}%)")
            actions = (f'<button class="small-btn" data-act="price-down" data-i="{d}"'
                       f'{" disabled" if S["priceStep"][d] <= 0 else ""}>− preço</button>'
                       f'<button class="small-btn" data-act="price-up" data-i="{d}"'
                       f'{" disabled" if S["priceStep"][d] >= len(PRICE_STEPS) - 1 else ""}>+ preço</button>')
            if not DRINK_CRAFT[d]:
                c10, c50 = DRINK_COST[d] * 10, DRINK_COST[d] * 50 * 0.9
                actions += (f'<button class="small-btn" data-act="buy10" data-i="{d}"'
                            f'{" disabled" if S["money"] < c10 else ""}>Comprar 10 · {R(c10)}</button>'
                            f'<button class="small-btn" data-act="buy50" data-i="{d}"'
                            f'{" disabled" if S["money"] < c50 else ""}>Comprar 50 · {R(c50)}</button>')
            else:
                actions += '<span class="desc">Produza na aba ⚗ Produção</span>'
            badge_cls = " zero" if S["stock"][d] == 0 else " low" if S["stock"][d] <= LOW_STOCK else ""
            warn = " ⚠" if S["stock"][d] <= LOW_STOCK and not DRINK_CRAFT[d] else ""
            info = (f'<div class="name">{DRINK_EMOJI[d]} {DRINK_NAME[d]} '
                    f'<span class="stock-badge{badge_cls}">estoque: {S["stock"][d]}{warn}</span></div>'
                    f'<div class="desc">Preço de venda: <strong>{label}</strong>'
                    + (" · artesanal da casa" if DRINK_CRAFT[d]
                       else f" · custo {R(DRINK_COST[d])}/un")
                    + f' · hoje: <span class="stock-in">+{S["stockInDay"][d]} entrou</span>'
                      f' / <span class="stock-out">-{S["stockOutDay"][d]} saiu</span></div>')
            row = self.row(info, actions)
            if warn:
                row = row.replace('<div class="row">', '<div class="row lowstock">', 1)
            out.append(row)
        return "".join(out)

    def _panel_equipe(self):
        S = self.S
        out = [self.row(
            f'<div class="name">Folha salarial: {R(self.daily_salaries())}/dia</div>'
            f'<div class="desc">Salários e aluguel ({R(self.rent_today())}/dia'
            + (" — aluguel de estreia, metade até o dia 3" if S["day"] <= 3 else "")
            + ") são cobrados no fechamento, às 2h.</div>", "")]
        for i in range(len(STAFF_NAME)):
            salary = STAFF_SALARY[i] * (1 + 0.6 * (S["staffLevel"][i] - 1))
            actions = (f'<button class="small-btn gold" data-act="hire" data-i="{i}"'
                       f'{" disabled" if S["money"] < self.hire_cost(i) else ""}>'
                       f'Contratar · {R(self.hire_cost(i))}</button>')
            if S["staffCount"][i] > 0:
                dis = " disabled" if S["staffLevel"][i] >= 5 or S["money"] < self.train_cost(i) else ""
                actions += (f'<button class="small-btn" data-act="train" data-i="{i}"{dis}>'
                            f'Treinar nv.{S["staffLevel"][i] + 1} · {R(self.train_cost(i))}</button>'
                            f'<button class="small-btn" data-act="fire" data-i="{i}">Demitir 1</button>')
            out.append(self.row(
                f'<div class="name">{STAFF_EMOJI[i]} {STAFF_NAME[i]} '
                f'<span class="stock-badge">x{S["staffCount"][i]} · nível {S["staffLevel"][i]}</span></div>'
                f'<div class="desc">{STAFF_DESC[i]} · salário {R(salary)}/dia cada</div>', actions))
        return "".join(out)

    def _panel_melhorias(self):
        S = self.S
        out = []
        if S["barLevel"] < len(LEVEL_NAME) - 1:
            cost = LEVEL_COST[S["barLevel"] + 1]
            out.append(self.row(
                f'<div class="name">🏙 Expandir para: {LEVEL_NAME[S["barLevel"] + 1]}</div>'
                f'<div class="desc">Capacidade {LEVEL_CAPACITY[S["barLevel"]]} → '
                f'{LEVEL_CAPACITY[S["barLevel"] + 1]} lugares · aluguel '
                f'{R(LEVEL_RENT[S["barLevel"]])} → {R(LEVEL_RENT[S["barLevel"] + 1])}/dia'
                " · novas bebidas no cardápio</div>",
                f'<button class="small-btn gold" data-act="expand"'
                f'{" disabled" if S["money"] < cost else ""}>Expandir · {R(cost)}</button>'))
        else:
            out.append(self.row(
                f'<div class="name">👑 {LEVEL_NAME[S["barLevel"]]}</div>'
                '<div class="desc">Seu bar já está no nível máximo. Lenda da noite baiana!</div>', ""))
        for i in range(len(UP_NAME)):
            maxed = S["upgradeLevel"][i] >= 10
            actions = ('<span class="desc">Nível máximo</span>' if maxed else
                       f'<button class="small-btn" data-act="upgrade" data-i="{i}"'
                       f'{" disabled" if S["money"] < self.upgrade_cost(i) else ""}>'
                       f'Melhorar · {R(self.upgrade_cost(i))}</button>')
            out.append(self.row(
                f'<div class="name">{UP_NAME[i]} <span class="stock-badge">nível {S["upgradeLevel"][i]}</span></div>'
                f'<div class="desc">{UP_DESC[i]}</div>', actions))
        return "".join(out)

    def _panel_producao(self):
        S = self.S
        out = []
        for i in range(len(ING_NAME)):
            c10 = ING_COST[i] * 10
            out.append(self.row(
                f'<div class="name">🧺 {ING_NAME[i]} <span class="stock-badge'
                f'{" zero" if S["ingStock"][i] == 0 else ""}">estoque: {S["ingStock"][i]}</span></div>'
                f'<div class="desc">Insumo de produção · {R(ING_COST[i])}/un</div>',
                f'<button class="small-btn" data-act="buying" data-i="{i}"'
                f'{" disabled" if S["money"] < c10 else ""}>Comprar 10 · {R(c10)}</button>'))
        for k in range(len(CRAFT_DRINK)):
            drink, ing = CRAFT_DRINK[k], CRAFT_ING[k]
            active = S["craftActive"] == k
            busy = S["craftActive"] >= 0
            enough = S["ingStock"][ing] >= CRAFT_ING_QTY[k]
            progress = ""
            if active:
                pct = min(100, round(S["craftProgress"] / CRAFT_TIME[k] * 100))
                progress = (f'<div class="progress"><i style="width:{pct}%"></i></div>'
                            f'<div class="crit">Produzindo… {pct}%</div>')
            label = ("Produzindo…" if active else "Produção ocupada" if busy
                     else "Produzir lote" if enough else "Falta insumo")
            out.append(self.row(
                f'<div class="name">{DRINK_EMOJI[drink]} {DRINK_NAME[drink]} '
                f'<span class="stock-badge">estoque: {S["stock"][drink]}</span></div>'
                f'<div class="desc">Lote: usa {CRAFT_ING_QTY[k]}x {ING_NAME[ing]} → rende '
                f'{CRAFT_YIELD[k]} un · vende a {R(self.price(drink))}</div>' + progress,
                f'<button class="small-btn gold" data-act="craft" data-i="{k}"'
                f'{" disabled" if busy or not enough else ""}>{label}</button>'))
        return "".join(out)

    def _crit_list(self, types, targets):
        out = []
        for t, target in zip(types, targets):
            val = self.crit_value(t)
            done = val >= target
            shown = (f"{val/10:.1f}".replace(".", ",") if t == 5
                     else money(val) if t == 1 else int(val))
            out.append(f'<div class="crit{" done" if done else ""}">'
                       f'{"✅" if done else "⬜"} {crit_label(t, target)} — atual: {shown}</div>')
        return "".join(out)

    def _panel_metas(self):
        S = self.S
        out = ['<div class="name" style="padding:4px 6px">🎯 Metas</div>',
               self.claim_button_html("metas")]
        for i in range(len(GOAL_NAME)):
            state = S["goalState"][i]
            pct = min(100, round(self.crit_value(GOAL_TYPE[i]) / GOAL_TARGET[i] * 100))
            actions = (f'<button class="small-btn gold" data-act="claim-goal" data-i="{i}">'
                       f'Resgatar {R(GOAL_PRIZE[i])}</button>' if state == 1
                       else '<span class="desc">Resgatado</span>' if state == 2 else "")
            out.append(self.row(
                f'<div class="name">{"✅" if state == 2 else "🎁" if state == 1 else "🎯"} {GOAL_NAME[i]} '
                f'<span class="stock-badge">prêmio {R(GOAL_PRIZE[i])}</span></div>'
                + self._crit_list([GOAL_TYPE[i]], [GOAL_TARGET[i]])
                + f'<div class="progress"><i style="width:{pct}%"></i></div>', actions))
        return "".join(out)

    def _panel_concursos(self):
        S = self.S
        out = ['<div class="name" style="padding:4px 6px">🏆 Concursos</div>',
               self.claim_button_html("concursos")]
        for i in range(len(CONTEST_NAME)):
            state = S["contestState"][i]
            actions = (f'<button class="small-btn gold" data-act="claim-contest" data-i="{i}">'
                       f'Resgatar {R(CONTEST_PRIZE[i])}</button>' if state == 1
                       else '<span class="desc">Vencido e resgatado</span>' if state == 2 else "")
            out.append(self.row(
                f'<div class="name">{"✅" if state == 2 else "🎁" if state == 1 else "🏆"} {CONTEST_NAME[i]} '
                f'<span class="stock-badge">prêmio {R(CONTEST_PRIZE[i])}</span></div>'
                + self._crit_list(CONTEST_CRIT_TYPE[i], CONTEST_CRIT_TARGET[i]), actions))
        return "".join(out)

    def mgmt_html(self):
        S = self.S
        salaries, rent = self.daily_salaries(), self.rent_today()
        profit = S["dayRevenue"] + S["dayTips"] - salaries - rent - S["loanDue"]
        stock_total = sum(S["stock"])
        stock_value = sum(q * DRINK_COST[i] for i, q in enumerate(S["stock"]))
        staff_lines = "".join(
            f"<li>{STAFF_EMOJI[i]} {STAFF_NAME[i]}: <b>{S['staffCount'][i]}</b> "
            f"(nível {S['staffLevel'][i]}) · "
            f"{R(STAFF_SALARY[i] * (1 + 0.6 * (S['staffLevel'][i] - 1)) * S['staffCount'][i])}/dia</li>"
            for i in range(len(STAFF_NAME)) if S["staffCount"][i]
        ) or "<li>Nenhum funcionário ainda — contrate na aba Equipe (F).</li>"
        cells = [
            ("Caixa", R(S["money"])),
            ("Lucro estimado de hoje", f'<span class="{"pos" if profit >= 0 else "neg"}">{R(profit)}</span>'),
            ("Vendas de hoje", R(S["dayRevenue"])), ("Gorjetas de hoje", R(S["dayTips"])),
            ("Salários (dia)", "-" + R(salaries)), ("Folha salarial (mês)", R(salaries * 30)),
            ("Aluguel (dia / mês)", f"{R(rent)} / {R(LEVEL_RENT[S['barLevel']] * 30)}"),
            ("Funcionários", str(self.staff_total())),
            ("Clientes hoje", f"{S['dayServed']} atendidos · {S['dayLost']} perdidos"),
            ("Clientes no total", f"{S['totalServed']} atendidos · {S['totalLost']} perdidos"),
            ("Nível do bar", f"{LEVEL_NAME[S['barLevel']]} · {self.capacity()} lugares"),
            ("Reputação / limpeza", f"{S['reputation']:.1f}★ · {round(S['cleanliness'])}%".replace(".", ",")),
            ("Estoque", f"{stock_total} bebidas · {R(stock_value)} em custo"),
            ("Metas / concursos",
             f"{sum(1 for g in S['goalState'] if g == 2)} metas · "
             f"{sum(1 for g in S['contestState'] if g == 2)} concursos"),
            ("Ganho histórico total", R(S["totalEarned"])),
            ("Dia / horário", f"Dia {S['day']} · {self.clock_text()}"),
        ]
        grid = "".join(f"<div><span>{k}</span><b>{v}</b></div>" for k, v in cells)
        in_day = sum(S["stockInDay"]); out_day = sum(S["stockOutDay"])
        stock_rows = ""
        for d in range(DRINKS):
            if not self.unlocked(d) and S["stock"][d] == 0:
                continue
            rupture = (' <span class="rupture">🚨 ruptura!</span>' if S["stock"][d] == 0
                       else ' <span class="rupture low">⚠ baixo</span>'
                       if S["stock"][d] <= LOW_STOCK else "")
            stock_rows += (f'<tr><td>{DRINK_EMOJI[d]} {DRINK_NAME[d]}{rupture}</td>'
                           f'<td><b>{S["stock"][d]}</b></td>'
                           f'<td class="stock-in">+{S["stockInDay"][d]}</td>'
                           f'<td class="stock-out">-{S["stockOutDay"][d]}</td></tr>')
        log_items = "".join(
            f'<li><span class="log-when">dia {e["day"]} · {e["clock"]}</span> '
            f'<b class="{"stock-in" if e["qty"] > 0 else "stock-out"}">'
            f'{"+" if e["qty"] > 0 else ""}{e["qty"]}</b> {esc(e["name"])} '
            f'<small>({esc(e["kind"])}{" · " + esc(e["note"]) if e["note"] else ""})</small></li>'
            for e in reversed(S["stockLog"][-14:]))
        if not log_items:
            log_items = "<li>Nenhuma movimentação registrada ainda hoje.</li>"
        stock_section = (
            f'<h5>📦 Entrada e saída de estoque</h5>'
            f'<p class="mgmt-note">Hoje: <b class="stock-in">+{in_day} entraram</b> '
            f'(compras + produção) · <b class="stock-out">-{out_day} saíram</b> (vendas) · '
            f'saldo: <b>{stock_total} bebidas</b> ({R(stock_value)} em custo).</p>'
            f'<table class="stock-table"><thead><tr><th>Bebida</th><th>Saldo</th>'
            f'<th>Entrou hoje</th><th>Saiu hoje</th></tr></thead>'
            f'<tbody>{stock_rows}</tbody></table>'
            f'<h5>🧾 Movimentações recentes</h5><ul class="stock-log">{log_items}</ul>')
        return (f'<div class="mgmt-grid">{grid}</div>' + stock_section
                + f'<h5>👥 Equipe e salários</h5><ul class="mgmt-staff">{staff_lines}</ul>'
                '<p class="mgmt-note">Salários e aluguel são cobrados no fechamento, às 2h. '
                'Folha mensal = salários do dia × 30.</p>')

    # ---------- snapshot para a ponte JS ----------
    def alert_html(self):
        low = self.low_stock_drinks()
        waiting_nostock = [c for c in self.customers if c["state"] == "nostock"]
        if not low and not waiting_nostock:
            return ""
        parts = []
        if waiting_nostock:
            drinks = sorted({DRINK_NAME[c["drink"]] for c in waiting_nostock})
            parts.append(f"🚨 {len(waiting_nostock)} cliente(s) esperando sem estoque: "
                         + ", ".join(drinks))
        elif low:
            parts.append("⚠ Estoque baixo: "
                         + ", ".join(f"{DRINK_NAME[d]} ({self.S['stock'][d]})" for d in low[:4]))
        return ('<div class="alert-strip"><span class="grow">' + esc(" · ".join(parts)) + "</span>"
                '<button class="small-btn gold" data-act="restock">📦 Repor o que falta</button></div>')

    def snapshot(self, force_panel=False, force_scene=False, force_save=False):
        S = self.S
        nxt = self.next_servable()
        batch_n = min(3, len(self.servable_sorted()))
        sig = (str(self.capacity()) + "#" + "|".join(
            f"{c['id']}:{c['seat']}:{c['drink']}:{c['state']}:{c['type']}:"
            f"{self.mood_name(c)}:{self.drunk_level(c)}:"
            f"{1 if self.can_serve(c) else 0}:{1 if c['id'] == self.selected_id else 0}"
            for c in self.customers)
            + "#" + ",".join(str(c["id"]) for c in self.servable_sorted()[:3]))
        scene = None
        if force_scene or sig != self.scene_sig:
            self.scene_sig = sig
            scene = self.scene_html()
        panel = None
        if force_panel or self.panel_dirty:
            self.panel_dirty = False
            panel = self.panel_html()
        save = None
        if force_save:
            S["lastSeenMs"] = self.now_ms
            save = json.dumps(S)
        events, self.events = self.events, []
        snap = {
            "money": R(S["money"]), "moneyNeg": S["money"] < 0,
            "day": S["day"], "clock": self.clock_text(),
            "rep": f"{S['reputation']:.1f}".replace(".", ",") + "★",
            "clean": f"{round(S['cleanliness'])}%",
            "occ": f"{len(self.customers)}/{self.capacity()}",
            "levelName": "· " + LEVEL_NAME[S["barLevel"]],
            "neon": LEVEL_NAME[S["barLevel"]].upper(),
            "speed": S["speed"], "paused": S["paused"],
            "nextClient": "pausado" if S["paused"] else f"{max(0, self.spawn_timer):.0f}s",
            "dayPct": clamp((S["clockMin"] - OPEN_MIN) / (CLOSE_MIN - OPEN_MIN) * 100, 0, 100),
            "serveNextLabel": ("🍺 Servir próximo: " + DRINK_EMOJI[nxt["drink"]] + " "
                               + DRINK_NAME[nxt["drink"]] if nxt else "🍺 Servir próximo"),
            "serveNextDisabled": nxt is None,
            "batchLabel": f"🍻 Servir lote ({batch_n})" if batch_n else "🍻 Servir lote",
            "batchDisabled": batch_n == 0,
            "combo": self.combo if self.combo >= 2 else 0,
            "queue": self.queue_count,
            "empty": len(self.customers) == 0,
            "tab": self.active_tab,
            "goalsReady": sum(1 for s in S["goalState"] if s == 1),
            "contestsReady": sum(1 for s in S["contestState"] if s == 1),
            "alertHtml": self.alert_html(),
            "flowHtml": self.flow_html(),
            "openDayEnabled": bool(self.day_closed),
            "openDayLabel": (f"☀️ Abrir dia {S['day'] + 1}" if self.day_closed
                             else "☀️ Abrir o dia"),
            "prizesReady": sum(1 for x in S["goalState"] if x == 1)
                           + sum(1 for x in S["contestState"] if x == 1),
            "staffHtml": self.staff_html(),
            "sceneHtml": scene,
            "panelHtml": panel,
            "mgmtHtml": self.mgmt_html(),
            "patience": {str(c["id"]): [round(self.patience_frac(c) * 100),
                                        max(0, round(c["patience"])),
                                        c["state"] in ("waiting", "nostock")]
                         for c in self.customers},
            "toasts": [t["msg"] for t in self.toasts],
            "events": events,
            "save": save,
        }
        return json.dumps(snap, ensure_ascii=False)

    def tick(self, dt_real, now_ms):
        self.now_ms = now_ms
        dt_real = min(dt_real, 0.5)
        self.update(dt_real)
        self.save_timer += dt_real
        force_save = self.save_timer > 5
        if force_save:
            self.save_timer = 0
        self.tab_timer += dt_real
        if self.tab_timer > 2:
            self.tab_timer = 0
            self.panel_dirty = True
        return self.snapshot(force_save=force_save)


# Instância única + API chamada pela ponte JS (bridge.js)
game = Game()


def py_init(save_json, now_ms):
    return game.init(save_json or "", int(now_ms))


def py_tick(dt_real, now_ms):
    return game.tick(float(dt_real), int(now_ms))


def py_action(act, i):
    return game.handle_action(str(act), i)


def py_key(k):
    return game.handle_key(str(k))
