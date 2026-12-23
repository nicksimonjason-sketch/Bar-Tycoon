"""Catálogos, constantes e formatação do Bar Tycoon."""
# ---------------- Catálogos (mesma economia do app/site original) ----------------
DRINK_NAME = ["Água", "Refrigerante", "Cerveja", "Caipirinha", "Vodka", "Rum",
              "Whisky", "Gin Tônica", "Vinho", "Energético",
              "Cerveja Artesanal", "Licor da Casa", "Coquetel Autoral"]
DRINK_EMOJI = ["💧", "🥤", "🍺", "🍋", "🍸", "🥃", "🥃", "🍸", "🍷", "⚡", "🍻", "🍹", "🍹"]
DRINK_PRICE = [4, 7, 9, 18, 20, 20, 32, 26, 24, 15, 22, 28, 42]
DRINK_COST = [1.2, 2.5, 3.5, 6, 8, 8, 14, 10, 10, 6, 0, 0, 0]
DRINK_EXOTIC = [0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 1, 1, 1]
DRINK_UNLOCK = [0, 0, 0, 0, 1, 1, 2, 2, 2, 1, 0, 0, 0]
DRINK_CRAFT = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1]
DRINKS = len(DRINK_NAME)
# Preços de 0,5x até 6,0x do base = até +500%
PRICE_STEPS = [0.5, 0.7, 0.85, 1.0, 1.15, 1.3, 1.5, 1.75, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0]
ING_NAME = ["Malte e lúpulo", "Frutas frescas", "Ervas e especiarias"]
ING_COST = [6, 5, 7]
CRAFT_DRINK = [10, 11, 12]
CRAFT_ING = [0, 1, 2]
CRAFT_ING_QTY = [6, 5, 4]
CRAFT_YIELD = [12, 10, 8]
CRAFT_TIME = [45, 60, 90]
STAFF_NAME = ["Bartender", "Garçom", "Caixa", "Faxineiro", "Mestre Cervejeiro", "Gestor"]
STAFF_EMOJI = ["🍸", "🤵", "🧾", "🧹", "👨‍🍳", "🧑‍💼"]
STAFF_DESC = ["Atende clientes sozinho, sem você tocar",
              "Clientes esperam mais e dão mais gorjeta",
              "Gorjetas maiores e fechamento organizado",
              "Mantém o bar limpo automaticamente",
              "Produção artesanal mais rápida e valiosa",
              "Toca o bar sozinho: atende, limpa, repõe, produz, sobe preços (nunca baixa), resgata prêmios, investe e reabre o bar"]
STAFF_HIRE = [600, 400, 450, 300, 900, 10000]
STAFF_SALARY = [120, 85, 90, 65, 160, 220]
ST_BARTENDER, ST_WAITER, ST_CASHIER, ST_CLEANER, ST_BREWER, ST_MANAGER = range(6)
UP_NAME = ["Mais lugares", "Som ambiente", "Letreiro neon", "Marketing", "Balcão profissional"]
UP_DESC = ["+4 lugares de capacidade", "Música no bar: +10% de clientes e mais paciência",
           "+12% de clientes; à noite (19h em diante) +20%",
           "+18% de clientes o dia todo",
           "Gorjetas maiores e bartender mais rápido"]
UP_COST = [500, 700, 900, 1100, 1300]
UP_SEATS, UP_SOUND, UP_NEON, UP_MARKETING, UP_COUNTER = range(5)
LEVEL_NAME = ["Boteco da Esquina", "Bar do Bairro", "Pub da Orla", "Lounge Salvador", "Clube Premium"]
LEVEL_CAPACITY = [6, 10, 16, 24, 36]
LEVEL_RENT = [80, 180, 380, 750, 1400]
LEVEL_COST = [0, 4000, 15000, 45000, 120000]
GOAL_NAME = ["Primeiras vendas", "Bar movimentado", "Cem clientes felizes", "Equipe formada",
             "Subiu de nível", "Boa fama no bairro", "Milhares no caixa", "Produtor artesanal",
             "Bar conhecido na cidade", "Campeão de concursos", "Império da noite"]
