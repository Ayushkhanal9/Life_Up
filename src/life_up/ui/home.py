"""Home screen: the hero stage on the left, your progress and today's dailies on the right."""

import flet as ft

from life_up.core import levels
from life_up.core.stats import STAT_NAMES
from life_up.core.streaks import required_dailies
from life_up.ui import theme as t
from life_up.ui.focus import open_focus
from life_up.ui.hero import H as STAGE_H
from life_up.ui.hero import W as STAGE_W


def build_home(app) -> ft.Control:
    st = app.game.status()
    hero_panel = _hero_panel(app, st)
    xp_card = _xp_card(app, st)
    focus_btn = _focus_button(app)
    stats_row = _stat_tiles(app, st)
    dailies = _dailies_card(app, st)
    quests = _quests_card(app)
    app.reveal(hero_panel, xp_card, focus_btn, stats_row, dailies, quests)

    if app.mobile:  # phone: hero on top, everything in one scrolling column
        return ft.Column(
            [hero_panel, xp_card, focus_btn, stats_row, dailies, quests, ft.Container(height=8)],
            spacing=14,
            expand=True,
            scroll=ft.ScrollMode.AUTO,
        )
    right = ft.Column(
        [xp_card, focus_btn, stats_row, dailies, quests], spacing=16, expand=True, scroll=ft.ScrollMode.AUTO
    )
    return ft.Row(
        [hero_panel, right], spacing=18, vertical_alignment=ft.CrossAxisAlignment.START, expand=True
    )


# ---------- left: the hero ----------


def _hero_panel(app, st) -> ft.Control:
    glow = t.STAGE_GLOW[st.stage]
    rank_color = t.RANK_COLORS[st.rank]

    masteries = app.game.stats.masteries()
    # Your two best mastery titles under the name, e.g. "Scholar · Slim".
    best = sorted(masteries, key=lambda m: (m.tier, m.value), reverse=True)[:2]
    titles = " · ".join(m.title for m in best)
    header = ft.Row(
        [
            ft.Column(
                [
                    t.label("Hunter"),
                    t.gradient_text(st.name.upper(), 34),
                    ft.Text(
                        titles, size=12, font_family="BodyBold", color=ft.Colors.with_opacity(0.6, t.TEXT)
                    ),
                ],
                spacing=0,
            ),
            _rank_emblem(st.rank, rank_color),
        ],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.START,
    )

    # Progress towards the next hero form.
    stage_start = levels.STAGES[st.stage - 1][1]
    if st.stage < len(levels.STAGES):
        next_name, next_level = levels.STAGES[st.stage]
        lo, hi = levels.total_xp_for_level(stage_start), levels.total_xp_for_level(next_level)
        to_next = (st.total_xp - lo) / (hi - lo)
        next_text = f"Evolves into {next_name} at Lv {next_level}"
    else:
        to_next, next_text = 1.0, "Final form reached"
    stage_bar = t.bar(to_next, height=6, colors=[glow, "#FFFFFF"], glow=False, animate=app.entering)

    footer = ft.Row(
        [
            _level_ring(st),
            ft.Column(
                [
                    t.label(f"Stage {st.stage} of 6"),
                    t.title(st.stage_name.upper(), 26, glow),
                    t.dim(next_text, 12),
                    stage_bar,
                ],
                spacing=4,
                expand=True,
            ),
        ],
        spacing=16,
    )
    return ft.Container(
        t.glass(
            ft.Column(
                [
                    header,
                    ft.Container(
                        ft.Stack([app.hero.control, *_stat_hud(masteries)], width=STAGE_W, height=STAGE_H),
                        alignment=ft.Alignment.CENTER,
                    ),
                    footer,
                ],
                spacing=4,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            ),
            padding=10 if app.mobile else 22,
            glow=glow,
        ),
        width=None if app.mobile else 400,
    )


