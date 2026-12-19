"""
style_3b1b.py — Kit visual padrão 3Blue1Brown (portado de 3b1b/videos para Manim Community)
com paleta Bronze Editorial para vídeos de arquitetura de software.

Inclui:
- Paleta Bronze harmonizada sobre fundo Obsidian (#0B0A09)
- Primitivas inspiradas em 3b1b/videos/custom/:
  • GlowDot (ponto luminoso com camadas concêntricas)
  • FlashAround (feixe de luz percorrendo o contorno de um elemento)
  • VHighlight (halo suave multi-camada atrás de um nó ou subsistema)
  • Ícones vetoriais limpos: db_icon, queue_icon, lock_icon, clock_icon
- NarratedArchScene(MovingCameraScene) com grid sutil, zoom suave, foco/desfoque,
  pulse_path e narração sincronizada via Gemini TTS (com cache SHA-256)
"""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from manim import (
    DOWN,
    LEFT,
    ORIGIN,
    PI,
    RIGHT,
    UP,
    Arc,
    Arrow,
    Circle,
    Circumscribe,
    CurvedArrow,
    DecimalNumber,
    Dot,
    Ellipse,
    Indicate,
    LaggedStart,
    Line,
    MovingCameraScene,
    NumberPlane,
    RoundedRectangle,
    ShowPassingFlash,
    SurroundingRectangle,
    Text,
    TracedPath,
    TransformMatchingShapes,
    ValueTracker,
    VGroup,
    always_redraw,
    smooth,
)

from gemini_tts import synthesize

# === Paleta Bronze Editorial (3B1B-inspired) ===
BG_OBSIDIAN = "#0B0A09"
SURFACE_CARD = "#171412"
SURFACE_BORDER = "#3A2E25"
GRID_LINE = "#2A211B"

BRONZE_PRIMARY = "#CD7F32"   # Serviços principais / destaque de marca
BRONZE_LIGHT = "#E6A86E"     # Setas ativas / bordas iluminadas
GOLD_WARM = "#F3C677"        # Eventos, mensagens, feixes de luz
COPPER_DEEP = "#A05A2C"      # Persistência / camadas base

SAGE_SUCCESS = "#7FB685"     # Commit, sucesso, estado consistente
TERRACOTTA_ERR = "#E06D53"   # Erros, falhas, compensações de Saga
SLATE_INFO = "#7AA2C4"       # Clientes externos / Gateways

TEXT_PRIMARY = "#F5EFE6"     # Marfim quente (títulos e labels)
TEXT_MUTED = "#A69888"       # Pedra quente (subtítulos e metadados)

FONT_SANS = "Helvetica Neue"
FONT_MONO = "Menlo"


# === Primitivas 3b1b/videos portadas para Manim Community ===

def GlowDot(
    point=None,
    radius: float = 0.14,
    color: str = GOLD_WARM,
    n_layers: int = 6,
    glow_factor: float = 2.6,
) -> VGroup:
    """Ponto luminoso com anéis concêntricos de decaimento (port do GlowDot de 3b1b)."""
    layers = VGroup()
    for i in range(n_layers, 0, -1):
        frac = i / float(n_layers)
        r = radius * (1.0 + (glow_factor - 1.0) * frac)
        opacity = 0.22 * ((1.0 - frac) ** 1.4 + 0.08)
        layers.add(Circle(radius=r, stroke_width=0, fill_color=color, fill_opacity=opacity))
    core = Dot(radius=radius * 0.55, color=TEXT_PRIMARY, fill_opacity=0.95)
    ring = Dot(radius=radius * 0.85, color=color, fill_opacity=0.9)
    dot = VGroup(layers, ring, core)
    if point is not None:
        dot.move_to(point)
    return dot


