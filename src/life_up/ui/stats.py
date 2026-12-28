"""Hero screen (was "Stats"): the character's stat sheet and mastery (v1.3),
then totals, a 14-day XP chart and the XP log (all straight from the ledgers)."""

from pathlib import Path

import flet as ft

from life_up.core import stats as stat_rules
from life_up.ui import theme as t
from life_up.ui.skill_tree import build_skills
from life_up.ui.skills import skills_link


def build_stats(app) -> ft.Control:
    if app.ui_state.get("hero_page") == "skills":
        return build_skills(app)
    skills = skills_link(app)
    sheet = _stat_sheet(app)
    st = app.game.status()
    counts = app.game.counts()
    # Phone: two tiles per row, sized to the screen.
    width = (app.page.width - 24 - 12) / 2 if app.mobile and app.page.width else 230
    tiles = ft.Row(
        [
            _tile(width, ft.Icons.BOLT_ROUNDED, "Total XP", f"{st.total_xp:,}", t.ACCENT_2),
            _tile(width, ft.Icons.TRENDING_UP_ROUNDED, "Level", str(st.level.level), t.ACCENT),
            _tile(width, ft.Icons.MILITARY_TECH_ROUNDED, "Rank", st.rank, t.RANK_COLORS[st.rank]),
            _tile(
                width,
                ft.Icons.LOCAL_FIRE_DEPARTMENT_ROUNDED,
                "Best streak",
                f"{max(app.game.longest_streak(), st.streak)} days",
                t.FIRE,
            ),
            _tile(width, ft.Icons.TASK_ALT_ROUNDED, "Todos done", str(counts["todos_done"]), t.XP_GREEN),
            _tile(width, ft.Icons.EMOJI_EVENTS_ROUNDED, "Quests done", str(counts["quests_done"]), t.GOLD),
        ],
        wrap=True,
        spacing=12 if app.mobile else 14,
        run_spacing=12 if app.mobile else 14,
    )

    n_days = 7 if app.mobile else 14
    days = app.game.daily_xp(n_days)
    peak = max([max(g, lost) for _, g, lost in days] + [1])
    bar_pairs = [_bar_pair(d, gained, lost, peak) for d, gained, lost in days]
    chart = t.glass(
        ft.Column(
            [
                t.section_header(
                    ft.Icons.INSIGHTS_ROUNDED,
                    f"XP, last {n_days} days",
                    t.ACCENT_2,
                    None
                    if app.mobile
                    else ft.Row([t.pill("gained", t.XP_GREEN), t.pill("lost", t.LOSS_RED)]),
                ),
                ft.Container(
                    ft.Row(
                        [p for p, _ in bar_pairs],
                        alignment=ft.MainAxisAlignment.SPACE_AROUND,
                        vertical_alignment=ft.CrossAxisAlignment.END,
                    ),
                    height=210,
                ),
            ],
            spacing=14,
        )
    )

    def grow_bars():  # bars rise from the floor
        for _, bars in bar_pairs:
            for b, height in bars:
                b.height = height

    app.after_render(grow_bars)

    log = t.glass(
        ft.Column(
            [t.section_header(ft.Icons.HISTORY_ROUNDED, "Recent XP", t.ACCENT)]
            + [
                t.row_tile(
                    ft.Row(
                        [
                            t.dim(e.for_date.strftime("%b %d"), 12),
                            ft.Text(e.note or e.source, expand=True, color=t.TEXT, font_family="BodyMedium"),
                            ft.Text(
                                f"{e.amount:+d}",
                                size=16,
                                font_family="Display",
                                color=t.XP_GREEN if e.amount > 0 else t.LOSS_RED,
                            ),
                        ]
                    )
                )
                for e in app.game.recent_events()
            ],
            spacing=6,
        )
    )

    def export(_e):
        folder = Path.home() / "Documents" / "Life Up exports"
        app.game.export_csv(folder)
        app.toast(f"Exported CSV files to {folder}", t.XP_GREEN, ft.Icons.DOWNLOAD_DONE_ROUNDED)

    export_btn = ft.OutlinedButton(
        "Export data to CSV (for Tableau / Power BI)",
        icon=ft.Icons.DOWNLOAD_ROUNDED,
        on_click=export,
        visible=not app.mobile,  # CSV export is for the laptop (Tableau / Power BI)
    )
    app.reveal(skills, sheet, tiles, chart, log)
    return ft.Column(
        [skills, sheet, tiles, chart, log, export_btn], spacing=18, expand=True, scroll=ft.ScrollMode.AUTO
    )


