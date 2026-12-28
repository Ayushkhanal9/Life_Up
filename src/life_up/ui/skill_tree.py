"""The Skills page (v2.1): a tree of 20 skills that branch out to 11 job roles.

Drag to pan and pinch to zoom. Pick one goal role: the branches it needs light
up and the rest of the tree dims. Nothing is locked, dim just means "not now".
Tap a skill or a role to open its details in a bottom sheet.

The data (branches, roles, positions) lives in core/skill_tree.py. The List tab
is the card list from ui/skills.py.
"""

import flet as ft
import flet.canvas as cv

from life_up.core import skill_tree as tree
from life_up.core.skills import TITLES
from life_up.ui import theme as t
from life_up.ui.skills import close_sheet, hours_text, icon_of, open_page, skill_card, skill_list

W, H = 760, 936
TOP = 64  # empty space above the drawing in tree.POS
GROUND = (384, 964)
SPLIT_NAME = 11  # longer names wrap onto two lines...
WIDE = {
    "Customer Work": 116,
    "Data Analysis": 112,
    "AI Engineer": 104,
    "Interviewing": 104,
}  # ...except these
BOX_W = {**WIDE, "Forward Deployed Engineer": 148}
THICK = {  # the trunk is thickest at the ground
    "Shell & Git": 22,
    "Python": 18,
    "SQL": 16,
    "APIs": 14,
    "AI Apps": 12,
    "IT Support": 12,
    "Data Analysis": 11,
    "Customer Work": 10,
    "Forward Deployed Engineer": 8,
}
BARK = ft.Colors.with_opacity(0.11, "#FFFFFF")
GOAL = t.GOLD
FIT_MARGIN = 0.97


def goal_role(app) -> tree.Role:
    name = app.game.setting("goal_role", tree.DEFAULT_GOAL)
    return tree.ROLE_BY_NAME.get(name, tree.ROLE_BY_NAME[tree.DEFAULT_GOAL])


def set_goal(app, role: tree.Role) -> None:
    app.game.set_setting("goal_role", role.name)
    app.ui_state["tree_at"] = role.name  # slide the tree over to the new goal
    close_sheet(app)
    app.toast(f"Goal: {role.name}", GOAL, ft.Icons.FLAG_ROUNDED)
    app.refresh()


def build_skills(app) -> ft.Control:
    skills = app.game.skills.all()
    view = app.ui_state.setdefault("skills_view", "tree")
    if app.entering:
        app.ui_state["tree_at"] = goal_role(app).name
    header = ft.Row(
        [
            ft.Row(
                [
                    ft.IconButton(
                        ft.Icons.ARROW_BACK_ROUNDED,
                        icon_color=t.TEXT,
                        tooltip="Back to Hero",
                        on_click=lambda e: open_page(app, None),
                    ),
                    t.title("Skills", 24),
                    t.label(f"{hours_text(sum(k.minutes for k in skills))} total", 10),
                ],
                spacing=6,
            ),
            _tabs(app, view),
        ],
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
    )
    if view == "list":
        needs = goal_role(app).needs
        return ft.Column([header, skill_list(app, skills, needs)], spacing=10, expand=True)
    return ft.Column(
        [header, _goal_card(app, skills), _tree(app, skills), ft.Container(height=2)], spacing=10, expand=True
    )


def _tabs(app, view: str) -> ft.Control:
    def tab(key: str, icon) -> ft.Control:
        on = key == view
        return ft.Container(
            ft.Icon(icon, size=18, color=t.TEXT if on else t.TEXT_DIM),
            padding=ft.Padding.symmetric(horizontal=14, vertical=7),
            border_radius=12,
            bgcolor=ft.Colors.with_opacity(0.35, t.ACCENT) if on else None,
            tooltip=key.capitalize(),
            on_click=lambda e: app.set_ui("skills_view", key),
        )

    return ft.Container(
        ft.Row(
            [tab("tree", ft.Icons.ACCOUNT_TREE_ROUNDED), tab("list", ft.Icons.VIEW_AGENDA_ROUNDED)],
            spacing=2,
            tight=True,
        ),
        border=ft.Border.all(1, t.GLASS_BORDER),
        border_radius=14,
        padding=2,
    )


