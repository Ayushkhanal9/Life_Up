"""The Skills page (v2.4): a star map of 20 skills that branch out to 11 jobs.

Each skill is a wheel with one dot per thing to learn: basics on the inner circle,
the rest on the outer one, the finish project as a diamond in the middle. Green =
you can do it, gold = your goal job needs it, gray = extra. Tap a dot to read it and
mark it. A laptop shows the whole map; a phone shows one wheel at a time, with the
map one tap away. Nothing is locked.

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

W, H = 1440, 850
INNER, OUTER, DOT = 26, 52, 7.5  # a wheel on the map: its two circles and the size of a dot
BIG = 2.05  # how much larger the phone's single wheel is
BIG_SIZE = 246
GOAL_SPACE = 120  # room for the goal card above the map

GOAL = t.GOLD
PANEL = "#1A1630"
DISC = "#131026"
LIMB, LIMB_LIT = "#37325A", "#D9AE1B"
CIRCLE, CIRCLE_LIT = "#3B3660", "#8A6F14"
LEARNED, NEEDED, EXTRA = (t.XP_GREEN, "#BBF7D0"), ("#3A2F12", GOAL), ("#211D38", "#5B5679")  # fill, edge
FADED = "#A9A5C6"


def goal_role(app) -> tree.Role:
    name = app.game.setting("goal_role", tree.DEFAULT_GOAL)
    return tree.ROLE_BY_NAME.get(name, tree.ROLE_BY_NAME[tree.DEFAULT_GOAL])


def build_skills(app) -> ft.Control:
    return SkillsPage(app).build()


class SkillsPage:
    """Marking a dot redraws the parts below in place, so the map doesn't jump."""

    def __init__(self, app):
        self.app = app
        # "skills_view": tree or list. "tree_dot": the open (skill, line). "tree_map": the phone shows the map.
        self.ui = app.ui_state
        self.view = self.ui.setdefault("skills_view", "tree")
        self.role = goal_role(app)
        self.load()
        if app.entering or self.ui.get("tree_dot", ("", ""))[0] not in self.skills:
            self.ui["tree_dot"] = self.first_dot(self.next_skill())
            self.ui["tree_map"] = False
        self.close_up = False  # laptop: zoomed in, so the card floats instead of sitting on the map
        self.goal_box = ft.Container()
        self.canvas = cv.Canvas([], width=W, height=H)
        self.stack = ft.Stack([], width=W, height=H)
        self.floating = ft.Container(left=12, bottom=12, width=300)
        self.wheel_box = ft.Column(spacing=5, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        self.sheet_body: ft.Column | None = None
        self.sheet_name = ""

    def load(self) -> None:
        self.skills = {k.name: k for k in self.app.game.skills.all()}
        self.roles = self.app.game.skills.roles()

    def next_skill(self) -> str:
        """Where to open the tree: the skill closest to Start that your goal still needs something from."""
        parts = self.roles[self.role.name].parts
        todo = [k for k, (done, needed) in parts.items() if done < needed and k in self.skills]
        shown = [k for k in tree.ALL_SKILLS if k in self.skills]
        return min((k for k in todo if k in tree.PARENT), key=tree.depth, default=(todo or shown or [""])[0])

    def first_dot(self, name: str) -> tuple[str, str]:
        """The first line you can't do yet, your goal's lines first."""
        if name not in self.skills:
            return name, "b1"
        left = [
            key for key in tree.orbits(name) if key != tree.PROJECT and key not in self.skills[name].learned
        ]
        needed = self.needed(name)
        return name, next((key for key in left if key in needed), (left or [tree.PROJECT])[0])

    def needed(self, name: str) -> set[str]:
        level = self.role.needs.get(name)
        return tree.needed_keys(name, level) if level else set()

    # ---------- the page ----------

    def build(self) -> ft.Control:
        on_phone_tree = self.app.mobile and self.view == "tree"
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
                        t.title("Skill tree" if self.view == "tree" else "Skills", 24),
                    ],
                    spacing=6,
                ),
                ft.Row([*([self.map_button()] if on_phone_tree else []), self.tabs()], spacing=8),
            ],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )
        if self.view == "list":
            body = skill_list(
                self.app, list(self.skills.values()), self.role.needs, lambda k: self.open_sheet(k.name)
            )
            return ft.Column([header, body], spacing=10, expand=True)
        self.draw()
        if not self.app.mobile:
            body = self.map_view()
        elif self.ui["tree_map"]:
            body = ft.Column([self.goal_box, self.map_view()], spacing=10, expand=True)
        else:
            body = ft.Column(
                [self.goal_box, self.wheel_box, ft.Container(height=4)],
                spacing=10,
                expand=True,
                scroll=ft.ScrollMode.AUTO,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            )
        return ft.Column([header, body, ft.Container(height=2)], spacing=10, expand=True)

    def map_button(self) -> ft.Control:
        on = self.ui["tree_map"]
        return _pill_button("Back" if on else "Whole map", lambda e: self.app.set_ui("tree_map", not on))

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
        if self.app.mobile and not self.ui["tree_map"]:
            self.wheel_box.controls = self.one_wheel()
        else:
            shown = [name for name in tree.ALL_SKILLS if name in self.skills]
            self.canvas.shapes = [
                *self.limbs(),
                *self.wheels([(name, *tree.POS[name]) for name in shown], 1),
            ]
            self.stack.controls = [
                self.canvas,
                _start(),
                *[n for name in shown for n in self.skill_node(name)],
                *[self.role_node(p) for p in self.roles.values()],
            ]
            if not self.app.mobile:
                # The gap in the middle of the map is the card's place. Zoomed in, it floats in the corner.
                self.stack.controls.append(
                    ft.Container(self.card(1.18), left=341, bottom=4, width=276, visible=not self.close_up)
                )
                self.floating.content = self.card(1)
                self.floating.visible = self.close_up
        if self.sheet_body:
            self.sheet_body.controls = self.details(self.sheet_name)

    def redraw(self) -> None:
        self.load()
        self.draw()
        self.app.page.update()

    # ---------- what taps do ----------

    def pick(self, name: str, key: str) -> None:
        self.ui["tree_dot"] = (name, key)
        self.redraw()

    def go(self, name: str) -> None:
        """Phone: open a skill's own wheel."""
        self.ui["tree_dot"] = self.first_dot(name)
        self.app.set_ui("tree_map", False)

    def tap_wheel(self, name: str, spot, scale: float) -> None:
        """Find the dot under a tap. `spot` is measured from the wheel's middle."""
        if self.app.mobile and self.ui["tree_map"]:
            self.go(name)
            return
        dots = {key: _place(at, scale) for key, at in tree.orbits(name).items()}
        key = min(dots, key=lambda k: math.dist(dots[k], spot))
        if math.dist(dots[key], spot) <= 18 * max(1, scale * 0.7):
            self.pick(name, key)
        elif scale == 1:
            self.pick(*self.first_dot(name))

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
        self.ui["tree_dot"] = self.first_dot(self.next_skill())
        self.app.toast(f"Goal: {role.name}", GOAL, ft.Icons.FLAG_ROUNDED)
        self.app.refresh()

    def open_sheet(self, name: str, at_end: bool = False) -> None:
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
        if at_end:
            self.app.page.run_task(self.sheet_body.scroll_to, offset=-1, duration=300)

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
                            ft.Container(names, expand=True, on_click=lambda e: self.open_sheet(role.name)),
                            menu,
                        ],
                        spacing=4,
                    ),
                    ft.Row(
                        [
                            ft.Container(
                                t.bar(p.progress, height=7, colors=["#F59E0B", GOAL], glow=False), expand=True
                            ),
                            ft.Text(
                                "Ready!" if p.reached else f"{p.learned} of {p.total}",
                                size=16,
                                font_family="Display",
                                color=GOAL if p.reached else t.TEXT,
                            ),
                        ],
                        spacing=12,
                    ),
                ],
                spacing=8,
            ),
            padding=ft.Padding.symmetric(horizontal=12, vertical=9),
            radius=18,
        )

    # ---------- the drawing ----------

    def limbs(self) -> list[cv.Shape]:
        """Every branch as one curve. The goal's branches are lit, on top of the rest."""
        wanted = {*self.role.needs, self.role.name}
        branches = [(p, c) for c, p in tree.PARENT.items()] + [(r.grows_from, r.name) for r in tree.ROLES]
        dim, lit = [], []
        for parent, child in branches:
            x1, y1 = tree.POS[parent] if parent else tree.START
            x2, y2 = tree.POS[child]
            dx, dy = x2 - x1, y2 - y1
            bend = 0.14 if abs(dx) > 8 and abs(dy) > 8 else 0
            (lit if child in wanted and (parent is None or parent in wanted) else dim).extend(
                [
                    cv.Path.MoveTo(x1, y1),
                    cv.Path.QuadraticTo((x1 + x2) / 2 + dy * bend, (y1 + y2) / 2 - dx * bend, x2, y2),
                ]
            )
        return [
            _stroke(dim, 4, LIMB),
            _stroke(lit, 13, ft.Colors.with_opacity(0.22, GOAL)),
            _stroke(lit, 4, LIMB_LIT),
        ]

    def wheels(self, places: list[tuple[str, float, float]], scale: float) -> list[cv.Shape]:
        """The wheels at these places. Dots of one color share a path, which keeps redraws quick."""
        shapes, dots, ticks = [], {EXTRA: [], NEEDED: [], LEARNED: []}, []
        chosen = []
        line = 1.5 if scale == 1 else 2
        for name, x, y in places:
            edge = CIRCLE_LIT if name in self.role.needs else CIRCLE
            shapes += [
                cv.Circle(x, y, OUTER * scale, paint=ft.Paint(color=DISC)),
                cv.Circle(x, y, OUTER * scale, paint=_line_paint(line, edge)),
                cv.Circle(x, y, INNER * scale, paint=_line_paint(line * 0.7, edge)),
            ]
            learned, needed = self.skills[name].learned, self.needed(name)
            for key, at in tree.orbits(name).items():
                dx, dy = _place(at, scale)
                r = DOT if scale == 1 else 15
                dot = _diamond(x, y, r * 1.55) if key == tree.PROJECT else _round(x + dx, y + dy, r)
                dots[LEARNED if key in learned else NEEDED if key in needed else EXTRA] += dot
                if key in learned and key != tree.PROJECT and scale > 1:
                    ticks += _tick(x + dx, y + dy)
                if (name, key) == self.ui["tree_dot"]:
                    chosen = dot
        shapes.append(_stroke(dots[LEARNED], 9, ft.Colors.with_opacity(0.2, t.XP_GREEN)))
        for (fill, edge), path in dots.items():
            shapes += [
                cv.Path(path, paint=ft.Paint(color=fill)),
                _stroke(path, 2 if scale == 1 else 2.5, edge),
            ]
        if ticks:
            shapes.append(_stroke(ticks, 3, "#0B2314"))
        if chosen and not (self.app.mobile and scale == 1):
            shapes += [_stroke(chosen, 9, "#59FFFFFF"), _stroke(chosen, 3, "#FFFFFF")]
        return shapes

    def skill_node(self, name: str) -> list[ft.Control]:
        """What sits on a wheel: the part that takes taps, and the name under it."""
        (x, y), size = tree.POS[name], 2 * (OUTER + 12)
        lit = name in self.role.needs
        return [
            ft.GestureDetector(
                ft.Container(width=size, height=size),
                left=x - size / 2,
                top=y - size / 2,
                mouse_cursor=ft.MouseCursor.CLICK,
                on_tap_up=lambda e: self.tap_wheel(name, _from_middle(e, size), 1),
            ),
            ft.Container(
                ft.Column(
                    [
                        ft.Text(
                            spans=[
                                ft.TextSpan(name + " ", ft.TextStyle(color=t.TEXT if lit else FADED)),
                                ft.TextSpan(
                                    self.count(name), ft.TextStyle(color="#FDE68A" if lit else FADED)
                                ),
                            ],
                            size=14,
                            font_family="BodyBold",
                            no_wrap=True,
                            style=ft.TextStyle(shadow=[ft.BoxShadow(blur_radius=6, color=t.BG)] * 2),
                        ),
                        *([t.dim("Every job needs this one", 13)] if name == "Interviewing" else []),
                    ],
                    spacing=0,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                left=x - 95,
                top=y + OUTER + 11,
                width=190,
                ignore_interactions=True,
            ),
        ]

    def count(self, name: str, between: str = "/") -> str:
        return f"{len(self.skills[name].learned)}{between}{len(tree.orbits(name))}"

    def one_wheel(self) -> list[ft.Control]:
        """Phone: the open skill's wheel, with buttons to the skills around it."""
        name, middle = self.ui["tree_dot"][0], BIG_SIZE / 2
        ups = [k for k, parent in tree.PARENT.items() if parent == name and k in self.skills]
        down = tree.PARENT.get(name)
        lit = name in self.role.needs
        return [
            ft.Row(
                [
                    _pill_button(k, lambda e, k=k: self.go(k), GOAL if k in self.role.needs else None)
                    for k in ups
                ],
                spacing=6,
                run_spacing=6,
                wrap=True,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            ft.GestureDetector(
                cv.Canvas(
                    [
                        *(
                            [cv.Line(middle, 0, middle, 20, paint=_line_paint(4, LIMB_LIT if lit else LIMB))]
                            if ups
                            else []
                        ),
                        *self.wheels([(name, middle, middle)], BIG),
                    ],
                    width=BIG_SIZE,
                    height=BIG_SIZE,
                ),
                on_tap_up=lambda e: self.tap_wheel(name, _from_middle(e, BIG_SIZE), BIG),
            ),
            ft.Row(
                [
                    ft.Text(
                        spans=[
                            ft.TextSpan(name + "  ", ft.TextStyle(color=t.TEXT)),
                            ft.TextSpan(self.count(name, " of "), ft.TextStyle(color=t.TEXT_DIM, size=16)),
                        ],
                        size=23,
                        font_family="Display",
                        expand=True,
                    ),
                    *(
                        [_pill_button(f"Back to {down}", lambda e: self.go(down))]
                        if down in self.skills
                        else []
                    ),
                ],
                spacing=8,
            ),
            ft.Row([ft.Container(self.card(1), expand=True)]),
        ]

    def card(self, scale: float) -> ft.Control:
        """The chosen dot: what it says and a button to mark it."""
        name, key = self.ui["tree_dot"]
        k = self.skills.get(name)
        if not k:
            return ft.Container()
        lists = SKILL_LISTS[name]
        done, needed = key in k.learned, key in self.needed(name)
        text = {**lists.basics, **lists.rest, tree.PROJECT: lists.project}[key]
        part = "Finish project" if key == tree.PROJECT else "Basics" if key in lists.basics else "The rest"
        if key == tree.PROJECT:
            label, on_click = (
                "Done" if done else "Go to its quest",
                lambda e: self.open_sheet(name, at_end=True),
            )
        else:
            label = "Learned. Tap to undo" if done else "I can do this without help"
            on_click = lambda e: self.tick(k, key)
        size = 16 if len(text) <= 130 else 13.5 if scale == 1 else 11.5
        return ft.Container(
            ft.Column(
                [
                    ft.Row(
                        [
                            ft.Text(
                                f"{name} · {part}", size=13 * scale, font_family="BodyBold", color="#C4B5FD"
                            ),
                            ft.Text(
                                "Needed for your goal" if needed else "Extra",
                                size=13 * scale,
                                font_family="BodyBold",
                                color="#FDE68A" if needed else t.TEXT_DIM,
                            ),
                        ],
                        wrap=True,
                        spacing=10,
                        run_spacing=0,
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Container(
                        ft.Text(text, size=size * scale, font_family="BodyMedium", color=t.TEXT),
                        padding=ft.Padding.only(bottom=6),
                    ),
                    ft.Container(
                        ft.Text(
                            label,
                            size=15 * scale,
                            font_family="BodyBold",
                            color="#BBF7D0" if done else "#0B2314",
                        ),
                        bgcolor="#1F3A2A" if done else t.XP_GREEN,
                        border_radius=24,
                        padding=ft.Padding.symmetric(horizontal=16, vertical=11),
                        on_click=on_click,
                    ),
                    ft.Container(
                        ft.Text(
                            f"Everything in {name}", size=13 * scale, font_family="BodyBold", color=t.ACCENT_2
                        ),
                        padding=ft.Padding.only(top=4, bottom=2),
                        on_click=lambda e: self.open_sheet(name),
                    ),
                ],
                spacing=6,
            ),
            padding=ft.Padding.symmetric(horizontal=16, vertical=12),
            border_radius=20,
            border=ft.Border.all(1, ft.Colors.with_opacity(0.16, "#FFFFFF")),
            bgcolor=PANEL,
        )

    def role_node(self, p: tree.RoleProgress) -> ft.Control:
        x, y = tree.POS[p.role.name]
        w = 168 if len(p.role.name) > 22 else 130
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
                size=14,
                font_family="BodyBold",
                text_align=ft.TextAlign.CENTER,
                style=ft.TextStyle(height=1.15),
            ),
            left=x - w / 2,
            top=y - 26,
            width=w,
            height=52,
            padding=ft.Padding.symmetric(horizontal=8),
            border_radius=26,
            alignment=ft.Alignment.CENTER,
            bgcolor="#3A2F12" if lit else "#1C1930",
            border=ft.Border.all(2, GOAL if lit else "#5B5679"),
            shadow=ft.BoxShadow(blur_radius=22, color=ft.Colors.with_opacity(0.45, GOAL)) if lit else None,
            on_click=lambda e: self.open_sheet(p.role.name),
        )

    def map_view(self) -> ft.Control:
        """The map inside a pan and zoom box. A laptop starts with all of it in view."""
        phone = self.app.mobile
        viewer = ft.InteractiveViewer(
            self.stack,
            constrained=False,
            min_scale=0.3,
            max_scale=2.5,
            boundary_margin=ft.Margin.all(120 if phone else 400),
            on_interaction_update=None if phone else lambda e: self.zoomed(True),
        )
        state = {"size": None}

        async def place() -> None:
            if state["size"] is None:
                return  # not laid out yet; on_size places it
            vw, vh = state["size"]
            await viewer.reset()
            if phone or self.close_up:
                x, y = tree.POS[self.ui["tree_dot"][0]]
                await viewer.pan(_start_at(vw, W, x), _start_at(vh, H, y))
            else:
                scale = min(vw / W, vh / H)
                spare = vh - H * scale  # the goal card sits in the spare space on top
                top = min(spare, GOAL_SPACE) + max(0, spare - GOAL_SPACE) / 2
                await viewer.zoom(scale)
                await viewer.pan((vw / scale - W) / 2, top / scale)

        def on_size(e):
            first, state["size"] = state["size"] is None, (e.width, e.height)
            if first or not (phone or self.close_up):  # keep the whole map in view when the window changes
                self.app.page.run_task(place)

        def toggle(_e):
            self.zoomed(not self.close_up)
            self.app.page.run_task(place)

        self.zoom_button = ft.IconButton(
            icon_color=t.TEXT,
            bgcolor=ft.Colors.with_opacity(0.85, "#1D1A31"),
            on_click=toggle,
            right=8,
            bottom=8,
        )
        self.draw_zoom_button()
        self.goal_box.width = None if phone else 380
        # The size listener must sit inside the positioned box, or Flutter shows a gray error box.
        layers = [
            ft.Container(ft.Container(viewer, on_size_change=on_size), left=0, top=0, right=0, bottom=0)
        ]
        if not phone:
            layers += [ft.Container(self.goal_box, left=12, top=12), self.floating, self.zoom_button]
        return ft.Container(
            ft.Stack(layers),
            expand=True,
            border_radius=20,
            border=ft.Border.all(1, t.GLASS_BORDER),
            bgcolor=ft.Colors.with_opacity(0.25, "#000000"),
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
        )

    def zoomed(self, close_up: bool) -> None:
        """Laptop: move the card between its place on the map and the corner of the window."""
        if close_up != self.close_up:
            self.close_up = close_up
            self.draw_zoom_button()
            self.redraw()

    def draw_zoom_button(self) -> None:
        close = self.close_up
        self.zoom_button.icon = (
            ft.Icons.ZOOM_OUT_MAP_ROUNDED if close else ft.Icons.CENTER_FOCUS_STRONG_ROUNDED
        )
        self.zoom_button.tooltip = "Whole map" if close else "Close up"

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
        self.sheet_name = name
        self.ui["tree_dot"] = self.first_dot(name)
        self.redraw()
        self.app.page.run_task(self.sheet_body.scroll_to, offset=0, duration=0)


# ---------- small pieces ----------


def _role_line(p: tree.RoleProgress) -> str:
    if p.reached:
        return "You're ready for this job!"
    return f"{p.learned} of {p.total} learned"


def _line_paint(width: float, color: str) -> ft.Paint:
    return ft.Paint(
        style=ft.PaintingStyle.STROKE,
        stroke_width=width,
        stroke_cap=ft.StrokeCap.ROUND,
        stroke_join=ft.StrokeJoin.ROUND,
        color=color,
    )


def _stroke(elements: list, width: float, color: str) -> cv.Path:
    return cv.Path(elements, paint=_line_paint(width, color))


def _place(at: tuple[int, float], scale: float) -> tuple[float, float]:
    """A dot's distance from the middle of its wheel."""
    orbit, angle = at
    r = (0, INNER, OUTER)[orbit] * scale
    return r * math.cos(angle), r * math.sin(angle)


def _from_middle(e, size: float) -> tuple[float, float]:
    return e.local_position.x - size / 2, e.local_position.y - size / 2


def _start_at(view: float, length: float, spot: float) -> float:
    """Center `spot`, but never show empty space past the map's edges."""
    if view >= length:
        return (view - length) / 2
    return min(0, max(view / 2 - spot, view - length))


def _round(x: float, y: float, r: float) -> list:
    return [cv.Path.Oval(x - r, y - r, 2 * r, 2 * r)]


def _diamond(x: float, y: float, r: float) -> list:
    corners = [cv.Path.LineTo(x + r, y), cv.Path.LineTo(x, y + r), cv.Path.LineTo(x - r, y)]
    return [cv.Path.MoveTo(x, y - r), *corners, cv.Path.Close()]


def _tick(x: float, y: float) -> list:
    return [cv.Path.MoveTo(x - 6, y), cv.Path.LineTo(x - 2, y + 4), cv.Path.LineTo(x + 6, y - 4)]


def _start() -> ft.Control:
    x, y = tree.START
    return ft.Container(
        ft.Text("Start", size=20, font_family="Display", color=t.TEXT),
        left=x - 38,
        top=y - 38,
        width=76,
        height=76,
        border_radius=38,
        border=ft.Border.all(3, "#C4B5FD"),
        bgcolor="#2A2150",
        alignment=ft.Alignment.CENTER,
        shadow=ft.BoxShadow(blur_radius=30, color=ft.Colors.with_opacity(0.7, t.ACCENT)),
    )


def _pill_button(text: str, on_click, edge: str | None = None) -> ft.Control:
    return ft.Container(
        ft.Text(text, size=13, font_family="BodyBold", color=t.TEXT, no_wrap=True),
        padding=ft.Padding.symmetric(horizontal=12, vertical=9),
        border_radius=20,
        border=ft.Border.all(1.5, edge or "#5B5679"),
        bgcolor="#1C1930",
        on_click=on_click,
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
