"""
geometry_kit.py — Primitivas matemáticas exatas, âncoras na razão áurea (φ) e
asserções geométricas pré-render para Manim Community v0.22.1.

Evita que o agente "chute" coordenadas arbitrárias ou gere sobreposições/cortes:
- Safe Frame (16:9): margem de 0.6u nas bordas de 14.22 x 8.0
- Âncoras φ (~38.2% e ~61.8%) para composição equilibrada estilo 3Blue1Brown
- Construtores paramétricos: n-ágonos, retângulo áureo, espiral logarítmica, sólidos platônicos
- Asserções rápidas pré-render: `assert_in_safe_bounds`, `assert_no_overlap`, `assert_euler`
"""

from __future__ import annotations

import math
from typing import Iterable

import numpy as np
from manim import (
    DOWN,
    LEFT,
    PI,
    RIGHT,
    TAU,
    UP,
    NumberLine,
    ParametricFunction,
    Polygon,
    Rectangle,
    Text,
    VGroup,
    config,
)

from style_3b1b import BRONZE_LIGHT, BRONZE_PRIMARY, FONT_MONO, GOLD_WARM, TEXT_MUTED

PHI = (1.0 + math.sqrt(5.0)) / 2.0
INV_PHI = 1.0 / PHI          # ~0.6180
COMP_PHI = 1.0 - INV_PHI     # ~0.3820

SAFE_PAD = 0.6


def safe_bounds() -> tuple[float, float, float, float]:
    """Retorna (x_min, x_max, y_min, y_max) dentro da margem de segurança."""
    hw = config.frame_width / 2.0 - SAFE_PAD
    hh = config.frame_height / 2.0 - SAFE_PAD
    return (-hw, hw, -hh, hh)


def phi_anchor(x_ratio: float = COMP_PHI, y_ratio: float = INV_PHI) -> np.ndarray:
    """Retorna coordenada 3D ancorada em frações do safe frame (padrão 38.2% x, 61.8% y)."""
    xmin, xmax, ymin, ymax = safe_bounds()
    x = xmin + (xmax - xmin) * x_ratio
    y = ymin + (ymax - ymin) * y_ratio
    return np.array([x, y, 0.0])


def assert_in_safe_bounds(mobject, label: str = "mobject") -> None:
    """Falha rápido se algum ponto do mobject sair da área segura da câmera."""
    xmin, xmax, ymin, ymax = safe_bounds()
    left = mobject.get_left()[0]
    right = mobject.get_right()[0]
    bottom = mobject.get_bottom()[1]
    top = mobject.get_top()[1]
    if left < xmin or right > xmax or bottom < ymin or top > ymax:
        raise ValueError(
            f"[geometry_kit] `{label}` fora dos limites seguros "
            f"x=[{left:.2f}, {right:.2f}] vs [{xmin:.2f}, {xmax:.2f}], "
            f"y=[{bottom:.2f}, {top:.2f}] vs [{ymin:.2f}, {ymax:.2f}]"
        )


def assert_no_overlap(*named_mobjects: tuple[str, object], min_gap: float = 0.05) -> None:
    """Falha rápido se dois mobjects tiverem caixas envolventes sobrepostas."""
    boxes = []
    for name, mob in named_mobjects:
        boxes.append(
            (
                name,
                mob.get_left()[0],
                mob.get_right()[0],
                mob.get_bottom()[1],
                mob.get_top()[1],
            )
        )
    for i in range(len(boxes)):
        n1, l1, r1, b1, t1 = boxes[i]
        for j in range(i + 1, len(boxes)):
            n2, l2, r2, b2, t2 = boxes[j]
            x_overlap = min(r1, r2) - max(l1, l2)
            y_overlap = min(t1, t2) - max(b1, b2)
            if x_overlap > -min_gap and y_overlap > -min_gap:
                raise ValueError(
                    f"[geometry_kit] Sobreposição/gap insuficiente entre `{n1}` e `{n2}` "
                    f"(x_overlap={x_overlap:.2f}, y_overlap={y_overlap:.2f})"
                )


def regular_ngon(n: int, radius: float = 1.5, color: str = BRONZE_LIGHT, stroke_width: float = 2.4) -> Polygon:
    """Polígono regular exato via raízes da unidade: r * (cos(k*tau/n), sin(k*tau/n), 0)."""
    if n < 3:
        raise ValueError("n must be >= 3")
    verts = [np.array([radius * math.cos(k * TAU / n), radius * math.sin(k * TAU / n), 0.0]) for k in range(n)]
    return Polygon(*verts, color=color, stroke_width=stroke_width)


def golden_rectangle(height: float = 2.5, color: str = GOLD_WARM, stroke_width: float = 2.2) -> Rectangle:
    """Retângulo áureo exato (largura = altura * φ)."""
    return Rectangle(width=height * PHI, height=height, color=color, stroke_width=stroke_width)


