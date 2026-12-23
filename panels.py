"""HTML das abas, da gestão, do fluxo e dos avisos."""
from catalog import (DRINK_NAME, DRINK_EMOJI, DRINK_COST, DRINK_UNLOCK, DRINK_CRAFT, DRINKS, PRICE_STEPS, ING_NAME, ING_COST, CRAFT_DRINK, CRAFT_ING, CRAFT_ING_QTY, CRAFT_YIELD, CRAFT_TIME, STAFF_NAME, STAFF_EMOJI, STAFF_DESC, STAFF_SALARY, UP_NAME, UP_DESC, LEVEL_NAME, LEVEL_CAPACITY, LEVEL_RENT, LEVEL_COST, GOAL_NAME, GOAL_TYPE, GOAL_TARGET, GOAL_PRIZE, CONTEST_NAME, CONTEST_PRIZE, CONTEST_CRIT_TYPE, CONTEST_CRIT_TARGET, LOW_STOCK, clamp, money, R, esc, crit_label)
from part import Part


class Panels(Part):
    @staticmethod
    def row(info, actions):
        return f'<div class="row"><div class="info">{info}</div><div class="actions">{actions}</div></div>'

    def claim_button_html(self, where):
        goals, contests = self.game.progress.prizes_ready()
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

    def flow_html(self):
        name, emoji, _, tip = self.game.flow.period_info()
        rate = self.game.flow.arrival_rate()
        level = ("🔥 lotando" if rate >= 14 else "🟢 movimentado" if rate >= 7
                 else "🟡 moderado" if rate >= 3.5 else "🔴 fraco")
        bars = []
        for label, v, detail in self.game.flow.flow_breakdown():
            pct = round(clamp((v - 0.3) / 1.7, 0, 1) * 100)
            cls = "good" if v > 1.05 else "bad" if v < 0.95 else "mid"
            bars.append(
                f'<span class="flow-factor" title="{esc(detail)}">{label} '
                f'<i class="flow-bar"><b class="{cls}" style="width:{pct}%"></b></i>'
                f'<em>{v:.2f}x</em></span>'.replace(".", ",", 1))
        if self.game.flow.happy_active():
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
        nxt = "pausado" if self.S["paused"] else f"{max(0, self.game.spawn_timer):.0f}s"
        return (f'<div class="flow-strip"><span class="flow-main">{emoji} <b>{name}</b> · '
                f'{level} · ≈<b>{rate:.1f} clientes/min</b> · próximo em <b>{nxt}</b>'
                f'<small>{esc(tip)}</small></span>'
                f'<span class="flow-factors">{"".join(bars)}</span>{happy_btn}</div>'
                .replace(f"{rate:.1f}", f"{rate:.1f}".replace(".", ",")))

    def panel_html(self):
        tab = self.game.active_tab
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
        low = self.game.economy.low_stock_drinks()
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
            if not self.game.economy.unlocked(d):
                out.append(self.row(
                    f'<div class="name locked">{DRINK_EMOJI[d]} {DRINK_NAME[d]}</div>'
                    f'<div class="desc">🔒 Desbloqueia no nível {LEVEL_NAME[DRINK_UNLOCK[d]]}</div>', ""))
                continue
            mult = PRICE_STEPS[S["priceStep"][d]]
            pct = round((mult - 1) * 100)
            label = R(self.game.economy.price(d)) + (" (preço base)" if pct == 0 else f" ({pct:+d}%)")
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
            f'<div class="name">Folha salarial: {R(self.game.economy.daily_salaries())}/dia</div>'
            f'<div class="desc">Salários e aluguel ({R(self.game.economy.rent_today())}/dia'
            + (" — aluguel de estreia, metade até o dia 3" if S["day"] <= 3 else "")
            + ") são cobrados no fechamento, às 2h.</div>", "")]
        for i in range(len(STAFF_NAME)):
            salary = STAFF_SALARY[i] * (1 + 0.6 * (S["staffLevel"][i] - 1))
            actions = (f'<button class="small-btn gold" data-act="hire" data-i="{i}"'
                       f'{" disabled" if S["money"] < self.game.economy.hire_cost(i) else ""}>'
                       f'Contratar · {R(self.game.economy.hire_cost(i))}</button>')
            if S["staffCount"][i] > 0:
                dis = " disabled" if S["staffLevel"][i] >= 5 or S["money"] < self.game.economy.train_cost(i) else ""
                actions += (f'<button class="small-btn" data-act="train" data-i="{i}"{dis}>'
                            f'Treinar nv.{S["staffLevel"][i] + 1} · {R(self.game.economy.train_cost(i))}</button>'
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
                       f'{" disabled" if S["money"] < self.game.economy.upgrade_cost(i) else ""}>'
                       f'Melhorar · {R(self.game.economy.upgrade_cost(i))}</button>')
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
                f'{CRAFT_YIELD[k]} un · vende a {R(self.game.economy.price(drink))}</div>' + progress,
                f'<button class="small-btn gold" data-act="craft" data-i="{k}"'
                f'{" disabled" if busy or not enough else ""}>{label}</button>'))
        return "".join(out)

    def _crit_list(self, types, targets):
        out = []
        for t, target in zip(types, targets):
            val = self.game.progress.crit_value(t)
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
            pct = min(100, round(self.game.progress.crit_value(GOAL_TYPE[i]) / GOAL_TARGET[i] * 100))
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
        salaries, rent = self.game.economy.daily_salaries(), self.game.economy.rent_today()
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
            ("Funcionários", str(self.game.economy.staff_total())),
            ("Clientes hoje", f"{S['dayServed']} atendidos · {S['dayLost']} perdidos"),
            ("Clientes no total", f"{S['totalServed']} atendidos · {S['totalLost']} perdidos"),
            ("Nível do bar", f"{LEVEL_NAME[S['barLevel']]} · {self.game.economy.capacity()} lugares"),
            ("Reputação / limpeza", f"{S['reputation']:.1f}★ · {round(S['cleanliness'])}%".replace(".", ",")),
            ("Estoque", f"{stock_total} bebidas · {R(stock_value)} em custo"),
            ("Metas / concursos",
             f"{sum(1 for g in S['goalState'] if g == 2)} metas · "
             f"{sum(1 for g in S['contestState'] if g == 2)} concursos"),
            ("Ganho histórico total", R(S["totalEarned"])),
            ("Dia / horário", f"Dia {S['day']} · {self.game.clock_text()}"),
        ]
        grid = "".join(f"<div><span>{k}</span><b>{v}</b></div>" for k, v in cells)
        in_day = sum(S["stockInDay"]); out_day = sum(S["stockOutDay"])
        stock_rows = ""
        for d in range(DRINKS):
            if not self.game.economy.unlocked(d) and S["stock"][d] == 0:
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
        manager_log = "".join(
            f'<li><span class="log-when">dia {e["day"]} · {e["clock"]}</span> {esc(e["text"])}</li>'
            for e in reversed(S.get("managerLog", [])))
        if manager_log:
            stock_section = f'<h5>🧑‍💼 O que o Gestor fez</h5><ul class="stock-log">{manager_log}</ul>' + stock_section
        return (f'<div class="mgmt-grid">{grid}</div>' + stock_section
                + f'<h5>👥 Equipe e salários</h5><ul class="mgmt-staff">{staff_lines}</ul>'
                '<p class="mgmt-note">Salários e aluguel são cobrados no fechamento, às 2h. '
                'Folha mensal = salários do dia × 30.</p>')

    # ---------- snapshot para a ponte JS ----------
    def alert_html(self):
        low = self.game.economy.low_stock_drinks()
        waiting_nostock = [c for c in self.game.customers if c.state == "nostock"]
        if not low and not waiting_nostock:
            return ""
        parts = []
        if waiting_nostock:
            drinks = sorted({DRINK_NAME[c.drink] for c in waiting_nostock})
            parts.append(f"🚨 {len(waiting_nostock)} cliente(s) esperando sem estoque: "
                         + ", ".join(drinks))
        elif low:
            parts.append("⚠ Estoque baixo: "
                         + ", ".join(f"{DRINK_NAME[d]} ({self.S['stock'][d]})" for d in low[:4]))
        return ('<div class="alert-strip"><span class="grow">' + esc(" · ".join(parts)) + "</span>"
                '<button class="small-btn gold" data-act="restock">📦 Repor o que falta</button></div>')
