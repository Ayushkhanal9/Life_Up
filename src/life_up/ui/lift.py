"""Gym log UI (v1.4): the routine editor and the full-screen live workout.

Live workout: each exercise shows what you did last time and the +5 lb hint,
sets come pre-filled, a tap on a number turns its box into a scroll wheel (v2.2),
a small note button opens your form cues (v2.6), you tick ✓ per set, a rest timer runs between sets, and Finish saves only the
ticked sets (as a lifting workout + its sets).
"""

import asyncio
from datetime import datetime, timedelta

import flet as ft

from life_up.core import lifting as rules
from life_up.core.notes import starter_note
from life_up.ui import theme as t
from life_up.ui import wheel

# ---------- routine editor ----------


def open_routine_editor(app, routine=None) -> None:
    """Dialog to create or edit a routine. `routine` is a RoutineView or None."""
    lifting = app.game.lifting
    name = t.text_field("Routine name, e.g. Push day", value=routine.name if routine else None)
    rows = ft.Column(
        spacing=14 if app.mobile else 8, tight=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH
    )
    new_ex = t.text_field("New exercise, e.g. Hip Thrust", expand=True)
    wheels = wheel.WheelGroup(app.page)

    names: dict[str, str] = {}  # exercise id (as the dropdown's key) -> name

    def exercise_options():
        names.update({str(i): n for i, n in lifting.exercises()})
        return [ft.DropdownOption(key=key, text=n) for key, n in names.items()]

    def add_row(ex_id=None, sets=3, reps=10):
        options = exercise_options()
        pick = ft.Dropdown(
            value=str(ex_id) if ex_id else (options[0].key if options else None),
            options=options,
            dense=True,
            expand=not app.mobile,  # only stretch sideways inside a Row (never in a scrolling Column)
            border_radius=12,
            border_color=t.GLASS_BORDER,
        )
        n_sets = wheel.NumberBox(
            wheels, sets, lambda v: rules.count_choices(1, 10, int(v)), on_change=lambda v: None
        )
        reps_box = ft.Row(spacing=6, tight=True)  # the reps (or time) box and its unit

        def show_reps(_e=None):
            """Reps, or the time if the picked exercise is timed. Rebuilt when you pick another one."""
            wheels.close(update=False)
            unit = rules.timed_unit(names.get(pick.value, ""))
            value = reps_box.data.value if reps_box.data else reps
            reps_box.data = wheel.NumberBox(
                wheels, value, wheel.amount_choices(unit), on_change=lambda v: None, unit=unit
            )
            unit_label = ft.Container(t.dim(unit or "reps", 12), width=26)
            reps_box.controls = [reps_box.data.control, unit_label]
            app.page.update()

        pick.on_select = show_reps
        remove = ft.IconButton(
            ft.Icons.REMOVE_CIRCLE_OUTLINE_ROUNDED,
            icon_color=t.TEXT_DIM,
            icon_size=20,
            on_click=lambda e: (rows.controls.remove(row), app.page.update()),
        )
        if app.mobile:  # phone: exercise on its own line, then sets / reps
            row = ft.Column(
                [pick, ft.Row([n_sets.control, ft.Text("×", color=t.TEXT_DIM), reps_box, remove], spacing=6)],
                spacing=6,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            )
        else:
            row = ft.Row([pick, n_sets.control, ft.Text("×", color=t.TEXT_DIM), reps_box, remove], spacing=6)
        row.data = (pick, n_sets, reps_box)
        rows.controls.append(row)
        show_reps()

    for item in routine.items if routine else []:
        add_row(item.exercise_id, item.sets, item.reps)
    if not rows.controls:
        add_row()

    def create_exercise(_e=None):
        if not (new_ex.value or "").strip():
            return
        ex_id = lifting.add_exercise(new_ex.value)
        new_ex.value = ""
        for r in rows.controls:  # refresh every dropdown with the new exercise
            r.data[0].options = exercise_options()
        add_row(ex_id)
        app.page.update()

    new_ex.on_submit = create_exercise

    def save(_e=None):
        items = []
        for r in rows.controls:
            pick, n_sets, reps_box = r.data
            if pick.value:
                items.append((int(pick.value), int(n_sets.value), int(reps_box.data.value)))
        if not (name.value or "").strip() or not items:
            app.toast("Give it a name and at least one exercise", t.LOSS_RED, ft.Icons.ERROR_OUTLINE_ROUNDED)
            return
        lifting.save_routine(name.value, items, routine.id if routine else None)
        app.page.pop_dialog()
        app.refresh()

    def remove(_e=None):
        lifting.delete_routine(routine.id)
        app.page.pop_dialog()
        app.refresh()

    actions = [
        ft.TextButton("Cancel", on_click=lambda e: app.page.pop_dialog()),
        ft.FilledButton("Save", on_click=save),
    ]
    if routine:
        actions.insert(0, ft.TextButton("Delete", on_click=remove, style=ft.ButtonStyle(color=t.LOSS_RED)))
    app.page.show_dialog(
        ft.AlertDialog(
            title=ft.Text("Edit routine" if routine else "New routine", font_family="Display"),
            bgcolor="#16132A",
            content=ft.Container(
                ft.GestureDetector(
                    ft.Column(
                        [
                            name,
                            t.label("Exercises · sets · reps"),
                            rows,
                            ft.TextButton(
                                "Add exercise",
                                icon=ft.Icons.ADD_ROUNDED,
                                on_click=lambda e: (add_row(), app.page.update()),
                            ),
                            ft.Row([new_ex, t.add_button(create_exercise)], spacing=8),
                        ],
                        spacing=10,
                        tight=True,
                        scroll=ft.ScrollMode.AUTO,
                        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    ),
                    on_tap=wheels.close,
                ),
                width=None if app.mobile else 520,
            ),
            actions=actions,
        )
    )


