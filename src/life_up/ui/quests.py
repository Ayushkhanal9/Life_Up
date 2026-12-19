"""Quests screen: big goals made of todo steps. Claim the quest for a big XP reward.

Progressive disclosure (v1.8): each quest is a slim card (name, progress, reward).
Tap it to open its steps. New quests and new steps come from quiet "ghost" rows,
and rarely used actions (abandon, finish early) sit behind a ⋯ menu.
"""

import flet as ft

from life_up.core import rewards
from life_up.ui import theme as t
from life_up.ui.tasks import ghost_adder, task_row


def build_quests(app) -> ft.Control:
    active = app.game.quests("active")
    done = app.game.quests("done")

    def add_quest(text: str, diff: str) -> None:
        app.game.add_quest(text, "", diff)
        app.ui_state["ghost_quest"] = False
        app.refresh()

    ready = sum(q.ready for q in active)
    summary = f"{len(active)} active" + (f" · {ready} ready to claim" if ready else "")
    header = ft.Row(
        [
            ft.Row(
                [t.icon_badge(ft.Icons.AUTO_AWESOME_ROUNDED, t.ACCENT, 32), t.title("Quests", 20)],
                spacing=12,
            ),
            t.label(summary.upper(), 10),
        ],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
    )
    cards = [_quest_card(app, q) for q in active]
    new_quest = ghost_adder(
        app,
        "quest",
        "Start a new quest",
        add_quest,
        with_difficulty=True,
        xp_for=rewards.quest_xp,
        default="medium",
    )
    controls = [header, *cards, new_quest]
    if done:
        controls.append(_completed(app, done))
    app.reveal(*cards)
    return ft.Column(controls, spacing=12, expand=True, scroll=ft.ScrollMode.AUTO)


def _quest_card(app, q) -> ft.Control:
    color = t.DIFFICULTY_COLORS[q.difficulty]
    opened: set = app.ui_state.setdefault("quests_open", set())
    is_open = q.id in opened

    def toggle(_e=None):
        opened.symmetric_difference_update({q.id})
        app.refresh()

    progress = q.steps_done / q.steps if q.steps else 0
    steps_text = f"{q.steps_done}/{q.steps} steps" if q.steps else "No steps yet"
    top = ft.Container(
        ft.Column(
            [
                ft.Row(
                    [
                        t.icon_badge(ft.Icons.FLAG_ROUNDED, color, 34),
                        ft.Column(
                            [
                                ft.Text(
                                    q.title,
                                    size=16,
                                    font_family="BodyBold",
                                    color=t.TEXT,
                                    max_lines=2,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                ),
                                ft.Row(
                                    [
                                        ft.Container(width=7, height=7, border_radius=4, bgcolor=color),
                                        t.label(f"{q.difficulty.upper()} · {steps_text.upper()}", 10),
                                    ],
                                    spacing=6,
                                ),
                            ],
                            spacing=3,
                            expand=True,
                        ),
                        ft.Text(f"+{q.xp:,}", size=14, font_family="BodyBold", color=t.GOLD),
                        ft.Icon(
                            ft.Icons.EXPAND_LESS_ROUNDED if is_open else ft.Icons.EXPAND_MORE_ROUNDED,
                            color=t.TEXT_DIM,
                            size=20,
                        ),
                    ],
                    spacing=12,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                t.bar(progress, height=5, colors=[t.XP_GREEN, t.ACCENT_2], glow=False),
            ],
            spacing=10,
        ),
        on_click=toggle,
    )
    parts = [top]
    if is_open:
        if q.description:
            parts.append(t.dim(q.description, 12))
        parts += [task_row(app, s, show_quest=False) for s in app.game.todos(quest_id=q.id)]

        def add_step(text: str, diff: str) -> None:
            app.game.add_todo(text, diff, q.id)
            app.refresh()

        parts.append(ghost_adder(app, f"step_{q.id}", "Add a step", add_step, with_difficulty=True))
        parts.append(
            ft.Row(
                [_menu(app, q), _claim(app, q) if q.ready else ft.Container()],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            )
        )
    elif q.ready:  # the reward moment shows even when the card is closed
        parts.append(ft.Row([_claim(app, q)], alignment=ft.MainAxisAlignment.END))
    return t.glass(ft.Column(parts, spacing=10), padding=14, radius=18, glow=t.GOLD if q.ready else None)


def _claim(app, q) -> ft.Control:
    return ft.Container(
        content=ft.Row(
            [
                ft.Icon(ft.Icons.EMOJI_EVENTS_ROUNDED, color="#1A1405", size=16),
                ft.Text(f"CLAIM +{q.xp:,} XP", font_family="Display", size=15, color="#1A1405"),
            ],
            spacing=6,
            tight=True,
        ),
        padding=ft.Padding.symmetric(horizontal=14, vertical=8),
        border_radius=12,
        gradient=ft.LinearGradient(colors=["#FDE68A", t.GOLD, "#F59E0B"]),
        shadow=ft.BoxShadow(blur_radius=20, spread_radius=-4, color=ft.Colors.with_opacity(0.6, t.GOLD)),
        on_click=lambda e: app.claim_quest(q.id),
    )


def _menu(app, q) -> ft.Control:
    """Rare actions, out of the way."""
    items = []
    if not q.ready:
        items.append(
            ft.PopupMenuItem(
                content=ft.Text(f"Finish early (+{q.xp:,} XP)"),
                icon=ft.Icons.EMOJI_EVENTS_OUTLINED,
                on_click=lambda e: app.claim_quest(q.id),
            )
        )
    items.append(
        ft.PopupMenuItem(
            content=ft.Text("Abandon quest", color=t.LOSS_RED),
            icon=ft.Icons.CLOSE_ROUNDED,
            on_click=lambda e: app.abandon_quest(q.id),
        )
    )
    return ft.PopupMenuButton(
        icon=ft.Icons.MORE_HORIZ_ROUNDED, icon_color=t.TEXT_DIM, icon_size=20, items=items, bgcolor="#1D1A31"
    )


def _completed(app, done) -> ft.Control:
    """Finished quests, folded away under one quiet line."""
    is_open = app.ui_state.get("quests_done_open", False)
    line = ft.Container(
        ft.Row(
            [
                ft.Icon(ft.Icons.MILITARY_TECH_ROUNDED, color=t.GOLD, size=18),
                ft.Text(f"Completed ({len(done)})", size=13, color=t.TEXT_DIM, expand=True),
                ft.Icon(
                    ft.Icons.EXPAND_LESS_ROUNDED if is_open else ft.Icons.EXPAND_MORE_ROUNDED,
                    color=t.TEXT_DIM,
                    size=18,
                ),
            ],
            spacing=8,
        ),
        padding=ft.Padding.symmetric(horizontal=12, vertical=8),
        on_click=lambda e: app.set_ui("quests_done_open", not is_open),
    )
    rows = [line]
    if is_open:
        rows += [
            ft.Container(
                ft.Row(
                    [
                        ft.Icon(ft.Icons.EMOJI_EVENTS_ROUNDED, color=t.GOLD, size=16),
                        ft.Text(q.title, size=14, color=t.TEXT, expand=True),
                        t.label(f"+{q.xp:,} XP", 11, t.XP_GREEN),
                    ],
                    spacing=10,
                ),
                padding=ft.Padding.symmetric(horizontal=12, vertical=6),
            )
            for q in done
        ]
    return ft.Column(rows, spacing=0)
