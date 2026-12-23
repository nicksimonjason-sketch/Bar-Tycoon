"""Bonecos, cadeiras, mesas e copos desenhados em SVG.

O palco de uma mesa mede 220 x 180. Quem senta à esquerda olha para a
direita; o lugar da direita é o mesmo desenho espelhado.
"""

LINE = "#2b1a14"
SKINS = ["#ffd9b3", "#f2bd8c", "#d99a6c", "#a86b45", "#7a4a2e"]
HAIRS = ["#2b1a14", "#5a3217", "#a85b1f", "#e8b84b", "#c0392b", "#6c5ce7"]
MOODS = ("calm", "happy", "celebrate", "impatient", "angry", "sad", "drunk")


def _stroke(width=2.5):
    return f'stroke="{LINE}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"'


def limb(path, color, width=11):
    """Braço ou perna: um traço grosso com contorno."""
    return (f'<path d="{path}" fill="none" stroke="{LINE}" stroke-width="{width + 4}" '
            f'stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{path}" fill="none" stroke="{color}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round"/>')


def circle(x, y, r, fill, extra=""):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" {extra}/>'


class Character:
    """Aparência de uma pessoa (sempre a mesma para o mesmo `seed`)."""

    def __init__(self, seed, shirt, pants):
        self.skin = SKINS[(seed * 7) % len(SKINS)]
        self.hair = HAIRS[(seed * 5 + 1) % len(HAIRS)]
        self.style = seed % 6
        self.glasses = seed % 7 == 3
        self.shirt = shirt
        self.pants = pants

    # ---------- cabeça ----------
    def _hair_back(self, x, y):
        s, h = self.style, self.hair
        if s == 1:      # longo
            return f'<path d="M{x-31} {y-6}Q{x-38} {y+34} {x-22} {y+32}L{x+22} {y+32}Q{x+38} {y+34} {x+31} {y-6}Z" fill="{h}" {_stroke()}/>'
        if s == 3:      # coque
            return circle(x - 8, y - 34, 12, h, _stroke())
        if s == 4:      # black power
            return circle(x - 2, y - 8, 37, h, _stroke())
        return ""

    def _hair_front(self, x, y):
        s, h = self.style, self.hair
        if s == 5:      # careca com brilho
            return f'<path d="M{x-15} {y-22}q8 -7 17 -5" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" opacity=".7"/>'
        if s == 2:      # topete
            return (f'<path d="M{x-29} {y-8}Q{x-34} {y-34} {x-8} {y-31}Q{x+2} {y-46} {x+22} {y-36}'
                    f'Q{x+14} {y-32} {x+20} {y-27}Q{x+31} {y-20} {x+29} {y-9}Q{x+8} {y-24} {x-29} {y-8}Z" fill="{h}" {_stroke()}/>')
        return (f'<path d="M{x-30} {y-4}C{x-34} {y-42} {x+34} {y-42} {x+30} {y-4}'
                f'Q{x+22} {y-22} {x+8} {y-19}Q{x-8} {y-14} {x-30} {y-4}Z" fill="{h}" {_stroke()}/>')

    def _eyes(self, x, y, mood):
        left, right = x - 9, x + 13
        if mood in ("happy", "celebrate"):          # olhos sorrindo ^ ^
            return "".join(f'<path d="M{e-6} {y+1}q6 -9 12 0" fill="none" {_stroke(3.2)}/>'
                           for e in (left, right))
        if mood == "drunk":                          # olhos em espiral
            return "".join(f'<path d="M{e} {y}a2 2 0 1 1 -2 2a4.5 4.5 0 1 1 6 -5a7 7 0 1 1 -11 3" '
                           f'fill="none" {_stroke(2)}/>' for e in (left, right))
        ry = 6 if mood == "impatient" else 8
        look = -2 if mood == "impatient" else 2      # impaciente olha de lado
        out = "".join(
            f'<ellipse cx="{e}" cy="{y}" rx="6.5" ry="{ry}" fill="#fff" {_stroke(2)}/>'
            + circle(e + look, y + (2 if mood == "sad" else 0), 3.8, LINE)
            + circle(e + look + 1.4, y - 1.6, 1.4, "#fff")
            for e in (left, right))
        return f'<g class="blink">{out}</g>'

    def _brows(self, x, y, mood):
        a, b = x - 9, x + 13
        shapes = {
            "angry": (f"M{a-7} {y-15}L{a+6} {y-9}", f"M{b+7} {y-15}L{b-6} {y-9}"),
            "sad": (f"M{a-7} {y-10}L{a+5} {y-15}", f"M{b+7} {y-10}L{b-5} {y-15}"),
            "impatient": (f"M{a-6} {y-11}L{a+6} {y-11}", f"M{b-6} {y-15}q6 -4 12 0"),
        }
        left, right = shapes.get(mood, (f"M{a-6} {y-13}q6 -4 12 0", f"M{b-6} {y-13}q6 -4 12 0"))
        return f'<path d="{left}" fill="none" {_stroke(3)}/><path d="{right}" fill="none" {_stroke(3)}/>'

    def _mouth(self, x, y, mood):
        m, t = x + 3, y + 14
        if mood == "happy":
            return f'<path d="M{m-10} {t-1}q10 13 20 0Z" fill="#8c2f39" {_stroke()}/>'
        if mood == "celebrate":
            return (f'<path d="M{m-12} {t-3}q12 24 24 0Z" fill="#8c2f39" {_stroke()}/>'
                    f'<path d="M{m-6} {t+6}q6 -5 12 0q-6 6 -12 0Z" fill="#ff7b89"/>')
        if mood == "angry":
            return (f'<path d="M{m-10} {t+7}q10 -15 20 0Z" fill="#8c2f39" {_stroke()}/>'
                    f'<path d="M{m-6} {t+2}h12" stroke="#fff" stroke-width="3"/>')
        if mood == "sad":
            return f'<path d="M{m-8} {t+6}q8 -9 16 0" fill="none" {_stroke(3)}/>'
        if mood == "impatient":
            return f'<path d="M{m-9} {t+3}l6 -2l5 3l7 -3" fill="none" {_stroke(3)}/>'
        if mood == "drunk":
            return (f'<path d="M{m-11} {t}q6 8 11 2q6 -6 11 1" fill="none" {_stroke(3)}/>'
                    f'<path d="M{m+2} {t+3}q1 10 7 8q4 -2 1 -10Z" fill="#ff7b89" {_stroke(2)}/>')
        return f'<path d="M{m-7} {t}q7 7 14 0" fill="none" {_stroke(3)}/>'

    def _extras(self, x, y, mood):
        """Sinais de humor em volta da cabeça."""
        if mood == "angry":
            return (f'<path class="pulse" d="M{x+22} {y-36}q5 4 0 9M{x+36} {y-36}q-5 4 0 9M{x+25} {y-39}q4 5 9 0'
                    f'M{x+25} {y-24}q4 -5 9 0" fill="none" stroke="#e8273b" stroke-width="3.5" stroke-linecap="round"/>')
        if mood == "impatient":
            return f'<path class="drop" d="M{x-30} {y-24}q-9 13 0 14q9 -1 0 -14Z" fill="#7fd4ff" {_stroke(2)}/>'
        if mood == "sad":
            return f'<path class="drop" d="M{x-11} {y+9}q-7 11 0 12q7 -1 0 -12Z" fill="#7fd4ff" {_stroke(1.5)}/>'
        if mood == "drunk":
            return "".join(f'<circle class="bubbles" cx="{x+a}" cy="{y+b}" r="{r}" fill="none" '
                           f'stroke="#cdeeff" stroke-width="2"/>'
                           for a, b, r in ((30, -22, 4), (38, -33, 6), (27, -42, 3)))
        if mood == "celebrate":
            return "".join(f'<rect class="confetti" x="{x+a}" y="{y+b}" width="5" height="9" rx="1" '
                           f'fill="{c}" transform="rotate({r} {x+a} {y+b})"/>'
                           for a, b, r, c in ((-42, -30, 30, "#ff4d8d"), (36, -34, -25, "#39ff6a"),
                                              (-36, -6, -40, "#4dc3ff"), (40, -8, 45, "#ffd54f")))
        return ""

    def _accessory(self, x, y, kind):
        """1 VIP (coroa), 2 crítico (monóculo), 3 turista (chapéu de palha)."""
        if kind == 1:
            return (f'<path d="M{x-17} {y-27}l-3 -20l11 9l9 -14l9 14l11 -9l-3 20Z" fill="#ffd54f" {_stroke()}/>'
                    + circle(x, y - 35, 3, "#e8273b"))
        if kind == 3:
            return (f'<ellipse cx="{x}" cy="{y-23}" rx="40" ry="9" fill="#e9c46a" {_stroke()}/>'
                    f'<path d="M{x-21} {y-25}q2 -23 21 -23q19 0 21 23Z" fill="#f4d58d" {_stroke()}/>'
                    f'<path d="M{x-20} {y-29}h40" stroke="#e76f51" stroke-width="5"/>')
        if kind == 2:
            return (circle(x + 13, y, 11, "none", 'stroke="#ffd54f" stroke-width="2.8"')
                    + f'<path d="M{x+23} {y+6}q4 14 -4 24" fill="none" stroke="#ffd54f" stroke-width="1.5"/>')
        if self.glasses:
            return (circle(x - 9, y, 10, "none", _stroke(2)) + circle(x + 13, y, 10, "none", _stroke(2))
                    + f'<path d="M{x+1} {y-2}h2" fill="none" {_stroke(2)}/>')
        return ""

    def head(self, x, y, mood, kind=0, drunk=0):
        skin = "#f59a80" if mood == "angry" else self.skin
        blush = {"happy": .55, "celebrate": .6, "drunk": .9}.get(mood, .25 + drunk * .2)
        return (f'<g class="head">{self._hair_back(x, y)}'
                + circle(x - 29, y + 3, 6, skin, _stroke())
                + circle(x, y, 30, skin, _stroke())
                + f'<ellipse cx="{x-17}" cy="{y+11}" rx="6" ry="4" fill="#ff5a6e" opacity="{blush:.2f}"/>'
                + f'<ellipse cx="{x+22}" cy="{y+11}" rx="5" ry="4" fill="#ff5a6e" opacity="{blush:.2f}"/>'
                + self._hair_front(x, y)
                + self._brows(x, y, mood) + self._eyes(x, y, mood) + self._mouth(x, y, mood)
                + self._accessory(x, y, kind) + self._extras(x, y, mood) + "</g>")

    def torso(self, x, y):
        return (f'<path d="M{x-20} {y+38}L{x-18} {y+8}Q{x-16} {y-4} {x} {y-4}Q{x+16} {y-4} {x+18} {y+8}'
                f'L{x+20} {y+38}Z" fill="{self.shirt}" {_stroke()}/>'
                f'<path d="M{x-7} {y-3}q7 9 14 0" fill="{self.skin}" {_stroke(2)}/>')

    def arm(self, sx, sy, path_to, sleeve=None):
        ex, ey, hx, hy = path_to
        return (limb(f"M{sx} {sy}Q{ex} {ey} {hx} {hy}", sleeve or self.shirt, 9)
                + circle(hx, hy, 6.5, self.skin, _stroke(2)))

    # ---------- poses ----------
    def seated_body(self):
        """Tronco, quadril e pernas dobradas sobre a cadeira."""
        leg = (limb("M50 142L78 142L80 168", self.pants, 11)
               + f'<path d="M73 170q1 -8 9 -7q11 1 11 8Z" fill="#3a2a22" {_stroke(2)}/>')
        return f'<g opacity=".85" transform="translate(-6,-3)">{leg}</g>{leg}{self.torso(48, 104)}'

    def seated_arms(self, mood):
        """Braços por cima da mesa; a pose conta o humor."""
        if mood == "celebrate":
            return (self.arm(34, 110, (10, 104, 12, 76)) + self.arm(62, 110, (92, 104, 90, 74)))
        if mood == "angry":
            return self.arm(58, 112, (68, 134, 90, 120)) + '<path class="pulse" d="M97 112l7 -5M99 120h8" stroke="#ffd54f" stroke-width="3" stroke-linecap="round"/>'
        if mood == "sad":
            return self.arm(58, 112, (60, 134, 68, 140))
        if mood == "impatient":   # mão no queixo
            return self.arm(58, 112, (86, 130, 66, 108))
        return self.arm(58, 112, (64, 134, 86, 122))

    def standing(self, x=48, walking=False, outfit=""):
        swing = ' class="leg-a"' if walking else ""
        swing_b = ' class="leg-b"' if walking else ""
        shoe = lambda px: f'<path d="M{px-7} 172q0 -8 8 -8q11 0 11 8Z" fill="#3a2a22" {_stroke(2)}/>'
        return (f'<g{swing} style="transform-origin:{x}px 138px">{limb(f"M{x-8} 138V167", self.pants)}{shoe(x-8)}</g>'
                f'<g{swing_b} style="transform-origin:{x}px 138px">{limb(f"M{x+8} 138V167", self.pants)}{shoe(x+8)}</g>'
                + self.torso(x, 104) + outfit
                + self.arm(x - 15, 112, (x - 28, 124, x - 24, 140))
                + self.arm(x + 15, 112, (x + 28, 124, x + 24, 140)))


