"""Quests screen: big goals made of todo steps. Claim the quest for a big XP reward."""

import flet as ft

from life_up.ui import theme as t
from life_up.ui.tasks import task_row


def build_quests(app) -> ft.Control:
    name = t.text_field("Quest name, e.g. Learn Python basics", expand=True if app.mobile else 2)
    desc = t.text_field("Why it matters (optional)", expand=True if app.mobile else 3)
    difficulty = t.difficulty_dropdown("medium")

    def add_quest(_e=None):
        if name.value.strip():
            app.game.add_quest(name.value, desc.value or "", difficulty.value)
            app.refresh()

    name.on_submit = add_quest
    form = t.glass(
        ft.Column(
            [
                t.section_header(ft.Icons.AUTO_AWESOME_ROUNDED, "Start a new quest", t.ACCENT),
                *(
                    [ft.Row([name]), ft.Row([desc]), ft.Row([difficulty, t.add_button(add_quest)])]
                    if app.mobile
                    else [ft.Row([name, desc, difficulty, t.add_button(add_quest)])]
                ),
                t.dim("Quest XP: Easy 250, Medium 500, Hard 1,000 (plus XP for each step)."),
            ],
            spacing=12,
        )
    )

    active = [_quest_card(app, q) for q in app.game.quests("active")]
    done = app.game.quests("done")
    done_box = t.glass(
        ft.ExpansionTile(
            title=t.title(f"Completed quests ({len(done)})", 18),
            leading=t.icon_badge(ft.Icons.MILITARY_TECH_ROUNDED, t.GOLD, 32),
            collapsed_icon_color=t.TEXT_DIM,
            icon_color=t.TEXT_DIM,
            shape=ft.RoundedRectangleBorder(radius=16),
            collapsed_shape=ft.RoundedRectangleBorder(radius=16),
            controls=[
                ft.ListTile(
                    leading=ft.Icon(ft.Icons.EMOJI_EVENTS_ROUNDED, color=t.GOLD),
                    title=ft.Text(q.title, color=t.TEXT),
                    subtitle=t.dim(f"+{q.xp} XP"),
                )
                for q in done
            ],
        ),
        padding=6,
    )
    empty = t.glass(t.dim("No active quests. Start one above!"))
    cards = [form, *(active or [empty]), done_box]
    app.reveal(*cards)
    return ft.Column(cards, spacing=18, expand=True, scroll=ft.ScrollMode.AUTO)


def _quest_card(app, q) -> ft.Control:
    color = t.DIFFICULTY_COLORS[q.difficulty]
    step_field = t.text_field("Add a step", expand=True)
    step_diff = t.difficulty_dropdown(width=120)

    def add_step(_e=None):
        if step_field.value.strip():
            app.game.add_todo(step_field.value, step_diff.value, q.id)
            app.refresh()

    step_field.on_submit = add_step
    progress = q.steps_done / q.steps if q.steps else 0
    quest_bar = t.bar(progress, height=10, colors=[t.XP_GREEN, t.ACCENT_2], animate=app.entering)
    claim = ft.Container(
        content=ft.Row(
            [
                ft.Icon(ft.Icons.EMOJI_EVENTS_ROUNDED, color="#1A1405", size=18),
                ft.Text(f"CLAIM +{q.xp} XP", font_family="Display", size=17, color="#1A1405"),
            ],
            spacing=8,
            tight=True,
        ),
        padding=ft.Padding.symmetric(horizontal=18, vertical=10),
        border_radius=14,
        gradient=ft.LinearGradient(colors=["#FDE68A", t.GOLD, "#F59E0B"]),
        shadow=ft.BoxShadow(blur_radius=24, spread_radius=-4, color=ft.Colors.with_opacity(0.6, t.GOLD)),
        on_click=lambda e: app.claim_quest(q.id),
    )
    locked = ft.Container(
        content=ft.Row(
            [
                ft.Icon(ft.Icons.LOCK_ROUNDED, color=t.TEXT_DIM, size=16),
                ft.Text(f"+{q.xp} XP when all steps are done", color=t.TEXT_DIM, size=13),
            ],
            spacing=6,
            tight=True,
        ),
        padding=ft.Padding.symmetric(horizontal=14, vertical=9),
        border_radius=14,
        border=ft.Border.all(1, t.GLASS_BORDER),
    )
    return t.glass(
        ft.Column(
            [
                ft.Row(
                    [
                        t.icon_badge(ft.Icons.FLAG_ROUNDED, color, 44),
                        ft.Column(
                            [t.title(q.title, 20 if app.mobile else 22)]
                            + ([t.dim(q.description)] if q.description else [])
                            + ([t.pill(q.difficulty.upper(), color)] if app.mobile else []),
                            spacing=0,
                            expand=True,
                        ),
                        *([] if app.mobile else [t.pill(q.difficulty.upper(), color)]),
                        ft.IconButton(
                            ft.Icons.CLOSE_ROUNDED,
                            icon_color=t.TEXT_DIM,
                            tooltip="Abandon quest",
                            on_click=lambda e: app.abandon_quest(q.id),
                        ),
                    ],
                    spacing=14,
                ),
                quest_bar,
                t.label(f"{q.steps_done} of {q.steps} steps done"),
                *[task_row(app, s) for s in app.game.todos(quest_id=q.id)],
                ft.Row([step_field, step_diff, t.add_button(add_step)]),
                ft.Row(
                    [claim]
                    if q.ready
                    else [
                        ft.TextButton("Mark done anyway", on_click=lambda e: app.claim_quest(q.id)),
                        locked,
                    ],
                    alignment=ft.MainAxisAlignment.END,
                ),
            ],
            spacing=10,
        ),
        glow=t.GOLD if q.ready else None,
    )