def FlashAround(
    mobject,
    color: str = GOLD_WARM,
    buff: float = 0.14,
    corner_radius: float = 0.2,
    stroke_width: float = 3.8,
    time_width: float = 0.55,
    run_time: float = 1.05,
):
    """Feixe de luz que percorre o contorno de um elemento (port do FlashAround de 3b1b)."""
    outline = SurroundingRectangle(
        mobject,
        buff=buff,
        corner_radius=corner_radius,
        color=color,
        stroke_width=stroke_width,
    )
    return ShowPassingFlash(outline, time_width=time_width, run_time=run_time)


def VHighlight(
    mobject,
    color: str = BRONZE_LIGHT,
    buff: float = 0.16,
    corner_radius: float = 0.22,
    n_layers: int = 5,
    max_stroke_width: float = 16.0,
) -> VGroup:
    """Halo suave multi-camada ao redor de um nó ou subsistema (port do VHighlight de 3b1b)."""
    halo = VGroup()
    for i in range(n_layers):
        frac = (i + 1) / float(n_layers)
        width = max_stroke_width * frac
        opacity = 0.22 * (1.0 - frac * 0.72)
        halo.add(
            SurroundingRectangle(
                mobject,
                buff=buff,
                corner_radius=corner_radius,
                stroke_color=color,
                stroke_width=width,
                stroke_opacity=opacity,
                fill_opacity=0,
            )
        )
    return halo


# === Ícones Vetoriais de Arquitetura (custom/drawings.py) ===

def db_icon(color: str = SAGE_SUCCESS, scale: float = 0.34) -> VGroup:
    """Ícone vetorial limpo de banco de dados (cilindro)."""
    top = Ellipse(width=1.0, height=0.34, color=color, stroke_width=2.4, fill_color=SURFACE_CARD, fill_opacity=1)
    top.shift(UP * 0.45)
    left_line = Line(top.get_left(), top.get_left() + DOWN * 0.9, color=color, stroke_width=2.4)
    right_line = Line(top.get_right(), top.get_right() + DOWN * 0.9, color=color, stroke_width=2.4)
    mid_arc = Arc(radius=0.5, start_angle=PI, angle=PI, color=color, stroke_width=2.0).stretch(0.34, 1)
    mid_arc.move_to(DOWN * 0.02)
    bot_arc = Arc(radius=0.5, start_angle=PI, angle=PI, color=color, stroke_width=2.4).stretch(0.34, 1)
    bot_arc.move_to(DOWN * 0.45)
    return VGroup(left_line, right_line, bot_arc, mid_arc, top).scale(scale)


def queue_icon(color: str = GOLD_WARM, scale: float = 0.34) -> VGroup:
    """Ícone vetorial limpo de fila/broker (3 partições de stream)."""
    bars = VGroup(
        *[
            RoundedRectangle(
                corner_radius=0.06,
                width=0.26,
                height=0.95,
                stroke_color=color,
                stroke_width=2.2,
                fill_color=color,
                fill_opacity=0.22 if i < 2 else 0.55,
            )
            for i in range(3)
        ]
    ).arrange(RIGHT, buff=0.1)
    return bars.scale(scale)


def lock_icon(color: str = BRONZE_LIGHT, scale: float = 0.34) -> VGroup:
    """Ícone vetorial limpo de segurança Zero-Trust (cadeado)."""
    body = RoundedRectangle(
        corner_radius=0.1,
        width=0.92,
        height=0.72,
        stroke_color=color,
        stroke_width=2.4,
        fill_color=SURFACE_CARD,
        fill_opacity=1,
    ).shift(DOWN * 0.18)
    shackle = Arc(radius=0.28, start_angle=0, angle=PI, color=color, stroke_width=2.4).next_to(body, UP, buff=-0.02)
    keyhole = Dot(radius=0.07, color=color).move_to(body.get_center())
    return VGroup(shackle, body, keyhole).scale(scale)


