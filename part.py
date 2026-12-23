"""Base das partes do jogo: cada uma conversa com as outras através de `game`."""


class Part:
    def __init__(self, game):
        self.game = game

    @property
    def S(self):
        return self.game.S