def log_spiral(
    a: float = 0.12,
    b: float | None = None,
    turns: float = 2.5,
    color: str = BRONZE_LIGHT,
    stroke_width: float = 2.6,
) -> ParametricFunction:
    """Espiral logarítmica áurea parametrizada (padrão b = ln(φ)/(π/2))."""
    growth = b if b is not None else math.log(PHI) / (PI / 2.0)
    return ParametricFunction(
        lambda t: np.array([a * math.exp(growth * t) * math.cos(t), a * math.exp(growth * t) * math.sin(t), 0.0]),
        t_range=[0.0, turns * TAU, 0.05],
        color=color,
        stroke_width=stroke_width,
    )


def platonic_mesh(name: str) -> tuple[list[np.ndarray], list[list[int]]]:
    """Retorna (vértices normalizados, faces) exatos para os 5 sólidos platônicos e valida V - E + F = 2."""
    key = name.strip().lower()
    if key == "tetrahedron":
        verts = [
            np.array([1.0, 1.0, 1.0]),
            np.array([1.0, -1.0, -1.0]),
            np.array([-1.0, 1.0, -1.0]),
            np.array([-1.0, -1.0, 1.0]),
        ]
        faces = [[0, 1, 2], [0, 3, 1], [0, 2, 3], [1, 3, 2]]
    elif key == "cube":
        verts = [np.array([sx, sy, sz]) for sx in (-1.0, 1.0) for sy in (-1.0, 1.0) for sz in (-1.0, 1.0)]
        faces = [
            [0, 1, 3, 2],
            [4, 6, 7, 5],
            [0, 2, 6, 4],
            [1, 5, 7, 3],
            [0, 4, 5, 1],
            [2, 3, 7, 6],
        ]
    elif key == "octahedron":
        verts = [
            np.array([1.0, 0.0, 0.0]),
            np.array([-1.0, 0.0, 0.0]),
            np.array([0.0, 1.0, 0.0]),
            np.array([0.0, -1.0, 0.0]),
            np.array([0.0, 0.0, 1.0]),
            np.array([0.0, 0.0, -1.0]),
        ]
        faces = [
            [0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4],
            [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5],
        ]
    elif key == "icosahedron":
        verts = []
        for s1 in (-1.0, 1.0):
            for s2 in (-1.0, 1.0):
                verts.append(np.array([0.0, s1, s2 * PHI]))
                verts.append(np.array([s1, s2 * PHI, 0.0]))
                verts.append(np.array([s2 * PHI, 0.0, s1]))
        # Faces com aresta mínima igual a 2.0
        faces = _triangulate_by_min_edge(verts, target_len=2.0)
    else:
        raise ValueError(f"Unsupported platonic solid: {name} (use tetrahedron | cube | octahedron | icosahedron)")

    norm_verts = [v / np.linalg.norm(v) for v in verts]
    assert_euler(norm_verts, faces)
    return norm_verts, faces


def _triangulate_by_min_edge(verts: list[np.ndarray], target_len: float, tol: float = 1e-4) -> list[list[int]]:
    n = len(verts)
    adj = [[False] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            if abs(float(np.linalg.norm(verts[i] - verts[j])) - target_len) < tol:
                adj[i][j] = adj[j][i] = True
    faces = []
    for i in range(n):
        for j in range(i + 1, n):
            if not adj[i][j]:
                continue
            for k in range(j + 1, n):
                if adj[i][k] and adj[j][k]:
                    faces.append([i, j, k])
    return faces


def assert_euler(verts: Iterable[np.ndarray], faces: list[list[int]]) -> None:
    """Verifica a fórmula de Euler V - E + F = 2 em malhas fechadas."""
    v_count = len(list(verts))
    edges: set[tuple[int, int]] = set()
    for face in faces:
        m = len(face)
        for idx in range(m):
            a, b = face[idx], face[(idx + 1) % m]
            edges.add((min(a, b), max(a, b)))
    e_count = len(edges)
    f_count = len(faces)
    if v_count - e_count + f_count != 2:
        raise AssertionError(f"Euler invariant violated: V={v_count}, E={e_count}, F={f_count}")


def timeline_track(
    t_max: float = 4.0,
    length: float = 9.5,
    labels: list[str] | None = None,
    color: str = BRONZE_PRIMARY,
) -> VGroup:
    """Linha do tempo limpa (estilo 3B1B) para visualizar concorrência e eventos ordenados."""
    line = NumberLine(
        x_range=[0, t_max, 1],
        length=length,
        color=color,
        include_numbers=False,
        include_tip=True,
        tip_width=0.18,
        tip_height=0.18,
    )
    tick_labels = VGroup()
    names = labels or [f"t{i}" for i in range(int(t_max) + 1)]
    for idx, name in enumerate(names):
        if idx > t_max:
            break
        lbl = Text(name, font=FONT_MONO, font_size=13, color=TEXT_MUTED).next_to(line.n2p(idx), DOWN, buff=0.18)
        tick_labels.add(lbl)
    return VGroup(line, tick_labels)