def clock_icon(color: str = BRONZE_PRIMARY, scale: float = 0.34) -> VGroup:
    """Ícone vetorial limpo de workflow/saga (relógio)."""
    outer = Circle(radius=0.52, stroke_color=color, stroke_width=2.4, fill_color=SURFACE_CARD, fill_opacity=1)
    h_hand = Line(outer.get_center(), outer.get_center() + UP * 0.28, color=color, stroke_width=2.4)
    m_hand = Line(outer.get_center(), outer.get_center() + RIGHT * 0.22, color=GOLD_WARM, stroke_width=2.2)
    center = Dot(radius=0.05, color=TEXT_PRIMARY).move_to(outer.get_center())
    return VGroup(outer, h_hand, m_hand, center).scale(scale)


# === Componentes de Diagrama ===

def arch_node(
    title: str,
    subtitle: str = "",
    color: str = BRONZE_PRIMARY,
    badge: str = "",
    icon: VGroup | None = None,
    width: float = 3.3,
    height: float = 1.32,
) -> VGroup:
    """Card de componente arquitetural com halo sutil e ícone vetorial opcional."""
    glow = RoundedRectangle(
        corner_radius=0.22,
        width=width + 0.08,
        height=height + 0.08,
        stroke_color=color,
        stroke_width=8,
        stroke_opacity=0.14,
        fill_opacity=0,
    )
    card = RoundedRectangle(
        corner_radius=0.18,
        width=width,
        height=height,
        stroke_color=color,
        stroke_width=2.2,
        fill_color=SURFACE_CARD,
        fill_opacity=0.96,
    )
    label = Text(title, font=FONT_SANS, font_size=22, color=TEXT_PRIMARY, weight="BOLD")
    text_items = [label]
    if subtitle:
        text_items.append(Text(subtitle, font=FONT_SANS, font_size=14, color=TEXT_MUTED))
    text_group = VGroup(*text_items).arrange(DOWN, buff=0.12, aligned_edge=LEFT if icon else ORIGIN)

    if icon is not None:
        content = VGroup(icon, text_group).arrange(RIGHT, buff=0.22)
    else:
        content = text_group
    content.move_to(card.get_center())

    elements = [glow, card, content]
    if badge:
        pill_text = Text(badge, font=FONT_MONO, font_size=11, color=BG_OBSIDIAN, weight="BOLD")
        pill_bg = RoundedRectangle(
            corner_radius=0.1,
            width=pill_text.width + 0.24,
            height=pill_text.height + 0.14,
            stroke_width=0,
            fill_color=color,
            fill_opacity=0.95,
        )
        pill_text.move_to(pill_bg.get_center())
        pill = VGroup(pill_bg, pill_text).move_to(card.get_top())
        elements.append(pill)

    return VGroup(*elements)


def flow_arrow(start, end, color: str = BRONZE_LIGHT, curved: bool = False, angle: float = 0.25):
    """Seta limpa de fluxo de dados (reta ou curva)."""
    if curved:
        return CurvedArrow(start, end, angle=angle, color=color, stroke_width=2.6, tip_length=0.2)
    return Arrow(
        start,
        end,
        buff=0.16,
        color=color,
        stroke_width=2.6,
        max_tip_length_to_length_ratio=0.18,
    )


def attach_trail(dot: VGroup, color: str = GOLD_WARM, dissipating_time: float = 0.45, stroke_width: float = 3.2) -> TracedPath:
    """Rastro luminoso que se dissipa suavemente atrás de um GlowDot em movimento."""
    return TracedPath(
        dot.get_center,
        stroke_color=color,
        stroke_width=stroke_width,
        dissipating_time=dissipating_time,
    )


def live_number(
    tracker: ValueTracker,
    prefix: str = "",
    suffix: str = "",
    color: str = SAGE_SUCCESS,
    font_size: int = 18,
) -> Text:
    """Contador numérico animado sem LaTeX; mantém posição relativa ao próprio centro."""
    mob = Text(
        f"{prefix}{int(round(tracker.get_value()))}{suffix}",
        font=FONT_MONO,
        font_size=font_size,
        color=color,
        weight="BOLD",
    )
    mob._live_cfg = (tracker, prefix, suffix, color, font_size)  # type: ignore[attr-defined]
    return mob


