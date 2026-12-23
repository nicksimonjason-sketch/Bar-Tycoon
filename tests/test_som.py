import json, pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import game
from customer import Customer


class SomAmbiente(unittest.TestCase):
    def test_each_level_brings_more_clients(self):
        g = game.Game()
        base = g.flow.arrival_rate()
        g.S["upgradeLevel"][1] = 1
        self.assertAlmostEqual(g.flow.arrival_rate(), base * 1.10)
        g.S["upgradeLevel"][1] = 3
        self.assertAlmostEqual(g.flow.arrival_rate(), base * 1.30)

    def test_music_level_goes_to_the_page(self):
        g = game.Game()
        self.assertEqual(json.loads(g.snapshot())["music"], 0)
        g.S["money"] = 5000
        snap = json.loads(g.handle_action("upgrade", 1))
        self.assertEqual(snap["music"], 1)
        self.assertIn("🎵 Som ambiente", g.panels.flow_html())


class TodasAsMelhorias(unittest.TestCase):
    """Cada melhoria tem de fazer o que a descrição promete."""

    def serve_one(self, level_counter):
        g = game.Game()
        g.rng.seed(7)
        g.S["upgradeLevel"][4] = level_counter
        g.customers.append(Customer(id=1, seat=0, type=0, drink=2, state="waiting",
                                    patience=50, patienceMax=60, shirt="#fff", pants="#000"))
        return g.crowd.serve(g.customers[0])

    def test_counter_gives_bigger_tips(self):
        self.assertGreater(self.serve_one(3), self.serve_one(0))

    def test_counter_makes_bartender_faster(self):
        def wait(level):
            g = game.Game()
            g.S["staffCount"][0] = 1
            g.S["upgradeLevel"][4] = level
            g.team.staff_work(0.1)
            return g.staff_timer
        self.assertLess(wait(3), wait(0))

    def test_seats(self):
        g = game.Game()
        before = g.economy.capacity()
        g.S["upgradeLevel"][0] = 1
        self.assertEqual(g.economy.capacity(), before + 4)

    def test_marketing_brings_clients_all_day(self):
        for hour in (10, 14, 18, 21, 25):
            g = game.Game()
            g.S["clockMin"] = hour * 60
            base = g.flow.arrival_rate()
            g.S["upgradeLevel"][3] = 1
            self.assertAlmostEqual(g.flow.arrival_rate(), base * 1.18)

    def test_neon_is_stronger_at_night(self):
        for hour, gain in ((11, 1.12), (15, 1.12), (19, 1.20), (23, 1.20), (25, 1.20)):
            g = game.Game()
            g.S["clockMin"] = hour * 60
            base = g.flow.arrival_rate()
            g.S["upgradeLevel"][2] = 1
            self.assertAlmostEqual(g.flow.arrival_rate(), base * gain, msg=hour)



class PrecoDoGestor(unittest.TestCase):
    def test_manager_is_expensive_to_hire_and_train(self):
        g = game.Game()
        self.assertEqual(g.economy.hire_cost(5), 10000)
        self.assertEqual([9000, 18000, 27000, 36000],
                         [g.S["staffLevel"].__setitem__(5, n) or g.economy.train_cost(5) for n in (1, 2, 3, 4)])


if __name__ == "__main__":
    unittest.main()
