"""Metas, concursos e prêmios."""
from catalog import (GOAL_NAME, GOAL_TYPE, GOAL_TARGET, GOAL_PRIZE, CONTEST_NAME, CONTEST_PRIZE, CONTEST_CRIT_TYPE, CONTEST_CRIT_TARGET, R)
from part import Part


class Progress(Part):
    def crit_value(self, t):
        S = self.S
        return {0: S["totalSales"], 1: S["totalEarned"], 2: S["totalServed"],
                3: self.game.economy.staff_total(), 4: S["barLevel"], 5: S["reputation"] * 10,
                6: sum(1 for s in S["contestState"] if s == 2),
                7: S["totalCrafted"], 8: self.game.economy.exotic_in_stock(),
                9: S["cleanliness"]}.get(t, 0)

    def check_goals_contests(self):
        S = self.S
        for i in range(len(GOAL_NAME)):
            if S["goalState"][i] == 0 and self.crit_value(GOAL_TYPE[i]) >= GOAL_TARGET[i]:
                S["goalState"][i] = 1
                self.game.events.append({"type": "sound", "name": "goal"})
                self.game.toast(f"Meta cumprida: {GOAL_NAME[i]} — resgate {R(GOAL_PRIZE[i])} "
                           f"na aba 🎯 Metas (tecla T)!")
        for i in range(len(CONTEST_NAME)):
            if S["contestState"][i] != 0:
                continue
            if all(self.crit_value(CONTEST_CRIT_TYPE[i][j]) >= CONTEST_CRIT_TARGET[i][j]
                   for j in range(len(CONTEST_CRIT_TYPE[i]))):
                S["contestState"][i] = 1
                self.game.celebration = {"title": f"🏆 Você venceu o concurso:\n{CONTEST_NAME[i]}!",
                                    "prize": CONTEST_PRIZE[i]}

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
            self.game.events.append({"type": "sound", "name": "goal"})
            self.game.toast(f"🎁 {n} prêmio(s) resgatado(s) de uma vez: +{R(total)} no caixa!")
        else:
            self.game.toast("🎁 Nenhum prêmio esperando agora — cumpra metas e vença concursos!")
        return total

    def prizes_ready(self):
        S = self.S
        goals = [GOAL_PRIZE[i] for i in range(len(GOAL_NAME)) if S["goalState"][i] == 1]
        contests = [CONTEST_PRIZE[i] for i in range(len(CONTEST_NAME)) if S["contestState"][i] == 1]
        return goals, contests
