"""Gera as versões leves dos GIFs do e-mail de boas-vindas (passos 1, 2 e 3).

Parte dos GIFs v3 (600x750) em boas-vindas/ e grava boas-vindas/oros-mobile-passoN-v4-leve.gif:
- largura 480 px (480x600);
- metade dos quadros de transição (a duração do quadro descartado soma no anterior,
  então o tempo total da animação não muda);
- paleta única de poucas cores, sem dithering (desenho chapado de interface).

No passo 3, os quadros da tela do e-mail ganham um botão "Entrar na comunidade" maior,
com a mesma cor do começo ao fim (sem escurecer no toque) e o indicador de toque
em anel sobre a seta, sem cobrir o texto.

Uso (precisa do Pillow; macOS, por causa da fonte Helvetica Neue):
    python3 -I gerador/boas-vindas-leve.py [pasta-do-repo]
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

RAIZ = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASTA = os.path.join(RAIZ, "boas-vindas")
FONTE = "/System/Library/Fonts/HelveticaNeue.ttc"  # índice 1 = Bold
LARGURA = 480
CORES = {1: 48, 2: 48, 3: 48}
TRANSICAO_MS = 120  # quadros mais curtos que isso são transição e podem ser rareados

VERDE = (37, 211, 102)
NOITE = (13, 12, 8)
BRANCO = (255, 255, 255)

# Tela do e-mail no passo 3 (quadros 0 a 4 do v3): área do botão antigo e do novo.
QUADROS_EMAIL_P3 = range(0, 5)
APAGAR = (80, 540, 520, 646)          # botão antigo + sombra, sobre fundo branco
BOTAO = (82, 546, 508, 636)           # botão novo: 426x90 (o antigo tinha 376x60)
SOMBRA = 7


def ler_quadros(caminho):
    im = Image.open(caminho)
    quadros = []
    for k in range(im.n_frames):
        im.seek(k)
        quadros.append((im.convert("RGB"), im.info.get("duration", 100)))
    return quadros


def desenhar_botao(quadro, toque):
    """Redesenha o botão maior. toque: None ou (raio, opacidade) do anel sobre a seta."""
    q = quadro.copy()
    d = ImageDraw.Draw(q)
    d.rectangle(APAGAR, fill=BRANCO)
    x0, y0, x1, y1 = BOTAO
    afundado = 3 if toque and toque[0] >= 22 else 0  # leve "afundar" no toque, mesma cor
    d.rounded_rectangle((x0 + SOMBRA, y0 + SOMBRA, x1 + SOMBRA, y1 + SOMBRA), radius=16, fill=NOITE)
    bx0, by0, bx1, by1 = x0 + afundado, y0 + afundado, x1 + afundado, y1 + afundado
    d.rounded_rectangle((bx0, by0, bx1, by1), radius=16, fill=VERDE, outline=NOITE, width=4)

    fonte = ImageFont.truetype(FONTE, 28, index=1)
    texto = "Entrar na comunidade"
    tw = d.textlength(texto, font=fonte)
    seta_w = 26
    total = tw + 14 + seta_w
    cx = (bx0 + bx1) / 2
    cy = (by0 + by1) / 2
    tx = cx - total / 2
    d.text((tx, cy), texto, font=fonte, fill=NOITE, anchor="lm")
    # seta
    sx = tx + tw + 14
    d.line((sx, cy, sx + seta_w, cy), fill=NOITE, width=5)
    d.line((sx + seta_w - 12, cy - 12, sx + seta_w, cy), fill=NOITE, width=5)
    d.line((sx + seta_w - 12, cy + 12, sx + seta_w, cy), fill=NOITE, width=5)

    if toque:
        raio, alfa = toque
        camada = Image.new("RGBA", q.size, (0, 0, 0, 0))
        dc = ImageDraw.Draw(camada)
        px, py = sx + seta_w / 2, cy
        dc.ellipse((px - raio, py - raio, px + raio, py + raio), outline=(13, 12, 8, alfa), width=4)
        q = Image.alpha_composite(q.convert("RGBA"), camada).convert("RGB")
    return q


def ajustar_passo3(quadros):
    toques = [None, (18, 255), (22, 255), (25, 255), (27, 255)]
    out = []
    for k, (q, dur) in enumerate(quadros):
        if k in QUADROS_EMAIL_P3:
            q = desenhar_botao(q, toques[k - QUADROS_EMAIL_P3.start])
        out.append((q, dur))
    return out


def rarear(quadros):
    """Descarta um a cada dois quadros de transição seguidos; a duração vai para o anterior."""
    out = []
    pular = False
    for q, dur in quadros:
        if dur < TRANSICAO_MS and out and out[-1][1] < 2 * TRANSICAO_MS and pular:
            q0, d0 = out[-1]
            out[-1] = (q0, d0 + dur)
            pular = False
            continue
        out.append((q, dur))
        pular = dur < TRANSICAO_MS
    return out


def paleta_unica(quadros, cores):
    """Paleta comum a todos os quadros, a partir de um mosaico deles."""
    w, h = quadros[0][0].size
    mosaico = Image.new("RGB", (w, h * len(quadros)))
    for k, (q, _) in enumerate(quadros):
        mosaico.paste(q, (0, h * k))
    return mosaico.quantize(colors=cores, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)


def gerar(n):
    quadros = ler_quadros(os.path.join(PASTA, f"oros-mobile-passo{n}-v3.gif"))
    if n == 3:
        quadros = ajustar_passo3(quadros)
    quadros = rarear(quadros)
    altura = round(quadros[0][0].height * LARGURA / quadros[0][0].width)
    quadros = [(q.resize((LARGURA, altura), Image.LANCZOS), d) for q, d in quadros]
    pal = paleta_unica(quadros, CORES[n])
    finais = [q.quantize(palette=pal, dither=Image.Dither.NONE) for q, _ in quadros]
    saida = os.path.join(PASTA, f"oros-mobile-passo{n}-v4-leve.gif")
    finais[0].save(saida, save_all=True, append_images=finais[1:], duration=[d for _, d in quadros],
                   loop=0, optimize=True, disposal=1)
    print(f"{os.path.relpath(saida, RAIZ)}: {len(finais)} quadros, {os.path.getsize(saida) // 1024} KB")


if __name__ == "__main__":
    for n in (1, 2, 3):
        gerar(n)