GOAL_TYPE = [0, 0, 2, 3, 4, 5, 1, 7, 5, 6, 1]
GOAL_TARGET = [25, 250, 100, 3, 1, 35, 20000, 60, 45, 2, 250000]
GOAL_PRIZE = [200, 800, 600, 1000, 2000, 2500, 5000, 3000, 8000, 10000, 50000]
CONTEST_NAME = ["Boteco Querido do Bairro", "Bar Mais Limpo da Rua", "Equipe dos Sonhos",
                "Carta de Bebidas Exóticas", "Rei da Caipirinha de Salvador", "Bar Revelação do Ano",
                "Concurso dos Bares Locais de Salvador", "Melhor Lounge da Bahia", "Lenda da Noite Baiana"]
CONTEST_PRIZE = [500, 900, 1800, 3000, 6000, 9000, 20000, 45000, 120000]
CONTEST_CRIT_TYPE = [[5, 0], [9, 2], [3, 5], [8, 0], [7, 5], [4, 5, 0], [5, 8, 2], [4, 5, 9], [4, 5, 1, 6]]
CONTEST_CRIT_TARGET = [[25, 30], [90, 150], [4, 30], [3, 400], [80, 38], [2, 40, 1000],
                       [42, 4, 600], [3, 45, 85], [4, 48, 300000, 5]]
TYPE_NAME = ["", "VIP", "Crítico", "Turista"]
OPEN_MIN, CLOSE_MIN = 600, 1560          # abre 10h, fecha 2h
SHIRTS = ["#e74c3c", "#3498db", "#2ecc71", "#f39c12", "#9b59b6",
          "#1abc9c", "#ff6b9d", "#f5f5f5", "#5d7fa3", "#e67e22"]
PANTS = ["#2c3e50", "#1a1a2e", "#5d4037", "#37474f", "#6d4c41", "#283593"]
FACES = ["😀", "😐", "😠", "😢", "🥴"]   # feliz, esperando, impaciente, triste, bêbado
TAB_ORDER = ["estoque", "equipe", "melhorias", "producao", "metas", "concursos"]
LOW_STOCK = 5                            # aviso acionável a partir daqui


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def money(v):
    neg = v < 0
    v = abs(v)
    if v >= 1000000:
        s = f"{v/1000000:.2f}".replace(".", ",") + " mi"
    elif v >= 10000:
        s = f"{v/1000:.1f}".replace(".", ",") + " mil"
    elif v == int(v):
        s = f"{int(v):,}".replace(",", ".")
    else:
        s = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("-" if neg else "") + s


def R(v):
    return "R$ " + money(v)


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def crit_label(t, target):
    if t == 0:
        return f"Vender {target} bebidas"
    if t == 1:
        return f"Ganhar R$ {money(target)} no total"
    if t == 2:
        return f"Atender {target} clientes"
    if t == 3:
        return f"Ter {target} funcionários"
    if t == 4:
        return f"Chegar ao nível {LEVEL_NAME[target]}"
    if t == 5:
        return f"Reputação {target/10:.1f}★".replace(".", ",")
    if t == 6:
        return f"Vencer {target} concursos"
    if t == 7:
        return f"Produzir {target} bebidas artesanais"
    if t == 8:
        return f"Ter {target} bebidas exóticas em estoque"
    if t == 9:
        return f"Limpeza em {target}%"
    return ""


def fresh_state():
    return {
        "money": 500, "day": 1, "clockMin": OPEN_MIN, "barLevel": 0,
        "reputation": 3.0, "cleanliness": 100, "speed": 1, "paused": False,
        "started": False, "tutorialSeen": False,
        "stock": [25, 20, 35, 14, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        "priceStep": [3] * DRINKS, "ingStock": [6, 5, 4],
        "staffCount": [0] * 6, "staffLevel": [1] * 6,
        "upgradeLevel": [0] * 5, "craftActive": -1, "craftProgress": 0,
        "totalSales": 0, "totalServed": 0, "totalLost": 0, "totalCrafted": 0,
        "totalEarned": 0, "dayRevenue": 0, "dayTips": 0, "dayServed": 0, "dayLost": 0,
        "drinkDemand": [0] * DRINKS,
        "goalState": [0] * len(GOAL_NAME), "contestState": [0] * len(CONTEST_NAME),
        "loanDue": 0, "loanDay": 0, "lastSeenMs": 0,
        "happyUntil": 0, "happyDay": 0,
        "stockInDay": [0] * DRINKS, "stockOutDay": [0] * DRINKS,
        "stockLog": [],
    }
