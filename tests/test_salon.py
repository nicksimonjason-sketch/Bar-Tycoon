import json, pathlib, sys, unittest, xml.dom.minidom, re
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import game
from characters import MOODS, Character, svg
from customer import Customer


class Drawing(unittest.TestCase):
    def test_every_face_is_valid_and_different(self):
        who = Character(3, "#e74c3c", "#2c3e50")
        faces = [who.head(50, 75, m) for m in MOODS]
        self.assertEqual(len(set(faces)), len(MOODS))
        for face in faces:
            xml.dom.minidom.parseString(svg(face))

    def test_full_bar_every_state(self):
        g = game.Game()
        g.S.update(barLevel=4, upgradeLevel=[1, 0, 0, 0, 0])
        states = ["entering", "waiting", "nostock", "drinking", "leaving"]
        for seat in range(g.economy.capacity()):
            g.customers.append(Customer(id=seat + 1, seat=seat, type=seat % 4, drink=seat % 13,
                                        patience=50, patienceMax=60, shirt="#fff", pants="#000",
                                        state=states[seat % 5]))
        html = g.salon.scene_html()
        for art in re.findall(r"<svg.*?</svg>", html, re.S):
            xml.dom.minidom.parseString(art)
        self.assertEqual(html.count('data-act="serve-customer"'), 40)
        self.assertEqual(html.count('class="table-unit"'), 20)


if __name__ == "__main__":
    unittest.main()
