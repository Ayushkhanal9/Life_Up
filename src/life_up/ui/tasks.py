"""Todos screen: one-off todos and daily habits.

Quest steps live on the Quests tab only, so this list shows plain todos.
Adding is tucked away (progressive disclosure, v1.8): a faint empty "ghost"
row sits at the bottom of each list. Tap it and it becomes a slim composer
(name + E / M / H difficulty dots). No big form up front.
"""

import flet as ft

from life_up.core import rewards
from life_up.ui import theme as t

DIFFS = ("easy", "medium", "hard")


def build_tasks(app) -> ft.Control:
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

    todo_rows.append(ghost_adder(app, "todo", "Add a todo", add_todo, with_difficulty=True))
    daily_rows.append(ghost_adder(app, "daily", "Add a daily habit", add_daily, with_difficulty=False))

    todo_box = t.glass(
        ft.Column(
            [
                t.section_header(
                    ft.Icons.TASK_ALT_ROUNDED,
                    "Todos",
                    t.ACCENT_2,
                    done_toggle,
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
                ),
                *daily_rows,
            ],
            spacing=8,
        )
    )
    app.reveal(todo_box, daily_box)
    return ft.Column([todo_box, daily_box], spacing=18, expand=True, scroll=ft.ScrollMode.AUTO)


# ---------- the add controls ----------


def ghost_adder(
    app, key: str, hint: str, on_add, with_difficulty: bool, xp_for=rewards.todo_xp, default: str = "easy"
) -> ft.Control:
    """A quiet row at the end of a list. Tap it and it becomes the composer.
    `xp_for(difficulty)` is shown on the E / M / H dots' tooltips."""
    state_key = f"ghost_{key}"
    if app.ui_state.get(state_key):
        return _composer(
            hint,
            on_add,
            with_difficulty,
            on_close=lambda e: app.set_ui(state_key, False),
            autofocus=True,
            xp_for=xp_for,
            default=default,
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


def _composer(
    hint: str,
    on_add,
    with_difficulty: bool,
    on_close=None,
    autofocus=False,
    xp_for=rewards.todo_xp,
    default: str = "easy",
) -> ft.Control:
    """One slim row: type a name, tap E / M / H, press Enter. Same size as a todo row."""
    chosen = {"diff": default}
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
        dots.controls = [_diff_dot(d, d == chosen["diff"], pick, xp_for) for d in DIFFS]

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


def _diff_dot(diff: str, selected: bool, on_pick, xp_for=rewards.todo_xp) -> ft.Control:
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
        tooltip=f"{diff.capitalize()} · {xp_for(diff):,} XP",
        on_click=lambda e: on_pick(diff),
    )


def _icon_toggle(icon, tip: str, on: bool, on_click) -> ft.Control:
    return ft.IconButton(
        icon, icon_size=18, icon_color=t.ACCENT_2 if on else t.TEXT_DIM, tooltip=tip, on_click=on_click
    )


# ---------- a todo / daily row (also used on the Quests tab) ----------

ACTION_W = 74  # width of each swipe action (Archive, Delete)
ROW_BG = "#1D1A31"  # solid, so the actions don't show through a closed row


def task_row(app, task, show_quest: bool = True) -> ft.Control:
    """A todo row. Swipe left (like iPhone Mail) to show Archive and Delete."""
    badges = []
    if task.kind == "todo":
        badges.append(t.pill(task.difficulty.upper(), t.DIFFICULTY_COLORS[task.difficulty]))
    if task.quest_title and show_quest:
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
    row = ft.Row(
        [
            t.check(task.done, lambda e, tid=task.id: app.toggle_task(tid, e.control.value)),
            ft.Column([title, ft.Row(badges, spacing=6, wrap=True, run_spacing=4)], spacing=4, expand=True)
            if app.mobile
            else title,
            *([] if app.mobile else badges),
        ]
    )
    return swipe_actions(
        app,
        ft.Container(
            row, padding=ft.Padding.only(left=8, right=12, top=6, bottom=6), opacity=0.6 if task.done else 1
        ),
        [
            ("Archive", ft.Icons.ARCHIVE_ROUNDED, "#6D5BD0", lambda: app.archive(task.id)),
            ("Delete", ft.Icons.DELETE_ROUNDED, "#DC2626", lambda: app.delete_task(task.id)),
        ],
    )


def swipe_actions(app, content: ft.Control, actions) -> ft.Control:
    """Wrap a row so a left swipe slides it over and reveals action buttons.

    `actions` = [(label, icon, color, callback), ...], left to right.
    Drag past a third of the way (or flick) and it snaps open; tap the row to close.
    """
    open_px = ACTION_W * len(actions)
    state = {"dx": 0.0, "width": 0.0}

    front = ft.Container(
        content,
        bgcolor=ROW_BG,
        border_radius=14,
        offset=ft.Offset(0, 0),
        animate_offset=ft.Animation(220, ft.AnimationCurve.EASE_OUT_CUBIC),
    )

    def place(dx: float) -> None:
        state["dx"] = max(-open_px - 24, min(0.0, dx))
        front.offset = ft.Offset(state["dx"] / (state["width"] or 1), 0)
        buttons.opacity = min(1.0, -state["dx"] / 30)
        card.update()

    def close() -> None:
        place(0)

    def on_size(e) -> None:
        state["width"] = e.width

    def drag(e: ft.DragUpdateEvent) -> None:
        if state["dx"] == 0:  # opening this row closes the one that was open
            other = app.ui_state.get("swipe_close")
            if other and other is not close:
                other()
        place(state["dx"] + (e.primary_delta or 0))

    def drag_end(e: ft.DragEndEvent) -> None:
        fling_left = (e.primary_velocity or 0) < -300
        if fling_left or state["dx"] < -open_px / 3:
            place(-open_px)
            app.ui_state["swipe_close"] = close
        else:
            close()

    def tap(_e) -> None:
        if state["dx"] != 0:
            close()

    def action_button(label, icon, color, callback) -> ft.Control:
        return ft.Container(
            ft.Column(
                [ft.Icon(icon, color="#FFFFFF", size=20), ft.Text(label, size=11, color="#FFFFFF")],
                spacing=2,
                tight=True,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            width=ACTION_W,
            bgcolor=color,
            alignment=ft.Alignment.CENTER,
            on_click=lambda e: callback(),
        )

    buttons = ft.Container(
        ft.Row([action_button(*a) for a in actions], spacing=0),
        right=0,
        top=0,
        bottom=0,
        opacity=0.0,
    )
    card = ft.Container(
        ft.GestureDetector(
            ft.Stack([buttons, front]),
            on_horizontal_drag_update=drag,
            on_horizontal_drag_end=drag_end,
            on_tap=tap,
            drag_interval=16,
        ),
        on_size_change=on_size,
        border_radius=14,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
    )
    return card
