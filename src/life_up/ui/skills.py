"""The List tab of the Skills page, and the parts of one skill's details (v2.0).

In the list, skills you've started get a card and the rest wait as slim rows.
Tap any of them to open its checklist (ui/skill_tree.py), which also uses the
proof project, day job and hide rows below.
"""

import flet as ft

from life_up.core.skill_lists import SKILL_LISTS
from life_up.core.skill_tree import HEAD_START
from life_up.core.skills import TITLES
from life_up.ui import theme as t
from life_up.ui.tasks import ghost_adder


def icon_of(skill) -> ft.IconData:
    return getattr(ft.Icons, skill.icon, ft.Icons.SCHOOL_ROUNDED)


def hours_text(minutes: float) -> str:
    """'0 h', '2.5 h', '96 h': decimals only while the number is small."""
    hours = minutes / 60
    return f"{hours:.0f} h" if hours >= 10 or hours == int(hours) else f"{hours:.1f} h"


def next_text(skill) -> str:
    lv = skill.level
    if lv.next_title is None:
        return "Highest title reached"
    if lv.blocked:
        return f"Hours done! Finish the proof project to reach {lv.next_title}"
    more = " + proof project" if lv.needs_proof else ""
    return f"{hours_text(lv.hours_left * 60)} to {lv.next_title}{more}"


def open_page(app, page: str | None) -> None:
    app.ui_state["hero_page"] = page
    app.entering = True
    app.refresh()


def close_sheet(app) -> None:
    """Close the tree's bottom sheet, if one is open."""
    sheet = app.ui_state.pop("sheet", None)
    if sheet and sheet.open:
        sheet.open = False
        sheet.update()


def skills_link(app) -> ft.Control:
    """The card on the Hero tab that opens the Skills page."""
    skills = app.game.skills.all()
    best = max(skills, key=lambda k: (k.level.tier, k.minutes), default=None)
    if best and best.minutes:
        line = f"Best: {best.name}, {best.level.name}"
    else:
        line = "Pick a skill in Focus and level it up"
    return ft.Container(
        t.glass(
            ft.Row(
                [
                    t.icon_badge(ft.Icons.SCHOOL_ROUNDED, t.GOLD, 44),
                    ft.Column(
                        [ft.Text("Skills", size=20, font_family="Display", color=t.TEXT), t.dim(line, 12)],
                        spacing=0,
                        expand=True,
                    ),
                    t.pill(f"{hours_text(sum(k.minutes for k in skills))} total", t.GOLD),
                    ft.Icon(ft.Icons.CHEVRON_RIGHT_ROUNDED, color=t.TEXT_DIM),
                ],
                spacing=12,
            ),
            padding=14,
        ),
        on_click=lambda e: open_page(app, "skills"),
    )


def skill_list(app, skills, goal_needs, on_open) -> ft.Control:
    """`on_open(skill)` runs on a tap. Started skills as cards, then the goal role's skills, then every other branch."""
    active = [k for k in skills if k.started]
    waiting = [k for k in skills if not k.started]

    def add(name: str, _diff: str) -> None:
        app.game.skills.add(name)
        app.ui_state["ghost_skill"] = False
        app.refresh()

    cards = [skill_card(k, on_open) for k in active]
    body: list[ft.Control] = [*cards]
    for caption, group in (
        ("Up next for your goal", [k for k in waiting if k.name in goal_needs]),
        ("Other branches", [k for k in waiting if k.name not in goal_needs]),
    ):
        if group:
            body.append(ft.Container(t.label(caption), padding=ft.Padding.only(top=8, left=4)))
            body += [_row(k, on_open) for k in group]
    body.append(ghost_adder(app, "skill", "Add a skill", add, with_difficulty=False))
    body.append(ft.Container(height=12))
    app.reveal(*cards)
    return ft.Column(body, spacing=12, expand=True, scroll=ft.ScrollMode.AUTO)


# ---------- one skill ----------


def _row(k, on_open) -> ft.Control:
    return ft.Container(
        ft.Row(
            [
                ft.Icon(icon_of(k), size=18, color=t.TEXT_DIM),
                ft.Text(k.name, size=15, font_family="BodyMedium", color=t.TEXT, expand=True),
                t.dim(k.level.name, 12),
                ft.Icon(ft.Icons.CHEVRON_RIGHT_ROUNDED, size=18, color=t.TEXT_DIM),
            ],
            spacing=12,
        ),
        padding=ft.Padding.symmetric(horizontal=14, vertical=11),
        border_radius=14,
        bgcolor=ft.Colors.with_opacity(0.03, "#FFFFFF"),
        on_click=lambda e: on_open(k),
    )


def learned_text(k) -> str:
    lists = SKILL_LISTS.get(k.name)
    return f"{len(k.learned)} of {len(lists.basics) + len(lists.rest) + 1} learned" if lists else ""