def state_cell(key: str, value_mob, color: str = BRONZE_PRIMARY, width: float = 3.6, height: float = 0.62) -> VGroup:
    """Célula interna de um documento/registro vivo; ancora `live_number` automaticamente."""
    box = RoundedRectangle(
        corner_radius=0.1,
        width=width,
        height=height,
        stroke_color=color,
        stroke_width=1.4,
        fill_color=BG_OBSIDIAN,
        fill_opacity=0.85,
    )
    key_txt = Text(key, font=FONT_MONO, font_size=14, color=TEXT_MUTED).align_to(box, LEFT).shift(RIGHT * 0.22)
    key_txt.set_y(box.get_y())
    value_mob.align_to(box, RIGHT).shift(LEFT * 0.22)
    value_mob.set_y(box.get_y())

    if hasattr(value_mob, "_live_cfg"):
        tracker, prefix, suffix, color_v, font_size = value_mob._live_cfg

        def _sync(m, _box=box, _trk=tracker, _p=prefix, _s=suffix, _c=color_v, _fs=font_size):
            new_m = Text(
                f"{_p}{int(round(_trk.get_value()))}{_s}",
                font=FONT_MONO,
                font_size=_fs,
                color=_c,
                weight="BOLD",
            )
            new_m.align_to(_box, RIGHT).shift(LEFT * 0.22).set_y(_box.get_y())
            m.become(new_m)

        value_mob.add_updater(_sync)

    return VGroup(box, key_txt, value_mob)


def data_packet(label: str = "EVENT", color: str = GOLD_WARM) -> VGroup:
    """Pílula luminosa representando um pacote/evento trafegando pelo sistema."""
    txt = Text(label, font=FONT_MONO, font_size=12, color=BG_OBSIDIAN, weight="BOLD")
    bg = RoundedRectangle(
        corner_radius=0.12,
        width=txt.width + 0.28,
        height=txt.height + 0.16,
        stroke_color=TEXT_PRIMARY,
        stroke_width=1,
        fill_color=color,
        fill_opacity=1.0,
    )
    txt.move_to(bg.get_center())
    return VGroup(bg, txt)


