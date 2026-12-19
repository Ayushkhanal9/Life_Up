"""Todos screen: one-off todos and daily habits.

Quest steps live on the Quests tab only, so this list shows plain todos.
Adding is tucked away (progressive disclosure): the big form only appears
when you ask for it. ADD_STYLE picks how you ask (prototypes, v1.8):

  "ghost" - an empty, dashed row at the bottom of the list. Tap it to type.
  "chip"  - a tiny "+ New" chip in the card header opens the composer.
  "fab"   - a small floating + button (bottom right) opens a bottom sheet.
"""

import flet as ft

from life_up.core import rewards
from life_up.ui import theme as t

ADD_STYLE = "ghost"
DIFFS = ("easy", "medium", "hard")


def build_tasks(app) -> ft.Control:
    style = app.ui_state.get("add_style", ADD_STYLE)
    show_done = app.ui_state.setdefault("show_done", False)
    todos = app.game.todos(include_done=show_done, standalone=True)
    dailies = app.game.dailies()

    def add_todo(text: str, diff: str) -> None:
        app.game.add_todo(text, diff)
        app.refresh()

    def add_daily(text: str, _diff: str) -> None:
        app.game.add_daily(text)
        app.refresh()

    done_toggle = _icon_toggle(
        ft.Icons.VISIBILITY_ROUNDED if show_done else ft.Icons.VISIBILITY_OFF_ROUNDED,
        "Hide done" if show_done else "Show done",
        show_done,
        lambda e: app.set_ui("show_done", not show_done),
    )

    todo_rows = [task_row(app, x) for x in todos]
    daily_rows = [task_row(app, d) for d in dailies]
    todo_trailing = [done_toggle]
    daily_trailing = []

    if style == "ghost":
        todo_rows.append(_ghost_adder(app, "todo", "Add a todo", add_todo, with_difficulty=True))
        daily_rows.append(_ghost_adder(app, "daily", "Add a daily habit", add_daily, with_difficulty=False))
    elif style == "chip":
        todo_open = app.ui_state.get("open_todo", False)
        daily_open = app.ui_state.get("open_daily", False)
        todo_trailing.insert(0, _new_chip(todo_open, lambda e: app.set_ui("open_todo", not todo_open)))
        daily_trailing.append(_new_chip(daily_open, lambda e: app.set_ui("open_daily", not daily_open)))
        if todo_open:
            todo_rows.insert(0, _composer("Todo name", add_todo, with_difficulty=True, autofocus=True))
        if daily_open:
            daily_rows.insert(0, _composer("Habit name", add_daily, with_difficulty=False, autofocus=True))

    if not todos and style != "ghost":
        todo_rows.append(_empty("Nothing to do. Tap + New to add one."))
    if not dailies and style != "ghost":
        daily_rows.append(_empty("No daily habits yet."))

    todo_box = t.glass(
        ft.Column(
            [
                t.section_header(
                    ft.Icons.TASK_ALT_ROUNDED,
                    "Todos",
                    t.ACCENT_2,
                    ft.Row(todo_trailing, spacing=6, tight=True),
                ),
                *todo_rows,
            ],
            spacing=8,
        )
    )
    daily_box = t.glass(
        ft.Column(
            [
                t.section_header(
                    ft.Icons.REPEAT_ROUNDED,
                    "Daily habits",
                    t.GOLD,
                    ft.Row(daily_trailing, spacing=6, tight=True) if daily_trailing else None,
                ),
                *daily_rows,
            ],
            spacing=8,
        )
    )
    app.reveal(todo_box, daily_box)
    page = ft.Column([todo_box, daily_box], spacing=18, expand=True, scroll=ft.ScrollMode.AUTO)
    if style != "fab":
        return page
    fab = ft.Container(
        content=ft.Icon(ft.Icons.ADD_ROUNDED, color="#FFFFFF", size=24),
        width=48,
        height=48,
        border_radius=24,
        alignment=ft.Alignment.CENTER,
        gradient=ft.LinearGradient(colors=[t.ACCENT, t.ACCENT_2]),
        shadow=ft.BoxShadow(blur_radius=22, spread_radius=-4, color=ft.Colors.with_opacity(0.7, t.ACCENT)),
        on_click=lambda e: _open_sheet(app, add_todo, add_daily),
        tooltip="New todo",
        right=4,
        bottom=8,
    )
    return ft.Stack([page, fab], expand=True)