class Furniture:
    WOOD, DARK = "#a9662f", "#6b3d1b"

    @classmethod
    def chair(cls):
        return (limb("M20 90L22 172", cls.DARK, 6) + limb("M66 148L68 172", cls.DARK, 6)
                + f'<rect x="12" y="86" width="15" height="42" rx="7" fill="{cls.WOOD}" {_stroke()}/>'
                + f'<rect x="17" y="142" width="56" height="10" rx="5" fill="{cls.WOOD}" {_stroke()}/>')

    @classmethod
    def table(cls):
        return ('<ellipse cx="110" cy="174" rx="30" ry="6" fill="#000" opacity=".3"/>'
                + limb("M110 132V170", cls.DARK, 9) + limb("M94 172H126", cls.DARK, 6)
                + f'<path d="M76 126v7q4 11 34 11t34 -11v-7Z" fill="{cls.DARK}" {_stroke()}/>'
                + f'<ellipse cx="110" cy="126" rx="34" ry="10" fill="#c9853f" {_stroke()}/>'
                + '<path d="M88 123q14 -6 34 -4" fill="none" stroke="#fff" stroke-width="2" opacity=".35"/>')


class Glass:
    """Copo de cada bebida do cardápio (mesma ordem de DRINK_NAME)."""
    # formato, cor do líquido
    KINDS = [("tall", "#bfe9ff"), ("can", "#e8273b"), ("mug", "#ffb627"), ("tumbler", "#b5e655"),
             ("shot", "#e8f6ff"), ("shot", "#b9652a"), ("tumbler", "#d98a2b"), ("tall", "#d6f5ff"),
             ("wine", "#9b1b3b"), ("can", "#2fd0c0"), ("mug", "#d9822b"), ("shot", "#c86bd8"),
             ("cocktail", "#ff5d8f")]

    @classmethod
    def draw(cls, drink, x):
        shape, color = cls.KINDS[drink]
        st = _stroke(2)
        if shape == "mug":
            return (f'<path d="M{x+7} 108h3q5 1 5 6t-8 7" fill="none" {st}/>'
                    f'<rect x="{x-8}" y="103" width="16" height="23" rx="3" fill="{color}" {st}/>'
                    + "".join(circle(x + a, 103, 5, "#fff") for a in (-5, 1, 6)))
        if shape == "wine":
            return (f'<path d="M{x} 115v10M{x-6} 126h12" fill="none" {st}/>'
                    f'<path d="M{x-8} 101h16q0 14 -8 14t-8 -14Z" fill="#fff" fill-opacity=".35" {st}/>'
                    f'<path d="M{x-7} 107h14q-2 7 -7 7t-7 -7Z" fill="{color}"/>')
        if shape == "cocktail":
            return (f'<path d="M{x} 115v10M{x-6} 126h12" fill="none" {st}/>'
                    f'<path d="M{x-11} 101h22L{x} 116Z" fill="{color}" {st}/>'
                    f'<path d="M{x+2} 108l9 -14" fill="none" {st}/>' + circle(x + 11, 101, 4, "#ffd54f", st))
        if shape == "can":
            return (f'<rect x="{x-6}" y="105" width="13" height="21" rx="3" fill="{color}" {st}/>'
                    f'<path d="M{x-4} 112h9" stroke="#fff" stroke-width="3"/>')
        top, width = {"tall": (103, 12), "tumbler": (111, 15), "shot": (115, 10)}[shape]
        return (f'<rect x="{x-width/2}" y="{top}" width="{width}" height="{126-top}" rx="2" fill="{color}" {st}/>'
                f'<path d="M{x+1} {top+3}l5 -11" fill="none" stroke="#ff4d8d" stroke-width="2.5"/>')


