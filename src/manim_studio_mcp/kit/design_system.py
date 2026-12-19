"""
design_system.py — Design System Matemático (3Blue1Brown + Bronze Editorial)
para Manim Community v0.22.1.

Constrói sobre `style_3b1b.py` e `geometry_kit.py` para eliminar coordenadas chutadas,
padronizar containers paramétricos, transições entre atos e guardrails de layout.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

import numpy as np
from manim import (
    BOLD,
    CurvedArrow,
    DOWN,
    FadeIn,
    FadeOut,
    LaggedStart,
    LEFT,
    ORIGIN,
    RIGHT,
    RoundedRectangle,
    ShowPassingFlash,
    Square,
    Text,
    UP,
    VGroup,
    ValueTracker,
    always_redraw,
    smooth,
)

from geometry_kit import (
    COMP_PHI,
    INV_PHI,
    PHI,
    SAFE_PAD,
    assert_in_safe_bounds,
    assert_no_overlap,
    safe_bounds,
)
from style_3b1b import (
    BG_OBSIDIAN,
    BRONZE_LIGHT,
    BRONZE_PRIMARY,
    COPPER_DEEP,
    FONT_MONO,
    FONT_SANS,
    FlashAround,
    GOLD_WARM,
    GlowDot,
    SAGE_SUCCESS,
    SLATE_INFO,
    SURFACE_BORDER,
    SURFACE_CARD,
    TERRACOTTA_ERR,
    TEXT_MUTED,
    TEXT_PRIMARY,
    arch_node,
    attach_trail,
)

# ============================================================================
# 1. TOKENS DE TIPOGRAFIA, FORMA E ESPAÇAMENTO
# ============================================================================
TYPE_H1 = 36
TYPE_H2 = 28
TYPE_BODY = 21
TYPE_MONO = 16
TYPE_SUPER = 19
MIN_FONT_SIZE = 14

RADIUS_SM = 0.08
RADIUS_MD = 0.12
RADIUS_LG = 0.16

STROKE_THIN = 1.2
STROKE_BASE = 1.8
STROKE_FOCUS = 3.0

GUTTER = 0.60


# ============================================================================
# 2. SISTEMA DE ZONAS MATEMÁTICAS (SAFE FRAME + RAZÃO ÁUREA φ)
# ============================================================================
@dataclass(frozen=True)
class Zone:
    name: str
    xmin: float
    xmax: float
    ymin: float
    ymax: float

    @property
    def width(self) -> float:
        return self.xmax - self.xmin

    @property
    def height(self) -> float:
        return self.ymax - self.ymin

    @property
    def center(self) -> np.ndarray:
        return np.array([(self.xmin + self.xmax) / 2.0, (self.ymin + self.ymax) / 2.0, 0.0])


def get_zones() -> dict[str, Zone]:
    """Calcula dinamicamente as zonas matemáticas dentro do safe_bounds() atual."""
    xmin, xmax, ymin, ymax = safe_bounds()
    stage_top = ymax - 0.85
    stage_bot = ymin + 0.70

    mid_x = (xmin + xmax) / 2.0
    phi_x = xmin + (xmax - xmin) * COMP_PHI  # ~38.2% a partir da esquerda

    return {
        "HEADER": Zone("HEADER", xmin, xmax, stage_top + 0.10, ymax),
        "FOOTER": Zone("FOOTER", xmin, xmax, ymin, stage_bot - 0.10),
        "STAGE": Zone("STAGE", xmin, xmax, stage_bot, stage_top),
        "LEFT_HALF": Zone("LEFT_HALF", xmin, mid_x - GUTTER / 2.0, stage_bot, stage_top),
        "RIGHT_HALF": Zone("RIGHT_HALF", mid_x + GUTTER / 2.0, xmax, stage_bot, stage_top),
        "LEFT_GOLDEN": Zone("LEFT_GOLDEN", xmin, phi_x - GUTTER / 2.0, stage_bot, stage_top),
        "RIGHT_GOLDEN": Zone("RIGHT_GOLDEN", phi_x + GUTTER / 2.0, xmax, stage_bot, stage_top),
    }


def place_in_zone(
    mobject,
    zone_name: str,
    *,
    max_fill: float = 0.96,
    validate: bool = True,
    label: str | None = None,
):
    """Centraliza o mobject na zona escolhida, escala suavemente se exceder e valida safe_bounds."""
    zone = get_zones()[zone_name]
    if mobject.width > zone.width * max_fill and mobject.width > 0:
        mobject.scale((zone.width * max_fill) / mobject.width)
    if mobject.height > zone.height * max_fill and mobject.height > 0:
        mobject.scale((zone.height * max_fill) / mobject.height)
    mobject.move_to(zone.center)
    if validate:
        assert_in_safe_bounds(mobject, label or zone_name)
    return mobject


def assert_inside_zone(mobject, zone_name: str, label: str = "mobject", tol: float = 0.05) -> None:
    """Falha rápido se o mobject escapar dos limites da zona designada."""
    z = get_zones()[zone_name]
    l, r = mobject.get_left()[0], mobject.get_right()[0]
    b, t = mobject.get_bottom()[1], mobject.get_top()[1]
    if l < z.xmin - tol or r > z.xmax + tol or b < z.ymin - tol or t > z.ymax + tol:
        raise ValueError(
            f"[design_system] `{label}` saiu da zona `{zone_name}`: "
            f"x=[{l:.2f}, {r:.2f}] vs [{z.xmin:.2f}, {z.xmax:.2f}], "
            f"y=[{b:.2f}, {t:.2f}] vs [{z.ymin:.2f}, {z.ymax:.2f}]"
        )


def assert_min_font_size(mobject, min_pt: float = MIN_FONT_SIZE, label: str = "scene") -> None:
    """Verifica recursivamente se nenhum Text filho ficou abaixo do tamanho mínimo legível."""
    for sub in mobject.get_family():
        if isinstance(sub, Text) and getattr(sub, "font_size", min_pt) < min_pt - 1e-3:
            raise ValueError(
                f"[design_system] Texto `{sub.text}` em `{label}` tem font_size={sub.font_size} < {min_pt}"
            )


# ============================================================================
# 3. TIPOGRAFIA PADRONIZADA
# ============================================================================
def section_header(text: str, color: str = BRONZE_LIGHT, size: int = TYPE_H2) -> Text:
    mob = Text(text, font=FONT_SANS, font_size=size, weight=BOLD, color=color)
    return place_in_zone(mob, "HEADER", label=f"header:{text}")


def footer_super(text: str, color: str = TEXT_MUTED) -> Text:
    mob = Text(text, font=FONT_SANS, font_size=TYPE_SUPER, color=color)
    return place_in_zone(mob, "FOOTER", label=f"footer:{text}")


# ============================================================================
# 4. CONTAINERS PARAMÉTRICOS (ZERO BUGS DE LAYOUT)
# ============================================================================
class ProbBarGroup(VGroup):
    """
    Grupo de barras probabilísticas ligadas a ValueTrackers.
    Garante alinhamento horizontal e vertical (.align_to(..., LEFT).set_y(...))
    automaticamente durante animações `always_redraw`.
    """

    def __init__(
        self,
        items: Sequence[tuple[str, float, str]],
        bar_width: float = 3.5,
        bar_height: float = 0.34,
        row_buff: float = 0.52,
        show_percent: bool = True,
    ):
        super().__init__()
        self.trackers: list[ValueTracker] = []
        rows = VGroup()

        for label_text, initial_pct, col in items:
            trk = ValueTracker(float(initial_pct))
            self.trackers.append(trk)

            lbl = Text(label_text, font=FONT_SANS, font_size=TYPE_BODY, weight=BOLD, color=TEXT_PRIMARY)
            bg = RoundedRectangle(
                corner_radius=RADIUS_SM * 0.75,
                width=bar_width,
                height=bar_height,
                fill_color=SURFACE_CARD,
                fill_opacity=0.92,
                stroke_color=SURFACE_BORDER,
                stroke_width=STROKE_THIN,
            )
            lbl.next_to(bg, LEFT, buff=0.24)

            fill = always_redraw(
                lambda _bg=bg, _t=trk, _c=col, _w=bar_width, _h=bar_height: RoundedRectangle(
                    corner_radius=RADIUS_SM * 0.75,
                    width=max(0.18, _w * (max(0.0, min(100.0, _t.get_value())) / 100.0)),
                    height=_h,
                    fill_color=_c,
                    fill_opacity=0.88,
                    stroke_width=0,
                )
                .align_to(_bg, LEFT)
                .set_y(_bg.get_y())
            )

            row = VGroup(lbl, bg, fill)
            if show_percent:
                pct = always_redraw(
                    lambda _bg=bg, _t=trk, _c=col: Text(
                        f"{int(round(_t.get_value()))}%",
                        font=FONT_MONO,
                        font_size=TYPE_MONO + 2,
                        weight=BOLD,
                        color=_c,
                    )
                    .next_to(_bg, RIGHT, buff=0.22)
                    .set_y(_bg.get_y())
                )
                row.add(pct)

            rows.add(row)

        rows.arrange(DOWN, buff=row_buff, aligned_edge=RIGHT)
        self.rows = rows
        self.add(rows)


def token_strip(
    tokens: Sequence[str],
    *,
    sublabels: Sequence[str] | None = None,
    highlight_indices: Iterable[int] = (),
    buff: float = 0.22,
    box_height: float = 0.66,
) -> VGroup:
    """Fileira de tokens com IDs ou tags (Q/K/V) alinhados limpos sob cada caixa."""
    hl_set = set(highlight_indices)
    strip = VGroup()
    subs = list(sublabels) if sublabels is not None else [""] * len(tokens)

    for idx, (tok, sub) in enumerate(zip(tokens, subs)):
        col = GOLD_WARM if idx in hl_set else BRONZE_PRIMARY
        w = max(0.76, len(tok) * 0.20 + 0.42)
        box = RoundedRectangle(
            corner_radius=RADIUS_SM,
            width=w,
            height=box_height,
            fill_color=SURFACE_CARD,
            fill_opacity=0.95,
            stroke_color=col,
            stroke_width=STROKE_BASE if idx not in hl_set else STROKE_BASE + 0.4,
        )
        lbl = Text(
            tok,
            font=FONT_SANS,
            font_size=TYPE_BODY,
            weight=BOLD if idx in hl_set else "NORMAL",
            color=TEXT_PRIMARY,
        ).move_to(box)
        item = VGroup(box, lbl)
        if sub:
            st = Text(sub, font=FONT_MONO, font_size=MIN_FONT_SIZE, weight=BOLD, color=GOLD_WARM).next_to(
                box, DOWN, buff=0.14
            )
            item.add(st)
        strip.add(item)

    strip.arrange(RIGHT, buff=buff, aligned_edge=UP)
    return strip


def layer_stack(
    labels: Sequence[str],
    *,
    width: float = 3.6,
    layer_height: float = 0.50,
    buff: float = 0.20,
    with_return_arc: bool = False,
    arc_side: np.ndarray = LEFT,
    arc_color: str = GOLD_WARM,
) -> tuple[VGroup, CurvedArrow | None]:
    """
    Cria uma pilha vertical de camadas (de baixo para cima) e, opcionalmente,
    um arco de retorno posicionado *fora* da borda para jamais cruzar texto.
    """
    stack = VGroup()
    for idx, text in enumerate(labels):
        rect = RoundedRectangle(
            corner_radius=RADIUS_SM,
            width=width,
            height=layer_height,
            fill_color=SURFACE_CARD,
            fill_opacity=0.95,
            stroke_color=BRONZE_PRIMARY if idx % 2 == 0 else BRONZE_LIGHT,
            stroke_width=STROKE_BASE,
        )
        lbl = Text(text, font=FONT_SANS, font_size=18, color=TEXT_PRIMARY).move_to(rect)
        stack.add(VGroup(rect, lbl))

    stack.arrange(UP, buff=buff)

    arc: CurvedArrow | None = None
    if with_return_arc:
        is_left = np.allclose(arc_side, LEFT)
        x_offset = (width / 2.0 + 0.18) * (-1.0 if is_left else 1.0)
        start = stack.get_top() + UP * 0.06 + RIGHT * x_offset
        end = stack.get_bottom() + DOWN * 0.06 + RIGHT * x_offset
        angle = 0.72 if is_left else -0.72
        arc = CurvedArrow(start, end, angle=angle, color=arc_color, stroke_width=2.6)

    return stack, arc


def causal_matrix(
    n: int,
    *,
    total_size: float = 2.2,
    active_color: str = GOLD_WARM,
    causal: bool = True,
) -> VGroup:
    """Grade N x N normalizada em tamanho fixo para visualizar atenção causal e O(N²)."""
    cell = total_size / float(n)
    grid = VGroup()
    for row in range(n):
        for col in range(n):
            active = (col <= row) if causal else True
            sq = Square(
                side_length=cell,
                fill_color=active_color if active else SURFACE_CARD,
                fill_opacity=0.78 if active else 0.24,
                stroke_color=BRONZE_PRIMARY,
                stroke_width=max(0.6, 1.4 - n * 0.08),
            )
            sq.move_to([col * cell, -row * cell, 0.0])
            grid.add(sq)
    grid.move_to(ORIGIN)
    return grid


def tradeoff_pair(
    pro_title: str,
    pro_sub: str,
    con_title: str,
    con_sub: str,
    *,
    width: float = 4.6,
    height: float = 1.4,
) -> VGroup:
    """Par simétrico de trade-offs alinhado automaticamente no STAGE."""
    pro = arch_node(pro_title, pro_sub, color=SAGE_SUCCESS, width=width, height=height)
    con = arch_node(con_title, con_sub, color=TERRACOTTA_ERR, width=width, height=height)
    pair = VGroup(pro, con).arrange(RIGHT, buff=GUTTER)
    return place_in_zone(pair, "STAGE", label="tradeoff_pair")


def cta_banner(
    headline: str,
    cta_line: str = "Like  •  Comente o próximo tema  •  Inscreva-se",
) -> tuple[Text, VGroup]:
    """Fechamento limpo 3B1B + barra de CTA enxuta centralizados no STAGE."""
    title = Text(headline, font=FONT_SANS, font_size=TYPE_H1, weight=BOLD, color=GOLD_WARM)
    bar = RoundedRectangle(
        corner_radius=RADIUS_LG,
        width=max(7.2, len(cta_line) * 0.165 + 0.8),
        height=0.84,
        fill_color=SURFACE_CARD,
        fill_opacity=0.96,
        stroke_color=BRONZE_PRIMARY,
        stroke_width=2.0,
    )
    txt = Text(cta_line, font=FONT_SANS, font_size=TYPE_BODY + 1, weight=BOLD, color=TEXT_PRIMARY).move_to(bar)
    cta = VGroup(bar, txt)

    bundle = VGroup(title, cta).arrange(DOWN, buff=0.55)
    place_in_zone(bundle, "STAGE", label="cta_banner")
    return title, cta


# ============================================================================
# 5. GRAMÁTICA DE TRANSIÇÕES & CONEXÕES 3B1B
# ============================================================================
def connect_arc(
    src_box,
    dst_box,
    *,
    weight: float = 1.0,
    color: str = GOLD_WARM,
    above: bool = True,
) -> CurvedArrow:
    """Arco de atenção/fluxo entre dois mobjects com espessura proporcional ao peso (0..1)."""
    edge = UP if above else DOWN
    p1 = src_box.get_top() + UP * 0.05 if above else src_box.get_bottom() + DOWN * 0.05
    p2 = dst_box.get_top() + UP * 0.05 if above else dst_box.get_bottom() + DOWN * 0.05
    going_left = p2[0] < p1[0]
    angle = (0.42 if going_left else -0.42) * (1.0 if above else -1.0)
    return CurvedArrow(
        p1,
        p2,
        angle=angle,
        color=color,
        stroke_width=1.4 + 3.2 * max(0.0, min(1.0, weight)),
    )


def reveal_staggered(items: Iterable, *, shift=UP * 0.14, lag: float = 0.14) -> LaggedStart:
    return LaggedStart(*[FadeIn(m, shift=shift) for m in items], lag_ratio=lag)


def highlight_beat(scene, target, color: str = GOLD_WARM, run_time: float = 0.9) -> None:
    scene.play(FlashAround(target, color=color), run_time=run_time)


def transition_beat(
    scene,
    outgoing: Sequence,
    incoming: Sequence,
    *,
    run_time: float = 0.85,
) -> None:
    """Troca limpa de ato sem listas manuais de FadeOut/FadeIn."""
    anims = [FadeOut(m) for m in outgoing] + [FadeIn(m, shift=UP * 0.12) for m in incoming]
    scene.play(*anims, run_time=run_time, rate_func=smooth)


__all__ = [
    "TYPE_H1",
    "TYPE_H2",
    "TYPE_BODY",
    "TYPE_MONO",
    "TYPE_SUPER",
    "MIN_FONT_SIZE",
    "RADIUS_SM",
    "RADIUS_MD",
    "RADIUS_LG",
    "STROKE_THIN",
    "STROKE_BASE",
    "STROKE_FOCUS",
    "GUTTER",
    "Zone",
    "get_zones",
    "place_in_zone",
    "assert_inside_zone",
    "assert_min_font_size",
    "section_header",
    "footer_super",
    "ProbBarGroup",
    "token_strip",
    "layer_stack",
    "causal_matrix",
    "tradeoff_pair",
    "cta_banner",
    "connect_arc",
    "reveal_staggered",
    "highlight_beat",
    "transition_beat",
]