def skill_card(k, on_open) -> ft.Control:
    lv = k.level
    color = t.SKILL_COLORS[lv.title]
    pips = ft.Row(
        [
            ft.Container(
                width=14,
                height=5,
                border_radius=3,
                bgcolor=t.SKILL_COLORS[name] if i <= lv.tier else t.TRACK,
                tooltip=f"{name} ({need} h)",
            )
            for i, (need, name) in enumerate(TITLES)
        ],
        spacing=4,
        tight=True,
    )
    name_row = [ft.Text(k.name, size=18, font_family="BodyBold", color=t.TEXT)]
    if k.starred:
        name_row.append(ft.Icon(ft.Icons.STAR_ROUNDED, color=t.GOLD, size=20, tooltip="Proven by a project"))
    top = ft.Container(
        ft.Column(
            [
                ft.Row(
                    [
                        t.icon_badge(icon_of(k), color, 46),
                        ft.Column(
                            [
                                ft.Row(name_row, spacing=4),
                                ft.Row(
                                    [
                                        ft.Text(lv.name, size=14, font_family="BodyBold", color=color),
                                        t.dim(learned_text(k), 13),
                                    ],
                                    spacing=8,
                                ),
                            ],
                            spacing=0,
                            expand=True,
                        ),
                        ft.Text(hours_text(k.minutes), size=28, font_family="Display", color=t.TEXT),
                    ],
                    spacing=12,
                ),
                t.bar(lv.progress, height=8, colors=[color, "#FFFFFF"], glow=False),
                ft.Row(
                    [
                        ft.Text(
                            next_text(k), size=12, color=t.GOLD if lv.blocked else t.TEXT_DIM, expand=True
                        ),
                        pips,
                    ],
                    spacing=10,
                ),
            ],
            spacing=10,
        ),
        on_click=lambda e: on_open(k),
    )
    return t.glass(top, padding=14, radius=20, glow=color if lv.tier >= 3 else None)


# ---------- parts of a skill's details ----------


def hide_button(app, k) -> ft.Control:
    def hide(_e):
        close_sheet(app)
        app.game.skills.archive(k.id)
        app.toast(f"{k.name} hidden. Add it again to bring it back.", t.TEXT, ft.Icons.VISIBILITY_OFF_ROUNDED)
        app.refresh()

    return ft.Row(
        [
            ft.TextButton(
                "Hide skill",
                icon=ft.Icons.VISIBILITY_OFF_ROUNDED,
                style=ft.ButtonStyle(color=t.TEXT_DIM),
                on_click=hide,
            )
        ],
        alignment=ft.MainAxisAlignment.END,
    )


def head_start_switch(app, k) -> ft.Control:
    """Past work that can count once toward this skill, as a switch."""
    hours, note = HEAD_START[k.name]

    def change(e):
        app.game.skills.set_head_start(k.id, e.control.value)
        close_sheet(app)
        app.toast(
            f"{k.name}: {note.lower()} hours {'added' if e.control.value else 'removed'}",
            t.GOLD,
            ft.Icons.WORK_HISTORY_ROUNDED,
        )
        app.refresh()

    return ft.Row(
        [
            ft.Icon(ft.Icons.WORK_HISTORY_ROUNDED, color=t.ACCENT_2, size=22),
            ft.Column(
                [
                    ft.Text(f"Count my {note.lower()}", size=14, font_family="BodyBold", color=t.TEXT),
                    t.dim(f"Adds {hours} hours once. No XP.", 12),
                ],
                spacing=1,
                expand=True,
            ),
            ft.Switch(value=k.head_start, active_color=t.ACCENT_2, on_change=change),
        ],
        spacing=10,
    )


def proof_row(app, k) -> ft.Control:
    """The proof project: a star when it's done, else its progress or a way to start it."""

    def open_quest(_e) -> None:
        close_sheet(app)
        app.go("quests")

    def start(title: str | None = None) -> None:
        close_sheet(app)
        app.ui_state.setdefault("quests_open", set()).add(app.game.skills.start_proof(k.id, title))
        app.toast(f"New quest: {title or k.proof_title}", t.GOLD, ft.Icons.FLAG_ROUNDED)
        app.refresh()

    if not (k.proof_title or k.starred):  # your own skill: name a project first
        return t.text_field(
            "Name a proof project",
            on_submit=lambda e: start(e.control.value) if e.control.value.strip() else None,
        )
    if k.starred:
        caption, action = "Proven by a finished project", None
    elif k.proof_quest_id:
        caption = (
            f"{k.proof_done}/{k.proof_steps} steps done" if k.proof_steps else "Add steps to it in Quests"
        )
        action = ft.TextButton("Open quest", on_click=open_quest)
    else:
        caption = "Finish it to earn this skill's star"
        action = ft.TextButton("Start quest", on_click=lambda e: start())
    return ft.Row(
        [
            ft.Icon(
                ft.Icons.STAR_ROUNDED if k.starred else ft.Icons.STAR_OUTLINE_ROUNDED, color=t.GOLD, size=22
            ),
            ft.Column(
                [
                    ft.Text(k.proof_title or "Proof star", size=14, font_family="BodyBold", color=t.TEXT),
                    t.dim(caption, 12),
                ],
                spacing=1,
                expand=True,
            ),
            *([action] if action else []),
        ],
        spacing=10,
    )
