"""Joga um roteiro fixo e resume tudo que é regra do jogo (sem o desenho)."""
import hashlib, json, random

SKIP = {"sceneHtml", "staffHtml", "queueHtml", "bartenderHtml"}
ACTS = [("hire", 0), ("hire", 1), ("hire", 3), ("hire", 5), ("hire", 2), ("hire", 4),
        ("train", 0), ("upgrade", 0), ("upgrade", 3), ("expand", -1), ("buy10", 2),
        ("buy50", 3), ("price-up", 2), ("price-down", 3), ("restock", -1), ("loan", -1),
        ("happy-hour", -1), ("buying", 0), ("craft", 0), ("claim-all", -1),
        ("claim-goal", 0), ("claim-contest", 0), ("clean", -1), ("serve-next", -1),
        ("serve-batch", -1), ("serve-customer", 3), ("fire", 1), ("next-day", -1)]
KEYS = list("sbadlhgqwefmrtc") + ["enter", "n", "v", "5", "+"]

def run(module, seed, steps=6000):
    game = module.Game()
    game.rng = random.Random(seed)
    drv = random.Random(seed + 1)
    log = hashlib.sha256()
    def feed(raw):
        snap = json.loads(raw)
        for k in SKIP: snap.pop(k, None)
        log.update(json.dumps(snap, sort_keys=True, ensure_ascii=False).encode())
    feed(game.init("", 1000))
    out = []
    for n in range(steps):
        if n % 1500 == 700: game.S["money"] += 60000   # chega aos níveis altos
        r = drv.random()
        if r < 0.06: feed(game.handle_action(*drv.choice(ACTS)))
        elif r < 0.12: feed(game.handle_key(drv.choice(KEYS)))
        else:
            if game.S["speed"] < 5: game.S["speed"] = 5
            game.S["paused"] = False
            feed(game.tick(0.25, 1000 + n * 250))
        if n % 500 == 499: out.append(log.hexdigest()[:16])
    st = dict(game.S)
    st.pop("lastSeenMs")
    return {"digests": out, "state": st}
