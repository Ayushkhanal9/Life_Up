"""Look and feel: colours, fonts, glass cards, gradient text, animated bars.

Every screen builds its widgets from these helpers, so changing the style
here restyles the whole app.
"""

from pathlib import Path

import flet as ft

ASSETS_DIR = Path(__file__).parent.parent / "assets"

# ---------- fonts (bundled in assets/fonts, both free OFL licence) ----------
# Flet registers one file per family name, so each weight gets its own name.
FONTS = {
    "Body": "fonts/Barlow-Regular.ttf",
    "BodyMedium": "fonts/Barlow-Medium.ttf",
    "BodyBold": "fonts/Barlow-SemiBold.ttf",
    "Display": "fonts/Rajdhani-Bold.ttf",
    "DisplaySemi": "fonts/Rajdhani-SemiBold.ttf",
}

# ---------- colours ----------
BG = "#0A0912"
BG_2 = "#120F24"
TEXT = "#ECEAF6"
TEXT_DIM = "#9C98B8"
ACCENT = "#8B5CF6"  # violet
ACCENT_2 = "#22D3EE"  # cyan
XP_GREEN = "#4ADE80"
LOSS_RED = "#F87171"
FIRE = "#FB923C"
GOLD = "#FACC15"
CARDIO_BLUE = "#3B82F6"
LIFT_RED = "#EF4444"
PT_GREEN = "#34D399"
KIND_COLORS = {"cardio": CARDIO_BLUE, "lifting": LIFT_RED, "other": "#A78BFA"}
STAT_COLORS = {"STR": LIFT_RED, "END": CARDIO_BLUE, "INT": "#A78BFA", "DIS": "#FACC15"}
SKILL_COLORS = {  # one colour per skill title (v2.0)
    "Novice": "#9CA3AF",
    "Beginner": "#4ADE80",
    "Intermediate": "#38BDF8",
    "Advanced": "#A78BFA",
    "Expert": "#F472B6",
    "Master": "#FACC15",
    "Grandmaster": "#FB923C",
}
STAT_ICONS = {
    "STR": ft.Icons.FITNESS_CENTER_ROUNDED,
    "END": ft.Icons.DIRECTIONS_RUN_ROUNDED,
    "INT": ft.Icons.PSYCHOLOGY_ROUNDED,
    "DIS": ft.Icons.SELF_IMPROVEMENT_ROUNDED,
}
LAMP = ["#FDE68A", "#FB923C", "#F97316"]  # Focus button / sun-lamp warm gradient

GLASS_TOP = ft.Colors.with_opacity(0.09, "#FFFFFF")
GLASS_BOTTOM = ft.Colors.with_opacity(0.03, "#FFFFFF")
GLASS_BORDER = ft.Colors.with_opacity(0.12, "#FFFFFF")
TRACK = ft.Colors.with_opacity(0.08, "#FFFFFF")

RANK_COLORS = {
    "Bronze": "#D08B4A",
    "Silver": "#CBD5E1",
    "Gold": "#FACC15",
    "Platinum": "#67E8F9",
    "Diamond": "#A78BFA",
    "Mythic": "#F472B6",
}
DIFFICULTY_COLORS = {"easy": "#4ADE80", "medium": "#FACC15", "hard": "#F87171"}

# Glow colour behind the hero at each stage.
STAGE_GLOW = {1: "#7C8FC9", 2: "#60A5FA", 3: "#38BDF8", 4: "#8B5CF6", 5: "#A855F7", 6: "#E879F9"}


def theme() -> ft.Theme:
    return ft.Theme(color_scheme_seed=ACCENT, font_family="Body")


# ---------- building blocks ----------


_compact = False  # phone layout: tighter card padding


def set_compact(on: bool) -> None:
    global _compact
    _compact = on