def _stat_hud(masteries) -> list[ft.Control]:
    """The four stats floating faintly in the corners of the hero stage, like a game HUD."""
    spots = {  # stat: (left side?, top)
        "STR": (True, 34),
        "INT": (False, 34),
        "END": (True, 250),
        "DIS": (False, 250),
    }
    out = []
    for m in masteries:
        left, top = spots[m.stat]
        color = t.STAT_COLORS[m.stat]
        align = ft.CrossAxisAlignment.START if left else ft.CrossAxisAlignment.END
        out.append(
            ft.Container(
                ft.Column(
                    [
                        ft.Row(
                            [
                                ft.Icon(t.STAT_ICONS[m.stat], size=13, color=color),
                                t.label(m.stat, 10, color),
                            ],
                            spacing=4,
                            tight=True,
                        ),
                        ft.Text(f"{m.value:.1f}", size=22, font_family="Display", color=t.TEXT),
                        ft.Text(m.title, size=10, color=t.TEXT_DIM),
                        ft.Container(  # tiny bar toward the next tier
                            ft.Container(width=46 * m.progress, height=3, border_radius=3, bgcolor=color),
                            width=46,
                            height=3,
                            border_radius=3,
                            bgcolor=t.TRACK,
                            alignment=ft.Alignment.CENTER_LEFT,
                        ),
                    ],
                    spacing=1,
                    tight=True,
                    horizontal_alignment=align,
                ),
                left=12 if left else None,
                right=12 if not left else None,
                top=top,
                opacity=0.62,
                tooltip=f"{STAT_NAMES[m.stat]}: {m.title}",
            )
        )
    return out