# ---------- the add controls ----------


def _ghost_adder(app, key: str, hint: str, on_add, with_difficulty: bool) -> ft.Control:
    """A quiet dashed row at the end of the list. Tap it and it becomes the composer."""
    state_key = f"ghost_{key}"
    if app.ui_state.get(state_key):
        return _composer(
            hint, on_add, with_difficulty, on_close=lambda e: app.set_ui(state_key, False), autofocus=True
        )
    return ft.Container(
        content=ft.Row(
            [
                ft.Container(
                    ft.Icon(ft.Icons.ADD_ROUNDED, size=16, color=t.TEXT_DIM),
                    width=40,
                    alignment=ft.Alignment.CENTER,
                ),
                ft.Text(hint, size=14, color=ft.Colors.with_opacity(0.55, t.TEXT_DIM)),
            ],
            spacing=0,
        ),
        height=44,
        border_radius=14,
        padding=ft.Padding.symmetric(horizontal=8),
        border=ft.Border.all(1, ft.Colors.with_opacity(0.07, "#FFFFFF")),
        on_click=lambda e: app.set_ui(state_key, True),
        ink=True,
    )


def _new_chip(is_open: bool, on_click) -> ft.Control:
    color = t.TEXT_DIM if is_open else t.ACCENT_2
    return ft.Container(
        content=ft.Row(
            [
                ft.Icon(ft.Icons.CLOSE_ROUNDED if is_open else ft.Icons.ADD_ROUNDED, size=14, color=color),
                ft.Text("Close" if is_open else "New", size=12, font_family="BodyBold", color=color),
            ],
            spacing=3,
            tight=True,
        ),
        padding=ft.Padding.symmetric(horizontal=10, vertical=5),
        border_radius=20,
        bgcolor=ft.Colors.with_opacity(0.10, color),
        border=ft.Border.all(1, ft.Colors.with_opacity(0.25, color)),
        on_click=on_click,
    )


def _composer(hint: str, on_add, with_difficulty: bool, on_close=None, autofocus=False) -> ft.Control:
    """One slim row: type a name, tap E / M / H, press Enter. Same size as a todo row."""
    chosen = {"diff": "easy"}
    field = ft.TextField(
        hint_text=hint,
        border=ft.InputBorder.NONE,
        dense=True,
        expand=True,
        autofocus=autofocus,
        text_size=15,
        hint_style=ft.TextStyle(color=t.TEXT_DIM, size=14),
        content_padding=ft.Padding.symmetric(vertical=10),
    )
    dots = ft.Row(spacing=4, tight=True)

    def paint():
        dots.controls = [_diff_dot(d, d == chosen["diff"], pick) for d in DIFFS]

    def pick(d):
        chosen["diff"] = d
        paint()
        dots.update()

    def submit(_e=None):
        if field.value and field.value.strip():
            on_add(field.value.strip(), chosen["diff"])

    field.on_submit = submit
    paint()
    parts = [
        ft.Container(
            ft.Icon(ft.Icons.EDIT_ROUNDED, size=16, color=t.ACCENT_2), width=40, alignment=ft.Alignment.CENTER
        ),
        field,
    ]
    if with_difficulty:
        parts.append(dots)
    parts.append(
        ft.IconButton(
            ft.Icons.ARROW_UPWARD_ROUNDED, icon_size=18, icon_color=t.ACCENT_2, tooltip="Add", on_click=submit
        )
    )
    if on_close:
        parts.append(
            ft.IconButton(ft.Icons.CLOSE_ROUNDED, icon_size=16, icon_color=t.TEXT_DIM, on_click=on_close)
        )
    return ft.Container(
        content=ft.Row(parts, spacing=2, vertical_alignment=ft.CrossAxisAlignment.CENTER),
        border_radius=14,
        padding=ft.Padding.only(left=8, right=2),
        bgcolor=ft.Colors.with_opacity(0.05, "#FFFFFF"),
        border=ft.Border.all(1, ft.Colors.with_opacity(0.45, t.ACCENT)),
    )


