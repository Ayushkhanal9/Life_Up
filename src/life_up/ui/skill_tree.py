"""The Skills page (v2.3): a tree of 20 skills that branch out to 11 jobs.

Each skill is a ring with one slice per thing to learn: green = you can do it,
gold = your goal job needs it, gray = extra. Tap a ring for its checklist, or a
job for what it needs. On a laptop the details sit beside the tree, on a phone
they open in a bottom sheet. Nothing is locked.

What to learn is in core/skill_lists.py; branches, jobs and positions are in
core/skill_tree.py. The List tab comes from ui/skills.py.
"""

import math

import flet as ft
import flet.canvas as cv

from life_up.core import skill_tree as tree
from life_up.core.skill_lists import SKILL_LISTS
from life_up.ui import theme as t
from life_up.ui.skills import (
    close_sheet,
    head_start_switch,
    hide_button,
    hours_text,
    icon_of,
    open_page,
    proof_row,
    skill_list,
)

W, H = 760, 850
GROUND = (384, 822)
RING, SLICE, GAP = 30, 6, 0.13  # ring radius, slice thickness, space between slices (radians)
SIDE_WIDTH = 380  # the details panel on a laptop

GOAL = t.GOLD
PANEL = "#1A1630"
LIMB, LIMB_GLOW, LIMB_LIT = "#332E54", "#7A6416", "#D9AE1B"
SLICE_LEARNED, SLICE_NEEDED, SLICE_EXTRA = t.XP_GREEN, "#A8850F", "#454069"
FADED = "#A9A5C6"


def goal_role(app) -> tree.Role:
    name = app.game.setting("goal_role", tree.DEFAULT_GOAL)
    return tree.ROLE_BY_NAME.get(name, tree.ROLE_BY_NAME[tree.DEFAULT_GOAL])


def build_skills(app) -> ft.Control:
    return SkillsPage(app).build()


