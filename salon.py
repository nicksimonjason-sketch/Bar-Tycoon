"""O salão: mesas, quem está sentado, quem chega, quem sai e a equipe."""
import math

from catalog import (DRINK_EMOJI, DRINK_NAME, TYPE_NAME, ST_BARTENDER, ST_WAITER, ST_CASHIER,
                     ST_CLEANER, ST_BREWER, ST_MANAGER, esc)
from characters import MIRROR, Character, Furniture, Glass, svg, worker
from part import Part

SEATED = ("waiting", "nostock", "drinking")


class Salon(Part):
    def scene_html(self):
        cap = self.game.economy.capacity()
        prio = {c.id: n + 1 for n, c in enumerate(self.game.crowd.servable_sorted()[:3])}
        by_seat = {c.seat: c for c in self.game.customers}
        tables = math.ceil(cap / 2)
        cols = tables if tables <= 3 else 3 if tables <= 6 else 4 if tables <= 10 else 5
        rows = math.ceil(tables / cols)
        dense = " dense" if cap > 16 else ""
        units = "".join(self.table_html(t, cap, by_seat, prio) for t in range(tables))
        return (f'<div class="bar-customers{dense}" id="barCustomers" '
                f'style="grid-template-columns:repeat({cols},minmax(0,1fr));'
                f'grid-template-rows:repeat({rows},minmax(0,1fr))">{units}</div>')

    def table_html(self, t, cap, by_seat, prio):
        """Uma mesa com dois lugares. Camadas do desenho, de trás para a frente:
        cadeiras, corpos, mesa, copos e braços, cabeças."""
        chairs, bodies, fronts, heads, moving, cards = [], [], [], [], [], []
        for side in (0, 1):
            seat = t * 2 + side
            if seat >= cap:
                continue
            wrap = (lambda art: MIRROR + art + "</g>") if side else (lambda art: art)
            chairs.append(wrap(Furniture.chair()))
            c = by_seat.get(seat)
            if c is None:
                continue
            who = Character(c.id, c.shirt, c.pants)
            mood = self.game.crowd.mood_name(c)
            drunk = self.game.crowd.drunk_level(c)
            if c.state in SEATED:
                bodies.append(wrap(who.seated_body()))
                if c.state == "drinking":
                    fronts.append(wrap(Glass.draw(c.drink, 92)))
                fronts.append(wrap(who.seated_arms(mood)))
                heads.append(wrap(f'<g class="mood-{mood}">{who.head(50, 75, mood, c.type, drunk)}</g>'))
            else:
                moving.append(wrap(self.walker(c, who, mood, drunk)))
            cards.append(self.card(c, side, mood, prio))
        art = svg("".join(chairs + bodies) + Furniture.table() + "".join(fronts + heads + moving))
        return f'<div class="table-unit"><div class="stage">{art}{"".join(cards)}</div></div>'

    def walker(self, c, who, mood, drunk):
        """Chegando ou indo embora, em pé. O atraso negativo mantém a
        animação no ponto certo quando a cena é redesenhada."""
        speed = max(1, self.S["speed"])
        cls = "walk-in" if c.state == "entering" else "walk-out"
        return (f'<g class="{cls}" style="animation-delay:-{c.stateTime / speed:.2f}s;'
                f'animation-duration:{(1.3 if cls == "walk-in" else 1.6) / speed:.2f}s">'
                f'{who.standing(48, walking=True)}{who.head(50, 75, mood, c.type, drunk)}</g>')

    def card(self, c, side, mood, prio):
        """Parte clicável de cada cliente: balão do pedido, selos e paciência."""
        crowd = self.game.crowd
        cls = f"customer side-{side} mood-{mood}"
        if prio.get(c.id) == 1:
            cls += " urgent"
        if crowd.can_serve(c):
            cls += " servable"
        if c.id == self.game.selected_id:
            cls += " selected"
        emoji = DRINK_EMOJI[c.drink]
        name = f'<span class="drink-name"> {esc(DRINK_NAME[c.drink])}</span>'
        hic = " hic!" if c.drunk > 0.55 else ""
        if c.state == "entering":
            text = "Oi! 👋"
        elif c.state == "drinking":
            text = f"{emoji} " + ("Uhuu!" if mood == "celebrate" else "😋") + hic
        elif c.state == "leaving":
            text = ("Valeu! 👋" if c.drinksHad > 0 else "Fui! 😤") + hic
        elif c.state == "nostock":
            text = f"{emoji}{name} acabou?"
        else:
            text = emoji + name + (" já!" if mood == "angry" else " ⏰" if mood == "impatient" else "") + hic
        waiting = c.state in ("waiting", "nostock")
        badge = ""
        if c.type:
            badge = f'<span class="type-badge t{c.type}">{TYPE_NAME[c.type]}</span>'
        rank = f'<span class="prio">{prio[c.id]}º</span>' if c.id in prio else ""
        secs = f'<span class="patience-sec" data-psec="{c.id}"></span>' if waiting else ""
        return (f'<button class="{cls}" data-act="serve-customer" data-i="{c.id}" '
                f'title="{esc(DRINK_NAME[c.drink])}">{rank}<span class="bubble">{text}</span>'
                f'<span class="foot">{badge}<span class="patience"><i data-patience="{c.id}"></i></span>'
                f'{secs}</span></button>')

    def staff_html(self):
        """Equipe atrás do balcão (o barman fixo fica no index.html)."""
        roles = [(ST_WAITER, "waiter", "Garçom"), (ST_CASHIER, "cashier", "Caixa"),
                 (ST_CLEANER, "cleaner", "Faxineiro"), (ST_BREWER, "brewer", "Mestre"),
                 (ST_MANAGER, "manager", "Gestor"), (ST_BARTENDER, "bartender", "Bartender")]
        out = []
        for idx, role, label in roles:
            count = self.S["staffCount"][idx]
            if count <= 0:
                continue
            extra = f" x{count}" if count > 1 else ""
            out.append(f'<span class="staff-fig staff-{role}">'
                       f'{svg(worker(role, idx * 3 + 2), "0 8 96 170")}'
                       f"<small>{label}{extra}</small></span>")
        return "".join(out)

    def queue_html(self):
        shirts = ["#e74c3c", "#3498db", "#2ecc71", "#f39c12", "#9b59b6", "#1abc9c"]
        out = []
        for i in range(min(4, self.game.queue_count)):
            who = Character(i + 11, shirts[i], "#2c3e50")
            out.append(f'<span class="queue-fig" style="--i:{i}">'
                       f'{svg(who.standing(48) + who.head(48, 75, "impatient"), "0 30 96 148")}</span>')
        return "".join(out)