def _diff_dot(diff: str, selected: bool, on_pick) -> ft.Control:
    color = t.DIFFICULTY_COLORS[diff]
    return ft.Container(
        content=ft.Text(
            diff[0].upper(), size=11, font_family="BodyBold", color="#0A0912" if selected else color
        ),
        width=24,
        height=24,
        border_radius=12,
        alignment=ft.Alignment.CENTER,
        bgcolor=color if selected else ft.Colors.with_opacity(0.10, color),
        border=ft.Border.all(1, ft.Colors.with_opacity(0.5, color)),
        tooltip=f"{diff.capitalize()} · {rewards.todo_xp(diff)} XP",
        on_click=lambda e: on_pick(diff),
    )


def _open_sheet(app, add_todo, add_daily) -> None:
    kind = {"value": "todo"}
    body = ft.Column(spacing=14, tight=True)

    def close_then(fn):
        def go(text, diff):
            app.page.pop_dialog()
            fn(text, diff)

        return go

    def render():
        is_todo = kind["value"] == "todo"
        body.controls = [
            ft.Row(
                [ft.Container(width=36, height=4, border_radius=2, bgcolor=t.GLASS_BORDER)],
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            ft.SegmentedButton(
                selected=[kind["value"]],
                segments=[
                    ft.Segment(value="todo", label=ft.Text("Todo")),
                    ft.Segment(value="daily", label=ft.Text("Daily habit")),
                ],
                on_change=switch,
                show_selected_icon=False,
            ),
            _composer(
                "Todo name" if is_todo else "Habit name",
                close_then(add_todo if is_todo else add_daily),
                with_difficulty=is_todo,
                autofocus=True,
            ),
        ]

    def switch(e):
        kind["value"] = next(iter(e.control.selected))
        render()
        body.update()

    render()
    app.page.show_dialog(
        ft.BottomSheet(
            ft.Container(body, padding=ft.Padding.only(left=18, right=18, top=10, bottom=28)),
            bgcolor="#16132A",
            show_drag_handle=False,
        )
    )


def _icon_toggle(icon, tip: str, on: bool, on_click) -> ft.Control:
    return ft.IconButton(
        icon, icon_size=18, icon_color=t.ACCENT_2 if on else t.TEXT_DIM, tooltip=tip, on_click=on_click
    )


def _empty(text: str) -> ft.Control:
    return ft.Container(t.dim(text), padding=ft.Padding.symmetric(horizontal=8, vertical=6))


# ---------- a todo / daily row (also used on the Quests tab) ----------


def task_row(app, task) -> ft.Control:
    badges = []
    if task.kind == "todo":
        badges.append(t.pill(task.difficulty.upper(), t.DIFFICULTY_COLORS[task.difficulty]))
    if task.quest_title:
        badges.append(t.pill(task.quest_title, t.ACCENT))
    badges.append(t.pill(f"+{task.xp} XP", t.XP_GREEN))
    title = ft.Text(
        task.title,
        size=15,
        font_family="BodyMedium",
        color=t.TEXT,
        expand=not app.mobile,
        style=ft.TextStyle(decoration=ft.TextDecoration.LINE_THROUGH) if task.done else None,
    )
    return t.row_tile(
        ft.Row(
            [
                t.check(task.done, lambda e, tid=task.id: app.toggle_task(tid, e.control.value)),
                ft.Column(
                    [title, ft.Row(badges, spacing=6, wrap=True, run_spacing=4)], spacing=4, expand=True
                )
                if app.mobile
                else title,
                *([] if app.mobile else badges),
                ft.IconButton(
                    ft.Icons.ARCHIVE_ROUNDED,
                    icon_size=18,
                    icon_color=t.TEXT_DIM,
                    tooltip="Archive",
                    on_click=lambda e, tid=task.id: app.archive(tid),
                ),
            ]
        ),
        done=task.done,
    )
