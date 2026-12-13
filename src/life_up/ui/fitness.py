"""Fitness screen: workout calendar, today's training, PT log, calories, weight and Apple Health sync."""

import calendar
from datetime import date, datetime

import flet as ft
import flet.canvas as cv

from life_up.core import lifting as lift_rules
from life_up.ui import theme as t
from life_up.ui.lift import open_routine_editor, start_routine

KIND_LABELS = {"cardio": "Cardio", "lifting": "Lifting", "other": "Other"}


def build_fitness(app) -> ft.Control:
    today = date.today()
    month = app.ui_state.setdefault("fit_month", (today.year, today.month))
    selected = app.ui_state.setdefault("fit_day", today)

    tiles = _tiles(app)
    routines = _routines_card(app)
    progress = _progress_card(app)
    cal = _calendar_card(app, month, selected)
    day_card = _day_card(app, selected)
    pt = _pt_card(app, selected)
    energy = _energy_card(app)
    weight = _weight_card(app)
    sync = _sync_card(app)
    app.reveal(tiles, routines, progress, cal, day_card, pt, energy, weight, sync)
    if app.mobile:  # phone: one card under another
        return ft.Column(
            [tiles, routines, cal, day_card, progress, pt, energy, weight, sync, ft.Container(height=8)],
            spacing=14,
            expand=True,
            scroll=ft.ScrollMode.AUTO,
        )
    return ft.Column(
        [
            tiles,
            ft.Row([routines, progress], spacing=18, vertical_alignment=ft.CrossAxisAlignment.START),
            ft.Row(
                [ft.Container(cal, width=420), day_card],
                spacing=18,
                vertical_alignment=ft.CrossAxisAlignment.START,
            ),
            ft.Row([pt, energy], spacing=18, vertical_alignment=ft.CrossAxisAlignment.START),
            weight,
            sync,
        ],
        spacing=18,
        expand=True,
        scroll=ft.ScrollMode.AUTO,
    )


# ---------- gym log: routines and progression (v1.4) ----------


def _routines_card(app) -> ft.Control:
    routines = app.game.lifting.routines()
    rows = []
    for r in routines:
        plan = " · ".join(f"{i.exercise} {i.sets}×{i.reps}" for i in r.items)
        rows.append(
            t.row_tile(
                ft.Row(
                    [
                        ft.Column(
                            [
                                ft.Text(r.name, size=16, font_family="BodyBold", color=t.TEXT),
                                t.dim(plan, 12),
                            ],
                            spacing=2,
                            expand=True,
                        ),
                        ft.IconButton(
                            ft.Icons.EDIT_OUTLINED,
                            icon_size=18,
                            icon_color=t.TEXT_DIM,
                            tooltip="Edit",
                            on_click=lambda e, r=r: open_routine_editor(app, r),
                        ),
                        ft.FilledButton(
                            "Start",
                            icon=ft.Icons.PLAY_ARROW_ROUNDED,
                            on_click=lambda e, r=r: start_routine(app, r),
                        ),
                    ],
                    spacing=8,
                )
            )
        )
    return t.glass(
        ft.Column(
            [
                t.section_header(
                    ft.Icons.LIST_ALT_ROUNDED,
                    "Routines",
                    t.LIFT_RED,
                    ft.TextButton(
                        "New", icon=ft.Icons.ADD_ROUNDED, on_click=lambda e: open_routine_editor(app)
                    ),
                ),
                *(
                    rows
                    or [
                        t.dim(
                            "Save a routine once (e.g. Push day: Chest Press 3×8, Tricep Machine 3×12), "
                            "then tap Start at the gym.",
                            12,
                        )
                    ]
                ),
            ],
            spacing=10,
        ),
        expand=not app.mobile,
    )