class NarratedArchScene(MovingCameraScene):
    """Cena base 3B1B Bronze com câmera animada, grid sutil e Gemini TTS em cache."""

    audio_cache_dir = Path(__file__).parent / "audio_cache"
    voice: str | None = None
    show_grid = True

    def setup(self):
        super().setup()
        from manim import config as manim_config

        manim_config.disable_caching = True
        self.camera.background_color = BG_OBSIDIAN
        self._default_frame_width = self.camera.frame.width
        self._default_frame_center = self.camera.frame.get_center().copy()
        if self.show_grid:
            grid = NumberPlane(
                x_range=[-10, 10, 1],
                y_range=[-6, 6, 1],
                background_line_style={
                    "stroke_color": GRID_LINE,
                    "stroke_width": 1,
                    "stroke_opacity": 0.28,
                },
                axis_config={"stroke_opacity": 0.0},
            )
            self.add(grid)

    @contextmanager
    def voiceover(self, text: str, pad: float = 0.25):
        """Context manager que toca o áudio e permite várias animações sequenciais durante a fala."""
        wav_path, duration = synthesize(text, cache_dir=self.audio_cache_dir, voice=self.voice)
        start_t = self.renderer.time
        self.add_sound(str(wav_path))
        yield duration
        elapsed = self.renderer.time - start_t
        remaining = (duration + pad) - elapsed
        if remaining > 0.05:
            self.wait(remaining)

    def narrate(self, text: str, *animations, pad: float = 0.25, anim_time: float | None = None):
        """Sintetiza (ou reutiliza cache SHA-256) e sincroniza animações com o áudio."""
        with self.voiceover(text, pad=pad) as duration:
            if animations:
                default_time = min(duration * 0.6, 2.0)
                run_time = min(duration, anim_time if anim_time is not None else max(0.5, default_time))
                self.play(*animations, run_time=run_time, rate_func=smooth)

    def zoom_to(self, mobject, scale: float = 0.62, run_time: float = 0.85):
        self.play(
            self.camera.frame.animate.set(width=self._default_frame_width * scale).move_to(mobject),
            run_time=run_time,
            rate_func=smooth,
        )

    def zoom_reset(self, run_time: float = 0.85):
        self.play(
            self.camera.frame.animate.set(width=self._default_frame_width).move_to(self._default_frame_center),
            run_time=run_time,
            rate_func=smooth,
        )

    def pan_to(self, target, scale: float = 1.0, run_time: float = 0.9):
        """Desliza a câmera continuamente para um novo quadro sem cortes secos."""
        self.play(
            self.camera.frame.animate.set(width=self._default_frame_width * scale).move_to(target),
            run_time=run_time,
            rate_func=smooth,
        )

    def _save_orig_opacities(self, mobject):
        for sub in mobject.family_members_with_points():
            if not hasattr(sub, "_orig_opacities"):
                sub._orig_opacities = (sub.get_stroke_opacity(), sub.get_fill_opacity())  # type: ignore[attr-defined]

    def focus_on(self, active: list, all_items: list, dim_opacity: float = 0.22, run_time: float = 0.55):
        anims = []
        active_ids = {id(m) for m in active}
        for item in all_items:
            self._save_orig_opacities(item)
            if id(item) in active_ids:
                for sub in item.family_members_with_points():
                    so, fo = getattr(sub, "_orig_opacities", (1.0, 1.0))
                    anims.append(sub.animate.set_stroke(opacity=so).set_fill(opacity=fo))
            else:
                anims.append(item.animate.set_opacity(dim_opacity))
        self.play(*anims, run_time=run_time, rate_func=smooth)

    def restore_focus(self, all_items: list, run_time: float = 0.45):
        anims = []
        for item in all_items:
            self._save_orig_opacities(item)
            for sub in item.family_members_with_points():
                so, fo = getattr(sub, "_orig_opacities", (1.0, 1.0))
                anims.append(sub.animate.set_stroke(opacity=so).set_fill(opacity=fo))
        self.play(*anims, run_time=run_time, rate_func=smooth)

    def pulse_path(self, arrow, color: str = GOLD_WARM, run_time: float = 0.9):
        highlight = arrow.copy().set_color(color).set_stroke(width=5)
        self.play(ShowPassingFlash(highlight, time_width=0.45), run_time=run_time)


__all__ = [
    "BG_OBSIDIAN",
    "SURFACE_CARD",
    "SURFACE_BORDER",
    "GRID_LINE",
    "BRONZE_PRIMARY",
    "BRONZE_LIGHT",
    "GOLD_WARM",
    "COPPER_DEEP",
    "SAGE_SUCCESS",
    "TERRACOTTA_ERR",
    "SLATE_INFO",
    "TEXT_PRIMARY",
    "TEXT_MUTED",
    "FONT_SANS",
    "FONT_MONO",
    "GlowDot",
    "FlashAround",
    "VHighlight",
    "attach_trail",
    "live_number",
    "state_cell",
    "db_icon",
    "queue_icon",
    "lock_icon",
    "clock_icon",
    "arch_node",
    "flow_arrow",
    "data_packet",
    "NarratedArchScene",
    "Circumscribe",
    "DecimalNumber",
    "Indicate",
    "LaggedStart",
    "TransformMatchingShapes",
    "ValueTracker",
]