def _goal_card(app, skills) -> ft.Control:
    role = goal_role(app)
    p = app.game.skills.roles()[role.name]
    menu = ft.PopupMenuButton(
        content=ft.Container(
            ft.Text("Change", size=13, font_family="BodyBold", color=t.ACCENT_2),
            padding=ft.Padding.symmetric(horizontal=8, vertical=6),
        ),
        tooltip="Pick another goal role",
        bgcolor="#1D1A31",
        items=[
            ft.PopupMenuItem(
                content=ft.Text(r.name, color=GOAL if r is role else t.TEXT),
                icon=getattr(ft.Icons, r.icon),
                on_click=lambda e, r=r: set_goal(app, r),
            )
            for r in tree.ROLES
        ],
    )
    return t.glass(
        ft.Column(
            [
                ft.Row(
                    [
                        ft.Container(
                            ft.Row(
                                [
                                    t.icon_badge(getattr(ft.Icons, role.icon), GOAL, 38),
                                    ft.Column(
                                        [
                                            t.label("Goal", 10),
                                            ft.Text(role.name, size=16, font_family="BodyBold", color=t.TEXT),
                                        ],
                                        spacing=0,
                                        expand=True,
                                    ),
                                ],
                                spacing=10,
                            ),
                            expand=True,
                            on_click=lambda e: _role_sheet(app, role),
                        ),
                        menu,
                    ],
                    spacing=4,
                ),
                t.bar(p.progress, height=7, colors=["#F59E0B", GOAL], glow=False),
                t.dim(_role_line(p), 12),
            ],
            spacing=8,
        ),
        padding=12,
        radius=18,
    )


def _role_line(p: tree.RoleProgress) -> str:
    if p.reached:
        return "Role reached!"
    line = f"{hours_text(p.hours * 60)} of {p.total} h"
    if not p.missing:
        return f"{line} · star needed: {p.role.grows_from}"
    n = len(p.missing)
    return f"{line} · {n} skill{'s' if n > 1 else ''} to go"


# ---------- the drawing ----------


def _spot(name: str) -> tuple[float, float]:
    x, y = tree.POS[name]
    return x, y - TOP


def _limbs() -> list[tuple[str | None, str]]:
    """Every branch as (from, to), skills first, then roles."""
    return [(p, c) for c, p in tree.PARENT.items()] + [(r.grows_from, r.name) for r in tree.ROLES]


def _limb_path(parent: str | None, child: str, width: float, color: str) -> cv.Path:
    x1, y1 = _spot(parent) if parent else (GROUND[0], GROUND[1] - TOP)
    x2, y2 = _spot(child)
    rise = y2 - y1
    return cv.Path(
        [
            cv.Path.MoveTo(x1, y1),
            cv.Path.CubicTo(x1, y1 + rise * 0.55, x2, y2 - rise * 0.6, x2, y2),
        ],
        paint=ft.Paint(
            style=ft.PaintingStyle.STROKE, stroke_width=width, stroke_cap=ft.StrokeCap.ROUND, color=color
        ),
    )


def _tree(app, skills) -> ft.Control:
    role = goal_role(app)
    wanted = {*role.needs, role.name}
    roles = app.game.skills.roles()
    by_name = {k.name: k for k in skills}

    def width(parent, child) -> float:
        return THICK.get(child, 4 if child in tree.ROLE_BY_NAME else 7)

    dim, lit = [], []
    for parent, child in _limbs():
        if child in wanted and (parent is None or parent in wanted):
            w = width(parent, child)
            lit.append(_limb_path(parent, child, w + 8, ft.Colors.with_opacity(0.10, GOAL)))
            lit.append(_limb_path(parent, child, w, "#7A6428"))
        else:
            dim.append(_limb_path(parent, child, width(parent, child), BARK))
    ground = cv.Line(
        24,
        GROUND[1] - TOP,
        W - 24,
        GROUND[1] - TOP,
        paint=ft.Paint(stroke_width=1.5, color=ft.Colors.with_opacity(0.25, "#FFFFFF")),
    )
    nodes = [_skill_node(app, by_name[n], n in wanted) for n in tree.ALL_SKILLS if n in by_name]
    nodes += [_role_node(app, roles[r.name], r is role) for r in tree.ROLES]
    viewer = ft.InteractiveViewer(
        ft.Stack([cv.Canvas([*dim, ground, *lit], width=W, height=H), *nodes], width=W, height=H),
        constrained=False,
        min_scale=0.3,
        max_scale=2.5,
        boundary_margin=ft.Margin.all(500),
    )
    state = {"size": None, "fit": app.ui_state.get("tree_fit", False)}

    async def place() -> None:
        """Zoom to the whole tree, or center the goal (or the last thing tapped)."""
        if state["size"] is None:
            return  # not laid out yet; on_size places it
        vw, vh = state["size"]
        await viewer.reset()
        if state["fit"]:
            scale = min(vw / W, vh / H) * FIT_MARGIN
            await viewer.zoom(scale)
            await viewer.pan((vw / scale - W) / 2, (vh / scale - H) / 2)
        else:
            x, y = _spot(app.ui_state.get("tree_at") or role.name)
            # Show the target near the top when it's high on the tree, so its branch is visible too.
            await viewer.pan(vw / 2 - x, min(24 - (y - 60) if y < vh / 2 else vh / 2 - y, 24))

    def on_size(e):
        first, state["size"] = state["size"] is None, (e.width, e.height)
        if first or state["fit"]:  # keep the whole tree in view when the Mac window changes size
            app.page.run_task(place)

    def toggle_fit(_e):
        state["fit"] = app.ui_state["tree_fit"] = not state["fit"]
        fit_btn.icon = _fit_icon(state["fit"])
        app.page.run_task(place)
        app.page.update()

    fit_btn = ft.IconButton(
        _fit_icon(state["fit"]),
        icon_color=t.TEXT,
        bgcolor=ft.Colors.with_opacity(0.85, "#1D1A31"),
        tooltip="Whole tree / goal",
        on_click=toggle_fit,
        right=8,
        bottom=8,
    )
    return ft.Container(
        ft.Stack(
            [
                # The size listener must sit inside the positioned box, or Flutter shows a gray error box.
                ft.Container(ft.Container(viewer, on_size_change=on_size), left=0, top=0, right=0, bottom=0),
                fit_btn,
            ],
        ),
        expand=True,
        border_radius=20,
        border=ft.Border.all(1, t.GLASS_BORDER),
        bgcolor=ft.Colors.with_opacity(0.25, "#000000"),
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
    )