def _progress_card(app) -> ft.Control:
    lifting = app.game.lifting
    logged = lifting.logged_exercises()
    header = t.section_header(ft.Icons.TRENDING_UP_ROUNDED, "Progress", t.XP_GREEN)
    if not logged:
        return t.glass(
            ft.Column(
                [header, t.dim("Finish a gym session and your weights per exercise show up here.", 12)],
                spacing=10,
            ),
            expand=not app.mobile,
        )
    ids = [i for i, _ in logged]
    current = app.ui_state.get("lift_ex")
    if current not in ids:
        current = ids[0]
    history = lifting.history(current)
    pick = ft.Dropdown(
        value=str(current),
        options=[ft.DropdownOption(key=str(i), text=n) for i, n in logged],
        dense=True,
        border_radius=12,
        border_color=t.GLASS_BORDER,
        width=200,
        on_select=lambda e: app.set_ui("lift_ex", int(e.control.value)),
    )
    best = max(history, key=lambda h: h[2])
    last = lifting.last_sets(current)
    chart = cv.Canvas(height=150)

    def draw(width: float, height: float):
        shapes = []
        if len(history) >= 2:
            pad = 24
            lo = min(min(h[1] for h in history), min(h[2] for h in history)) * 0.95
            hi = max(h[2] for h in history) * 1.05
            n = len(history)

            def xy(i, v):
                return pad + (width - 2 * pad) * i / (n - 1), pad + (height - 2 * pad) * (
                    1 - (v - lo) / (hi - lo)
                )

            for key, color in ((2, t.XP_GREEN), (1, t.LIFT_RED)):
                pts = [xy(i, h[key]) for i, h in enumerate(history)]
                path = [cv.Path.MoveTo(*pts[0])] + [cv.Path.LineTo(x, y) for x, y in pts[1:]]
                shapes.append(
                    cv.Path(path, paint=ft.Paint(color=color, stroke_width=3, style=ft.PaintingStyle.STROKE))
                )
                shapes += [cv.Circle(x, y, 3.5, paint=ft.Paint(color=color)) for x, y in pts]
        else:
            shapes.append(
                cv.Text(
                    10, height / 2 - 8, "Log it twice to see a trend.", style=ft.TextStyle(color=t.TEXT_DIM)
                )
            )
        chart.shapes = shapes
        chart.update()

    chart.on_resize = lambda e: draw(e.width, e.height)
    return t.glass(
        ft.Column(
            [
                ft.Row([header, pick], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, wrap=True),
                ft.Row(
                    [
                        t.pill(f"Best {best[1]:g} lb", t.LIFT_RED),
                        t.pill(f"Est. 1RM {best[2]:g} lb", t.XP_GREEN),
                    ],
                    spacing=8,
                ),
                chart,
                t.dim(f"Last time: {lift_rules.format_sets(last)}", 12),
            ],
            spacing=10,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        ),
        expand=not app.mobile,
    )


# ---------- top tiles ----------


