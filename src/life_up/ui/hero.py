"""The hero stage on the Home screen: the character, its spotlight, a glowing
platform, drifting sparks, and "+XP" numbers that float up.

The app only tells it the `stage` (1-6) and calls `celebrate()`, `sulk()` or
`pop_xp()`; the hero decides how that looks.
"""

import asyncio
import random
from pathlib import Path

import flet as ft

from life_up.ui import theme as t

# Stage artwork: assets/hero/stage_N.png. Swap any of them for your own art.
ART_DIR = Path(__file__).parent.parent / "assets" / "hero"
ART_W, ART_H = 270, 412
W, H = 340, 420  # whole stage area


def stage_art(stage: int) -> bytes | None:
    file = ART_DIR / f"stage_{stage}.png"
    return file.read_bytes() if file.exists() else None


class Hero:
    def __init__(self, stage: int = 1):
        self.stage = stage
        self._alive = True
        self._breath_in = False

        self.image = ft.Container(width=ART_W, height=ART_H)
        # This container is what moves: breathing (scale), hops (offset), sulking (opacity).
        self.figure = ft.Container(
            content=self.image,
            left=(W - ART_W) / 2,
            top=8,
            scale=1.0,
            offset=ft.Offset(0, 0),
            opacity=1.0,
            animate_scale=ft.Animation(1400, ft.AnimationCurve.EASE_IN_OUT_SINE),
            animate_offset=ft.Animation(320, ft.AnimationCurve.EASE_OUT_BACK),
            animate_opacity=400,
        )
        self.spotlight = ft.Container(
            left=(W - 360) / 2,
            top=40,
            width=360,
            height=360,
            border_radius=360,
            animate=ft.Animation(800, ft.AnimationCurve.EASE_OUT),
        )
        self.platform_glow = ft.Container(
            left=(W - 260) / 2,
            top=354,
            width=260,
            height=56,
            border_radius=200,
            animate=ft.Animation(800, ft.AnimationCurve.EASE_OUT),
        )
        self.platform_ring = ft.Container(
            left=(W - 230) / 2,
            top=362,
            width=230,
            height=40,
            border_radius=200,
            animate=ft.Animation(800, ft.AnimationCurve.EASE_OUT),
        )
        # v1.5 glow-up: a soft light beam from above, a second "magic circle" ring that pulses,
        # and HUD corner brackets so the stage reads like a game status window.
        self.beam = ft.Container(
            left=(W - 150) / 2,
            top=-10,
            width=150,
            height=380,
            border_radius=80,
            animate_opacity=ft.Animation(1400, ft.AnimationCurve.EASE_IN_OUT_SINE),
        )
        self.outer_ring = ft.Container(
            left=(W - 300) / 2,
            top=352,
            width=300,
            height=60,
            border_radius=200,
            opacity=0.5,
            scale=1.0,
            animate_opacity=ft.Animation(1400, ft.AnimationCurve.EASE_IN_OUT_SINE),
            animate_scale=ft.Animation(1400, ft.AnimationCurve.EASE_IN_OUT_SINE),
        )
        self.corners = [self._corner(left, top) for left in (True, False) for top in (True, False)]
        rnd = random.Random(3)
        self.sparks = [
            ft.Container(
                left=rnd.uniform(30, W - 30),
                top=rnd.uniform(60, H - 90),
                width=(size := rnd.choice([3, 4, 5, 6])),
                height=size,
                border_radius=size,
                opacity=0.0,
                offset=ft.Offset(0, 0),
                animate_offset=ft.Animation(2400, ft.AnimationCurve.EASE_IN_OUT_SINE),
                animate_opacity=ft.Animation(1200, ft.AnimationCurve.EASE_IN_OUT),
            )
            for _ in range(14)
        ]
        self.float_layer = ft.Stack(width=W, height=H)
        self.control = ft.Stack(
            [
                *self.corners,
                self.beam,
                self.spotlight,
                self.platform_glow,
                self.outer_ring,
                self.platform_ring,
                *self.sparks,
                self.figure,
                self.float_layer,
            ],
            width=W,
            height=H,
        )
        self._paint()

    @staticmethod
    def _corner(left: bool, top: bool) -> ft.Container:
        """One L-shaped HUD bracket in a corner of the stage."""
        side = ft.BorderSide(1.5, ft.Colors.with_opacity(0.35, "#FFFFFF"))
        none = ft.BorderSide(0, ft.Colors.TRANSPARENT)
        return ft.Container(
            width=22,
            height=22,
            left=6 if left else None,
            right=6 if not left else None,
            top=4 if top else None,
            bottom=4 if not top else None,
            border=ft.Border(
                left=side if left else none,
                right=side if not left else none,
                top=side if top else none,
                bottom=side if not top else none,
            ),
        )

    # ---------- public API ----------

    def set_stage(self, stage: int) -> None:
        if stage != self.stage:
            self.stage = stage
            self._paint()

    async def celebrate(self) -> None:
        """A little hop of joy."""
        for dy in (-0.07, 0, -0.035, 0):
            self.figure.offset = ft.Offset(0, dy)
            self._safe_update()
            await asyncio.sleep(0.28)

    async def sulk(self) -> None:
        """Shrinks and fades for a moment (level / rank down)."""
        self.figure.opacity, self.figure.scale = 0.4, 0.9
        self._safe_update()
        await asyncio.sleep(1.4)
        self.figure.opacity, self.figure.scale = 1.0, 1.0
        self._safe_update()

    async def pop_xp(self, amount: int) -> None:
        """'+25 XP' rises from the hero's chest and fades out."""
        color = t.XP_GREEN if amount >= 0 else t.LOSS_RED
        text = ft.Container(
            content=ft.Text(
                f"{amount:+d} XP",
                size=26,
                font_family="Display",
                color=color,
                style=ft.TextStyle(shadow=ft.BoxShadow(blur_radius=14, color=color)),
            ),
            left=W / 2 - 50 + random.uniform(-30, 30),
            top=H / 2 - 40,
            width=100,
            alignment=ft.Alignment.CENTER,
            offset=ft.Offset(0, 0.4),
            opacity=0.0,
            scale=0.6,
            animate_offset=ft.Animation(1100, ft.AnimationCurve.EASE_OUT_CUBIC),
            animate_opacity=ft.Animation(350),
            animate_scale=ft.Animation(350, ft.AnimationCurve.EASE_OUT_BACK),
        )
        self.float_layer.controls.append(text)
        self._safe_update()
        await asyncio.sleep(0.03)
        text.offset, text.opacity, text.scale = ft.Offset(0, -3), 1.0, 1.0
        self._safe_update()
        await asyncio.sleep(0.75)
        text.opacity = 0.0
        self._safe_update()
        await asyncio.sleep(0.5)
        self.float_layer.controls.remove(text)
        self._safe_update()

    async def idle_loop(self) -> None:
        """Runs forever: slow breathing and drifting sparks."""
        rnd = random.Random()
        while self._alive:
            self._breath_in = not self._breath_in
            self.figure.scale = 1.018 if self._breath_in else 1.0
            self.outer_ring.opacity = 0.85 if self._breath_in else 0.35  # the floor circle pulses
            self.outer_ring.scale = 1.06 if self._breath_in else 1.0
            self.beam.opacity = 1.0 if self._breath_in else 0.65
            for s in self.sparks:
                if rnd.random() < 0.5:
                    s.offset = ft.Offset(rnd.uniform(-3, 3), rnd.uniform(-9, -2))
                    s.opacity = rnd.uniform(0.3, 0.95)
                else:
                    s.offset = ft.Offset(0, 0)
                    s.opacity = 0.0
            self._safe_update()
            await asyncio.sleep(1.4)

    def stop(self) -> None:
        self._alive = False

    # ---------- drawing ----------

    def _paint(self) -> None:
        glow = t.STAGE_GLOW[self.stage]
        art = stage_art(self.stage)
        self.image.content = (
            ft.Image(src=art, width=ART_W, height=ART_H, fit=ft.BoxFit.CONTAIN)
            if art
            else ft.Icon(ft.Icons.PERSON_ROUNDED, size=200, color=glow)
        )
        self.spotlight.gradient = ft.RadialGradient(
            colors=[
                ft.Colors.with_opacity(0.45, glow),
                ft.Colors.with_opacity(0.12, glow),
                ft.Colors.with_opacity(0, glow),
            ],
            stops=[0.0, 0.45, 1.0],
        )
        self.platform_glow.gradient = ft.RadialGradient(
            colors=[ft.Colors.with_opacity(0.55, glow), ft.Colors.with_opacity(0, glow)]
        )
        self.beam.gradient = ft.LinearGradient(  # soft at the sides, brightest in the middle
            begin=ft.Alignment.CENTER_LEFT,
            end=ft.Alignment.CENTER_RIGHT,
            colors=[
                ft.Colors.with_opacity(0.0, glow),
                ft.Colors.with_opacity(0.16, glow),
                ft.Colors.with_opacity(0.0, glow),
            ],
        )
        self.outer_ring.border = ft.Border.all(1, ft.Colors.with_opacity(0.6, t.ACCENT_2))
        self.outer_ring.shadow = ft.BoxShadow(blur_radius=18, color=ft.Colors.with_opacity(0.45, t.ACCENT_2))
        self.platform_ring.border = ft.Border.all(2, ft.Colors.with_opacity(0.8, glow))
        self.platform_ring.shadow = ft.BoxShadow(blur_radius=24, color=ft.Colors.with_opacity(0.7, glow))
        for s in self.sparks:
            s.bgcolor = glow
            s.shadow = ft.BoxShadow(blur_radius=8, color=glow)
        self._safe_update()

    def _safe_update(self) -> None:
        """Only redraw when the hero is actually on screen."""
        try:
            self.control.update()
        except RuntimeError:
            pass  # not on the page yet (or the window closed): nothing to redraw