def _fit_icon(fit: bool):
    return ft.Icons.CENTER_FOCUS_STRONG_ROUNDED if fit else ft.Icons.ZOOM_OUT_MAP_ROUNDED


def _node(
    app, name: str, lines: list[ft.Control], color: str, strength: float, on_click, **box
) -> ft.Control:
    """One box on the tree. `strength` 0..1 is how brightly it's lit."""
    x, y = _spot(name)
    w = BOX_W.get(name, 92)
    tall = len(name) > SPLIT_NAME and name not in WIDE
    h = (46 if tall else 30) + 13 * (len(lines) - 1)

    def click(_e):
        app.ui_state["tree_at"] = name
        on_click()

    return ft.Container(
        ft.Column(
            lines,
            spacing=0,
            tight=True,
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        left=x - w / 2,
        top=y - h / 2,
        width=w,
        height=h,
        alignment=ft.Alignment.CENTER,
        bgcolor=ft.Colors.with_opacity(1, "#17132B"),
        border=ft.Border.all(1.5, ft.Colors.with_opacity(0.35 + 0.65 * strength, color)),
        shadow=ft.BoxShadow(blur_radius=18, color=ft.Colors.with_opacity(0.45, color))
        if strength == 1
        else None,
        on_click=click,
        **box,
    )


def _name(name: str, color: str) -> ft.Text:
    return ft.Text(
        name,
        size=12.5,
        font_family="BodyBold",
        color=color,
        text_align=ft.TextAlign.CENTER,
        max_lines=2,
        style=ft.TextStyle(height=1.15),
    )


def _small(text: str, color: str, star: bool = False) -> ft.Control:
    words = ft.Text(text, size=11, font_family="BodyBold", color=color, style=ft.TextStyle(height=1.15))
    if not star:
        return words
    return ft.Row(
        [words, ft.Icon(ft.Icons.STAR_ROUNDED, size=12, color=GOAL)],
        spacing=2,
        tight=True,
        alignment=ft.MainAxisAlignment.CENTER,
    )


def _skill_node(app, k, wanted: bool) -> ft.Control:
    """Started skills glow in their title's colour. The goal's skills get a gold edge."""
    started = k.minutes > 0 or k.starred
    color = t.SKILL_COLORS[k.level.title] if started else GOAL if wanted else "#FFFFFF"
    text = t.TEXT if started or wanted else ft.Colors.with_opacity(0.45, t.TEXT)
    lines: list[ft.Control] = [_name(k.name, text)]
    if started:
        lines.append(_small(hours_text(k.minutes), color, star=k.starred))
    elif k.name == "Interviewing":  # beside the tree and always open: every role uses it
        color, text, wanted = t.ACCENT_2, t.TEXT, True
        lines = [_name(k.name, text), _small("for every role", t.TEXT_DIM)]
    strength = 1 if started else 0.4 if wanted else 0
    return _node(
        app,
        k.name,
        lines,
        color,
        strength,
        lambda: _skill_sheet(app, k),
        border_radius=9,
        tooltip=k.level.name,
    )


def _role_node(app, p: tree.RoleProgress, is_goal: bool) -> ft.Control:
    on = is_goal or p.reached
    color = GOAL if on else t.XP_GREEN
    text = t.TEXT if on else ft.Colors.with_opacity(0.5, t.TEXT)
    lines: list[ft.Control] = [_name(p.role.name, text)]
    if p.reached:
        lines.append(_small("Reached", GOAL, star=True))
    elif is_goal or p.hours:
        lines.append(_small(f"{int(p.progress * 100)}%", color))
    return _node(
        app, p.role.name, lines, color, 1 if on else 0, lambda: _role_sheet(app, p.role), border_radius=24
    )


# ---------- bottom sheets ----------


def _open_sheet(app, content: ft.Control) -> None:
    sheet = ft.BottomSheet(
        ft.Container(content, padding=ft.Padding.only(left=16, right=16, bottom=20), width=560),
        bgcolor="#17132B",
        show_drag_handle=True,
        scrollable=True,
        draggable=True,
    )
    app.ui_state["sheet"] = sheet
    app.page.show_dialog(sheet)


def _skill_sheet(app, k) -> None:
    grows = tree.PARENT.get(k.name)
    where = (
        f"Grows from {grows}"
        if grows
        else "Every role uses it"
        if k.name == "Interviewing"
        else "A root skill"
    )
    needed = [r.name for r in tree.ROLES if k.name in r.needs]
    parts = [skill_card(app, k, in_sheet=True), t.dim(where, 13)]
    if needed:
        parts.append(t.dim(f"Needed for {', '.join(needed)}", 13))
    _open_sheet(app, ft.Column(parts, spacing=10, tight=True))


def _role_sheet(app, role: tree.Role) -> None:
    skills = {k.name: k for k in app.game.skills.all()}
    p = app.game.skills.roles()[role.name]
    titles = [name for _, name in TITLES]

    def need_row(name: str, title: str) -> ft.Control:
        k = skills.get(name)
        ok = name not in p.missing
        have = min(k.minutes / 60, tree.HOURS[title]) if k else 0
        detail = "hidden" if k is None else f"{hours_text(have * 60)} / {tree.HOURS[title]} h"
        if k and tree.HOURS[title] <= k.minutes / 60 and not ok:
            detail = "needs its star"
        return ft.Row(
            [
                ft.Icon(
                    ft.Icons.CHECK_CIRCLE_ROUNDED
                    if ok
                    else icon_of(k)
                    if k
                    else ft.Icons.VISIBILITY_OFF_ROUNDED,
                    size=18,
                    color=t.XP_GREEN if ok else t.TEXT_DIM,
                ),
                ft.Text(name, size=14, font_family="BodyMedium", color=t.TEXT, expand=True),
                ft.Text(title, size=12, font_family="BodyBold", color=t.SKILL_COLORS[title]),
                ft.Container(t.dim(detail, 12), width=86, alignment=ft.Alignment.CENTER_RIGHT),
            ],
            spacing=10,
        )

    is_goal = role is goal_role(app)
    ordered = sorted(role.needs.items(), key=lambda kv: -titles.index(kv[1]))
    star_row = ft.Row(
        [
            ft.Icon(
                ft.Icons.STAR_OUTLINE_ROUNDED if p.needs_star else ft.Icons.STAR_ROUNDED, size=18, color=GOAL
            ),
            ft.Text(f"{role.grows_from} proof project", size=14, color=t.TEXT, expand=True),
            t.dim("to do" if p.needs_star else "done", 12),
        ],
        spacing=10,
    )
    _open_sheet(
        app,
        ft.Column(
            [
                ft.Row(
                    [
                        t.icon_badge(getattr(ft.Icons, role.icon), GOAL, 44),
                        ft.Column(
                            [
                                ft.Text(role.name, size=19, font_family="BodyBold", color=t.TEXT),
                                t.dim(_role_line(p), 13),
                            ],
                            spacing=0,
                            expand=True,
                        ),
                    ],
                    spacing=12,
                ),
                t.bar(p.progress, height=8, colors=["#F59E0B", GOAL], glow=False),
                *[need_row(n, title) for n, title in ordered],
                star_row,
                ft.Row(
                    [
                        ft.FilledButton(
                            "This is your goal" if is_goal else "Make this my goal",
                            icon=ft.Icons.FLAG_ROUNDED,
                            disabled=is_goal,
                            on_click=lambda e: set_goal(app, role),
                        )
                    ],
                    alignment=ft.MainAxisAlignment.END,
                ),
            ],
            spacing=10,
            tight=True,
        ),
    )
