"""Desenha as capas ilustradas do site (SVG), nas cores da marca.

Uso:
    python scripts/gerar_capa.py            -> desenha todas as capas que faltam
    python scripts/gerar_capa.py --refazer  -> desenha todas de novo

São desenhos próprios: não dependem de internet nem de direito autoral de ninguém.
"""
import sys
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent / "public" / "images" / "capas"

MARINHO, TINTA, VERMELHO, VINHO = "#12418F", "#14213A", "#D0211C", "#8A1B15"
CLARO, MEDIO, NEVOA, BRANCO, LUZ = "#DCE7F2", "#7F9CBC", "#B4C8DC", "#FFFFFF", "#FFD98A"


def r(x, y, w, h, cor, raio=0, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{raio}" fill="{cor}" {extra}/>'


def c(x, y, raio, cor, extra=""):
    return f'<circle cx="{x}" cy="{y}" r="{raio}" fill="{cor}" {extra}/>'


def p(d, cor, extra=""):
    return f'<path d="{d}" fill="{cor}" {extra}/>'


def t(d, cor, largura, extra=""):
    return (f'<path d="{d}" fill="none" stroke="{cor}" stroke-width="{largura}" '
            f'stroke-linecap="round" stroke-linejoin="round" {extra}/>')


# ---------------------------------------------------------------- cenário

def casa(x, base, w, h, porta, noite):
    """Casinha colonial: parede branca, telhado de barro, janelas coloridas."""
    parede = "#C9D6E4" if noite else BRANCO
    vidro = LUZ if noite else porta
    s = r(x, base - h, w, h, parede)
    s += r(x + w * .72, base - h, w * .28, h, "#000", 0, 'opacity=".06"')
    s += p(f"M{x-10} {base-h}L{x+16} {base-h-34}H{x+w-16}L{x+w+10} {base-h}Z", VINHO if noite else VERMELHO)
    s += r(x - 10, base - h, w + 20, 6, "#6E1510")
    n = max(2, int(w // 48))
    passo = w / n
    for i in range(n):
        jx = x + passo * i + passo / 2 - 11
        s += r(jx - 3, base - h + 21, 28, 36, porta) + r(jx, base - h + 24, 22, 30, vidro)
        if i == n // 2:
            s += r(jx - 3, base - 47, 28, 47, porta)
        elif h > 100:
            s += r(jx - 3, base - 50, 28, 32, porta) + r(jx, base - 47, 22, 26, vidro)
    return s


def igreja(x, base, e, noite):
    """Igreja barroca de duas torres. x = centro, e = escala."""
    parede, pedra = ("#D5DFEA", "#5F7FA3") if noite else (BRANCO, NEVOA)
    vidro = LUZ if noite else MARINHO
    s = f'<g transform="translate({x} {base}) scale({e})">'
    s += r(-70, -170, 140, 170, parede)
    s += p("M-70 -170C-50 -172 -44 -214 0 -218C44 -214 50 -172 70 -170Z", parede)
    s += t("M-70 -170C-50 -172 -44 -214 0 -218C44 -214 50 -172 70 -170", pedra, 7)
    for lado in (-1, 1):
        tx = lado * 95 - 28
        s += r(tx, -215, 56, 215, parede) + r(tx, -215, 7, 215, pedra) + r(tx + 49, -215, 7, 215, pedra)
        s += r(tx - 5, -220, 66, 9, pedra)
        s += p(f"M{tx-2} -220C{tx+4} -262 {tx+20} -262 {tx+28} -292C{tx+36} -262 {tx+52} -262 {tx+58} -220Z", MARINHO)
        s += c(tx + 28, -294, 5, VERMELHO)
        s += p(f"M{tx+17} -160V-186A11 11 0 0 1 {tx+39} -186V-160Z", vidro)
    s += t("M0 -218V-256M-11 -243H11", MARINHO, 6)
    s += c(0, -150, 17, pedra) + c(0, -150, 11, vidro)
    s += p("M-21 0V-62A21 21 0 0 1 21 -62V0Z", pedra) + p("M-15 0V-60A15 15 0 0 1 15 -60V0Z", VERMELHO)
    s += r(-52, -112, 24, 38, vidro, 3) + r(28, -112, 24, 38, vidro, 3)
    return s + "</g>"


def cenario(noite=False, chao=None, com_igreja=True, giro=0):
    ceu = ("#0F1B33", "#2F5480") if noite else ("#8FB4D9", "#EAF2F9")
    s = (f'<defs><linearGradient id="ceu" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{ceu[0]}"/>'
         f'<stop offset="1" stop-color="{ceu[1]}"/></linearGradient></defs>')
    s += r(0, 0, 1200, 675, "url(#ceu)")
    if noite:
        for i in range(34):
            s += c((i * 173 + 40) % 1200, (i * 67 + 25) % 250, 1.5 + i % 3 * .7, "#fff", 'opacity=".75"')
        s += c(1010, 110, 44, "#F4F7FB") + c(1030, 98, 40, "#1A2F50")
    else:
        s += c(1000, 120, 52, BRANCO, 'opacity=".85"')
        for x, y in ((170, 110), (700, 80)):
            s += p(f"M{x} {y+34}a24 24 0 0 1 8 -46a38 38 0 0 1 70 -6a28 28 0 0 1 32 52Z", BRANCO, 'opacity=".8"')
    longe, meio, perto = ("#2A4A72", "#203C60", "#182E4D") if noite else ("#A9C1D9", "#7F9FBF", "#4F7196")
    # Serra com o Pico do Itacolomi (a pedra inclinada)
    s += p("M0 330L150 262L290 300L430 218L505 232L548 204L584 176L596 134L640 112L652 158L700 204L830 260L960 214L1200 300V675H0Z", longe)
    s += p("M0 400C180 330 330 380 520 350S900 330 1200 380V675H0Z", meio)
    casas = [(20, 470, 130, 92), (165, 486, 104, 76), (285, 474, 150, 104), (770, 474, 136, 100),
             (922, 486, 110, 78), (1046, 470, 140, 96)]
    cores = [MARINHO, VERMELHO, "#2F6B8F"]
    for i, (x, b, w, h) in enumerate(casas):
        s += casa(x, b, w, h, cores[(i + giro) % 3], noite)
    if com_igreja:
        s += igreja(600, 474, .95, noite)
    s += p("M0 462C240 446 420 478 640 462S1010 452 1200 466V675H0Z", perto)
    s += p("M0 560C300 536 820 536 1200 562V675H0Z", chao or ("#0F1B33" if noite else MARINHO))
    return s


def sombra(x, y, w):
    return f'<ellipse cx="{x}" cy="{y}" rx="{w}" ry="15" fill="#000" opacity=".25"/>'


# ---------------------------------------------------------------- temas

def geral():
    s = cenario(com_igreja=False)
    return s + sombra(600, 602, 190) + igreja(600, 600, 1.5, False)


def cone(x, y, e=1):
    return (f'<g transform="translate({x} {y}) scale({e})">' + p("M-34 0L-9 -108H9L34 0Z", VERMELHO)
            + p("M-25 -39L-18 -69H18L25 -39Z", BRANCO) + r(-48, -8, 96, 15, VINHO, 5) + "</g>")


def obras():
    s = cenario(com_igreja=False) + sombra(610, 612, 330)
    s += t("M700 402L520 214L352 336", LUZ, 40) + t("M700 402L520 214L352 336", "#E0A93B", 12)
    s += p("M318 318L392 344L372 440C330 452 288 432 276 400Z", TINTA)
    for x in (290, 314, 338):
        s += p(f"M{x} 428l4 34l16 -30Z", NEVOA)
    s += p("M650 400H920V520H610Z", LUZ) + r(610, 494, 310, 26, "#E0A93B")
    s += p("M690 400V276H812L842 400Z", LUZ) + p("M708 388V296H800L822 388Z", CLARO) + r(752, 296, 8, 92, "#E0A93B")
    s += r(862, 370, 20, 34, TINTA, 4)
    s += r(580, 520, 366, 84, TINTA, 42) + r(598, 536, 330, 52, "#33486A", 26)
    for x in (626, 694, 762, 830, 900):
        s += c(x, 562, 20, NEVOA) + c(x, 562, 8, TINTA)
    return s + cone(180, 616, 1.05) + cone(1050, 612, .85)


def encosta():
    s = cenario(com_igreja=False)
    s += p("M420 640C560 560 640 300 800 214C940 150 1080 170 1200 150V675H420Z", "#8C5A3C")
    s += p("M700 330C760 240 900 160 1200 150V206C980 206 820 262 730 372Z", "#4F7B4A")
    s += p("M860 330C930 380 930 470 1010 520L1060 675H1200V260Z", "#6F4229", 'opacity=".55"')
    s += p("M330 616L470 440H640L700 616Z", NEVOA)
    for i in range(4):
        y, x0, x1 = 452 + i * 42, 462 - i * 34, 646 + i * 14
        n = 4 + i
        for k in range(n):
            w = (x1 - x0) / n
            s += r(round(x0 + k * w + 3), y, round(w - 6), 36, BRANCO if (i + k) % 2 else CLARO, 4)
    return s + cone(230, 618, 1.1) + cone(790, 622, .9)


def chuva():
    s = cenario()
    s += r(0, 0, 1200, 675, MARINHO, 0, 'opacity=".42"')
    for i in range(46):
        x, y = (i * 131 + 30) % 1200, (i * 83 + 20) % 540
        s += t(f"M{x} {y}l-12 38", CLARO, 5, 'opacity=".75"')
    s += f'<ellipse cx="600" cy="622" rx="330" ry="24" fill="{MEDIO}" opacity=".6"/>'
    s += t("M600 250V556a34 34 0 0 1 -68 0", TINTA, 15)
    s += p("M330 366C330 214 460 130 600 130S870 214 870 366C840 332 780 332 735 366C700 332 640 332 600 366C560 332 500 332 465 366C420 332 360 332 330 366Z", VERMELHO)
    s += p("M600 130C540 180 470 260 465 366C500 332 560 332 600 366Z", "#CF4138")
    s += p("M600 130C740 130 870 214 870 366C840 332 780 332 735 366C730 260 660 180 600 130Z", VINHO)
    return s + t("M600 130V108", TINTA, 12)


def agua():
    s = cenario(com_igreja=False) + sombra(600, 628, 270)
    s += r(400, 262, 400, 340, BRANCO) + r(400, 262, 26, 340, NEVOA) + r(774, 262, 26, 340, NEVOA)
    s += p("M380 262C450 256 470 178 600 172S750 256 820 262Z", NEVOA) + p("M420 262C480 250 500 198 600 194S720 250 780 262Z", BRANCO)
    s += t("M600 172V120M580 138H620", MARINHO, 9)
    s += r(452, 300, 296, 86, CLARO, 8) + t("M480 328H720M520 356H680", MEDIO, 8)
    for x in (520, 680):
        s += c(x, 424, 28, NEVOA) + c(x, 424, 13, TINTA)
        s += t(f"M{x} 430C{x+4} 470 {x+4} 500 {x+4} 552", "#4FA3D9", 17) + t(f"M{x-3} 446V540", BRANCO, 4)
    s += p("M370 548H830L800 628H400Z", "#93A9C0") + p("M392 556H808L802 578H398Z", "#4FA3D9")
    return s + t("M440 566H500M640 566H740", BRANCO, 4)


def camara():
    s = cenario() + r(0, 0, 1200, 675, MARINHO, 0, 'opacity=".25"') + sombra(600, 640, 230)
    s += t("M540 318C520 250 540 220 556 202M660 318C680 250 660 220 644 202", TINTA, 9)
    s += r(530, 142, 34, 72, TINTA, 17) + r(636, 142, 34, 72, TINTA, 17)
    s += r(533, 176, 28, 6, NEVOA) + r(639, 176, 28, 6, NEVOA)
    s += p("M392 306H808L780 364H420Z", "#A8683F") + p("M432 364H768L742 640H458Z", "#7E4727")
    s += p("M660 364H768L742 640H650Z", "#000", 'opacity=".13"')
    s += c(600, 484, 68, BRANCO) + t("M568 486L592 512L634 460", VERMELHO, 17)
    return s


def documento():
    s = cenario() + r(0, 0, 1200, 675, MARINHO, 0, 'opacity=".25"') + sombra(560, 636, 210)
    s += r(400, 108, 330, 520, NEVOA, 12, 'transform="rotate(5 560 360)"')
    s += r(380, 104, 330, 524, BRANCO, 12)
    s += r(414, 140, 262, 36, MARINHO, 5) + r(414, 194, 170, 12, VERMELHO, 6)
    for i in range(9):
        s += r(414, 232 + i * 38, (262, 250, 262, 206)[i % 4], 13, "#C5D3E1", 6)
    s += t("M790 470L892 572", MARINHO, 50)
    s += c(700, 380, 122, CLARO, 'opacity=".95"') + f'<circle cx="700" cy="380" r="122" fill="none" stroke="{MARINHO}" stroke-width="34"/>'
    return s + t("M648 382L688 426L758 338", VERMELHO, 29)


def dinheiro():
    s = cenario() + r(0, 0, 1200, 675, MARINHO, 0, 'opacity=".25"') + sombra(600, 632, 330)
    for i, (x, n) in enumerate(((360, 4), (520, 7), (680, 5), (840, 10))):
        for k in range(n):
            y = 600 - k * 36
            s += p(f"M{x-66} {y-16}V{y+8}A66 20 0 0 0 {x+66} {y+8}V{y-16}Z", "#C48A22")
            s += f'<ellipse cx="{x}" cy="{y-16}" rx="66" ry="20" fill="{LUZ}"/>'
        y = 600 - (n - 1) * 36 - 16
        s += f'<ellipse cx="{x}" cy="{y}" rx="44" ry="12" fill="#E9B54A"/>'
    s += t("M330 392L500 292L660 340L842 158", VERMELHO, 17) + p("M880 118L872 192L812 134Z", VERMELHO)
    return s


def saude():
    s = cenario(com_igreja=False) + sombra(600, 626, 260)
    s += t("M520 262V220A30 30 0 0 1 550 190H650A30 30 0 0 1 680 220V262", TINTA, 26)
    s += r(350, 254, 500, 366, VERMELHO, 38) + r(350, 254, 60, 366, VINHO, 30) + r(790, 254, 60, 366, VINHO, 30)
    return s + c(600, 436, 128, BRANCO) + r(568, 350, 64, 172, VERMELHO, 9) + r(514, 404, 172, 64, VERMELHO, 9)


def transito():
    s = cenario() + r(0, 566, 1200, 109, "#2B3547")
    for x in range(20, 1200, 170):
        s += r(x, 632, 90, 9, BRANCO, 4)
    s += sombra(600, 606, 360) + r(260, 288, 680, 290, VERMELHO, 34) + r(260, 470, 680, 34, BRANCO)
    s += r(292, 324, 500, 116, "#22314A", 14) + p("M812 324H900Q916 324 920 344L934 440H812Z", CLARO)
    for x in (390, 494, 598, 702):
        s += r(x, 324, 10, 116, VERMELHO)
    for x in (302, 408, 512, 616, 716):
        s += p(f"M{x+14} 428L{x+44} 336H{x+62}L{x+32} 428Z", BRANCO, 'opacity=".18"')
    for x in (400, 790):
        s += c(x, 578, 54, TINTA) + c(x, 578, 25, NEVOA) + c(x, 578, 9, TINTA)
    return s + r(916, 520, 26, 24, LUZ, 6) + r(420, 300, 210, 12, LUZ, 6)


def seguranca():
    s = cenario() + r(0, 0, 1200, 675, MARINHO, 0, 'opacity=".25"') + sombra(600, 632, 160)
    s += p("M600 116C670 168 750 186 818 186C826 400 772 550 600 624C428 550 374 400 382 186C450 186 530 168 600 116Z", BRANCO)
    s += p("M600 156C664 198 726 214 782 218C784 390 738 520 600 584C462 520 416 390 418 218C474 214 536 198 600 156Z", MARINHO)
    s += p("M600 156C664 198 726 214 782 218C784 390 738 520 600 584Z", TINTA, 'opacity=".5"')
    return s + t("M510 372L578 446L700 292", BRANCO, 44)


def bandeirinhas(y=70):
    s = t(f"M0 {y}Q300 {y+90} 600 {y+20}T1200 {y}", TINTA, 4)
    for i in range(17):
        x = 24 + i * 72
        k = x / 600 if x < 600 else (x - 600) / 600
        yy = y + (2 * k * (1 - k) * 90 + k * k * 20 if x < 600 else (1 - k) ** 2 * 20 - 2 * k * (1 - k) * 50)
        s += p(f"M{x} {yy:.0f}h42v58l-21 -20l-21 20Z", (VERMELHO, BRANCO, MARINHO, LUZ)[i % 4])
    return s


def cultura():
    s = cenario(com_igreja=True) + bandeirinhas() + sombra(600, 630, 250)
    s += r(400, 382, 400, 220, VERMELHO) + f'<ellipse cx="600" cy="602" rx="200" ry="36" fill="{VINHO}"/>'
    s += t("M400 412L467 598L533 432L600 624L667 432L733 598L800 412", BRANCO, 10)
    s += f'<ellipse cx="600" cy="382" rx="212" ry="50" fill="{TINTA}"/><ellipse cx="600" cy="374" rx="194" ry="40" fill="#F4EEDF"/>'
    for a, b in (((330, 214), (546, 366)), ((870, 214), (654, 366))):
        s += t(f"M{a[0]} {a[1]}L{b[0]} {b[1]}", "#A8683F", 17) + c(b[0], b[1], 21, LUZ)
    return s


def natal():
    s = cenario(noite=True) + sombra(600, 636, 200)
    s += r(570, 560, 60, 72, "#6B4128")
    for y, w in ((560, 236), (440, 190), (330, 140)):
        s += p(f"M{600-w} {y}L600 {y-210}L{600+w} {y}Q600 {y+44} {600-w} {y}Z", "#2C6B4A")
        s += p(f"M600 {y-210}L{600+w} {y}Q{600+w/2} {y+22} 600 {y+22}Z", "#1F5239")
        for i in range(5):
            x = 600 - w * .75 + i * w * .375
            s += c(round(x), round(y - 6 - abs(i - 2) * -4 - 14), 11, (LUZ, VERMELHO, BRANCO)[i % 3])
    s += p("M600 62L614 100L654 102L622 126L634 164L600 142L566 164L578 126L546 102L586 100Z", LUZ)
    s += t("M0 60Q150 150 300 70M900 70Q1050 150 1200 60", NEVOA, 3)
    for i in range(6):
        for ox in (0, 900):
            k = i / 5
            s += c(round(ox + 300 * k), round(64 + 170 * k * (1 - k)), 10, (LUZ, VERMELHO, BRANCO)[i % 3])
    return s


def educacao():
    s = cenario(com_igreja=True) + sombra(600, 624, 330)
    s += p("M600 330C520 270 380 264 270 296V598C380 566 520 574 600 622C680 574 820 566 930 598V296C820 264 680 270 600 330Z", VERMELHO)
    s += p("M600 318C520 252 390 250 292 276V572C390 546 520 554 600 604Z", BRANCO)
    s += p("M600 318C680 252 810 250 908 276V572C810 546 680 554 600 604Z", CLARO)
    for i in range(4):
        y = 340 + i * 50
        s += t(f"M336 {y}C410 {y-14} 490 {y-2} 556 {y+30}", MEDIO, 9) + t(f"M864 {y}C790 {y-14} 710 {y-2} 644 {y+30}", MEDIO, 9)
    return s


def arvore(x, y, e=1):
    return (f'<g transform="translate({x} {y}) scale({e})">' + p("M-17 0L-9 -190H9L17 0Z", "#6B4128")
            + c(-62, -210, 72, "#3D7A55") + c(62, -214, 76, "#2C6246") + c(0, -276, 88, "#4B8D65") + c(-26, -300, 34, "#67A880") + "</g>")


def praca():
    s = cenario(com_igreja=True) + p("M0 675C260 590 760 580 1200 620V675Z", "#C96A4A") + t("M40 668C300 596 760 590 1180 640", BRANCO, 5, 'stroke-dasharray="34 26"')
    s += arvore(250, 590, 1.05) + arvore(965, 592, 1.2)
    s += t("M760 592V270M760 270Q760 226 716 226", TINTA, 13) + p("M684 226H748L736 258H696Z", LUZ)
    s += sombra(560, 590, 170)
    for y in (424, 456, 500):
        s += r(410, y, 300, 22, VERMELHO, 8)
    return s + t("M440 420V586M680 420V586", TINTA, 14)


def cafe():
    s = cenario(com_igreja=True) + sombra(580, 630, 280)
    s += t("M500 262C470 220 540 194 508 144M588 262C558 220 628 194 596 144M676 262C646 220 716 194 684 144", BRANCO, 15, 'opacity=".85"')
    s += t("M780 352C880 334 892 482 758 494", BRANCO, 36)
    s += p("M380 300H800C800 460 760 584 660 584H520C420 584 380 460 380 300Z", BRANCO)
    s += p("M690 300H800C800 460 760 584 660 584H610C680 520 694 420 690 300Z", CLARO)
    s += f'<ellipse cx="590" cy="302" rx="210" ry="38" fill="{NEVOA}"/><ellipse cx="590" cy="306" rx="186" ry="28" fill="#4A2A1B"/>'
    s += f'<ellipse cx="590" cy="600" rx="280" ry="30" fill="{VERMELHO}"/><ellipse cx="590" cy="592" rx="180" ry="14" fill="{VINHO}"/>'
    for x, y, a in ((250, 612, 20), (930, 616, -24), (1000, 590, 30)):
        s += f'<g transform="rotate({a} {x} {y})"><ellipse cx="{x}" cy="{y}" rx="36" ry="24" fill="#6E4028"/>' + t(f"M{x-32} {y}Q{x} {y-12} {x+32} {y}", "#3A2013", 5) + "</g>"
    return s


def acolhimento():
    s = cenario(com_igreja=False) + sombra(600, 624, 290)
    s += r(390, 340, 420, 276, BRANCO) + r(700, 340, 110, 276, CLARO)
    s += p("M330 356L600 150L870 356L838 392L600 214L362 392Z", VERMELHO)
    s += p("M600 520C520 462 484 424 484 382C484 344 512 322 542 322C568 322 588 336 600 360C612 336 632 322 658 322C688 322 716 344 716 382C716 424 680 462 600 520Z", VERMELHO)
    return s + r(424, 520, 72, 96, MARINHO, 6) + r(704, 520, 72, 60, MARINHO, 6)


def meioambiente():
    s = cenario(com_igreja=False) + sombra(600, 616, 230)
    return s + arvore(600, 612, 1.45) + arvore(200, 590, .75) + arvore(1020, 588, .8)


def esporte():
    s = cenario(com_igreja=True, chao="#2F6B4A") + sombra(600, 628, 190)
    s += c(600, 420, 200, BRANCO) + p("M600 220A200 200 0 0 1 600 620C700 560 720 300 600 220Z", CLARO)
    s += p("M600 336L678 392L648 484H552L522 392Z", TINTA)
    s += t("M600 336V262M678 392L752 366M648 484L696 548M552 484L504 548M522 392L448 366", TINTA, 11)
    for d in ("M548 228L600 262L652 228A200 200 0 0 0 548 228Z", "M790 358L752 366L746 440L794 466A200 200 0 0 0 790 358Z",
              "M410 358L448 366L454 440L406 466A200 200 0 0 1 410 358Z", "M724 576L696 548L640 566L640 616A200 200 0 0 0 724 576Z",
              "M476 576L504 548L560 566L560 616A200 200 0 0 1 476 576Z"):
        s += p(d, TINTA)
    return s


# tema -> (função que desenha, descrição da imagem, palavras que levam a esse tema)
TEMAS = {
    "natal": (natal, "Ilustração: árvore de Natal iluminada diante das casas de Ouro Preto", "natal natalin papai noel reveillon presepio"),
    "encosta": (encosta, "Ilustração: muro de contenção segurando uma encosta", "encosta contencao deslizamento morro da forca area de risco"),
    "agua": (agua, "Ilustração: chafariz de pedra com água corrente", "bica chafariz saneamento saneouro abastecimento agua esgoto"),
    "chuva": (chuva, "Ilustração: guarda-chuva vermelho sob a chuva", "chuva drenagem boca de lobo bocas de lobo alagamento temporal enchente previsao do tempo defesa civil"),
    "transito": (transito, "Ilustração: ônibus vermelho na rua", "onibus transito transporte tarifa estacionamento rodovia estrada passe livre br-356 mg-129 motorista"),
    "saude": (saude, "Ilustração: maleta de primeiros socorros", "saude vacina hospital upa ubs medico medicamento dengue cirurgia santa casa"),
    "seguranca": (seguranca, "Ilustração: escudo com sinal de confirmado", "seguranca guarda policia delegacia patrulha crime violencia bombeiro"),
    "educacao": (educacao, "Ilustração: livro aberto", "educacao escola creche professor aluno matricula ufop ifmg biblioteca"),
    "dinheiro": (dinheiro, "Ilustração: pilhas de moedas e uma seta", "orcamento recurso credito iptu imposto verba contas gasto emenda divida"),
    "cafe": (cafe, "Ilustração: xícara de café", "cafe agricultura produtor rural feira gastronomia"),
    "acolhimento": (acolhimento, "Ilustração: casa com um coração", "lar idoso assistencia social cras moradia habitacao mulher doacao contribuicao"),
    "praca": (praca, "Ilustração: praça com banco, árvores e ciclovia", "praca lazer parque ciclovia espaco multiuso"),
    "esporte": (esporte, "Ilustração: bola de futebol", "esporte futebol campeonato quadra atleta corrida"),
    "meioambiente": (meioambiente, "Ilustração: árvores na serra", "meio ambiente climatic lixo coleta seletiva animal reciclagem queimada"),
    "cultura": (cultura, "Ilustração: tambor e bandeirinhas de festa", "cultura festival carnaval ze pereira musica teatro museu patrimonio igreja show banda exposicao"),
    "obras": (obras, "Ilustração: escavadeira trabalhando", "obra pavimentacao calcamento reforma construcao asfalto ponte"),
    "camara": (camara, "Ilustração: tribuna da Câmara com microfones", "camara vereador votacao audiencia publica mesa diretora plenario"),
    "documento": (documento, "Ilustração: documento sendo conferido com uma lupa", "lei decreto edital licitacao diario oficial portaria concurso processo seletivo"),
    "geral": (geral, "Ilustração: igreja e casario de Ouro Preto", ""),
}


def desenhar(tema):
    funcao, descricao, _ = TEMAS[tema]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 675" width="1200" height="675" role="img">'
            f"<title>{descricao}</title>{funcao()}</svg>")


def gerar_todas(refazer=False):
    PASTA.mkdir(parents=True, exist_ok=True)
    for tema in TEMAS:
        arquivo = PASTA / f"{tema}.svg"
        if refazer or not arquivo.exists():
            arquivo.write_text(desenhar(tema), encoding="utf-8")
            print("desenhada:", arquivo.name)


if __name__ == "__main__":
    gerar_todas("--refazer" in sys.argv)
