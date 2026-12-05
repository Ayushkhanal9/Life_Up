"""Todos screen: one-off todos (optionally steps of a quest) and daily habits."""

import flet as ft

from life_up.ui import theme as t


def build_tasks(app) -> ft.Control:
    # ----- todos -----
    title_field = t.text_field("New todo", expand=True)
    difficulty = t.difficulty_dropdown()
    quest_pick = ft.Dropdown(
        value="none",
        width=None if app.mobile else 210,
        expand=app.mobile,
        dense=True,
        border_radius=14,
        filled=True,
        fill_color=ft.Colors.with_opacity(0.05, "#FFFFFF"),
        border_color=t.GLASS_BORDER,
        options=[ft.DropdownOption(key="none", text="No quest")]
        + [ft.DropdownOption(key=str(q.id), text=q.title) for q in app.game.quests()],
    )

    def add_todo(_e=None):
        if not title_field.value.strip():
            return
        quest_id = None if quest_pick.value in (None, "none") else int(quest_pick.value)
        app.game.add_todo(title_field.value, difficulty.value, quest_id)
        app.refresh()

    title_field.on_submit = add_todo
    show_done = app.ui_state.setdefault("show_done", False)
    todos = app.game.todos(include_done=show_done)

    todo_box = t.glass(
        ft.Column(
            [
                t.section_header(
                    ft.Icons.TASK_ALT_ROUNDED,
                    "Todos",
                    t.ACCENT_2,
                    ft.Switch(
                        label="Show done",
                        value=show_done,
                        active_color=t.ACCENT,
                        on_change=lambda e: app.set_ui("show_done", e.control.value),
                    ),
                ),
                t.dim("One-off tasks. Easy 25 XP, Medium 50, Hard 75."),
                *(
                    [
                        ft.Row([title_field, t.add_button(add_todo)]),
                        ft.Row([difficulty, quest_pick], spacing=8),
                    ]
                    if app.mobile
                    else [ft.Row([title_field, difficulty, quest_pick, t.add_button(add_todo)])]
                ),
                *([task_row(app, x) for x in todos] or [t.dim("Nothing to do. Add a todo above!")]),
            ],
            spacing=8,
        )
    )

    # ----- dailies -----
    daily_field = t.text_field("New daily habit", expand=True, on_submit=lambda e: app.add_daily(e.control))
    daily_box = t.glass(
        ft.Column(
            [
                t.section_header(ft.Icons.REPEAT_ROUNDED, "Daily habits", t.GOLD),
                t.dim("Reset every day. Finish all but one to keep your streak. Missing them costs XP."),
                ft.Row([daily_field, t.add_button(lambda e: app.add_daily(daily_field))]),
                *([task_row(app, d) for d in app.game.dailies()] or [t.dim("No daily habits yet.")]),
            ],
            spacing=8,
        )
    )
    app.reveal(todo_box, daily_box)
    return ft.Column([todo_box, daily_box], spacing=18, expand=True, scroll=ft.ScrollMode.AUTO)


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