def glass(
    content: ft.Control,
    padding: int | None = None,
    expand: bool | int = False,
    radius: int = 22,
    glow: str | None = None,
) -> ft.Container:
    """A frosted-glass card: see-through gradient, thin light border, soft shadow,
    and a blur of whatever is behind it."""
    shadows = [
        ft.BoxShadow(
            blur_radius=40,
            spread_radius=-6,
            color=ft.Colors.with_opacity(0.45, "#000000"),
            offset=ft.Offset(0, 14),
        )
    ]
    if glow:
        shadows.append(
            ft.BoxShadow(blur_radius=50, spread_radius=-10, color=ft.Colors.with_opacity(0.35, glow))
        )
    return ft.Container(
        content=content,
        padding=padding if padding is not None else (14 if _compact else 20),
        expand=expand,
        border_radius=radius,
        border=ft.Border.all(1, GLASS_BORDER),
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT, colors=[GLASS_TOP, GLASS_BOTTOM]
        ),
        blur=ft.Blur(20, 20),
        shadow=shadows,
    )


def background() -> ft.Control:
    """Dark gradient with a few soft coloured 'orbs' for the glass to blur."""

    def orb(left, top, size, color, opacity):
        return ft.Container(
            left=left,
            top=top,
            width=size,
            height=size,
            border_radius=size,
            gradient=ft.RadialGradient(
                colors=[ft.Colors.with_opacity(opacity, color), ft.Colors.with_opacity(0, color)]
            ),
        )

    return ft.Container(
        expand=True,
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT, colors=[BG_2, BG, "#07060D"]
        ),
        content=ft.Stack(
            [
                orb(-120, -160, 620, ACCENT, 0.35),
                orb(700, 380, 640, ACCENT_2, 0.16),
                orb(380, 80, 420, "#EC4899", 0.10),
            ],
            expand=True,
        ),
    )


def title(text: str, size: int = 22, color: str = TEXT) -> ft.Text:
    return ft.Text(
        text, size=size, font_family="Display", color=color, style=ft.TextStyle(letter_spacing=0.6)
    )


def label(text: str, size: int = 11, color: str = TEXT_DIM) -> ft.Text:
    """Small all-caps label, like a game HUD."""
    return ft.Text(
        text.upper(), size=size, font_family="BodyBold", color=color, style=ft.TextStyle(letter_spacing=1.6)
    )


def dim(text: str, size: int = 13) -> ft.Text:
    return ft.Text(text, size=size, color=TEXT_DIM)


def gradient_text(text: str, size: int = 28, colors: list[str] | None = None) -> ft.Control:
    """Text filled with a gradient (a ShaderMask paints the gradient through the letters)."""
    return ft.ShaderMask(
        content=ft.Text(
            text, size=size, font_family="Display", color="#FFFFFF", style=ft.TextStyle(letter_spacing=1)
        ),
        shader=ft.LinearGradient(colors=colors or [ACCENT_2, ACCENT, "#F472B6"]),
        blend_mode=ft.BlendMode.SRC_IN,
    )


def pill(text: str, color: str, size: int = 11) -> ft.Container:
    return ft.Container(
        content=ft.Text(
            text, size=size, font_family="BodyBold", color=color, style=ft.TextStyle(letter_spacing=0.6)
        ),
        bgcolor=ft.Colors.with_opacity(0.14, color),
        border=ft.Border.all(1, ft.Colors.with_opacity(0.25, color)),
        border_radius=20,
        padding=ft.Padding.symmetric(horizontal=10, vertical=3),
    )


def icon_badge(icon, color: str = ACCENT, size: int = 38) -> ft.Container:
    """An icon on a softly glowing gradient tile."""
    return ft.Container(
        content=ft.Icon(icon, color=color, size=size * 0.55),
        width=size,
        height=size,
        border_radius=size * 0.3,
        alignment=ft.Alignment.CENTER,
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
            colors=[ft.Colors.with_opacity(0.30, color), ft.Colors.with_opacity(0.08, color)],
        ),
        border=ft.Border.all(1, ft.Colors.with_opacity(0.3, color)),
        shadow=ft.BoxShadow(blur_radius=16, spread_radius=-4, color=ft.Colors.with_opacity(0.5, color)),
    )


def section_header(icon, text: str, color: str = ACCENT, trailing: ft.Control | None = None) -> ft.Row:
    return ft.Row(
        [ft.Row([icon_badge(icon, color, 32), title(text, 20)], spacing=12), trailing or ft.Container()],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
    )


# Last measured width of named bars, so an animated bar can start from where it was.
_bar_widths: dict[str, float] = {}