class SkillsPage:
    """Ticking a line redraws the parts below in place, so the tree and the list don't jump."""

    def __init__(self, app):
        self.app = app
        self.ui = app.ui_state  # "skills_view", "tree_sel" (the open skill or job), "tree_at", "tree_fit"
        self.view = self.ui.setdefault("skills_view", "tree")
        self.role = goal_role(app)
        self.load()
        if app.entering or self.ui.get("tree_sel") not in tree.POS:
            self.ui["tree_sel"] = self.ui["tree_at"] = self.next_skill()
        self.goal_box = ft.Container()
        self.canvas = cv.Canvas([], width=W, height=H)
        self.stack = ft.Stack([], width=W, height=H)
        self.side = ft.Column(spacing=10, expand=True, scroll=ft.ScrollMode.AUTO)
        self.sheet_body: ft.Column | None = None
        self.sheet_name = ""

    def load(self) -> None:
        self.skills = {k.name: k for k in self.app.game.skills.all()}
        self.roles = self.app.game.skills.roles()

    def next_skill(self) -> str:
        """Where to open the tree: the lowest skill your goal still needs something from."""
        parts = self.roles[self.role.name].parts
        todo = [k for k, (done, needed) in parts.items() if done < needed and k in tree.PARENT]
        return max(todo, key=lambda k: tree.POS[k][1], default=self.role.name)

    # ---------- the page ----------

    def build(self) -> ft.Control:
        header = ft.Row(
            [
                ft.Row(
                    [
                        ft.IconButton(
                            ft.Icons.ARROW_BACK_ROUNDED,
                            icon_color=t.TEXT,
                            tooltip="Back to Hero",
                            on_click=lambda e: open_page(self.app, None),
                        ),
                        t.title("Skills", 24),
                        t.label(f"{hours_text(sum(k.minutes for k in self.skills.values()))} total", 10),
                    ],
                    spacing=6,
                ),
                self.tabs(),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )
        if self.view == "list":
            body = skill_list(
                self.app, list(self.skills.values()), self.role.needs, lambda k: self.open_sheet(k.name)
            )
            return ft.Column([header, body], spacing=10, expand=True)
        self.draw()
        left = ft.Column([self.goal_box, self.tree_view()], spacing=10, expand=True)
        body = left
        if not self.app.mobile:
            panel = ft.Container(
                self.side,
                width=SIDE_WIDTH,
                padding=ft.Padding.only(left=18, right=12, top=16, bottom=8),
                border_radius=20,
                border=ft.Border.all(1, t.GLASS_BORDER),
                bgcolor=PANEL,
            )
            body = ft.Row(
                [left, panel],
                spacing=14,
                expand=True,
                vertical_alignment=ft.CrossAxisAlignment.STRETCH,
            )
        return ft.Column([header, body, ft.Container(height=2)], spacing=10, expand=True)

    def tabs(self) -> ft.Control:
        def tab(key: str, icon) -> ft.Control:
            on = key == self.view
            return ft.Container(
                ft.Icon(icon, size=18, color=t.TEXT if on else t.TEXT_DIM),
                padding=ft.Padding.symmetric(horizontal=14, vertical=7),
                border_radius=12,
                bgcolor=ft.Colors.with_opacity(0.35, t.ACCENT) if on else None,
                tooltip=key.capitalize(),
                on_click=lambda e: self.app.set_ui("skills_view", key),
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

    def draw(self) -> None:
        """Fill every part from the latest data. Call `redraw` once the page is on screen."""
        self.goal_box.content = self.goal_card()
        self.canvas.shapes = [*self.limbs(), *self.rings()]
        nodes = [n for name in tree.ALL_SKILLS if name in self.skills for n in self.skill_node(name)]
        self.stack.controls = [self.canvas, *nodes, *[self.role_node(p) for p in self.roles.values()]]
        if not self.app.mobile:
            self.side.controls = self.details(self.ui["tree_sel"])
        if self.sheet_body:
            self.sheet_body.controls = self.details(self.sheet_name)

    def redraw(self) -> None:
        self.load()
        self.draw()
        self.app.page.update()

    # ---------- what taps do ----------

    def select(self, name: str) -> None:
        self.ui["tree_sel"] = self.ui["tree_at"] = name
        if self.app.mobile:
            self.open_sheet(name)
        else:
            self.redraw()
            self.app.page.run_task(self.side.scroll_to, offset=0, duration=0)

    def tick(self, k, item: str) -> None:
        was = self.roles
        self.app.game.skills.set_learned(k.id, item, item not in k.learned)
        self.redraw()
        if any(p.reached and not was[n].reached for n, p in self.roles.items()):
            close_sheet(self.app)
            self.app.check_roles(was)

    def set_goal(self, role: tree.Role) -> None:
        self.app.game.set_setting("goal_role", role.name)
        self.role = role
        close_sheet(self.app)
        self.load()
        self.ui["tree_sel"] = self.ui["tree_at"] = role.name
        self.app.toast(f"Goal: {role.name}", GOAL, ft.Icons.FLAG_ROUNDED)
        self.app.refresh()

    def open_sheet(self, name: str) -> None:
        self.sheet_name = name
        self.sheet_body = ft.Column(self.details(name), spacing=10, scroll=ft.ScrollMode.AUTO, expand=True)
        sheet = ft.BottomSheet(
            ft.Container(
                self.sheet_body,
                padding=ft.Padding.only(left=18, right=18),
                width=560,
                height=(self.app.page.height or 800) * 0.74,
            ),
            bgcolor=PANEL,
            show_drag_handle=True,
            scrollable=True,
            draggable=True,
            on_dismiss=lambda e: self.sheet_closed(),
        )
        self.ui["sheet"] = sheet
        self.app.page.show_dialog(sheet)

    def sheet_closed(self) -> None:
        self.sheet_body = None
        if self.view == "list" and self.ui.get("skills_view") == "list":
            self.app.refresh()  # the cards show what was just ticked

    # ---------- the goal ----------

    def goal_card(self) -> ft.Control:
        role, p = self.role, self.roles[self.role.name]
        menu = ft.PopupMenuButton(
            content=ft.Container(
                ft.Text("Change", size=13, font_family="BodyBold", color=t.ACCENT_2),
                padding=ft.Padding.symmetric(horizontal=8, vertical=6),
            ),
            tooltip="Pick another goal job",
            bgcolor="#1D1A31",
            items=[
                ft.PopupMenuItem(
                    content=ft.Text(r.name, color=GOAL if r is role else t.TEXT),
                    icon=getattr(ft.Icons, r.icon),
                    on_click=lambda e, r=r: self.set_goal(r),
                )
                for r in tree.ROLES
            ],
        )
        names = ft.Row(
            [
                t.icon_badge(getattr(ft.Icons, role.icon), GOAL, 38),
                ft.Column(
                    [
                        t.label("Goal job", 10),
                        ft.Text(role.name, size=16, font_family="BodyBold", color=t.TEXT),
                    ],
                    spacing=0,
                    expand=True,
                ),
            ],
            spacing=10,
        )
        return t.glass(
            ft.Column(
                [
                    ft.Row(
                        [
                            ft.Container(names, expand=True, on_click=lambda e: self.select(role.name)),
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

    # ---------- the drawing ----------

    def limbs(self) -> list[cv.Shape]:
        """Every branch as one curve. The goal's branches are lit, on top of the rest."""
        wanted = {*self.role.needs, self.role.name}
        branches = [(p, c) for c, p in tree.PARENT.items()] + [(r.grows_from, r.name) for r in tree.ROLES]
        dim, lit = [], []
        for parent, child in branches:
            x1, y1 = tree.POS[parent] if parent else GROUND
            x2, y2 = tree.POS[child]
            mid = (y1 + y2) / 2
            (lit if child in wanted and (parent is None or parent in wanted) else dim).extend(
                [cv.Path.MoveTo(x1, y1), cv.Path.CubicTo(x1, mid, x2, mid, x2, y2)]
            )
        return [
            cv.Line(24, GROUND[1], W - 24, GROUND[1], paint=ft.Paint(stroke_width=1.5, color="#4B4570")),
            _stroke(dim, 7, LIMB),
            _stroke(lit, 13, LIMB_GLOW),
            _stroke(lit, 5, LIMB_LIT),
        ]

    def rings(self) -> list[cv.Shape]:
        """A disc per skill, then all the slices: one path per colour keeps redraws quick."""
        discs, slices = [], {SLICE_EXTRA: [], SLICE_NEEDED: [], SLICE_LEARNED: []}
        for name, k in self.skills.items():
            if name not in tree.ALL_SKILLS:
                continue
            x, y = tree.POS[name]
            on = name == self.ui["tree_sel"] and not self.app.mobile
            discs.append(cv.Circle(x, y, RING, paint=ft.Paint(color="#3B2F73" if on else "#151129")))
            needed = tree.needed_keys(name, self.role.needs[name]) if name in self.role.needs else set()
            keys = [*SKILL_LISTS[name].basics, *SKILL_LISTS[name].rest]
            step, r = 2 * math.pi / len(keys), RING - SLICE / 2 - 2
            for i, key in enumerate(keys):
                color = SLICE_LEARNED if key in k.learned else SLICE_NEEDED if key in needed else SLICE_EXTRA
                slices[color].append(
                    cv.Path.Arc(x - r, y - r, 2 * r, 2 * r, -math.pi / 2 + i * step + GAP / 2, step - GAP)
                )
        return [*discs, *[_stroke(arcs, SLICE, color, round_ends=False) for color, arcs in slices.items()]]

    def skill_node(self, name: str) -> list[ft.Control]:
        """What sits on a ring: the number learned (a star once its project is done) and its name."""
        k, (x, y) = self.skills[name], tree.POS[name]
        color = t.TEXT if name in self.role.needs else FADED
        middle = (
            ft.Icon(ft.Icons.STAR_ROUNDED, size=24, color=GOAL)
            if k.starred
            else ft.Text(str(len(k.learned)), size=20, font_family="Display", color=color)
        )
        return [
            ft.Container(
                middle,
                left=x - RING,
                top=y - RING,
                width=2 * RING,
                height=2 * RING,
                border_radius=RING,
                alignment=ft.Alignment.CENTER,
                on_click=lambda e: self.select(name),
            ),
            ft.Container(
                ft.Container(
                    ft.Text(name, size=12, font_family="BodyBold", color=color, no_wrap=True),
                    padding=ft.Padding.symmetric(horizontal=4),
                    border_radius=6,
                    bgcolor=ft.Colors.with_opacity(0.85, t.BG),
                ),
                left=x - 62,
                top=y + RING + 1,
                width=124,
                alignment=ft.Alignment.CENTER,
            ),
        ]

    def role_node(self, p: tree.RoleProgress) -> ft.Control:
        x, y = tree.POS[p.role.name]
        w = 136 if len(p.role.name) > 22 else 102
        lit = p.role is self.role or p.reached
        return ft.Container(
            ft.Text(
                spans=[
                    ft.TextSpan(p.role.name + " ", ft.TextStyle(color=t.TEXT if lit else "#C9C5DF")),
                    ft.TextSpan(
                        "Ready" if p.reached else f"{int(p.progress * 100)}%",
                        ft.TextStyle(color=GOAL if lit else FADED),
                    ),
                ],
                size=12,
                font_family="BodyBold",
                text_align=ft.TextAlign.CENTER,
                style=ft.TextStyle(height=1.15),
            ),
            left=x - w / 2,
            top=y - 27,
            width=w,
            height=54,
            padding=ft.Padding.symmetric(horizontal=6),
            border_radius=27,
            alignment=ft.Alignment.CENTER,
            bgcolor="#3A2F12" if lit else "#1C1930",
            border=ft.Border.all(2, GOAL if lit else "#5B5679"),
            shadow=ft.BoxShadow(blur_radius=22, color=ft.Colors.with_opacity(0.45, GOAL)) if lit else None,
            on_click=lambda e: self.select(p.role.name),
        )

    def tree_view(self) -> ft.Control:
        """The drawing inside a pan and zoom box, with a button for the whole tree."""
        viewer = ft.InteractiveViewer(
            self.stack,
            constrained=False,
            min_scale=0.3,
            max_scale=2.5,
            boundary_margin=ft.Margin.all(180 if self.app.mobile else 400),
        )
        state = {"size": None}

        def start(view: float, length: float, spot: float) -> float:
            """Center `spot`, but never show empty space past the drawing's edges."""
            if view >= length:
                return (view - length) / 2
            return min(0, max(view / 2 - spot, view - length))

        async def place() -> None:
            if state["size"] is None:
                return  # not laid out yet; on_size places it
            vw, vh = state["size"]
            await viewer.reset()
            if self.ui.get("tree_fit"):
                scale = min(vw / W, vh / H)
                await viewer.zoom(scale)
                await viewer.pan((vw / scale - W) / 2, (vh / scale - H) / 2)
            else:
                x, y = tree.POS[self.ui["tree_at"]]
                await viewer.pan(start(vw, W, x), start(vh, H, y))

        def on_size(e):
            first, state["size"] = state["size"] is None, (e.width, e.height)
            if first or self.ui.get("tree_fit"):  # keep the whole tree in view when the window changes size
                self.app.page.run_task(place)

        def toggle_fit(_e):
            self.ui["tree_fit"] = not self.ui.get("tree_fit")
            fit_btn.icon = fit_icon()
            self.app.page.run_task(place)
            self.app.page.update()

        def fit_icon():
            zoomed_out = self.ui.get("tree_fit")
            return ft.Icons.CENTER_FOCUS_STRONG_ROUNDED if zoomed_out else ft.Icons.ZOOM_OUT_MAP_ROUNDED

        fit_btn = ft.IconButton(
            fit_icon(),
            icon_color=t.TEXT,
            bgcolor=ft.Colors.with_opacity(0.85, "#1D1A31"),
            tooltip="Whole tree / close up",
            on_click=toggle_fit,
            right=8,
            bottom=8,
        )
        return ft.Container(
            ft.Stack(
                [
                    # The size listener must sit inside the positioned box, or Flutter shows a gray error box.
                    ft.Container(
                        ft.Container(viewer, on_size_change=on_size), left=0, top=0, right=0, bottom=0
                    ),
                    fit_btn,
                ],
            ),
            expand=True,
            border_radius=20,
            border=ft.Border.all(1, t.GLASS_BORDER),
            bgcolor=ft.Colors.with_opacity(0.25, "#000000"),
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
        )

    # ---------- details: a skill's checklist, or what a job needs ----------

    def details(self, name: str) -> list[ft.Control]:
        if name in self.roles:
            return self.role_details(self.roles[name])
        return (
            self.skill_details(self.skills[name]) if name in self.skills else [t.dim("This skill is hidden.")]
        )

    def skill_details(self, k) -> list[ft.Control]:
        color = t.SKILL_COLORS[k.level.title]
        parts = [
            _heading(icon_of(k), color, k.name, f"{k.level.name} · {hours_text(k.minutes)} in Focus", color),
        ]
        lists = SKILL_LISTS.get(k.name)
        if lists:
            level = self.role.needs.get(k.name, 0)
            need = tree.LEVEL_NAMES[level].lower() if level else ""
            parts += [
                ft.Text(lists.about, size=14, color=t.TEXT),
                *([_start_here(lists)] if lists.start else []),
                ft.Text(
                    f"Your goal needs: {need}" if level else "Not needed for your goal",
                    size=14,
                    font_family="BodyBold",
                    color=GOAL if level else t.TEXT_DIM,
                ),
                *self.section(k, "Basics", lists.basics, level >= tree.BASICS),
                *self.section(k, "The rest", lists.rest, level >= tree.WHOLE),
                _section_head("Finish project", int(k.starred), 1, level >= tree.COMPLETE),
                t.dim(lists.project, 13),
            ]
        parts.append(proof_row(self.app, k))
        if k.name in tree.HEAD_START:
            parts.append(head_start_switch(self.app, k))
        return [*parts, hide_button(self.app, k), ft.Container(height=8)]

    def section(self, k, title: str, items: dict[str, str], needed: bool) -> list[ft.Control]:
        done = sum(key in k.learned for key in items)
        return [
            _section_head(title, done, len(items), needed),
            ft.Column([self.line(k, key, text, needed) for key, text in items.items()], spacing=0),
        ]

    def line(self, k, key: str, text: str, needed: bool) -> ft.Control:
        on = key in k.learned
        return ft.Container(
            ft.Row(
                [
                    ft.Icon(
                        ft.Icons.CHECK_CIRCLE_ROUNDED if on else ft.Icons.CIRCLE_OUTLINED,
                        size=24,
                        color=t.XP_GREEN if on else GOAL if needed else "#8D89AB",
                    ),
                    ft.Text(text, size=14.5, color="#A9D8BA" if on else t.TEXT, expand=True),
                ],
                spacing=12,
            ),
            padding=ft.Padding.symmetric(vertical=10),
            border=ft.Border.only(top=ft.BorderSide(1, ft.Colors.with_opacity(0.08, "#FFFFFF"))),
            on_click=lambda e: self.tick(k, key),
        )

    def role_details(self, p: tree.RoleProgress) -> list[ft.Control]:
        role, is_goal = p.role, p.role is self.role

        def need_row(name: str, level: int) -> ft.Control:
            done, needed = p.parts[name]
            ok, k = done == needed, self.skills.get(name)
            icon = icon_of(k) if k else ft.Icons.VISIBILITY_OFF_ROUNDED
            return ft.Container(
                ft.Row(
                    [
                        ft.Icon(
                            ft.Icons.CHECK_CIRCLE_ROUNDED if ok else icon,
                            size=20,
                            color=t.XP_GREEN if ok else t.TEXT_DIM,
                        ),
                        ft.Column(
                            [
                                ft.Text(name, size=15, font_family="BodyMedium", color=t.TEXT),
                                t.dim(tree.LEVEL_NAMES[level] if k else "Hidden", 12),
                            ],
                            spacing=0,
                            expand=True,
                        ),
                        ft.Text(
                            f"{done} of {needed}",
                            size=14,
                            font_family="BodyBold",
                            color=t.XP_GREEN if ok else t.TEXT_DIM,
                        ),
                    ],
                    spacing=12,
                ),
                padding=ft.Padding.symmetric(vertical=7),
                on_click=(lambda e: self.jump(name)) if k else None,
            )

        return [
            _heading(getattr(ft.Icons, role.icon), GOAL, role.name, _role_line(p), t.TEXT_DIM),
            t.bar(p.progress, height=8, colors=["#F59E0B", GOAL], glow=False),
            ft.Column(
                [need_row(n, lv) for n, lv in sorted(role.needs.items(), key=lambda kv: -kv[1])], spacing=0
            ),
            ft.Row(
                [
                    ft.FilledButton(
                        "This is your goal" if is_goal else "Make this my goal",
                        icon=ft.Icons.FLAG_ROUNDED,
                        disabled=is_goal,
                        on_click=lambda e: self.set_goal(role),
                    )
                ],
                alignment=ft.MainAxisAlignment.END,
            ),
            ft.Container(height=8),
        ]

    def jump(self, name: str) -> None:
        """From a job's needs to one of its skills."""
        if self.sheet_body:
            self.sheet_name = name
            self.ui["tree_at"] = name
            self.redraw()
            self.app.page.run_task(self.sheet_body.scroll_to, offset=0, duration=0)
        else:
            self.select(name)


# ---------- small pieces ----------


def _role_line(p: tree.RoleProgress) -> str:
    if p.reached:
        return "You're ready for this job!"
    return f"{p.learned} of {p.total} learned"


def _stroke(elements: list, width: float, color: str, round_ends: bool = True) -> cv.Path:
    return cv.Path(
        elements,
        paint=ft.Paint(
            style=ft.PaintingStyle.STROKE,
            stroke_width=width,
            stroke_cap=ft.StrokeCap.ROUND if round_ends else ft.StrokeCap.BUTT,
            color=color,
        ),
    )


def _heading(icon, color: str, name: str, line: str, line_color: str) -> ft.Control:
    return ft.Row(
        [
            t.icon_badge(icon, color, 44),
            ft.Column(
                [
                    ft.Text(name, size=20, font_family="BodyBold", color=t.TEXT),
                    ft.Text(line, size=13, font_family="BodyMedium", color=line_color),
                ],
                spacing=0,
                expand=True,
            ),
        ],
        spacing=12,
    )


def _section_head(title: str, done: int, total: int, needed: bool) -> ft.Control:
    color = t.XP_GREEN if done == total else GOAL if needed else t.TEXT_DIM
    return ft.Container(
        ft.Row(
            [
                ft.Text(title, size=15, font_family="BodyBold", color=t.TEXT),
                ft.Text(f"{done} of {total}", size=14, font_family="BodyBold", color=color),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        ),
        padding=ft.Padding.only(top=8),
    )


def _start_here(lists) -> ft.Control:
    """The "Start with..." line, with its courses as links."""
    spans, rest = [], lists.start
    for name, url in lists.links:
        before, found, after = rest.partition(name)
        if found:
            link = ft.TextStyle(color=t.ACCENT_2, decoration=ft.TextDecoration.UNDERLINE)
            spans += [ft.TextSpan(before), ft.TextSpan(name, link, url=url)]
            rest = after
    return ft.Text(spans=[*spans, ft.TextSpan(rest)], size=13, color=t.TEXT_DIM)