# ---------- stat sheet and mastery (v1.3) ----------


def _stat_sheet(app) -> ft.Control:
    masteries = app.game.stats.masteries()
    focus_done = app.game.stats.focus_count()
    cards = [_stat_card(app, m) for m in masteries]
    if app.mobile:
        grid = ft.Column(cards, spacing=12)
    else:
        grid = ft.Column(
            [ft.Row(cards[i : i + 2], spacing=14) for i in range(0, len(cards), 2)],
            spacing=14,
        )
    return ft.Column(
        [
            ft.Row(
                [
                    t.section_header(ft.Icons.SHIELD_ROUNDED, "Stats", t.ACCENT_2),
                    t.pill(f"{focus_done} focus sessions", t.FIRE),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
            t.dim("Everyone starts at 10, an average human. Train to grow; skip a week and it slips.", 12),
            grid,
        ],
        spacing=12,
    )


def _stat_card(app, m: stat_rules.Mastery) -> ft.Control:
    color = t.STAT_COLORS[m.stat]
    tiers = stat_rules.TIERS[m.stat]

    def badge(i: int, need: int, name: str) -> ft.Control:
        unlocked = i <= m.tier
        return ft.Container(
            ft.Icon(
                ft.Icons.WORKSPACE_PREMIUM_ROUNDED if unlocked else ft.Icons.LOCK_ROUNDED,
                size=14,
                color=color if unlocked else t.TEXT_DIM,
            ),
            width=26,
            height=26,
            border_radius=26,
            alignment=ft.Alignment.CENTER,
            bgcolor=ft.Colors.with_opacity(0.18, color) if unlocked else t.TRACK,
            tooltip=f"{name} ({need})",
        )

    next_text = f"Next: {m.next_title} at {m.next_at:g}" if m.next_title else "Max mastery!"
    return t.glass(
        ft.Column(
            [
                ft.Row(
                    [
                        t.icon_badge(t.STAT_ICONS[m.stat], color, 44),
                        ft.Column(
                            [
                                t.label(f"{m.stat} · {stat_rules.STAT_NAMES[m.stat]}"),
                                ft.Text(m.title, size=20, font_family="Display", color=t.TEXT),
                            ],
                            spacing=0,
                            expand=True,
                        ),
                        ft.Text(f"{m.value:.1f}", size=30, font_family="Display", color=color),
                    ],
                    spacing=12,
                ),
                t.bar(m.progress, height=8, colors=[color, "#FFFFFF"], glow=False),
                ft.Row(
                    [t.dim(next_text, 12), t.dim(f"from {stat_rules.STAT_SOURCES[m.stat]}", 11)],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    wrap=True,
                ),
                ft.Row([badge(i, need, name) for i, (need, name) in enumerate(tiers)], spacing=6),
            ],
            spacing=10,
        ),
        expand=not app.mobile,
        glow=color if m.tier >= 2 else None,
    )


def _tile(width: float, icon, caption: str, value: str, color: str) -> ft.Control:
    return ft.Container(
        t.glass(
            ft.Row(
                [
                    t.icon_badge(icon, color, 42),
                    ft.Column(
                        [t.label(caption), ft.Text(value, size=24, font_family="Display", color=color)],
                        spacing=0,
                    ),
                ],
                spacing=12,
            ),
            padding=12 if width < 230 else 14,
            radius=18,
        ),
        width=width,
    )


def _bar_pair(day, gained: int, lost: int, peak: int):
    max_h = 160

    def one(value, colors, tip):
        b = ft.Container(
            width=11,
            height=2,
            border_radius=ft.BorderRadius.only(top_left=6, top_right=6),
            gradient=ft.LinearGradient(
                begin=ft.Alignment.BOTTOM_CENTER, end=ft.Alignment.TOP_CENTER, colors=colors
            ),
            tooltip=tip,
            animate_size=ft.Animation(800, ft.AnimationCurve.EASE_OUT_CUBIC),
        )
        return b, max(2, value / peak * max_h)

    g = one(gained, ["#16A34A", t.XP_GREEN], f"+{gained} XP")
    lo = one(lost, ["#B91C1C", t.LOSS_RED], f"-{lost} XP")
    col = ft.Column(
        [
            ft.Row([g[0], lo[0]], spacing=3, vertical_alignment=ft.CrossAxisAlignment.END),
            t.dim(day.strftime("%d"), 11),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=6,
        alignment=ft.MainAxisAlignment.END,
    )
    return col, [g, lo]