def _rank_emblem(rank: str, color: str) -> ft.Control:
    """A glowing diamond badge with the rank's first letter."""
    diamond = ft.Container(
        width=40,
        height=40,
        border_radius=8,
        rotate=ft.Rotate(0.785),  # 45 degrees, in radians
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
            colors=[color, ft.Colors.with_opacity(0.35, color)],
        ),
        border=ft.Border.all(1.5, ft.Colors.with_opacity(0.9, "#FFFFFF")),
        shadow=ft.BoxShadow(blur_radius=22, color=ft.Colors.with_opacity(0.7, color)),
    )
    letter = ft.Text(rank[0], size=22, font_family="Display", color="#120F1F")
    return ft.Column(
        [
            ft.Stack([diamond, ft.Container(letter, width=40, height=40, alignment=ft.Alignment.CENTER)]),
            t.label(rank, 10, color),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=10,
    )


def _level_ring(st) -> ft.Control:
    size = 84
    return ft.Stack(
        [
            ft.Container(
                width=size,
                height=size,
                border_radius=size,
                shadow=ft.BoxShadow(blur_radius=24, color=ft.Colors.with_opacity(0.45, t.ACCENT)),
            ),
            ft.Container(
                ft.ProgressRing(
                    value=st.level.progress,
                    stroke_width=6,
                    color=t.ACCENT_2,
                    bgcolor=t.TRACK,
                    width=size,
                    height=size,
                    stroke_cap=ft.StrokeCap.ROUND,
                ),
                width=size,
                height=size,
            ),
            ft.Container(
                ft.Column(
                    [
                        t.label("LV", 10),
                        ft.Text(str(st.level.level), size=30, font_family="Display", color=t.TEXT),
                    ],
                    spacing=0,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    tight=True,
                ),
                width=size,
                height=size,
                alignment=ft.Alignment.CENTER,
            ),
        ],
        width=size,
        height=size,
    )


# ---------- right: progress and today ----------


def _focus_button(app) -> ft.Control:
    """The warm 'sun lamp' button that opens the full-screen Focus timer."""
    return ft.Container(
        ft.Row(
            [
                ft.Icon(ft.Icons.BOLT_ROUNDED, color="#3B1706", size=26),
                ft.Column(
                    [
                        ft.Text("Focus", size=20, font_family="Display", color="#3B1706"),
                        ft.Text("25 min session · +10 XP · +INT", size=12, color="#5A2A0C"),
                    ],
                    spacing=0,
                    expand=True,
                ),
                ft.Icon(ft.Icons.ARROW_FORWARD_ROUNDED, color="#3B1706"),
            ],
            spacing=14,
        ),
        padding=ft.Padding.symmetric(horizontal=18, vertical=14),
        border_radius=20,
        gradient=ft.LinearGradient(begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT, colors=t.LAMP),
        shadow=ft.BoxShadow(blur_radius=30, spread_radius=-8, color=ft.Colors.with_opacity(0.6, "#F97316")),
        on_click=lambda e: open_focus(app),
    )


def _xp_card(app, st) -> ft.Control:
    progress = st.level.progress
    if st.level.level > app.shown_level:
        start = 0.0  # new level: refill from empty
    elif st.level.level < app.shown_level:
        start = 1.0  # dropped a level: drain from full
    else:
        start = app.shown_progress
    xp_bar = t.bar(progress, height=14, animate=True, start=start, key="xp")
    app.shown_progress, app.shown_level = progress, st.level.level
    return t.glass(
        ft.Column(
            [
                ft.Row(
                    [
                        ft.Row(
                            [
                                t.icon_badge(ft.Icons.BOLT_ROUNDED, t.ACCENT_2, 44),
                                ft.Column(
                                    [t.label("Experience"), t.title(f"Level {st.level.level}", 26)], spacing=0
                                ),
                            ],
                            spacing=14,
                        ),
                        ft.Column(
                            [t.label("Total XP"), t.gradient_text(f"{st.total_xp:,}", 30)],
                            spacing=0,
                            horizontal_alignment=ft.CrossAxisAlignment.END,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                xp_bar,
                ft.Row(
                    [
                        t.dim(f"{st.level.xp_into_level:,} / {st.level.xp_needed:,} XP"),
                        t.dim(
                            f"{st.level.xp_needed - st.level.xp_into_level:,} XP to level {st.level.level + 1}"
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
            ],
            spacing=12,
        )
    )


def _stat_tiles(app, st) -> ft.Control:
    def tile(icon, color, caption, value, note):
        return t.glass(
            ft.Row(
                [
                    t.icon_badge(icon, color, 40),
                    ft.Column(
                        [
                            t.label(caption),
                            ft.Text(value, size=22, font_family="Display", color=t.TEXT),
                            t.dim(note, 11),
                        ],
                        spacing=0,
                        expand=True,
                    ),
                ],
                spacing=12,
            ),
            padding=14,
            expand=not app.mobile,
            radius=18,
        )

    active = len(app.game.quests())
    return (ft.Column if app.mobile else ft.Row)(
        [
            tile(
                ft.Icons.LOCAL_FIRE_DEPARTMENT_ROUNDED,
                t.FIRE,
                "Streak",
                f"{st.streak} days",
                _streak_hint(st),
            ),
            tile(
                ft.Icons.WB_SUNNY_ROUNDED,
                t.GOLD,
                "Today",
                f"{st.today_done}/{st.today_total} dailies",
                "Finish all but one",
            ),
            tile(ft.Icons.EMOJI_EVENTS_ROUNDED, t.ACCENT, "Quests", f"{active} active", "Big goals, big XP"),
        ],
        spacing=14,
    )


def _dailies_card(app, st) -> ft.Control:
    new_daily = t.text_field(
        "Add a daily habit, e.g. Read 10 pages", expand=True, on_submit=lambda e: app.add_daily(e.control)
    )
    rows = [
        t.row_tile(
            ft.Row(
                [
                    t.check(d.done, lambda e, tid=d.id: app.toggle_task(tid, e.control.value)),
                    ft.Text(d.title, size=15, font_family="BodyMedium", color=t.TEXT, expand=True),
                    t.pill(f"+{d.xp} XP", t.XP_GREEN),
                ]
            ),
            done=d.done,
        )
        for d in app.game.dailies()
    ]
    return t.glass(
        ft.Column(
            [
                t.section_header(
                    ft.Icons.REPEAT_ROUNDED,
                    "Today's dailies",
                    t.GOLD,
                    t.pill(f"{st.today_done}/{st.today_total} done", t.GOLD),
                ),
                *(rows or [t.dim("No dailies yet. Add one below to start a streak!")]),
                ft.Row([new_daily, t.add_button(lambda e: app.add_daily(new_daily))]),
            ],
            spacing=8,
        )
    )


def _quests_card(app) -> ft.Control:
    rows = []
    for q in app.game.quests()[:4]:
        quest_bar = t.bar(
            q.steps_done / q.steps if q.steps else 0,
            height=8,
            colors=[t.XP_GREEN, t.ACCENT_2],
            animate=app.entering,
        )
        rows.append(
            ft.Column(
                [
                    ft.Row(
                        [
                            ft.Text(q.title, size=15, font_family="BodyBold", color=t.TEXT),
                            t.dim(f"{q.steps_done}/{q.steps} steps"),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    quest_bar,
                ],
                spacing=6,
            )
        )
    see_all = ft.TextButton(
        "See all", icon=ft.Icons.ARROW_FORWARD_ROUNDED, on_click=lambda e: app.go("quests")
    )
    return t.glass(
        ft.Column(
            [
                t.section_header(ft.Icons.EMOJI_EVENTS_ROUNDED, "Active quests", t.ACCENT, see_all),
                *(rows or [t.dim("No quests yet. Big goals give big XP.")]),
            ],
            spacing=12,
        )
    )


def _streak_hint(st) -> str:
    if st.today_total == 0:
        return "Add dailies to start one"
    need = required_dailies(st.today_total) - st.today_done
    if need > 0:
        word = "dailies" if need > 1 else "daily"
        return f"{need} more {word} to keep it"
    return "Today counts!"