# ---------- live workout ----------


# Column widths of the set table (header and rows line up).
W_SET, W_PREV, W_NUM, W_CHECK = 34, 72, 64, 40
DONE_TINT = ft.Colors.with_opacity(0.10, t.XP_GREEN)


def _cell(content: ft.Control, width: int) -> ft.Container:
    return ft.Container(content, width=width, alignment=ft.Alignment.CENTER)


class SetRow:
    """One line of the set table: set no · last time · lb · reps (or time) · ✓."""

    def __init__(self, block, set_no: int, weight: float, reps: int, prev: tuple[float, int] | None):
        self.block = block
        self.set_no = set_no
        timed = block.unit is not None
        wheels = block.screen.wheels
        self.weight_box = None
        if not timed:
            self.weight_box = wheel.NumberBox(
                wheels,
                weight,
                rules.weight_choices,
                self._weight_changed,
                width=W_NUM,
            )
        self.reps_box = wheel.NumberBox(
            wheels, reps, wheel.amount_choices(block.unit), lambda v: None, unit=block.unit, width=W_NUM
        )
        self.shown_weight = self.weight
        if prev is None:
            prev_text = "—"
        elif timed:
            prev_text = f"{prev[1]} {block.unit}"
        else:
            prev_text = f"{prev[0]:g}×{prev[1]}"
        self.check = ft.Container(
            ft.Icon(ft.Icons.CHECK_ROUNDED, size=18, color=ft.Colors.TRANSPARENT),
            width=30,
            height=30,
            border_radius=9,
            alignment=ft.Alignment.CENTER,
            border=ft.Border.all(1.5, ft.Colors.with_opacity(0.35, t.TEXT_DIM)),
            animate=ft.Animation(160, ft.AnimationCurve.EASE_OUT),
            on_click=self._toggle,
        )
        self.done = False
        self.number = ft.Text(str(set_no), size=13, font_family="BodyBold", color=t.TEXT_DIM)
        cells = [
            _cell(self.number, W_SET),
            _cell(ft.Text(prev_text, size=12, color=ft.Colors.with_opacity(0.7, t.TEXT_DIM)), W_PREV),
            ft.Container(expand=True),
        ]
        if self.weight_box:
            cells.append(self.weight_box.control)
        cells += [self.reps_box.control, _cell(self.check, W_CHECK)]
        self.control = ft.Container(
            ft.Row(cells, spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            padding=ft.Padding.symmetric(horizontal=4, vertical=3),
            border_radius=12,
            animate=ft.Animation(160, ft.AnimationCurve.EASE_OUT),
        )

    @property
    def weight(self) -> float:
        return self.weight_box.value if self.weight_box else 0.0

    @property
    def reps(self) -> int:
        return int(self.reps_box.value)

    def _weight_changed(self, value: float) -> None:
        """Later sets that had the same weight follow along, so you pick it once."""
        old, self.shown_weight = self.shown_weight, value
        for row in self.block.rows:
            if row.set_no > self.set_no and not row.done and row.weight == old:
                row.weight_box.set(value)
                row.shown_weight = value

    def _toggle(self, _e=None) -> None:
        self.block.screen.wheels.close(update=False)
        self.done = not self.done
        self.check.bgcolor = t.XP_GREEN if self.done else None
        self.check.border = ft.Border.all(
            1.5, t.XP_GREEN if self.done else ft.Colors.with_opacity(0.35, t.TEXT_DIM)
        )
        self.check.content.color = "#0A0912" if self.done else ft.Colors.TRANSPARENT
        self.control.bgcolor = DONE_TINT if self.done else None
        self.number.color = t.XP_GREEN if self.done else t.TEXT_DIM
        self.block.refresh_count()
        if self.done:
            self.block.screen.start_rest()
        else:
            self.block.screen.page.update()


class NotePanel:
    """An exercise's form note: hidden until its button is tapped, then opens under the header.

    Tap the note to edit it. Every keystroke is saved, so finishing the workout
    or locking the phone mid-edit loses nothing.
    """

    def __init__(self, screen, planned):
        self.screen = screen
        self.exercise_id = planned.exercise_id
        self.starter = starter_note(planned.exercise)
        self.text = planned.note
        self.icon = ft.Icon(ft.Icons.STICKY_NOTE_2_OUTLINED, size=18)
        self.button = ft.Container(
            self.icon,
            width=36,
            height=36,
            border_radius=10,
            alignment=ft.Alignment.CENTER,
            tooltip="Note",
            on_click=self._toggle,
        )
        self.panel = ft.Container(
            visible=False,
            padding=ft.Padding.symmetric(horizontal=12, vertical=10),
            border_radius=12,
            bgcolor=ft.Colors.with_opacity(0.08, t.GOLD),
            border=ft.Border.all(1, ft.Colors.with_opacity(0.25, t.GOLD)),
        )
        self._show_button()

    def _show_button(self) -> None:
        """Quiet until opened. A plus on the icon means there's no note yet."""
        has_note = bool(self.text.strip())
        self.icon.icon = ft.Icons.STICKY_NOTE_2_OUTLINED if has_note else ft.Icons.NOTE_ADD_OUTLINED
        self.icon.color = t.GOLD if self.panel.visible else t.TEXT_DIM
        self.button.bgcolor = ft.Colors.with_opacity(0.14, t.GOLD) if self.panel.visible else None

    def _toggle(self, _e=None) -> None:
        self.screen.wheels.close(update=False)
        self.panel.visible = not self.panel.visible
        if self.panel.visible and self.text.strip():
            self._read()
        elif self.panel.visible:
            self._edit()  # nothing to read yet, so go straight to typing
        self._show_button()
        self.screen.page.update()

    def _read(self) -> None:
        self.panel.content = ft.Row(
            [
                ft.Text(self.text.strip(), size=13, color=t.TEXT, expand=True),
                ft.Icon(ft.Icons.EDIT_OUTLINED, size=16, color=t.TEXT_DIM),
            ],
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.START,
        )
        self.panel.on_click = self._start_edit

    def _start_edit(self, _e=None) -> None:
        self._edit()
        self.screen.page.update()

    def _edit(self) -> None:
        self.panel.on_click = None
        field = ft.TextField(
            value=self.text,
            hint_text="Bench angle, grip, what to feel...",
            hint_style=ft.TextStyle(color=t.TEXT_DIM),
            autofocus=True,
            multiline=True,
            min_lines=2,
            max_lines=8,
            text_size=13,
            dense=True,
            border=ft.InputBorder.NONE,
            content_padding=0,
            on_change=lambda e: self._save(e.control.value),
        )
        buttons = [ft.Container(expand=True), ft.TextButton("Done", on_click=self._done)]
        if self.starter:
            buttons.insert(
                0,
                ft.TextButton(
                    "Use starter note", on_click=self._reset, style=ft.ButtonStyle(color=t.TEXT_DIM)
                ),
            )
        self.panel.content = ft.Column([field, ft.Row(buttons)], spacing=4, tight=True)

    def _save(self, text: str) -> None:
        self.text = text or ""
        self.screen.app.game.lifting.set_note(self.exercise_id, self.text)
        self._show_button()
        self.screen.page.update()

    def _reset(self, _e=None) -> None:
        self._read_after(self.starter)

    def _done(self, _e=None) -> None:
        self._read_after(self.text)

    def _read_after(self, text: str) -> None:
        self._save(text)
        if text.strip():
            self._read()
        else:  # an empty note has nothing to show
            self.panel.visible = False
            self._show_button()
        self.screen.page.update()


class ExerciseBlock:
    def __init__(self, screen, planned):
        self.screen = screen
        self.planned = planned
        self.unit = rules.timed_unit(planned.exercise)
        self.note = NotePanel(screen, planned)
        self.rows: list[SetRow] = []
        self.rows_col = ft.Column(spacing=4)
        for i in range(planned.sets):
            self._append_row(rules.opening_weight(planned.exercise, planned.last_sets, i))

        color = t.PT_GREEN if self.unit else t.LIFT_RED
        icon = ft.Icons.TIMER_OUTLINED if self.unit else ft.Icons.FITNESS_CENTER_ROUNDED
        self.count = ft.Text("", size=12, font_family="BodyBold", color=t.TEXT_DIM)
        hint = None
        if (
            not self.unit
            and planned.suggested
            and planned.last_sets
            and planned.suggested > max(w for w, _ in planned.last_sets)
        ):
            hint = ft.Container(
                ft.Row(
                    [
                        ft.Icon(ft.Icons.TRENDING_UP_ROUNDED, size=13, color=t.XP_GREEN),
                        ft.Text(
                            f"{planned.suggested:g} lb", size=11, font_family="BodyBold", color=t.XP_GREEN
                        ),
                    ],
                    spacing=3,
                    tight=True,
                ),
                padding=ft.Padding.symmetric(horizontal=8, vertical=3),
                border_radius=20,
                bgcolor=ft.Colors.with_opacity(0.14, t.XP_GREEN),
                tooltip=f"Hit every rep last time: try +{rules.WEIGHT_STEP_LB} lb",
            )
        subtitle = f"{planned.sets} × {planned.reps}{' ' + self.unit if self.unit else ''}"
        if not planned.last_sets:
            subtitle += " · first time"
        header = ft.Row(
            [
                t.icon_badge(icon, color, 30),
                ft.Column(
                    [
                        ft.Text(
                            rules.display_name(planned.exercise),
                            size=16,
                            font_family="BodyBold",
                            color=t.TEXT,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                        t.label(subtitle.upper(), 10),
                    ],
                    spacing=1,
                    expand=True,
                ),
                *([hint] if hint else []),
                self.count,
                self.note.button,
            ],
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )
        columns = [
            _cell(t.label("SET", 10), W_SET),
            _cell(t.label("LAST", 10), W_PREV),
            ft.Container(expand=True),
        ]
        if not self.unit:
            columns.append(_cell(t.label("LB", 10), W_NUM))
        columns += [
            _cell(t.label((self.unit or "reps").upper(), 10), W_NUM),
            _cell(ft.Icon(ft.Icons.CHECK_ROUNDED, size=13, color=t.TEXT_DIM), W_CHECK),
        ]
        add_set = ft.Container(
            ft.Row(
                [
                    ft.Icon(ft.Icons.ADD_ROUNDED, size=14, color=t.TEXT_DIM),
                    ft.Text("Add set", size=12, color=t.TEXT_DIM),
                ],
                spacing=4,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            padding=ft.Padding.symmetric(vertical=7),
            border_radius=10,
            bgcolor=ft.Colors.with_opacity(0.03, "#FFFFFF"),
            on_click=self._add_set,
        )
        self.refresh_count(update=False)
        self.control = t.glass(
            ft.Column(
                [
                    header,
                    self.note.panel,
                    ft.Container(ft.Row(columns, spacing=8), padding=ft.Padding.only(left=4, right=4, top=6)),
                    self.rows_col,
                    add_set,
                ],
                spacing=6,
            ),
            padding=14,
            radius=18,
        )

    def _append_row(self, weight) -> None:
        i = len(self.rows)
        prev = self.planned.last_sets[i] if i < len(self.planned.last_sets) else None
        row = SetRow(self, i + 1, weight, self.planned.reps, prev)
        self.rows.append(row)
        self.rows_col.controls.append(row.control)

    def refresh_count(self, update: bool = True) -> None:
        done = sum(r.done for r in self.rows)
        self.count.value = f"{done}/{len(self.rows)}"
        self.count.color = t.XP_GREEN if done and done == len(self.rows) else t.TEXT_DIM
        self.screen.refresh_progress()

    def _add_set(self, _e=None) -> None:
        self._append_row(self.rows[-1].weight)
        self.refresh_count()
        self.screen.page.update()

    def done_sets(self) -> list[tuple[int, int, float, int]]:
        out = []
        for r in self.rows:
            if r.done and r.reps > 0:
                out.append((self.planned.exercise_id, r.set_no, r.weight, r.reps))
        return out


class LiftScreen:
    def __init__(self, app, routine):
        self.app = app
        self.page = app.page
        self.routine = routine
        self.start = datetime.now()
        self.rest_until: datetime | None = None
        self.open = False
        self.wheels = wheel.WheelGroup(self.page)
        self.confirm_discard = False
        self.progress = ft.ProgressBar(
            value=0, bar_height=5, border_radius=3, color=t.XP_GREEN, bgcolor=t.TRACK
        )
        self.progress_text = t.label("", 11)
        self.blocks: list[ExerciseBlock] = []
        self.blocks = [ExerciseBlock(self, p) for p in app.game.lifting.plan(routine.id)]
        self.refresh_progress()

        self.clock = ft.Text("00:00", size=13, font_family="BodyBold", color=t.TEXT_DIM)
        self.close_btn = ft.TextButton(
            "Close", on_click=self._close_click, style=ft.ButtonStyle(color=t.TEXT_DIM)
        )
        self.rest_text = ft.Text("", size=16, font_family="BodyBold", color=t.TEXT)
        self.rest_bar = ft.Container(
            ft.Row(
                [
                    ft.Icon(ft.Icons.TIMER_OUTLINED, color=t.ACCENT_2),
                    self.rest_text,
                    ft.Container(expand=True),
                    ft.TextButton("Skip", on_click=self._skip_rest),
                ],
                spacing=10,
            ),
            padding=ft.Padding.symmetric(horizontal=16, vertical=8),
            border_radius=16,
            bgcolor="#221D3D",
            border=ft.Border.all(1, ft.Colors.with_opacity(0.4, t.ACCENT_2)),
            visible=False,
        )
        finish = ft.Container(
            ft.Row(
                [
                    ft.Icon(ft.Icons.CHECK_ROUNDED, size=16, color="#FFFFFF"),
                    ft.Text("Finish", size=14, font_family="BodyBold", color="#FFFFFF"),
                ],
                spacing=4,
                tight=True,
            ),
            padding=ft.Padding.symmetric(horizontal=14, vertical=8),
            border_radius=20,
            gradient=ft.LinearGradient(colors=[t.ACCENT, t.ACCENT_2]),
            shadow=ft.BoxShadow(
                blur_radius=16, spread_radius=-4, color=ft.Colors.with_opacity(0.6, t.ACCENT)
            ),
            on_click=self._finish,
        )
        header = ft.Column(
            [
                ft.Row(
                    [
                        self.close_btn,
                        ft.Column(
                            [t.title(routine.name, 20), self.clock],
                            spacing=0,
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            expand=True,
                        ),
                        finish,
                    ],
                ),
                ft.Row([self.progress_text], alignment=ft.MainAxisAlignment.END),
                self.progress,
            ],
            spacing=4,
        )
        body = ft.Column(
            [header, *[b.control for b in self.blocks], ft.Container(height=70)],
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )
        self.layer = ft.Container(
            left=0,
            top=0,
            right=0,
            bottom=0,
            content=ft.Stack(
                [
                    t.background(),
                    ft.SafeArea(
                        ft.Container(
                            ft.Stack(
                                [
                                    ft.Column(
                                        [ft.GestureDetector(body, on_tap=self.wheels.close, expand=True)],
                                        expand=True,
                                    ),
                                    ft.Container(self.rest_bar, left=0, right=0, bottom=6),
                                ],
                                expand=True,
                            ),
                            padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                            alignment=ft.Alignment.TOP_CENTER,
                            expand=True,
                        ),
                        expand=True,
                    ),
                ],
                expand=True,
            ),
            opacity=0.0,
            animate_opacity=ft.Animation(300),
        )

    def refresh_progress(self) -> None:
        rows = [r for b in self.blocks for r in b.rows]
        done = sum(r.done for r in rows)
        self.progress.value = done / len(rows) if rows else 0
        self.progress_text.value = f"{done} OF {len(rows)} SETS"

    # ---------- timers ----------

    def start_rest(self) -> None:
        self.rest_until = datetime.now() + timedelta(seconds=rules.REST_SECONDS)
        self._render()
        self.page.update()

    def _skip_rest(self, _e=None) -> None:
        self.rest_until = None
        self._render()
        self.page.update()

    def _render(self) -> None:
        mins, secs = divmod(int((datetime.now() - self.start).total_seconds()), 60)
        self.clock.value = f"{mins:02d}:{secs:02d}"
        if self.rest_until:
            left = (self.rest_until - datetime.now()).total_seconds()
            if left <= 0:
                self.rest_until = None
            else:
                m, s = divmod(int(left), 60)
                self.rest_text.value = f"Rest {m}:{s:02d}"
        self.rest_bar.visible = self.rest_until is not None

    async def _tick(self) -> None:
        while self.open:
            self._render()
            self.page.update()
            await asyncio.sleep(1)

    # ---------- buttons ----------

    def _close_click(self, _e=None) -> None:
        anything = any(b.done_sets() for b in self.blocks)
        if anything and not self.confirm_discard:  # ask once before throwing sets away
            self.confirm_discard = True
            self.close_btn.content = "Discard?"
            self.close_btn.style = ft.ButtonStyle(color=t.LOSS_RED)
            self.page.update()
            return
        self.hide()

    def _finish(self, _e=None) -> None:
        sets = [s for b in self.blocks for s in b.done_sets()]
        if not sets:
            self.app.toast("Tick ✓ at least one set first", t.LOSS_RED, ft.Icons.ERROR_OUTLINE_ROUNDED)
            return
        before = self.app.game.status()
        report = self.app.game.lifting.finish(self.routine.name, self.start, datetime.now(), sets)
        self.hide()
        self.app.after_xp_change(before)
        if report.prs:
            self.app.toast(
                f"New PR! {', '.join(report.prs)}  +{report.pr_xp} XP", t.GOLD, ft.Icons.EMOJI_EVENTS_ROUNDED
            )
        else:
            self.app.toast(
                f"{self.routine.name} saved · {len(sets)} sets", t.XP_GREEN, ft.Icons.CHECK_ROUNDED
            )

    # ---------- open / close ----------

    async def show(self) -> None:
        self.open = True
        if self.page.navigation_bar:
            self.page.navigation_bar.visible = False
        self.page.overlay.append(self.layer)
        self.page.update()
        await asyncio.sleep(0.03)
        self.layer.opacity = 1.0
        self.page.update()
        await self._tick()

    def hide(self) -> None:
        self.open = False
        if self.layer in self.page.overlay:
            self.page.overlay.remove(self.layer)
        if self.page.navigation_bar:
            self.page.navigation_bar.visible = True
        self.app.lift = None
        self.page.update()


def start_routine(app, routine) -> None:
    if getattr(app, "lift", None):
        return
    app.lift = LiftScreen(app, routine)
    app.page.run_task(app.lift.show)
