"""O que a equipe faz sozinha (bartender e gestor)."""
from catalog import ST_BARTENDER, UP_COUNTER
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
