"""Big full-screen moments: the level-up / level-down burst."""

import asyncio
import math

import flet as ft

from life_up.ui import theme as t


def _rays(color: str) -> ft.Container:
    """A spinning starburst: a sweep gradient that alternates colour and clear."""
    colors, stops = [], []
    n = 16
    for i in range(n):
        a, b = i / n, (i + 0.5) / n
        colors += [ft.Colors.with_opacity(0.0, color), ft.Colors.with_opacity(0.35, color)]
        stops += [a, b]
    colors.append(ft.Colors.with_opacity(0.0, color))
    stops.append(1.0)
    disc = ft.Container(
        width=760, height=760, border_radius=760, gradient=ft.SweepGradient(colors=colors, stops=stops)
    )
    # A dark radial fade on top melts the rays into the background, so there's no hard rim.
    fade = ft.Container(
        width=762,
        height=762,
        border_radius=762,
        gradient=ft.RadialGradient(
            colors=[ft.Colors.with_opacity(0, t.BG), ft.Colors.with_opacity(0, t.BG), t.BG],
            stops=[0.0, 0.3, 1.0],
        ),
    )
    return ft.Container(
        ft.Stack([disc, fade], width=762, height=762),
        rotate=ft.Rotate(0),
        animate_rotation=ft.Animation(4000, ft.AnimationCurve.LINEAR),
        opacity=0.0,
        animate_opacity=ft.Animation(500),
    )


async def burst(page: ft.Page, headline: str, lines: list[str], color: str, up: bool = True) -> None:
    """Show a full-screen burst, then fade it away (click to skip)."""
    rays = _rays(color)
    core = ft.Container(
        width=380,
        height=380,
        border_radius=380,
        gradient=ft.RadialGradient(
            colors=[ft.Colors.with_opacity(0.55, color), ft.Colors.with_opacity(0, color)]
        ),
    )
    words = ft.Column(
        [
            t.gradient_text(headline, 76, ["#FFFFFF", color] if up else ["#FECACA", color]),
            *[
                ft.Text(line, size=20, font_family="BodyBold", color=t.TEXT, text_align=ft.TextAlign.CENTER)
                for line in lines
            ],
            ft.Container(height=10),
            t.label("click anywhere to continue"),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        tight=True,
        spacing=6,
    )
    words_box = ft.Container(words, scale=0.3, animate_scale=ft.Animation(900, ft.AnimationCurve.ELASTIC_OUT))
    layer = ft.Container(
        left=0,
        top=0,
        right=0,
        bottom=0,
        bgcolor=ft.Colors.with_opacity(0.94, "#0A0912"),
        alignment=ft.Alignment.CENTER,
        content=ft.Stack([rays, core, words_box], alignment=ft.Alignment.CENTER),
        opacity=0.0,
        animate_opacity=ft.Animation(300),
    )
    closed = False

    def close(_e=None):
        nonlocal closed
        if closed:
            return
        closed = True
        layer.opacity = 0.0
        page.update()

    layer.on_click = close
    page.overlay.append(layer)
    page.update()
    await asyncio.sleep(0.03)
    layer.opacity = 1.0
    rays.opacity = 1.0
    rays.rotate = ft.Rotate(math.pi / 2 if up else -math.pi / 4)
    words_box.scale = 1.0
    page.update()
    for _ in range(36):  # about 3.6 s unless clicked
        if closed:
            break
        await asyncio.sleep(0.1)
    close()
    await asyncio.sleep(0.35)
    page.overlay.remove(layer)
    page.update()