def svg(body, view="0 -14 220 194", cls="art"):
    return (f'<svg class="{cls}" viewBox="{view}" preserveAspectRatio="xMidYMax meet" '
            f'aria-hidden="true">{body}</svg>')


MIRROR = '<g transform="translate(220,0) scale(-1,1)">'

# ---------- equipe ----------
UNIFORM = {   # papel: (camisa, calça, detalhe)
    "bartender": ("#f5f5f5", "#263238", "apron"), "waiter": ("#263238", "#1a1a2e", "bowtie"),
    "cashier": ("#2e86de", "#263238", "badge"), "cleaner": ("#2ecc71", "#2e7d32", "broom"),
    "brewer": ("#f5f5f5", "#5d4037", "chef"), "manager": ("#6c5ce7", "#1a1a2e", "tie"),
}


def worker(role, seed, mood="happy"):
    """Funcionário em pé, com o uniforme do cargo."""
    shirt, pants, detail = UNIFORM[role]
    who = Character(seed, shirt, pants)
    outfit = front = ""
    if detail == "apron":
        outfit = f'<path d="M36 112h24l4 30h-32Z" fill="#ffb340" {_stroke(2)}/>'
    elif detail == "bowtie":
        outfit = f'<path d="M39 106l18 8v-8l-18 8Z" fill="#e8273b" {_stroke(2)}/>'
    elif detail == "tie":
        outfit = f'<path d="M48 107l5 8l-5 22l-5 -22Z" fill="#ffd54f" {_stroke(2)}/>'
    elif detail == "badge":
        outfit = f'<rect x="54" y="114" width="10" height="7" rx="2" fill="#ffd54f" {_stroke(1.5)}/>'
    elif detail == "broom":
        front = (limb("M76 92L68 162", "#a9662f", 4)
                 + f'<path d="M58 160h22l5 14h-32Z" fill="#e9c46a" {_stroke(2)}/>')
    elif detail == "chef":
        front = ('<path d="M30 46v-14q-10 -16 8 -17q10 -14 22 -1q18 0 8 18v14Z" fill="#fff" {_stroke()}/>')
    return who.standing(48, outfit=outfit) + who.head(48, 75, mood) + front
