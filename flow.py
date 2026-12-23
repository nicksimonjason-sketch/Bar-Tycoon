"""Movimento do bar: faixas de horário, fatores e happy hour."""
from catalog import (DRINKS, PRICE_STEPS, UP_SOUND, UP_NEON, UP_MARKETING, LEVEL_NAME, CLOSE_MIN)
from part import Part


class Flow(Part):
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
        steps = [PRICE_STEPS[S["priceStep"][i]] for i in range(DRINKS) if self.game.economy.unlocked(i)]
        avg = sum(steps) / max(1, len(steps))
        price_f = max(0.35, 1.6 / avg) if avg > 1.6 else 1.0
        clean_f = 0.6 if S["cleanliness"] < 40 else 1.0
        neon = 0.20 if S["clockMin"] >= 19 * 60 else 0.12    # brilha mais à noite
        factors = [
            ("⭐ Reputação", 0.7 + S["reputation"] * 0.14,
             f"{S['reputation']:.1f}★".replace(".", ",")),
            ("🏷 Preço médio", price_f,
             f"{avg:.1f}x o base".replace(".", ",") + (" — caro espanta!" if avg > 1.6 else "")),
            ("🧹 Limpeza", clean_f,
             f"{round(S['cleanliness'])}%" + (" — sujo afasta!" if clean_f < 1 else "")),
            ("✨ Neon + marketing",
             1 + S["upgradeLevel"][UP_NEON] * neon + S["upgradeLevel"][UP_MARKETING] * 0.18,
             f"neon nv.{S['upgradeLevel'][UP_NEON]} · marketing nv.{S['upgradeLevel'][UP_MARKETING]}"),
            ("🏙 Nível do bar", 1 + S["barLevel"] * 0.25, LEVEL_NAME[S["barLevel"]]),
            ("🍻 Happy hour", 1.8 if self.happy_active() else 1.0,
             "ativo!" if self.happy_active() else "inativo (tecla H)"),
        ]
        sound = S["upgradeLevel"][UP_SOUND]
        if sound:
            factors.insert(3, ("🎵 Som ambiente", 1 + sound * 0.10,
                               f"música ao vivo no bar · nv.{sound}"))
        return factors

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

    def start_happy_hour(self):
        S = self.S
        if self.happy_active():
            self.game.toast("🍻 Happy hour já está rolando!")
            return
        if S.get("happyDay") == S["day"]:
            self.game.toast("🍻 Um happy hour por dia — amanhã tem mais.")
            return
        if self.game.day_closed:
            self.game.toast("🌙 O dia já fechou — abra o próximo dia (tecla N) primeiro.")
            return
        if S["money"] < 80:
            self.game.toast("Sem R$ 80 para divulgar o happy hour. Venda um pouco antes!")
            return
        S["money"] -= 80
        S["happyDay"] = S["day"]
        S["happyUntil"] = min(CLOSE_MIN, S["clockMin"] + 120)
        self.game.toast("🍻 HAPPY HOUR! Divulgação feita: clientes chegando 1,8x mais rápido "
                   "por 2h de jogo, bebidas com 20% de desconto. Encha a casa!")
