"""Gym log UI (v1.4): the routine editor and the full-screen live workout.

Live workout: each exercise shows what you did last time and the +5 lb hint,
sets come pre-filled, you tick ✓ per set, a rest timer runs between sets, and
Finish saves only the ticked sets (as a lifting workout + its sets).
"""

import asyncio
from datetime import datetime, timedelta

import flet as ft

from life_up.core import lifting as rules
from life_up.ui import theme as t

# ---------- routine editor ----------


def open_routine_editor(app, routine=None) -> None:
    """Dialog to create or edit a routine. `routine` is a RoutineView or None."""
    lifting = app.game.lifting
    name = t.text_field("Routine name, e.g. Push day", value=routine.name if routine else None)
    rows = ft.Column(
        spacing=14 if app.mobile else 8, tight=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH
    )
    new_ex = t.text_field("New exercise, e.g. Hip Thrust", expand=True)

    def exercise_options():
        return [ft.DropdownOption(key=str(i), text=n) for i, n in lifting.exercises()]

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
        n_sets = t.text_field("Sets", value=str(sets), width=70, input_filter=ft.NumbersOnlyInputFilter())
        n_reps = t.text_field("Reps", value=str(reps), width=70, input_filter=ft.NumbersOnlyInputFilter())
        remove = ft.IconButton(
            ft.Icons.REMOVE_CIRCLE_OUTLINE_ROUNDED,
            icon_color=t.TEXT_DIM,
            icon_size=20,
            on_click=lambda e: (rows.controls.remove(row), app.page.update()),
        )
        if app.mobile:  # phone: exercise on its own line, then sets / reps
            row = ft.Column(
                [pick, ft.Row([n_sets, ft.Text("×", color=t.TEXT_DIM), n_reps, remove], spacing=6)],
                spacing=6,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            )
        else:
            row = ft.Row([pick, n_sets, n_reps, remove], spacing=6)
        row.data = (pick, n_sets, n_reps)
        rows.controls.append(row)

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
            pick, n_sets, n_reps = r.data
            if pick.value:
                items.append((int(pick.value), int(n_sets.value or 3), int(n_reps.value or 10)))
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
                width=None if app.mobile else 460,
            ),
            actions=actions,
        )
    )


# ---------- live workout ----------


class SetRow:
    def __init__(self, screen, set_no: int, weight: float | None, reps: int):
        self.screen = screen
        self.set_no = set_no
        self.weight = t.text_field(
            "lb",
            value=f"{weight:g}" if weight else None,
            width=84,
            input_filter=ft.InputFilter(r"^[0-9]*\.?[0-9]*$"),
            text_align=ft.TextAlign.CENTER,
        )
        self.reps = t.text_field(
            "reps",
            value=str(reps),
            width=70,
            input_filter=ft.NumbersOnlyInputFilter(),
            text_align=ft.TextAlign.CENTER,
        )
        self.check = t.check(False, self._ticked)
        self.control = ft.Row(
            [
                ft.Container(t.label(f"Set {set_no}", 12), width=48),
                self.weight,
                ft.Text("×", color=t.TEXT_DIM),
                self.reps,
                ft.Container(expand=True),
                self.check,
            ],
            spacing=8,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

    @property
    def done(self) -> bool:
        return bool(self.check.value)

    def values(self) -> tuple[float, int] | None:
        try:
            return float(self.weight.value or 0), int(self.reps.value or 0)
        except ValueError:
            return None

    def _ticked(self, e) -> None:
        if e.control.value:
            self.screen.start_rest()


class ExerciseBlock:
    def __init__(self, screen, planned):
        self.screen = screen
        self.planned = planned
        start_weight = planned.suggested or (planned.last_sets[0][0] if planned.last_sets else None)
        self.rows = [SetRow(screen, i + 1, start_weight, planned.reps) for i in range(planned.sets)]
        self.rows_col = ft.Column([r.control for r in self.rows], spacing=6)
        last = rules.format_sets(planned.last_sets) if planned.last_sets else "First time, pick a weight"
        hint = None
        if (
            planned.suggested
            and planned.last_sets
            and planned.suggested > max(w for w, _ in planned.last_sets)
        ):
            hint = t.pill(f"Try {planned.suggested:g} lb (+{rules.WEIGHT_STEP_LB})", t.XP_GREEN)
        self.control = t.glass(
            ft.Column(
                [
                    ft.Row(
                        [
                            ft.Column(
                                [
                                    t.title(planned.exercise, 20),
                                    t.dim(f"Target {planned.sets}×{planned.reps} · Last: {last}", 12),
                                ],
                                spacing=2,
                                expand=True,
                            ),
                            hint or ft.Container(),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    ),
                    self.rows_col,
                    ft.TextButton("Add set", icon=ft.Icons.ADD_ROUNDED, on_click=self._add_set),
                ],
                spacing=8,
            ),
            radius=18,
        )

    def _add_set(self, _e=None) -> None:
        prev = self.rows[-1].values() if self.rows else None
        row = SetRow(self.screen, len(self.rows) + 1, prev[0] if prev else None, self.planned.reps)
        self.rows.append(row)
        self.rows_col.controls.append(row.control)
        self.screen.page.update()

    def done_sets(self) -> list[tuple[int, int, float, int]]:
        out = []
        for r in self.rows:
            v = r.values()
            if r.done and v and v[1] > 0:
                out.append((self.planned.exercise_id, r.set_no, v[0], v[1]))
        return out


class LiftScreen:
    def __init__(self, app, routine):
        self.app = app
        self.page = app.page
        self.routine = routine
        self.start = datetime.now()
        self.rest_until: datetime | None = None
        self.open = False
        self.confirm_discard = False
        self.blocks = [ExerciseBlock(self, p) for p in app.game.lifting.plan(routine.id)]

        self.clock = ft.Text("00:00", size=15, font_family="BodyBold", color=t.TEXT_DIM)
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
        header = ft.Row(
            [
                self.close_btn,
                ft.Column(
                    [t.title(routine.name, 22), self.clock],
                    spacing=0,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    expand=True,
                ),
                ft.FilledButton("Finish", icon=ft.Icons.CHECK_ROUNDED, on_click=self._finish),
            ],
        )
        body = ft.Column(
            [header, *[b.control for b in self.blocks], ft.Container(height=70)],
            spacing=14,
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
                                    ft.Column([body], expand=True),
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
