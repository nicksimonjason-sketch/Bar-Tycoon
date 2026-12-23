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

Organização orientada a objetos:
  game.py       Game: relógio, ações do jogador e a API chamada pelo bridge.js
  customer.py   Customer          customers.py  Crowd (clientes e atendimento)
  economy.py    Economy           flow.py       Flow (movimento e happy hour)
  staff.py      Team              progress.py   Progress (metas e concursos)
  panels.py     Panels (abas)     salon.py      Salon (desenho do salão)
  characters.py bonecos e móveis em SVG
  catalog.py    constantes        part.py       base das partes
"""
import json
import random

from catalog import (UP_SOUND, DRINK_NAME, DRINK_EMOJI, DRINK_CRAFT, DRINKS, PRICE_STEPS, ING_NAME, ING_COST, CRAFT_DRINK, CRAFT_ING, CRAFT_ING_QTY, STAFF_NAME, ST_BARTENDER, ST_CLEANER, UP_NAME, LEVEL_NAME, LEVEL_COST, GOAL_PRIZE, CONTEST_PRIZE, OPEN_MIN, CLOSE_MIN, TAB_ORDER, clamp, R, fresh_state)
from economy import Economy
from flow import Flow
from manager import Manager
from customers import Crowd
from staff import Team
from progress import Progress
from panels import Panels
from salon import Salon


class Game:
    def __init__(self):
        self.S = fresh_state()
        self.economy = Economy(self)
        self.flow = Flow(self)
        self.manager = Manager(self)
        self.crowd = Crowd(self)
        self.team = Team(self)
        self.progress = Progress(self)
        self.panels = Panels(self)
        self.salon = Salon(self)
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

    def clock_text(self):
        m = int(self.S["clockMin"])
        return f"{(m // 60) % 24:02d}:{m % 60:02d}"

    def toast(self, msg):
        self.toasts.append({"msg": msg, "age": 0})
        self.toasts = self.toasts[-4:]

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
                    self.economy.log_stock("venda offline", DRINK_NAME[d], -1, drink=d)
                    break
        S["money"] += gain
        S["totalEarned"] += gain
        self.offline_report = (f"Sua equipe trabalhou enquanto você estava fora!\n"
                               f"Ganho offline: {R(gain)} ({hours:.1f}h de trabalho).".replace(".", ",", 1))

    # ---------- fechamento / novo dia ----------
    def close_day(self):
        S = self.S
        self.customers = []
        salaries = self.economy.daily_salaries()
        rent = self.economy.rent_today()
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
        if self.day_closed:
            self.manager.while_closed(dt_real)
            return
        if self.S["paused"]:
            return
        dt = dt_real * self.S["speed"]   # velocidade acelera tudo, inclusive a entrada
        self.S["clockMin"] += dt
        if self.S["clockMin"] >= CLOSE_MIN:
            self.close_day()
            return
        self.crowd.spawn(dt)
        self.crowd.update_customers(dt)
        self.team.staff_work(dt)
        self.manager.work(dt)
        self.economy.production(dt)
        S = self.S
        S["cleanliness"] = max(0, S["cleanliness"] - dt * 0.012 * (1 + len(self.customers) * 0.15))
        if S["staffCount"][ST_CLEANER] > 0:
            rate = S["staffCount"][ST_CLEANER] * (0.55 + 0.25 * S["staffLevel"][ST_CLEANER])
            S["cleanliness"] = min(100, S["cleanliness"] + dt * rate)
        self.progress.check_goals_contests()
        if self.celebration:
            c, self.celebration = self.celebration, None
            self.events.append({
                "type": "modal", "title": c["title"],
                "body": (f"Prêmio de {R(c['prize'])} esperando na aba 🏆 Concursos (tecla C)!"
                         if c["prize"] > 0 else "Parabéns!"),
                "btn": "Continuar", "act": ""})

    def handle_action(self, act, i):
        S = self.S
        i = int(i) if str(i).lstrip("-").isdigit() else -1
        if act == "price-down":
            S["priceStep"][i] = max(0, S["priceStep"][i] - 1)
        elif act == "price-up":
            S["priceStep"][i] = min(len(PRICE_STEPS) - 1, S["priceStep"][i] + 1)
        elif act == "buy10":
            self.economy.buy_stock(i, 10)
        elif act == "buy50":
            self.economy.buy_stock(i, 50)
        elif act == "restock":
            self.economy.restock_missing()
        elif act == "loan":
            self.economy.emergency_loan()
        elif act == "happy-hour":
            self.flow.start_happy_hour()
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
                self.economy.log_stock("compra", ING_NAME[i], 10, note=R(cost))
                self.toast(f"+10 {ING_NAME[i]} no estoque.")
        elif act == "craft":
            if S["craftActive"] >= 0:
                return self.snapshot(force_panel=True)
            ing = CRAFT_ING[i]
            if S["ingStock"][ing] < CRAFT_ING_QTY[i]:
                self.toast(f"Falta {ING_NAME[ing]}.")
            else:
                S["ingStock"][ing] -= CRAFT_ING_QTY[i]
                self.economy.log_stock("produção (insumo)", ING_NAME[ing], -CRAFT_ING_QTY[i])
                S["craftActive"] = i
                S["craftProgress"] = 0
                self.toast(f"Produção de {DRINK_NAME[CRAFT_DRINK[i]]} iniciada!")
        elif act == "hire":
            cost = self.economy.hire_cost(i)
            if S["money"] < cost:
                self.toast("Dinheiro insuficiente para contratar.")
            else:
                S["money"] -= cost
                S["staffCount"][i] += 1
                self.toast(f"{STAFF_NAME[i]} contratado(a)!")
                # Aviso anti-quebra: folha + aluguel vs caixa
                if self.economy.daily_salaries() + self.economy.rent_today() > S["money"]:
                    self.toast("⚠ Atenção: salários + aluguel de hoje passam do caixa atual. "
                               "Venda bem até as 2h!")
        elif act == "train":
            if S["staffCount"][i] > 0 and S["staffLevel"][i] < 5:
                cost = self.economy.train_cost(i)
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
                cost = self.economy.upgrade_cost(i)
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
            self.progress.claim_all_prizes()
        elif act == "claim-contest":
            if S["contestState"][i] == 1:
                S["contestState"][i] = 2
                S["money"] += CONTEST_PRIZE[i]
                S["totalEarned"] += CONTEST_PRIZE[i]
                self.toast(f"Prêmio do concurso resgatado: +{R(CONTEST_PRIZE[i])}!")
        elif act == "serve-customer":
            c = next((x for x in self.customers if x.id == i), None)
            if c:
                self.selected_id = c.id
                if self.crowd.serve(c) < 0 and c.state == "nostock":
                    self.toast(f"Sem {DRINK_NAME[c.drink]} em estoque! "
                               "Use o botão “Repor o que falta” ou espere o cliente trocar.")
        elif act == "serve-next":
            self.crowd.serve_next()
        elif act == "serve-batch":
            self.crowd.serve_batch()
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
        elif act == "manager-open":
            if self.day_closed and self.manager.active():
                self.manager.open_bar()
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
        self.progress.check_goals_contests()
        if self.celebration:
            c, self.celebration = self.celebration, None
            self.events.append({"type": "modal", "title": c["title"],
                                "body": (f"Prêmio de {R(c['prize'])} esperando na aba 🏆 Concursos (tecla C)!"
                                         if c["prize"] > 0 else "Parabéns!"),
                                "btn": "Continuar", "act": ""})
        return self.snapshot(force_panel=True, force_save=True)

    def handle_key(self, k):
        S = self.S
        k = (k or "").lower()
        if k in ("s", " "):
            self.crowd.serve_next()
        elif k == "b":
            self.crowd.serve_batch()
        elif k in ("a", "d"):
            lst = sorted([c for c in self.customers if c.state in ("waiting", "nostock")],
                         key=self.crowd.priority)
            if not lst:
                self.toast("Nenhum cliente esperando agora.")
            else:
                idx = next((n for n, c in enumerate(lst) if c.id == self.selected_id), -1)
                idx = 0 if idx < 0 else (idx + (1 if k == "d" else -1)) % len(lst)
                self.selected_id = lst[idx].id
                c = lst[idx]
                self.toast(f"Cliente escolhido: quer {DRINK_NAME[c.drink]}"
                           + (" — Enter para servir." if self.crowd.can_serve(c) else " (sem estoque)."))
        elif k == "enter":
            c = next((x for x in self.customers if x.id == self.selected_id), None)
            if not (c and self.crowd.serve(c) >= 0):
                self.crowd.serve_next()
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
            self.flow.start_happy_hour()
        elif k == "g":
            self.progress.claim_all_prizes()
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

    def snapshot(self, force_panel=False, force_scene=False, force_save=False):
        S = self.S
        nxt = self.crowd.next_servable()
        batch_n = min(3, len(self.crowd.servable_sorted()))
        sig = (str(self.economy.capacity()) + "#" + "|".join(
            f"{c.id}:{c.seat}:{c.drink}:{c.state}:{c.type}:"
            f"{self.crowd.mood_name(c)}:{self.crowd.drunk_level(c)}:"
            f"{1 if self.crowd.can_serve(c) else 0}:{1 if c.id == self.selected_id else 0}"
            for c in self.customers)
            + "#" + ",".join(str(c.id) for c in self.crowd.servable_sorted()[:3]))
        scene = None
        if force_scene or sig != self.scene_sig:
            self.scene_sig = sig
            scene = self.salon.scene_html()
        panel = None
        if force_panel or self.panel_dirty:
            self.panel_dirty = False
            panel = self.panels.panel_html()
        save = None
        if force_save:
            S["lastSeenMs"] = self.now_ms
            save = json.dumps(S)
        events, self.events = self.events, []
        if self.manager.active():          # o Gestor fecha os avisos e segue o trabalho
            for e in events:
                if e["type"] == "modal" and e["title"].startswith(("🌙", "🏆", "🎉")):
                    e["auto"] = True
        snap = {
            "money": R(S["money"]), "moneyNeg": S["money"] < 0,
            "day": S["day"], "clock": self.clock_text(),
            "rep": f"{S['reputation']:.1f}".replace(".", ",") + "★",
            "clean": f"{round(S['cleanliness'])}%",
            "occ": f"{len(self.customers)}/{self.economy.capacity()}",
            "levelName": "· " + LEVEL_NAME[S["barLevel"]],
            "neon": LEVEL_NAME[S["barLevel"]].upper(),
            "speed": S["speed"], "paused": S["paused"],
            "nextClient": "pausado" if S["paused"] else f"{max(0, self.spawn_timer):.0f}s",
            "dayPct": clamp((S["clockMin"] - OPEN_MIN) / (CLOSE_MIN - OPEN_MIN) * 100, 0, 100),
            "serveNextLabel": ("🍺 Servir próximo: " + DRINK_EMOJI[nxt.drink] + " "
                               + DRINK_NAME[nxt.drink] if nxt else "🍺 Servir próximo"),
            "serveNextDisabled": nxt is None,
            "batchLabel": f"🍻 Servir lote ({batch_n})" if batch_n else "🍻 Servir lote",
            "batchDisabled": batch_n == 0,
            "combo": self.combo if self.combo >= 2 else 0,
            "queue": self.queue_count,
            "empty": len(self.customers) == 0,
            "tab": self.active_tab,
            "goalsReady": sum(1 for s in S["goalState"] if s == 1),
            "contestsReady": sum(1 for s in S["contestState"] if s == 1),
            "alertHtml": self.panels.alert_html(),
            "flowHtml": self.panels.flow_html(),
            "openDayEnabled": bool(self.day_closed),
            "openDayLabel": (f"☀️ Abrir dia {S['day'] + 1}" if self.day_closed
                             else "☀️ Abrir o dia"),
            "prizesReady": sum(1 for x in S["goalState"] if x == 1)
                           + sum(1 for x in S["contestState"] if x == 1),
            "staffHtml": self.salon.staff_html(),
            "queueHtml": self.salon.queue_html(),
            "sceneHtml": scene,
            "panelHtml": panel,
            "mgmtHtml": self.panels.mgmt_html(),
            "patience": {str(c.id): [round(self.crowd.patience_frac(c) * 100),
                                        max(0, round(c.patience)),
                                        c.state in ("waiting", "nostock")]
                         for c in self.customers},
            "toasts": [t["msg"] for t in self.toasts],
            "events": events,
            "music": S["upgradeLevel"][UP_SOUND],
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
