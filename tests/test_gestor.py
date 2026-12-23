import json, pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import game
from customer import Customer


def bar(money=100000, **extra):
    g = game.Game()
    g.S.update(money=money, clockMin=1200, **extra)
    g.S["staffCount"][5] = 1
    return g


def cycle(g, n=1):
    for _ in range(n):
        g.manager_timer = 0
        g.manager.work(0.1)


class Gestor(unittest.TestCase):
    def test_never_lowers_a_price(self):
        g = bar()
        g.S["priceStep"] = [12] * 13
        cycle(g, 20)
        self.assertTrue(all(s >= 12 for s in g.S["priceStep"]))

    def test_raises_demanded_drink_but_not_past_what_scares_clients(self):
        g = bar()
        for _ in range(20):
            g.S["drinkDemand"][2] = 10
            cycle(g)
        self.assertEqual(g.S["priceStep"][2], 6)          # 1,5x

    def test_restocks_and_buys_ingredients_and_produces(self):
        g = bar(stock=[0] * 13, ingStock=[0, 0, 0])
        cycle(g)
        self.assertGreaterEqual(g.S["stock"][2], 20)
        self.assertGreaterEqual(g.S["craftActive"], 0)

    def test_claims_goal_and_contest_prizes(self):
        g = bar()
        g.S["goalState"][0] = 1
        g.S["contestState"][0] = 1
        cycle(g)
        self.assertEqual((g.S["goalState"][0], g.S["contestState"][0]), (2, 2))

    def test_invests_in_the_bar(self):
        g = bar()
        cycle(g, 10)
        self.assertGreater(sum(g.S["upgradeLevel"]) + g.S["barLevel"], 0)
        self.assertGreater(sum(g.S["staffCount"]), 1)
        self.assertGreater(g.S["money"], 2 * (g.economy.rent_today() + g.economy.daily_salaries()))

    def test_does_not_invest_without_reserve(self):
        g = bar(money=400)
        cycle(g, 10)
        self.assertEqual((sum(g.S["upgradeLevel"]), g.S["barLevel"], sum(g.S["staffCount"])), (0, 0, 1))
        self.assertGreaterEqual(g.S["money"], 0)

    def test_cleans_and_serves(self):
        g = bar(money=0, cleanliness=20)
        g.customers.append(Customer(id=1, seat=0, type=0, drink=2, state="waiting",
                                    patience=50, patienceMax=60, shirt="#fff", pants="#000"))
        cycle(g)
        self.assertGreater(g.S["cleanliness"], 50)
        self.assertEqual(g.customers[0].state, "drinking")

    def test_reports_what_it_did(self):
        g = bar(stock=[0] * 13)
        cycle(g)
        self.assertTrue(g.S["managerLog"])
        self.assertIn("Gestor", g.toasts[-1]["msg"])
        self.assertTrue(any(e["type"] == "manager_note" for e in g.events))
        self.assertIn("O que o Gestor fez", g.panels.mgmt_html())

    def test_reopens_the_bar_after_closing(self):
        g = bar()
        g.close_day()
        modal = [e for e in json.loads(g.snapshot())["events"] if e["type"] == "modal"][0]
        self.assertTrue(modal["auto"])
        g.update(0.5)
        self.assertIsNotNone(g.day_closed)          # dá tempo de ler o fechamento
        for _ in range(8):
            g.update(0.5)
        self.assertEqual((g.day_closed, g.S["day"]), (None, 2))
        self.assertTrue(any("Gestor abriu o bar" in t["msg"] for t in g.toasts))

    def test_page_can_ask_to_reopen(self):
        g = bar()
        g.close_day()
        g.handle_action("manager-open", -1)
        self.assertEqual(g.S["day"], 2)

    def test_without_manager_the_bar_stays_closed(self):
        g = game.Game()
        g.close_day()
        for _ in range(20):
            g.update(0.5)
        self.assertIsNotNone(g.day_closed)
        self.assertNotIn("auto", [e for e in g.events if e["type"] == "modal"][0])



class GestorPoupaParaExpandir(unittest.TestCase):
    def test_saves_for_the_next_level_instead_of_pricey_extras(self):
        g = bar(money=60000, barLevel=3, upgradeLevel=[8] * 5,
                staffCount=[1, 1, 1, 1, 1, 1], staffLevel=[5] * 6)
        cycle(g, 3)
        self.assertEqual((g.S["upgradeLevel"], g.S["barLevel"]), ([8] * 5, 3))

    def test_reinforces_the_counter_when_clients_give_up(self):
        g = bar(barLevel=4, dayLost=20, staffCount=[1, 1, 1, 1, 1, 1])
        cycle(g)
        self.assertGreater(g.S["staffCount"][0] + g.S["staffLevel"][0], 2)


if __name__ == "__main__":
    unittest.main()