def bar(
    progress: float,
    height: int = 10,
    colors: list[str] | None = None,
    glow: bool = True,
    animate: bool = False,
    start: float = 0.0,
    key: str | None = None,
) -> ft.Container:
    """A rounded gradient progress bar.

    Static bars split a row by ratio. Animated bars need a width in pixels, so
    the track reports its size once laid out (`on_size_change`) and the fill
    then grows from `start` to `progress` (Flet animates the width change).
    """
    progress = max(0.0, min(1.0, progress))
    colors = colors or [ACCENT_2, ACCENT]
    shadow = ft.BoxShadow(blur_radius=12, color=ft.Colors.with_opacity(0.6, colors[-1])) if glow else None
    if not animate:
        filled = round(progress * 1000)
        parts = [ft.Container(expand=1000 - filled)]
        if filled:
            parts.insert(
                0,
                ft.Container(
                    expand=filled,
                    border_radius=height,
                    shadow=shadow,
                    gradient=ft.LinearGradient(colors=colors),
                ),
            )
        return ft.Container(
            height=height, border_radius=height, bgcolor=TRACK, content=ft.Row(parts, spacing=0)
        )

    known = _bar_widths.get(key, 0) if key else 0
    fill = ft.Container(
        left=0,
        top=0,
        bottom=0,
        width=start * known,
        border_radius=height,
        shadow=shadow,
        gradient=ft.LinearGradient(colors=colors),
        animate=ft.Animation(1000, ft.AnimationCurve.EASE_OUT_CUBIC),
    )

    def on_size(e):
        if key:
            _bar_widths[key] = e.width
        fill.width = progress * e.width
        fill.update()

    return ft.Container(
        height=height, border_radius=height, bgcolor=TRACK, content=ft.Stack([fill]), on_size_change=on_size
    )


def text_field(hint: str, **kw) -> ft.TextField:
    return ft.TextField(
        hint_text=hint,
        dense=True,
        border_radius=14,
        filled=True,
        fill_color=ft.Colors.with_opacity(0.05, "#FFFFFF"),
        border_color=GLASS_BORDER,
        focused_border_color=ACCENT,
        hint_style=ft.TextStyle(color=TEXT_DIM),
        **kw,
    )


def difficulty_dropdown(value: str = "easy", width: int = 150) -> ft.Dropdown:
    return ft.Dropdown(
        value=value,
        width=width,
        dense=True,
        border_radius=14,
        filled=True,
        fill_color=ft.Colors.with_opacity(0.05, "#FFFFFF"),
        border_color=GLASS_BORDER,
        options=[ft.DropdownOption(key=d, text=d.capitalize()) for d in ("easy", "medium", "hard")],
    )


def check(value: bool, on_change) -> ft.Checkbox:
    return ft.Checkbox(
        value=value,
        on_change=on_change,
        shape=ft.RoundedRectangleBorder(radius=7),
        fill_color={ft.ControlState.SELECTED: ACCENT, ft.ControlState.DEFAULT: ft.Colors.TRANSPARENT},
        border_side={ft.ControlState.DEFAULT: ft.BorderSide(1.5, TEXT_DIM)},
    )


def add_button(on_click) -> ft.Control:
    return ft.Container(
        content=ft.Icon(ft.Icons.ADD_ROUNDED, color="#FFFFFF", size=20),
        width=40,
        height=40,
        border_radius=12,
        alignment=ft.Alignment.CENTER,
        gradient=ft.LinearGradient(colors=[ACCENT, ACCENT_2]),
        shadow=ft.BoxShadow(blur_radius=18, spread_radius=-4, color=ft.Colors.with_opacity(0.6, ACCENT)),
        on_click=on_click,
        tooltip="Add",
    )


def row_tile(content: ft.Control, done: bool = False) -> ft.Container:
    """A list row that lights up on hover."""
    base = ft.Colors.with_opacity(0.03, "#FFFFFF")
    hover = ft.Colors.with_opacity(0.08, "#FFFFFF")
    tile = ft.Container(
        content=content,
        bgcolor=base,
        border_radius=14,
        padding=ft.Padding.symmetric(horizontal=8, vertical=2),
        animate=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
        opacity=0.6 if done else 1.0,
    )

    def on_hover(e):
        tile.bgcolor = hover if e.data in (True, "true") else base
        tile.update()

    tile.on_hover = on_hover
    return tile