def _tiles(app) -> ft.Control:
    fit = app.game.fitness
    week = fit.week_summary()
    today_energy = fit.energy(1)[0]
    weights = fit.weights(60)

    def tile(icon, color, caption, value, note):
        return t.glass(
            ft.Row(
                [
                    t.icon_badge(icon, color, 42),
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

    if weights:
        latest = weights[-1][1]
        change = latest - weights[0][1]
        weight_note = (
            f"{change:+.1f} lb over {(weights[-1][0] - weights[0][0]).days} days"
            if len(weights) > 1
            else "First weigh-in"
        )
        weight_value = f"{latest:.1f} lb"
    else:
        weight_value, weight_note = "--", "Log your weight below"
    return (ft.Column if app.mobile else ft.Row)(
        [
            tile(
                ft.Icons.FITNESS_CENTER_ROUNDED,
                t.LIFT_RED,
                "This week",
                f"{week['workouts']} workouts",
                f"{week['cardio']} cardio · {week['lifting']} lifting · {int(week['minutes'])} min",
            ),
            tile(
                ft.Icons.LOCAL_FIRE_DEPARTMENT_ROUNDED,
                t.FIRE,
                "Today's calories",
                f"{int(today_energy.active)} active",
                f"{int(today_energy.total)} kcal total",
            ),
            tile(ft.Icons.MONITOR_WEIGHT_ROUNDED, t.ACCENT_2, "Weight", weight_value, weight_note),
        ],
        spacing=12 if app.mobile else 14,
    )


# ---------- calendar ----------


def _calendar_card(app, month: tuple[int, int], selected: date) -> ft.Control:
    year, mon = month
    days = app.game.fitness.calendar_month(year, mon)
    today = date.today()

    def shift(step):
        y, m = year, mon + step
        if m == 0:
            y, m = y - 1, 12
        elif m == 13:
            y, m = y + 1, 1
        app.ui_state["fit_month"] = (y, m)
        app.refresh()

    def pick(d):
        app.ui_state["fit_day"] = d
        app.refresh()

    cell_w = 40 if app.mobile else 46

    def cell(d: date | None) -> ft.Control:
        if d is None:
            return ft.Container(width=cell_w, height=42)
        info = days.get(d)
        kind = info.kind if info else None
        bg, gradient, text_color = None, None, t.TEXT_DIM
        if kind == "both":
            gradient = ft.LinearGradient(
                begin=ft.Alignment.TOP_LEFT,
                end=ft.Alignment.BOTTOM_RIGHT,
                colors=[t.CARDIO_BLUE, t.CARDIO_BLUE, t.LIFT_RED, t.LIFT_RED],
                stops=[0, 0.5, 0.5, 1],
            )
            text_color = "#FFFFFF"
        elif kind:
            bg, text_color = t.KIND_COLORS[kind], "#FFFFFF"
        border = (
            ft.Border.all(2, "#FFFFFF")
            if d == selected
            else (ft.Border.all(1.5, t.ACCENT_2) if d == today else None)
        )
        dot = ft.Container(
            width=6, height=6, border_radius=6, bgcolor=t.PT_GREEN, visible=bool(info and info.pt)
        )
        return ft.Container(
            content=ft.Column(
                [ft.Text(str(d.day), size=14, font_family="BodyBold", color=text_color), dot],
                spacing=1,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            width=cell_w,
            height=42,
            border_radius=10,
            bgcolor=None if gradient else (bg or ft.Colors.with_opacity(0.04, "#FFFFFF")),
            gradient=gradient,
            border=border,
            alignment=ft.Alignment.CENTER,
            shadow=ft.BoxShadow(blur_radius=12, color=ft.Colors.with_opacity(0.45, bg or t.ACCENT))
            if kind
            else None,
            on_click=lambda e, d=d: pick(d),
            tooltip=f"{int(info.minutes)} min" if info and info.minutes else None,
        )

    weeks = calendar.Calendar(firstweekday=0).monthdatescalendar(year, mon)
    grid = [
        ft.Row(
            [t.label(x, 10) for x in ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")],
            alignment=ft.MainAxisAlignment.SPACE_AROUND,
        )
    ]
    for week in weeks:
        grid.append(
            ft.Row(
                [cell(d if d.month == mon else None) for d in week],
                alignment=ft.MainAxisAlignment.SPACE_AROUND,
            )
        )

    def legend(color, text):
        return ft.Row(
            [ft.Container(width=10, height=10, border_radius=3, bgcolor=color), t.dim(text, 11)],
            spacing=5,
            tight=True,
        )

    return t.glass(
        ft.Column(
            [
                ft.Row(
                    [
                        ft.Row(
                            [
                                t.icon_badge(ft.Icons.CALENDAR_MONTH_ROUNDED, t.CARDIO_BLUE, 32),
                                t.title(f"{calendar.month_name[mon]} {year}", 20),
                            ],
                            spacing=12,
                        ),
                        ft.Row(
                            [
                                ft.IconButton(
                                    ft.Icons.CHEVRON_LEFT_ROUNDED,
                                    icon_color=t.TEXT_DIM,
                                    on_click=lambda e: shift(-1),
                                ),
                                ft.IconButton(
                                    ft.Icons.CHEVRON_RIGHT_ROUNDED,
                                    icon_color=t.TEXT_DIM,
                                    on_click=lambda e: shift(1),
                                ),
                            ],
                            spacing=0,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                *grid,
                ft.Row(
                    [
                        legend(t.CARDIO_BLUE, "Cardio"),
                        legend(t.LIFT_RED, "Lifting"),
                        legend(t.KIND_COLORS["other"], "Other"),
                        legend(t.PT_GREEN, "PT"),
                    ],
                    spacing=14,
                ),
            ],
            spacing=8,
        ),
        padding=None if app.mobile else 18,
    )


# ---------- selected day: workouts ----------


def _day_card(app, day: date) -> ft.Control:
    fit = app.game.fitness
    workouts = fit.workouts(day, day)
    name = t.text_field("Workout, e.g. Push day, Run", expand=True)
    kind = ft.Dropdown(
        value="lifting",
        width=None if app.mobile else 130,
        expand=app.mobile,
        dense=True,
        border_radius=14,
        filled=True,
        fill_color=ft.Colors.with_opacity(0.05, "#FFFFFF"),
        border_color=t.GLASS_BORDER,
        options=[ft.DropdownOption(key=k, text=v) for k, v in KIND_LABELS.items()],
    )
    minutes = t.text_field("Min", width=80, input_filter=ft.NumbersOnlyInputFilter())
    kcal = t.text_field("kcal", width=90, input_filter=ft.NumbersOnlyInputFilter())

    def add(_e=None):
        if not name.value.strip() or not minutes.value:
            app.toast("Give the workout a name and minutes", t.LOSS_RED, ft.Icons.ERROR_OUTLINE_ROUNDED)
            return
        before = app.game.status()
        start = datetime.combine(day, datetime.now().time()) if day != date.today() else None
        fit.add_workout(
            name.value,
            kind.value,
            float(minutes.value),
            float(kcal.value) if kcal.value else None,
            start=start,
        )
        app.after_xp_change(before)

    name.on_submit = add

    def delete(wid):
        before = app.game.status()
        fit.delete_workout(wid)
        app.after_xp_change(before)

    rows = []
    gym = app.game.lifting.summaries([w.id for w in workouts])  # sets logged in the gym log
    for w in workouts:
        color = t.KIND_COLORS[w.kind]
        details = [f"{int(w.minutes)} min"]
        if w.active_kcal:
            details.append(f"{int(w.active_kcal)} kcal")
        if w.distance_km:
            details.append(f"{w.distance_km * 0.621371:.2f} mi")
        rows.append(
            t.row_tile(
                ft.Row(
                    [
                        ft.Container(width=4, height=34, border_radius=4, bgcolor=color),
                        ft.Column(
                            [
                                ft.Text(w.activity, size=15, font_family="BodyBold", color=t.TEXT),
                                t.dim(f"{w.start:%I:%M %p} · " + " · ".join(details), 12),
                                *([t.dim(gym[w.id], 12)] if w.id in gym else []),
                            ],
                            spacing=0,
                            expand=True,
                        ),
                        t.pill(KIND_LABELS[w.kind].upper(), color),
                        ft.Icon(
                            ft.Icons.WATCH_ROUNDED,
                            color=t.TEXT_DIM,
                            size=16,
                            tooltip="From Apple Watch",
                            visible=w.source != "manual",
                        ),
                        ft.IconButton(
                            ft.Icons.DELETE_OUTLINE_ROUNDED,
                            icon_size=18,
                            icon_color=t.TEXT_DIM,
                            tooltip="Delete",
                            on_click=lambda e, wid=w.id: delete(wid),
                        ),
                    ],
                    spacing=10,
                )
            )
        )
    heading = "Today" if day == date.today() else day.strftime("%A, %b %d")
    return t.glass(
        ft.Column(
            [
                t.section_header(ft.Icons.FITNESS_CENTER_ROUNDED, f"Workouts · {heading}", t.LIFT_RED),
                *(rows or [t.dim("No workouts logged for this day.")]),
                *(
                    [ft.Row([name, t.add_button(add)]), ft.Row([kind, minutes, kcal], spacing=8)]
                    if app.mobile
                    else [ft.Row([name, kind, minutes, kcal, t.add_button(add)])]
                ),
                t.dim(
                    "XP: 1 per workout minute (max 120 a day). Apple Watch workouts show up here after a sync.",
                    11,
                ),
            ],
            spacing=10,
        ),
        expand=not app.mobile,
    )


# ---------- PT ----------


def _pt_card(app, day: date) -> ft.Control:
    fit = app.game.fitness
    name = t.text_field("Exercise, e.g. Clamshells", expand=True)
    sets = t.text_field("Sets", width=70, input_filter=ft.NumbersOnlyInputFilter())
    reps = t.text_field("Reps", width=70, input_filter=ft.NumbersOnlyInputFilter())

    def log(exercise: str, s: str | None = None, r: str | None = None):
        before = app.game.status()
        fit.add_pt(exercise, int(s) if s else None, int(r) if r else None, day=day)
        app.after_xp_change(before)

    def add(_e=None):
        if name.value.strip():
            log(name.value, sets.value, reps.value)

    name.on_submit = add

    def delete(pid):
        before = app.game.status()
        fit.delete_pt(pid)
        app.after_xp_change(before)

    favourites = [
        ft.Container(
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.ADD_ROUNDED, size=14, color=t.PT_GREEN),
                    ft.Text(n, size=12, color=t.TEXT, font_family="BodyMedium"),
                ],
                spacing=4,
                tight=True,
            ),
            padding=ft.Padding.symmetric(horizontal=10, vertical=5),
            border_radius=20,
            border=ft.Border.all(1, ft.Colors.with_opacity(0.4, t.PT_GREEN)),
            bgcolor=ft.Colors.with_opacity(0.08, t.PT_GREEN),
            on_click=lambda e, n=n: log(n),
            tooltip="Log again",
        )
        for n in fit.pt_favourites()
    ]
    rows = [
        t.row_tile(
            ft.Row(
                [
                    ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, color=t.PT_GREEN, size=20),
                    ft.Text(p.name, size=15, font_family="BodyMedium", color=t.TEXT, expand=True),
                    t.dim(f"{p.sets or '-'} x {p.reps or '-'}"),
                    ft.IconButton(
                        ft.Icons.DELETE_OUTLINE_ROUNDED,
                        icon_size=18,
                        icon_color=t.TEXT_DIM,
                        on_click=lambda e, pid=p.id: delete(pid),
                    ),
                ]
            )
        )
        for p in fit.pt_logs(day)
    ]
    return t.glass(
        ft.Column(
            [
                t.section_header(ft.Icons.SELF_IMPROVEMENT_ROUNDED, "Physical therapy", t.PT_GREEN),
                ft.Row(favourites, wrap=True, spacing=8, run_spacing=8)
                if favourites
                else t.dim("Exercises you log show up here as one-tap buttons.", 12),
                *(rows or [t.dim("Nothing logged for this day yet.")]),
                ft.Row([name, sets, reps, t.add_button(add)]),
                t.dim("XP: 10 per exercise (max 40 a day).", 11),
            ],
            spacing=10,
        ),
        expand=not app.mobile,
    )


# ---------- calories ----------


def _energy_card(app) -> ft.Control:
    fit = app.game.fitness
    days = fit.energy(14)
    peak = max([d.total for d in days] + [1])
    max_h = 130

    def column(d):
        total_h = max(3, d.total / peak * max_h)
        active_h = d.active / peak * max_h
        return ft.Column(
            [
                ft.Container(
                    width=14,
                    height=total_h,
                    border_radius=ft.BorderRadius.only(top_left=5, top_right=5),
                    bgcolor=ft.Colors.with_opacity(0.16, "#FFFFFF"),
                    alignment=ft.Alignment.BOTTOM_CENTER,
                    tooltip=f"{int(d.active)} active / {int(d.total)} total kcal",
                    content=ft.Container(
                        width=14,
                        height=active_h,
                        border_radius=5,
                        gradient=ft.LinearGradient(
                            begin=ft.Alignment.BOTTOM_CENTER,
                            end=ft.Alignment.TOP_CENTER,
                            colors=["#EA580C", t.FIRE],
                        ),
                    ),
                ),
                t.dim(d.day.strftime("%d"), 10),
            ],
            spacing=4,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.END,
        )

    today = days[-1]
    active = t.text_field(
        "kcal",
        width=None if app.mobile else 120,
        expand=app.mobile,
        label="Active kcal",
        value=str(int(today.active)) if today.active else None,
        input_filter=ft.NumbersOnlyInputFilter(),
    )
    basal = t.text_field(
        "kcal",
        width=None if app.mobile else 120,
        expand=app.mobile,
        label="Resting kcal",
        value=str(int(today.basal)) if today.basal else None,
        input_filter=ft.NumbersOnlyInputFilter(),
    )

    def save(_e=None):
        before = app.game.status()
        fit.set_energy(float(active.value or 0), float(basal.value or 0))
        app.after_xp_change(before)

    avg_active = sum(d.active for d in days[:-1]) / 13
    return t.glass(
        ft.Column(
            [
                t.section_header(
                    ft.Icons.LOCAL_FIRE_DEPARTMENT_ROUNDED,
                    "Calories, 14 days",
                    t.FIRE,
                    ft.Row([t.pill("active", t.FIRE), t.pill("total", t.TEXT_DIM)]),
                ),
                ft.Container(
                    ft.Row(
                        [column(d) for d in days],
                        alignment=ft.MainAxisAlignment.SPACE_AROUND,
                        vertical_alignment=ft.CrossAxisAlignment.END,
                    ),
                    height=160,
                ),
                t.dim(
                    f"Average active: {int(avg_active)} kcal a day. XP: 10 per 100 active kcal (max 50).", 11
                ),
                ft.Row(
                    ([] if app.mobile else [t.dim("Today by hand:", 12)])
                    + [active, basal, ft.FilledButton("Save", on_click=save)],
                    spacing=8,
                ),
            ],
            spacing=10,
        ),
        expand=not app.mobile,
    )


# ---------- weight ----------


def _weight_card(app) -> ft.Control:
    fit = app.game.fitness
    points = fit.weights(90)
    field = t.text_field("Weight (lb)", width=130, input_filter=ft.InputFilter(r"^[0-9]*\.?[0-9]*$"))

    def save(_e=None):
        if field.value:
            fit.set_weight(float(field.value))
            app.toast(f"Logged {float(field.value):.1f} lb", t.ACCENT_2, ft.Icons.MONITOR_WEIGHT_ROUNDED)
            app.refresh()

    field.on_submit = save
    # Fixed height, full width (the Column below stretches it). No expand=True here: inside a
    # scrolling page that asks for infinite height, which debug builds (iPhone via Xcode) reject.
    chart = cv.Canvas(height=170)

    def draw(width: float, height: float):
        shapes = []
        if len(points) >= 2:
            lo = min(w for _, w in points) - 1
            hi = max(w for _, w in points) + 1
            first, last = points[0][0], points[-1][0]
            span = max(1, (last - first).days)
            pad = 30

            def xy(d, w):
                return (
                    pad + (d - first).days / span * (width - pad * 2),
                    10 + (hi - w) / (hi - lo) * (height - 30),
                )

            coords = [xy(d, w) for d, w in points]
            area = (
                [cv.Path.MoveTo(coords[0][0], height - 20)]
                + [cv.Path.LineTo(x, y) for x, y in coords]
                + [cv.Path.LineTo(coords[-1][0], height - 20), cv.Path.Close()]
            )
            shapes.append(
                cv.Path(
                    area,
                    paint=ft.Paint(
                        gradient=ft.PaintLinearGradient(
                            (0, 0),
                            (0, height),
                            [ft.Colors.with_opacity(0.35, t.ACCENT_2), ft.Colors.with_opacity(0, t.ACCENT_2)],
                        )
                    ),
                )
            )
            line = [cv.Path.MoveTo(*coords[0])] + [cv.Path.LineTo(x, y) for x, y in coords[1:]]
            shapes.append(
                cv.Path(
                    line,
                    paint=ft.Paint(
                        color=t.ACCENT_2,
                        stroke_width=3,
                        style=ft.PaintingStyle.STROKE,
                        stroke_join=ft.StrokeJoin.ROUND,
                    ),
                )
            )
            for x, y in coords:
                shapes.append(cv.Circle(x, y, 3.5, paint=ft.Paint(color="#FFFFFF")))
            for d, w in (points[0], points[-1]):
                x, y = xy(d, w)
                shapes.append(
                    cv.Text(
                        x - 18,
                        y - 24,
                        f"{w:.1f}",
                        style=ft.TextStyle(size=11, color=t.TEXT, font_family="BodyBold"),
                    )
                )
                shapes.append(
                    cv.Text(
                        x - 18,
                        height - 16,
                        d.strftime("%b %d"),
                        style=ft.TextStyle(size=10, color=t.TEXT_DIM),
                    )
                )
        else:
            shapes.append(
                cv.Text(
                    20,
                    height / 2 - 8,
                    "Log two weigh-ins to see your trend line.",
                    style=ft.TextStyle(size=13, color=t.TEXT_DIM),
                )
            )
        chart.shapes = shapes
        chart.update()

    chart.on_resize = lambda e: draw(e.width, e.height)
    log_row = ft.Row([field, ft.FilledButton("Log", on_click=save)], spacing=8)
    return t.glass(
        ft.Column(
            [
                t.section_header(
                    ft.Icons.MONITOR_WEIGHT_ROUNDED,
                    "Weight, 90 days",
                    t.ACCENT_2,
                    None if app.mobile else log_row,
                ),
                chart,
                *([log_row] if app.mobile else []),
            ],
            spacing=10,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
    )


# ---------- Apple Health sync ----------


def _sync_card(app) -> ft.Control:
    if app.healthkit:
        return _iphone_sync_card(app)
    folder = app.health_inbox
    last = app.ui_state.get("last_sync")
    status = f"Last sync: {last:%b %d, %I:%M %p}" if last else "Not synced yet this session"
    return t.glass(
        ft.Column(
            [
                t.section_header(
                    ft.Icons.WATCH_ROUNDED,
                    "Apple Health sync" if app.mobile else "Apple Watch / Apple Health sync",
                    t.ACCENT,
                    None if app.mobile else t.pill(status, t.ACCENT),
                ),
                *([t.pill(status, t.ACCENT)] if app.mobile else []),
                t.dim(
                    "Apple doesn't let Mac apps read Health directly, so your iPhone sends files. "
                    "Life Up checks this folder every few minutes and imports anything new:",
                    12,
                ),
                ft.Container(
                    ft.Text(
                        str(folder), size=12, font_family="BodyMedium", color=t.ACCENT_2, selectable=True
                    ),
                    padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                    border_radius=10,
                    bgcolor=ft.Colors.with_opacity(0.05, "#FFFFFF"),
                ),
                ft.Row(
                    [
                        ft.FilledButton(
                            "Sync now", icon=ft.Icons.SYNC_ROUNDED, on_click=lambda e: app.sync_health()
                        ),
                        ft.OutlinedButton(
                            "Import Health export (.zip)",
                            icon=ft.Icons.UPLOAD_FILE_ROUNDED,
                            on_click=app.pick_health_file,
                        ),
                    ],
                    spacing=10,
                    run_spacing=10,
                    wrap=True,
                ),
                t.dim(
                    "Automatic: Health Auto Export app › automation › JSON › iCloud Drive/Life Up.  "
                    "Manual: iPhone Health › your picture › Export All Health Data › import the zip here.",
                    11,
                ),
            ],
            spacing=10,
        )
    )


def _iphone_sync_card(app) -> ft.Control:
    """On iPhone the app reads Apple Health itself: no folders, no files."""
    last = app.ui_state.get("last_sync")
    status = f"Synced {last:%I:%M %p}" if last else "Syncing…"
    return t.glass(
        ft.Column(
            [
                t.section_header(
                    ft.Icons.FAVORITE_ROUNDED, "Apple Health", t.LOSS_RED, t.pill(status, t.XP_GREEN)
                ),
                t.dim(
                    "Workouts, calories and weight from your iPhone and Apple Watch come in by themselves "
                    "every time you open Life Up.",
                    12,
                ),
                ft.FilledButton(
                    "Sync now",
                    icon=ft.Icons.SYNC_ROUNDED,
                    on_click=lambda e: app.page.run_task(app.sync_iphone_health),
                ),
                t.dim(
                    "Nothing showing up? iPhone Settings › Health › Data Access & Devices › Life Up › Turn On All.",
                    11,
                ),
            ],
            spacing=10,
        )
    )
