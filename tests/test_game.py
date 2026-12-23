import json, pathlib, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
import game, scenario

GOLDEN = ROOT / "tests" / "golden.json"

class RulesUnchanged(unittest.TestCase):
    def test_same_as_original(self):
        expected = json.loads(GOLDEN.read_text())
        for seed, want in expected.items():
            self.assertEqual(json.loads(json.dumps(scenario.run(game, int(seed)))), want, seed)

if __name__ == "__main__":
    unittest.main()
