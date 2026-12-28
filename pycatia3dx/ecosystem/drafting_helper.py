"""
High-Level 3D-Linked Generative Drafting & PDF Export Automation for 3DEXPERIENCE.

Allows any ``3DXPYAM`` (``pycatia3dx``) user to generate a complete ISO technical
drawing (with true 3D-linked generative views, section cuts, title block,
annotations/dimensions, and direct PDF export) from an open Physical Product
(``VPMReference`` / ``VPMRootOccurrence``) in just a few lines of Python.
"""
from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Any, Sequence

from pycatia3dx.annotation.drawing_dimension import DrawingDimension
from pycatia3dx.annotation.drawing_text_properties import DrawingTextProperties
from pycatia3dx.annotation.enums import CatDimLineRep, CatDimType, CatTextAnchorPosition
from pycatia3dx.drafting.drawing_gen_service import DrawingGenService
from pycatia3dx.drafting.drawing_root import DrawingRoot
from pycatia3dx.drafting.drawing_view import DrawingView
from pycatia3dx.drafting.enums import CatProjViewType, CatSheetProjectionMethod
from pycatia3dx.interfaces.enums import CatPaperOrientation, CatPaperSize, CatPrintColor


_ISO_STANDARD_SCALES: tuple[tuple[float, str], ...] = (
    (2.0, "2:1"),
    (1.0, "1:1"),
    (1.0 / 1.5, "1:1.5"),
    (0.5, "1:2"),
    (0.4, "1:2.5"),
    (0.2, "1:5"),
    (0.1, "1:10"),
    (0.05, "1:20"),
    (0.04, "1:25"),
    (0.02, "1:50"),
    (0.01, "1:100"),
)


def _format_iso_scale(scale: float) -> str:
    for val, lbl in _ISO_STANDARD_SCALES:
        if abs(scale - val) <= max(1e-4, val * 0.02):
            return lbl
    if scale >= 1.0:
        return f"{scale:.2g}:1"
    return f"1:{(1.0 / scale):.2g}"


_PAPER_SIZES: dict[str, tuple[int, float, float]] = {
    "A0": (CatPaperSize.catPaperA0, 1189.0, 841.0),
    "A1": (CatPaperSize.catPaperA1, 841.0, 594.0),
    "A2": (CatPaperSize.catPaperA2, 594.0, 420.0),
    "A3": (CatPaperSize.catPaperA3, 420.0, 297.0),
    "A4": (CatPaperSize.catPaperA4, 297.0, 210.0),
}

_PROJ_DIRS: dict[str, int] = {
    "right": CatProjViewType.catRightView,
    "left": CatProjViewType.catLeftView,
    "top": CatProjViewType.catTopView,
    "bottom": CatProjViewType.catBottomView,
    "rear": CatProjViewType.catRearView,
}


def _set_vis_style(sel, items: Sequence[Any], *, width: int | None = None, line_type: int | None = None) -> None:
    if not items:
        return
    # Skip redundant CSO mutations for CATIA's default thin solid style (width=1, line_type=1)
    if (width is None or width == 1) and (line_type is None or line_type == 1):
        return
    sel_com = getattr(sel, "com_object", sel)
    try:
        sel_com.Clear()
        for it in items:
            sel_com.Add(getattr(it, "com_object", it))
        vp = sel_com.VisProperties
        if width is not None and width != 1:
            vp.SetRealWidth(int(width), 1)
        if line_type is not None and line_type != 1:
            vp.SetRealLineType(int(line_type), 1)
    finally:
        try:
            sel_com.Clear()
        except Exception:
            pass


def _add_poly(f2d, pts: Sequence[tuple[float, float]], *, closed: bool = True, bucket: list | None = None) -> list:
    segs = []
    n = len(pts)
    count = n if closed else n - 1
    for i in range(count):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        if abs(x2 - x1) < 1e-6 and abs(y2 - y1) < 1e-6:
            continue
        ln = f2d.create_line(float(x1), float(y1), float(x2), float(y2))
        segs.append(ln)
        if bucket is not None:
            bucket.append(ln)
    return segs


def _add_text(
    texts,
    content: str,
    x: float,
    y: float,
    *,
    size: float = 2.8,
    anchor: int = CatTextAnchorPosition.catMiddleCenter,
    bold: bool = False,
    angle: float = 0.0,
):
    txt = texts.add(content, float(x), float(y))
    if abs(angle) > 1e-6:
        txt.angle = float(angle)
    tp = DrawingTextProperties(txt.com_object.TextProperties)
    tp.font_size = float(size)
    tp.anchor_point = anchor
    if bold:
        tp.bold = 1
    tp.update()
    return txt


class TechnicalDrawingBuilder:
    """
    Builder for an associative CATIA 3DEXPERIENCE ``Drawing`` linked to a 3D
    Physical Product (``VPMRootOccurrence``).
    """

    def __init__(
        self,
        application,
        editor,
        drawing_root: DrawingRoot,
        root_occurrence,
        *,
        width: float = 297.0,
        height: float = 210.0,
    ):
        self.app = application
        self.editor = editor
        self.drawing_root = drawing_root
        self.sheet = drawing_root.active_sheet
        self.views = self.sheet.views
        self.root_occurrence = root_occurrence
        self.link = (root_occurrence,)
        self.width = width
        self.height = height

        self._dgs = DrawingGenService(
            self.app.get_session_service("CATDrawingGenService").com_object
        )
        self._ddgv = self.views.drawing_define_gen_view
        self._gen_view_prop = self._dgs.drawing_gen_view_prop
        self._sel = self.editor.selection

    # ------------------------------------------------------------------
    # ISO Border & Title Block (Background View)
    # ------------------------------------------------------------------
    def _get_builtin_view(self, one_based_index: int, fallback_name: str) -> DrawingView:
        """
        Retrieve a sheet's built-in Main View (index ``1``) or Background View
        (index ``2``) by 1-based index so it works in **any** 3DEXPERIENCE UI
        language (e.g. ``View.2`` in English, ``Calque de fond`` / ``Vue.2`` in
        French, etc.), falling back to ``fallback_name`` only if indexing fails.
        """
        try:
            view_obj = self.views.item(one_based_index)
        except Exception:
            view_obj = self.views.item(fallback_name)
        return DrawingView(getattr(view_obj, "com_object", view_obj))

    def add_iso_title_block(
        self,
        *,
        title: str,
        organization: str = "",
        author: str = "",
        date_str: str = "",
        scale_label: str = "1:1",
        paper_label: str = "A4",
        sheet_number: str = "1/1",
        note: str | None = None,
        first_angle: bool = True,
        language: str = "en",
    ) -> None:
        """Draw an ISO frame, zone grid (D-C-B-A / 4-3-2-1), and title block in the Background View.

        ``language`` accepts ``"en"`` (default) or ``"fr"`` for French ISO title-block labels.
        """
        lang = str(language or "en").strip().lower()
        if lang.startswith("fr"):
            lbl_designed = "DESSINÉ PAR :"
            lbl_checked = "VÉRIFIÉ PAR :"
            lbl_date = "DATE :"
            lbl_size = "FORMAT"
            lbl_scale = "ÉCHELLE"
            lbl_sheet = "FEUILLE"
            default_note = "Généré avec 3DXPYAM (pycatia3dx)"
        else:
            lbl_designed = "DESIGNED BY:"
            lbl_checked = "CHECKED BY:"
            lbl_date = "DATE:"
            lbl_size = "SIZE"
            lbl_scale = "SCALE"
            lbl_sheet = "SHEET"
            default_note = "Generated with 3DXPYAM (pycatia3dx)"
        resolved_note = default_note if note is None else note

        bg_view = self._get_builtin_view(2, "View.2")
        bg_view.activate()
        f_bg = bg_view.factory_2d
        t_bg = bg_view.texts

        W, H, M = self.width, self.height, 10.0
        thick: list = []
        thin: list = []

        # Outer & inner border
        _add_poly(f_bg, [(0, 0), (W, 0), (W, H), (0, H)], closed=True, bucket=thin)
        _add_poly(f_bg, [(M, M), (W - M, M), (W - M, H - M), (M, H - M)], closed=True, bucket=thick)

        # Zone grid markers
        cols = ["D", "C", "B", "A"]
        rows = ["1", "2", "3", "4"]
        cw = (W - 2 * M) / 4.0
        rh = (H - 2 * M) / 4.0
        for idx, ch in enumerate(cols):
            cx = M + (idx + 0.5) * cw
            _add_text(t_bg, ch, cx, H - M * 0.5, size=3.2)
            _add_text(t_bg, ch, cx, M * 0.5, size=3.2)
            if idx > 0:
                x_div = M + idx * cw
                _add_poly(f_bg, [(x_div, M), (x_div, M - 4.0)], closed=False, bucket=thin)
                _add_poly(f_bg, [(x_div, H - M), (x_div, H - M + 4.0)], closed=False, bucket=thin)
        for idx, rn in enumerate(rows):
            ry = M + (idx + 0.5) * rh
            _add_text(t_bg, rn, M * 0.5, ry, size=3.2)
            _add_text(t_bg, rn, W - M * 0.5, ry, size=3.2)
            if idx > 0:
                y_div = M + idx * rh
                _add_poly(f_bg, [(M, y_div), (M - 4.0, y_div)], closed=False, bucket=thin)
                _add_poly(f_bg, [(W - M, y_div), (W - M + 4.0, y_div)], closed=False, bucket=thin)

        # Title block in bottom-right corner (180 mm wide x 48 mm tall)
        tx1 = W - M
        tx0 = max(M, tx1 - 180.0)
        ty0 = M
        ty1 = M + 48.0
        c1 = tx0 + 45.0
        c2 = tx1 - 25.0
        _add_poly(f_bg, [(tx0, ty0), (tx1, ty0), (tx1, ty1), (tx0, ty1)], closed=True, bucket=thick)
        _add_poly(f_bg, [(c1, ty0), (c1, ty1)], closed=False, bucket=thin)
        _add_poly(f_bg, [(c2, ty0), (c2, ty1)], closed=False, bucket=thin)
        _add_poly(f_bg, [(tx0, ty0 + 22.0), (c2, ty0 + 22.0)], closed=False, bucket=thin)
        _add_poly(f_bg, [(tx0, ty0 + 11.0), (c2, ty0 + 11.0)], closed=False, bucket=thin)
        _add_poly(f_bg, [(tx0, ty0 + 35.0), (c1, ty0 + 35.0)], closed=False, bucket=thin)
        _add_poly(f_bg, [(tx0 + 18.0, ty0), (tx0 + 18.0, ty0 + 22.0)], closed=False, bucket=thin)
        _add_poly(f_bg, [(c2 - 22.0, ty0), (c2 - 22.0, ty0 + 11.0)], closed=False, bucket=thin)

        # Projection symbol (ISO First-Angle / Third-Angle)
        sx = tx0 + 22.0
        sy = ty0 + 16.5
        if first_angle:
            _add_poly(f_bg, [(sx, sy - 2.0), (sx + 6.0, sy - 3.5), (sx + 6.0, sy + 3.5), (sx, sy + 2.0)], closed=True, bucket=thin)
            f_bg.create_circle(sx + 14.0, sy, 3.5, 0.0, 2.0 * math.pi)
            f_bg.create_circle(sx + 14.0, sy, 1.8, 0.0, 2.0 * math.pi)
        else:
            f_bg.create_circle(sx + 4.0, sy, 3.5, 0.0, 2.0 * math.pi)
            f_bg.create_circle(sx + 4.0, sy, 1.8, 0.0, 2.0 * math.pi)
            _add_poly(f_bg, [(sx + 11.0, sy - 2.0), (sx + 17.0, sy - 3.5), (sx + 17.0, sy + 3.5), (sx + 11.0, sy + 2.0)], closed=True, bucket=thin)

        # Texts (generous padding so no text clips cell borders)
        _add_text(t_bg, lbl_designed, tx0 + 2.0, ty1 - 1.4, size=1.5, anchor=CatTextAnchorPosition.catTopLeft)
        if author:
            _add_text(t_bg, author, tx0 + 22.5, ty1 - 7.0, size=2.4)
        if date_str:
            _add_text(t_bg, f"{lbl_date} {date_str}", tx0 + 2.0, ty0 + 36.2, size=1.6, anchor=CatTextAnchorPosition.catBottomLeft)
        _add_text(t_bg, lbl_checked, tx0 + 2.0, ty0 + 33.8, size=1.5, anchor=CatTextAnchorPosition.catTopLeft)
        _add_text(t_bg, lbl_size, tx0 + 9.0, ty0 + 19.6, size=1.5)
        _add_text(t_bg, paper_label, tx0 + 9.0, ty0 + 14.3, size=3.0, bold=True)
        _add_text(t_bg, lbl_scale, tx0 + 9.0, ty0 + 8.6, size=1.5)
        _add_text(t_bg, scale_label, tx0 + 9.0, ty0 + 3.4, size=2.8, bold=True)

        title_cx = (c1 + c2) / 2.0
        title_size = 4.2 if len(title) <= 24 else max(2.8, 4.2 * 24.0 / len(title))
        _add_text(t_bg, title, title_cx, ty0 + 35.0, size=title_size, bold=True)
        if organization:
            _add_text(t_bg, organization, title_cx, ty0 + 16.5, size=3.2)
        _add_text(t_bg, lbl_sheet, c2 - 11.0, ty0 + 8.6, size=1.5)
        _add_text(t_bg, sheet_number, c2 - 11.0, ty0 + 3.4, size=2.6)
        if resolved_note:
            _add_text(t_bg, resolved_note, (c1 + (c2 - 22.0)) / 2.0, ty0 + 5.5, size=1.9)

        # Revision rows
        for k, lettre in enumerate(["A", "B", "C", "D", "E", "F", "G"]):
            yk = ty0 + 3.3 + k * 6.4
            if k < 6:
                _add_poly(f_bg, [(c2, ty0 + (k + 1) * 6.4), (tx1, ty0 + (k + 1) * 6.4)], closed=False, bucket=thin)
            _add_text(t_bg, f"{lettre}  -", (c2 + tx1) / 2.0, yk, size=2.0)

        try:
            self.sheet.update()
        except Exception:
            pass
        fresh_sel = self.editor.selection
        _set_vis_style(fresh_sel, thick, width=3, line_type=1)
        _set_vis_style(fresh_sel, thin, width=1, line_type=1)

        # Reactivate main working view (1-based index 1, language-independent)
        self._get_builtin_view(1, "View.1").activate()

    # ------------------------------------------------------------------
    # True 3D-Linked Generative Views
    # ------------------------------------------------------------------
    def _configure_view_caption(
        self,
        view: DrawingView,
        caption: str | None,
        show_caption: bool,
        caption_pos: tuple[float, float] | None = None,
    ) -> None:
        view.frame_visualization = False
        if not show_caption and caption is None:
            while view.texts.count > 0:
                view.texts.remove(1)
        elif caption is not None and view.texts.count > 0:
            t0 = view.texts.item(1)
            t0.text = caption
            if caption_pos is not None:
                t0.x = float(caption_pos[0])
                t0.y = float(caption_pos[1])

    def add_front_view(
        self,
        x: float,
        y: float,
        *,
        plane: tuple[float, float, float, float, float, float] = (1.0, 0.0, 0.0, 0.0, 0.0, 1.0),
        caption: str | None = None,
        show_caption: bool = False,
    ) -> DrawingView:
        """Create a true 3D-linked Generative Front View."""
        view = self._ddgv.define_front_view(
            float(x), float(y), self.link, plane, "", False, self._gen_view_prop
        )
        view.drawing_gen_view.put_links(1, self.link)
        view.drawing_gen_view.update()
        self._configure_view_caption(view, caption, show_caption)
        return view

    def add_projection_view(
        self,
        x: float,
        y: float,
        parent_view: DrawingView,
        direction: str | int = "left",
        *,
        unalign: bool = False,
        caption: str | None = None,
        show_caption: bool = False,
    ) -> DrawingView:
        """Create a true 3D-linked Generative Projection View (left/right/top/bottom/rear)."""
        proj_type = _PROJ_DIRS[direction.lower()] if isinstance(direction, str) else int(direction)
        view = self._ddgv.define_projection_view(
            float(x), float(y), parent_view, proj_type, "", True, self._gen_view_prop
        )
        if unalign:
            view.un_aligned_with_reference_view()
            view.x_axis_data = float(x)
            view.y_axis_data = float(y)
        self._configure_view_caption(view, caption, show_caption)
        return view

    def add_section_view(
        self,
        x: float,
        y: float,
        parent_view: DrawingView,
        profile: Sequence[float],
        *,
        side: int = 0,
        section_type: str = "SectionView",
        profile_type: str = "CatOffsetSectionProfile",
        unalign: bool = False,
        caption: str | None = None,
        show_caption: bool = True,
        caption_pos: tuple[float, float] | None = None,
    ) -> DrawingView:
        """Create a true 3D-linked Generative Section View (with automatic CATIA hatching & callouts)."""
        view = self._ddgv.define_section_view(
            float(x),
            float(y),
            tuple(float(v) for v in profile),
            section_type,
            profile_type,
            int(side),
            parent_view,
            "",
            True,
            self._gen_view_prop,
        )
        if unalign:
            view.un_aligned_with_reference_view()
            view.x_axis_data = float(x)
            view.y_axis_data = float(y)
        self._configure_view_caption(view, caption, show_caption, caption_pos=caption_pos)
        return view

    def add_isometric_view(
        self,
        x: float,
        y: float,
        *,
        plane: tuple[float, float, float, float, float, float] = (
            0.70710678,
            -0.70710678,
            0.0,
            0.40824829,
            0.40824829,
            0.81649658,
        ),
        caption: str | None = None,
        show_caption: bool = False,
    ) -> DrawingView:
        """Create a true 3D-linked Generative Isometric View."""
        view = self._ddgv.define_isometric_view(
            float(x), float(y), self.link, plane, "", False, self._gen_view_prop
        )
        view.drawing_gen_view.put_links(1, self.link)
        view.drawing_gen_view.update()
        self._configure_view_caption(view, caption, show_caption)
        return view

    @staticmethod
    def _view_box(view: DrawingView) -> tuple[float, float, float, float, float, float]:
        """Return ``(width, height, dx_min, dx_max, dy_min, dy_max)`` relative to the view axis."""
        xmin, xmax, ymin, ymax = view.size()
        ax, ay = float(view.x_axis_data), float(view.y_axis_data)
        w = max(1.0, float(xmax) - float(xmin))
        h = max(1.0, float(ymax) - float(ymin))
        return w, h, float(xmin) - ax, float(xmax) - ax, float(ymin) - ay, float(ymax) - ay

    @staticmethod
    def _place_view_centered(view: DrawingView, target_cx: float, target_cy: float) -> None:
        """Shift ``view`` so its true 2D bounding-box center lands at ``(target_cx, target_cy)``."""
        _, _, dx0, dx1, dy0, dy1 = TechnicalDrawingBuilder._view_box(view)
        cur_cx_offset = 0.5 * (dx0 + dx1)
        cur_cy_offset = 0.5 * (dy0 + dy1)
        view.x_axis_data = float(target_cx) - cur_cx_offset
        view.y_axis_data = float(target_cy) - cur_cy_offset

    def add_standard_views(
        self,
        *,
        front_plane: tuple[float, float, float, float, float, float] = (1.0, 0.0, 0.0, 0.0, 0.0, 1.0),
        side_direction: str = "right",
        top_direction: str = "bottom",
        include_iso: bool = True,
        auto_scale: bool = True,
        title_block_height: float = 52.0,
        margin: float = 24.0,
        gutter: float = 36.0,
        show_captions: bool = False,
    ) -> dict[str, Any]:
        """
        Create a clean, non-overlapping ISO 4-view layout (**Front**, **Side**,
        **Top**, and optional **Isometric**) automatically scaled and positioned
        inside the printable sheet zone above the title block.

        In ISO First-Angle projection (default), ``side_direction="right"`` places
        the Left-side projection to the right of Front, and ``top_direction="bottom"``
        places the Top view neatly below Front (or above Front when projected upward).

        Returns a dict ``{"front", "side", "top", "iso", "scale", "scale_label"}``.
        """
        # 1. Create the 4 generative views at temporary positions
        front = self.add_front_view(80.0, 130.0, plane=front_plane, show_caption=show_captions)
        side = self.add_projection_view(170.0, 130.0, front, side_direction, show_caption=show_captions)
        top = self.add_projection_view(80.0, 80.0, front, top_direction, show_caption=show_captions)
        iso = self.add_isometric_view(220.0, 145.0, show_caption=show_captions) if include_iso else None
        self.sheet.update()

        # 2. Measure true 2D view bounding boxes at current sheet scale
        cur_scale = float(self.sheet.scale) or 1.0
        wf, hf, *_ = self._view_box(front)
        ws, hs, *_ = self._view_box(side)
        wt, ht, *_ = self._view_box(top)
        wi, hi = (self._view_box(iso)[:2] if iso is not None else (0.0, 0.0))

        # Normalize dimensions to scale=1.0
        wf1, hf1 = wf / cur_scale, hf / cur_scale
        ws1, hs1 = ws / cur_scale, hs / cur_scale
        wt1, ht1 = wt / cur_scale, ht / cur_scale
        wi1, hi1 = wi / cur_scale, hi / cur_scale

        # Safe drawing area above the bottom-right title block
        x_left = 10.0 + margin
        x_right = self.width - 10.0 - margin
        y_top = self.height - 10.0 - margin
        y_bot_left = 10.0 + margin  # Left side can go down to bottom border (title block is right-aligned)
        y_bot_right = 10.0 + title_block_height + 10.0  # Right side stays clearly above the 48mm title block

        avail_w = max(40.0, x_right - x_left)
        avail_h_left = max(40.0, y_top - y_bot_left)
        avail_h_right = max(40.0, y_top - y_bot_right)

        # 3. Choose largest clean ISO scale so all 4 views + dimension gutters fit cleanly
        chosen_scale = cur_scale
        if auto_scale:
            col1_w1 = max(wf1, wt1)
            col2_w1 = max(ws1, wi1)
            req_w1 = col1_w1 + col2_w1
            req_h_left1 = hf1 + ht1
            req_h_right1 = max(hs1, hi1) if iso is None else (hs1 + hi1)

            s_w = (avail_w - gutter) / max(1.0, req_w1)
            s_hl = (avail_h_left - gutter) / max(1.0, req_h_left1)
            s_hr = (avail_h_right - (gutter if iso is not None else 0.0)) / max(1.0, req_h_right1)
            s_max = min(s_w, s_hl, s_hr)

            chosen_scale = _ISO_STANDARD_SCALES[-1][0]
            for sc_val, _ in _ISO_STANDARD_SCALES:
                if sc_val <= s_max + 1e-6:
                    chosen_scale = sc_val
                    break

            if abs(chosen_scale - cur_scale) > 1e-6:
                self.sheet.scale = float(chosen_scale)
                for v in (front, side, top, iso):
                    if v is not None:
                        try:
                            v.scale = float(chosen_scale)
                        except Exception:
                            pass
                self.sheet.update()

        # 4. Re-read exact view sizes at chosen scale and position with guaranteed separation
        wf, hf, *_ = self._view_box(front)
        ws, hs, *_ = self._view_box(side)
        wt, ht, *_ = self._view_box(top)
        wi, hi = (self._view_box(iso)[:2] if iso is not None else (0.0, 0.0))

        # Horizontal column centers
        col1_w = max(wf, wt)
        col2_w = max(ws, wi)
        total_w = col1_w + gutter + col2_w
        x_start = x_left + max(0.0, 0.5 * (avail_w - total_w))
        col1_cx = x_start + 0.5 * col1_w
        col2_cx = x_start + col1_w + gutter + 0.5 * col2_w

        # Vertical centers: Front in upper-left, Top cleanly below Front;
        # Side horizontally aligned with Front (upper-right or mid-right), Iso cleanly placed without overlap
        row1_h = max(hf, hs)
        front_cy = y_top - 0.5 * row1_h
        top_cy = max(y_bot_left + 0.5 * ht, front_cy - 0.5 * row1_h - gutter - 0.5 * ht)

        # Ensure Front stays above title block too if Side is aligned horizontally with Front
        if iso is not None:
            # Put Side aligned horizontally with Front in upper-right if room, and Iso cleanly in bottom-left/mid-right
            # Check if Side + Iso fit stacked in column 2 above title block:
            if (hs + gutter + hi) <= avail_h_right + 2.0:
                front_cy = y_top - 0.5 * row1_h
                side_cy = front_cy
                iso_cy = max(y_bot_right + 0.5 * hi, side_cy - 0.5 * hs - gutter - 0.5 * hi)
                top_cy = max(y_bot_left + 0.5 * ht, front_cy - 0.5 * hf - gutter - 0.5 * ht)
            else:
                # 3-column horizontal layout: Front (left), Side (center), Iso (top-right), Top (below Front)
                c1_w = max(wf, wt)
                gap = max(16.0, min(gutter, (avail_w - c1_w - ws - wi) / 2.0))
                col1_cx = x_left + 0.5 * c1_w
                col2_cx = x_left + c1_w + gap + 0.5 * ws
                iso_cx = x_right - 0.5 * wi
                front_cy = y_top - 0.5 * max(hf, hs)
                side_cy = front_cy
                iso_cy = y_top - 0.5 * hi
                top_cy = max(y_bot_left + 0.5 * ht, front_cy - 0.5 * hf - gap - 0.5 * ht)

                self._place_view_centered(front, col1_cx, front_cy)
                self._place_view_centered(side, col2_cx, side_cy)
                self._place_view_centered(top, col1_cx, top_cy)
                self._place_view_centered(iso, iso_cx, iso_cy)
                self.sheet.update()
                return {
                    "front": front,
                    "side": side,
                    "top": top,
                    "iso": iso,
                    "scale": chosen_scale,
                    "scale_label": _format_iso_scale(chosen_scale),
                }
        else:
            side_cy = front_cy
            iso_cy = None

        self._place_view_centered(front, col1_cx, front_cy)
        self._place_view_centered(side, col2_cx, side_cy)
        self._place_view_centered(top, col1_cx, top_cy)
        if iso is not None and iso_cy is not None:
            self._place_view_centered(iso, col2_cx, iso_cy)

        self.sheet.update()
        return {
            "front": front,
            "side": side,
            "top": top,
            "iso": iso,
            "scale": chosen_scale,
            "scale_label": _format_iso_scale(chosen_scale),
        }

    # ------------------------------------------------------------------
    # Native CATIA DrawingDimension Objects & 3D Associative Dimensions
    # ------------------------------------------------------------------
    def _hide_elements(self, elements: Sequence[Any]) -> None:
        if not elements:
            return
        self._sel.clear()
        for el in elements:
            self._sel.add(el)
        self._sel.vis_properties.set_show(1)  # catVisPropertyNoShowAttr
        self._sel.clear()

    def set_dimensions_color(self, dims: Sequence[DrawingDimension], rgb: tuple[int, int, int] = (0, 0, 0)) -> None:
        """
        Set visual color (default ISO jet black ``(0, 0, 0)``) on one or more
        CATIA ``DrawingDimension`` objects, updating both ``VisProperties`` (with
        override inheritance=0) and the dimension/extension line & symbol colors
        so dimensions never stay CATIA's default neon green.
        """
        if not dims:
            return
        r, g, b = int(rgb[0]), int(rgb[1]), int(rgb[2])
        packed_rgb = (r & 0xFF) | ((g & 0xFF) << 8) | ((b & 0xFF) << 16)

        for d in dims:
            try:
                dl = d.get_dim_line()
                dl.color = packed_rgb
                for s_idx in (1, 2, 3):
                    try:
                        dl.set_symb_color(s_idx, packed_rgb)
                    except Exception:
                        pass
            except Exception:
                pass
            try:
                el = d.get_dim_ext_line()
                el.color = packed_rgb
            except Exception:
                pass

        try:
            fresh_sel = self.editor.selection
            fresh_sel.clear()
            for d in dims:
                fresh_sel.add(d)
            fresh_sel.vis_properties.set_real_color(r, g, b, 0)
            fresh_sel.clear()
        except Exception:
            try:
                self._sel.clear()
                for d in dims:
                    self._sel.add(d)
                self._sel.vis_properties.set_real_color(r, g, b, 1)
                self._sel.clear()
            except Exception:
                pass

    def generate_dimensions(self) -> None:
        """Invoke CATIA's associative 3D-to-2D ``GenerateDimensions`` across the sheet."""
        self.sheet.generate_dimensions()
        self.sheet.update()

    def generate_dimensions_for_view(
        self,
        view: DrawingView,
        *,
        selector=None,
        color_black: bool = True,
    ) -> list[DrawingDimension]:
        """
        Generate 100% genuine 3D-associative dimensions exclusively onto ``view``
        by temporarily locking all other generative views on the sheet and calling
        CATIA's native ``sheet.generate_dimensions()``.

        Parameters
        ----------
        view:
            Target ``DrawingView`` that should receive the 3D-linked dimensions.
        selector:
            Optional callable ``selector(dim, dim_type, value, bbox)`` called for
            each generated dimension on ``view``:
            - Return ``None`` or ``False`` to discard the dimension.
            - Return ``True`` to keep it at CATIA's default position.
            - Return ``(tx, ty)`` to keep it and place its value at ``(tx, ty)``.
            - Return a ``dict`` supporting ``pos=(tx, ty)``, ``prefix`` (str),
              ``suffix`` (str), ``symbols_side`` (int) to keep and style it.
        color_black:
            If ``True``, set the kept dimensions to crisp ISO black ``(0, 0, 0)``.
        """
        gen_views = [
            DrawingView(self.views.item(i).com_object)
            for i in range(3, self.views.count + 1)
        ]
        prev_locks = [v.lock_status for v in gen_views]
        target_name = view.name
        try:
            for v in gen_views:
                v.lock_status = (v.name != target_name)
            self.sheet.generate_dimensions()
            self.sheet.update()
        finally:
            for v, prev in zip(gen_views, prev_locks):
                v.lock_status = prev

        kept: list[DrawingDimension] = []
        to_remove: list[int] = []
        for idx in range(1, view.dimensions.count + 1):
            d = view.dimensions.item(idx)
            if selector is None:
                kept.append(d)
                continue
            dt = int(d.dim_type)
            val = float(d.get_value().value)
            try:
                bx = tuple(float(c) for c in d.get_boundary_box())
            except Exception:
                bx = ()
            decision = selector(d, dt, val, bx)
            if decision is None or decision is False:
                to_remove.append(idx)
                continue
            if isinstance(decision, dict):
                if "prefix" in decision or "suffix" in decision:
                    d.get_value().set_bault_text(
                        1,
                        str(decision.get("prefix", "")),
                        str(decision.get("suffix", "")),
                        "",
                        "",
                    )
                if "symbols_side" in decision:
                    d.symbols_side = int(decision["symbols_side"])
                if "pos" in decision and decision["pos"] is not None:
                    tx, ty = decision["pos"]
                    d.move_value(float(tx), float(ty), 0, 0)
            elif isinstance(decision, (tuple, list)) and len(decision) == 2:
                d.move_value(float(decision[0]), float(decision[1]), 0, 0)
            kept.append(d)

        for idx in reversed(to_remove):
            view.dimensions.remove(idx)

        if color_black and kept:
            self.set_dimensions_color(kept, (0, 0, 0))
        return kept

    def generate_and_arrange_dimensions(
        self,
        *,
        views: Sequence[DrawingView] | None = None,
        exclude_views: Sequence[DrawingView] = (),
        remove_duplicates: bool = True,
        ignore_values: Sequence[float] = (),
        color_black: bool = True,
        margin: float = 8.5,
        step: float = 7.0,
    ) -> list[DrawingDimension]:
        """
        Invoke CATIA's associative 3D-to-2D ``GenerateDimensions()`` cleanly onto
        orthographic views (locking any ``exclude_views`` such as Isometric views),
        deduplicate dimensions across the sheet, stagger them neatly outside each
        view's exact geometry bounding box in ISO 129 order (smallest inner,
        largest outer, zero text overlap, scale-compensated), and style them in
        crisp ISO black.
        """
        all_gen_views = [
            DrawingView(self.views.item(i).com_object)
            for i in range(3, self.views.count + 1)
        ]
        excluded_names = {getattr(v, "name", "") for v in exclude_views if v is not None}
        if views is not None:
            included_names = {getattr(v, "name", "") for v in views}
            for v in all_gen_views:
                if v.name not in included_names:
                    excluded_names.add(v.name)

        # Snapshot pure 3D geometry bounds in view-local model coordinates BEFORE
        # GenerateDimensions() so dimensions never distort the geometry box.
        geom_boxes: dict[str, tuple[float, float, float, float, float]] = {}
        for v in all_gen_views:
            if v.name in excluded_names:
                continue
            try:
                v_scale = float(v.scale) or float(self.sheet.scale) or 1.0
            except Exception:
                v_scale = 1.0
            try:
                xmin, xmax, ymin, ymax = v.size()
                ax, ay = float(v.x_axis_data), float(v.y_axis_data)
                geom_boxes[v.name] = (
                    (float(xmin) - ax) / v_scale,
                    (float(xmax) - ax) / v_scale,
                    (float(ymin) - ay) / v_scale,
                    (float(ymax) - ay) / v_scale,
                    v_scale,
                )
            except Exception:
                geom_boxes[v.name] = (-20.0, 20.0, -10.0, 30.0, v_scale)

        prev_locks = [v.lock_status for v in all_gen_views]
        try:
            for v in all_gen_views:
                if v.name in excluded_names:
                    v.lock_status = True
            self.sheet.generate_dimensions()
            self.sheet.update()
        finally:
            for v, prev in zip(all_gen_views, prev_locks):
                v.lock_status = prev

        target_views = [v for v in all_gen_views if v.name not in excluded_names]
        _RADIAL_TYPES = {4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 17, 18, 19}

        kept: list[DrawingDimension] = []
        seen_sheet_keys: set[tuple[int, float]] = set()
        for view in target_views:
            # Remove ignored or duplicate dimensions across the sheet (iterate backwards)
            to_remove: list[int] = []
            for idx in range(1, view.dimensions.count + 1):
                d = view.dimensions.item(idx)
                val = round(float(d.get_value().value), 3)
                if any(abs(val - ig) < 1e-2 for ig in ignore_values):
                    to_remove.append(idx)
                    continue
                key = (int(d.dim_type), val)
                if remove_duplicates and key in seen_sheet_keys:
                    to_remove.append(idx)
                else:
                    seen_sheet_keys.add(key)

            for idx in reversed(to_remove):
                view.dimensions.remove(idx)

            if view.dimensions.count == 0:
                continue

            lx0, lx1, ly0, ly1, v_scale = geom_boxes.get(
                view.name, (-20.0, 20.0, -10.0, 30.0, 1.0)
            )
            inv_s = 1.0 / (v_scale if v_scale > 1e-6 else 1.0)
            m = float(margin) * inv_s
            st = float(step) * inv_s
            cx = 0.5 * (lx0 + lx1)
            cy = 0.5 * (ly0 + ly1)

            # Sheet inner-border bounds converted into view-local coordinates so
            # no dimension ever crosses outside the ISO drawing border.
            try:
                vax, vay = float(view.x_axis_data), float(view.y_axis_data)
                min_lx = (15.0 - vax) * inv_s
                max_lx = (self.width - 15.0 - vax) * inv_s
                min_ly = (15.0 - vay) * inv_s
                max_ly = (self.height - 15.0 - vay) * inv_s
            except Exception:
                min_lx, max_lx, min_ly, max_ly = -1e6, 1e6, -1e6, 1e6

            def _clamp(px: float, py: float) -> tuple[float, float]:
                return (
                    max(min_lx, min(max_lx, float(px))),
                    max(min_ly, min(max_ly, float(py))),
                )

            # Classify every dimension by true orientation using its initial bbox
            lanes: dict[str, list[tuple[float, float, float, DrawingDimension]]] = {
                "top": [],
                "bottom": [],
                "left": [],
                "right": [],
            }
            radials: list[tuple[float, float, float, DrawingDimension]] = []
            view_dims: list[DrawingDimension] = []

            for idx in range(1, view.dimensions.count + 1):
                d = view.dimensions.item(idx)
                view_dims.append(d)
                dt = int(d.dim_type)
                val = float(d.get_value().value)
                orig_cx, orig_cy = cx, cy
                is_vertical = False
                try:
                    bb = d.get_boundary_box()
                    if bb and len(bb) >= 8:
                        orig_cx = 0.25 * (bb[0] + bb[2] + bb[4] + bb[6])
                        orig_cy = 0.25 * (bb[1] + bb[3] + bb[5] + bb[7])
                        edge_dx = abs(float(bb[2]) - float(bb[0]))
                        edge_dy = abs(float(bb[3]) - float(bb[1]))
                        is_vertical = edge_dy > edge_dx
                except Exception:
                    pass

                if dt in _RADIAL_TYPES:
                    radials.append((val, orig_cx, orig_cy, d))
                elif is_vertical:
                    # Prefer nearer side, balance so neither side gets overloaded
                    pref = "left" if orig_cx < cx else "right"
                    other = "right" if pref == "left" else "left"
                    lane = other if len(lanes[pref]) >= len(lanes[other]) + 2 else pref
                    lanes[lane].append((val, orig_cx, orig_cy, d))
                else:
                    pref = "bottom" if orig_cy <= cy else "top"
                    other = "top" if pref == "bottom" else "bottom"
                    lane = other if len(lanes[pref]) >= len(lanes[other]) + 2 else pref
                    lanes[lane].append((val, orig_cx, orig_cy, d))

            # ISO 129 order: smallest dimension closest to the part, largest outermost
            for lane_name, items in lanes.items():
                items.sort(key=lambda t: t[0])
                for k, (_, ox, oy, d) in enumerate(items):
                    if lane_name == "top":
                        tx, ty = _clamp(max(lx0, min(lx1, ox)), ly1 + m + k * st)
                    elif lane_name == "bottom":
                        tx, ty = _clamp(max(lx0, min(lx1, ox)), ly0 - m - k * st)
                    elif lane_name == "right":
                        tx, ty = _clamp(lx1 + m + k * st, max(ly0, min(ly1, oy)))
                    else:
                        tx, ty = _clamp(lx0 - m - k * st, max(ly0, min(ly1, oy)))
                    try:
                        d.move_value(tx, ty, 0, 0)
                    except Exception:
                        pass

            # Fan radial / diameter / angle dimensions cleanly into outer corners
            if radials:
                radials.sort(key=lambda t: t[0])
                top_rows = len(lanes["top"])
                left_rows = len(lanes["left"])
                right_rows = len(lanes["right"])
                corner_slots = [
                    ("tl", lx0 - m - left_rows * st, ly1 + m + max(0, top_rows - 1) * st, -1.0, 1.0),
                    ("tr", lx1 + m + right_rows * st, ly1 + m + max(0, top_rows - 1) * st, 1.0, 1.0),
                    ("bl", lx0 - m - left_rows * st, ly0 - m, -1.0, -1.0),
                    ("br", lx1 + m + right_rows * st, ly0 - m, 1.0, -1.0),
                ]
                corner_counts = {c[0]: 0 for c in corner_slots}
                for _, ox, oy, d in radials:
                    key_c = ("t" if oy >= cy else "b") + ("l" if ox <= cx else "r")
                    # Use each corner once before stacking a second leader in any corner
                    if corner_counts[key_c] >= 1:
                        # Prefer adjacent corner on the same horizontal side first
                        alt_same_x = ("b" if key_c[0] == "t" else "t") + key_c[1]
                        if corner_counts[alt_same_x] == 0:
                            key_c = alt_same_x
                        else:
                            key_c = min(corner_counts, key=lambda ck: corner_counts[ck])
                    slot = next(c for c in corner_slots if c[0] == key_c)
                    k = corner_counts[key_c]
                    corner_counts[key_c] += 1
                    _, bx, by, sx, sy = slot
                    tx, ty = _clamp(
                        bx + sx * (k * 10.0 * inv_s),
                        by + sy * (k * 7.0 * inv_s),
                    )
                    try:
                        d.move_value(tx, ty, 0, 0)
                    except Exception:
                        pass

            if color_black and view_dims:
                self.set_dimensions_color(view_dims, (0, 0, 0))
            kept.extend(view_dims)

        self.sheet.update()
        return kept

    def add_dimension(
        self,
        view: DrawingView,
        p1: tuple[float, float],
        p2: tuple[float, float],
        pos: tuple[float, float],
        *,
        vertical: bool = False,
        prefix: str = "",
        suffix: str = "",
        black: bool = True,
    ) -> DrawingDimension:
        """
        Create a genuine native CATIA ``DrawingDimension`` (distance) inside ``view``
        between 2D local points ``p1`` and ``p2``, positioned at ``pos``.
        """
        view.activate()
        f2d = view.factory_2d
        pt1 = f2d.create_point(float(p1[0]), float(p1[1]))
        pt2 = f2d.create_point(float(p2[0]), float(p2[1]))
        self._hide_elements((pt1, pt2))

        rep = CatDimLineRep.catDimVert if vertical else CatDimLineRep.catDimHoriz
        dim = view.dimensions.add(
            CatDimType.catDimDistance,
            (pt1, pt2),
            (float(p1[0]), float(p1[1]), float(p2[0]), float(p2[1])),
            rep,
        )
        if prefix or suffix:
            dim.get_value().set_bault_text(1, prefix, suffix, "", "")
        dim.move_value(float(pos[0]), float(pos[1]), 0, 0)
        if black:
            self.set_dimensions_color((dim,), (0, 0, 0))
        return dim

    def add_diameter_dimension(
        self,
        view: DrawingView,
        center: tuple[float, float],
        radius: float,
        pos: tuple[float, float],
        *,
        touch_angle_deg: float = 135.0,
        black: bool = True,
    ) -> DrawingDimension:
        """Create a genuine native CATIA diameter ``DrawingDimension`` inside ``view``."""
        view.activate()
        f2d = view.factory_2d
        cx, cy = float(center[0]), float(center[1])
        r = float(radius)
        circ = f2d.create_closed_circle(cx, cy, r)
        self._hide_elements((circ,))

        ang = math.radians(touch_angle_deg)
        sx, sy = cx + r * math.cos(ang), cy + r * math.sin(ang)
        dim = view.dimensions.add(
            CatDimType.catDimDiameter,
            (circ,),
            (sx, sy),
            CatDimLineRep.catDimAuto,
        )
        dim.move_value(float(pos[0]), float(pos[1]), 0, 0)
        if black:
            self.set_dimensions_color((dim,), (0, 0, 0))
        return dim

    def add_radius_dimension(
        self,
        view: DrawingView,
        center: tuple[float, float],
        radius: float,
        pos: tuple[float, float],
        *,
        touch_angle_deg: float = 45.0,
        black: bool = True,
    ) -> DrawingDimension:
        """Create a genuine native CATIA radius ``DrawingDimension`` inside ``view``."""
        view.activate()
        f2d = view.factory_2d
        cx, cy = float(center[0]), float(center[1])
        r = float(radius)
        circ = f2d.create_closed_circle(cx, cy, r)
        self._hide_elements((circ,))

        ang = math.radians(touch_angle_deg)
        sx, sy = cx + r * math.cos(ang), cy + r * math.sin(ang)
        dim = view.dimensions.add(
            CatDimType.catDimRadius,
            (circ,),
            (sx, sy),
            CatDimLineRep.catDimAuto,
        )
        dim.move_value(float(pos[0]), float(pos[1]), 0, 0)
        if black:
            self.set_dimensions_color((dim,), (0, 0, 0))
        return dim

    def add_angle_dimension(
        self,
        view: DrawingView,
        vertex: tuple[float, float],
        angle1_deg: float,
        angle2_deg: float,
        pos: tuple[float, float],
        *,
        leg_length: float = 10.0,
        black: bool = True,
    ) -> DrawingDimension:
        """Create a genuine native CATIA angle ``DrawingDimension`` inside ``view``."""
        view.activate()
        f2d = view.factory_2d
        vx, vy = float(vertex[0]), float(vertex[1])
        a1, a2 = math.radians(angle1_deg), math.radians(angle2_deg)
        x1, y1 = vx + leg_length * math.cos(a1), vy + leg_length * math.sin(a1)
        x2, y2 = vx + leg_length * math.cos(a2), vy + leg_length * math.sin(a2)
        l1 = f2d.create_line(vx, vy, x1, y1)
        l2 = f2d.create_line(vx, vy, x2, y2)
        self._hide_elements((l1, l2))

        dim = view.dimensions.add(
            CatDimType.catDimAngle,
            (l1, l2),
            (x1, y1, x2, y2),
            CatDimLineRep.catDimAuto,
        )
        dim.move_value(float(pos[0]), float(pos[1]), 0, 0)
        if black:
            self.set_dimensions_color((dim,), (0, 0, 0))
        return dim

    def add_linear_dimension(
        self,
        view: DrawingView,
        p1: tuple[float, float],
        p2: tuple[float, float],
        *,
        line_pos: float,
        label: str,
        vertical: bool = False,
        text_offset: tuple[float, float] = (0.0, 0.0),
        font_size: float = 2.6,
    ) -> None:
        """Add a clean ISO linear dimension anchored in the generative view's local 2D frame."""
        view.activate()
        f2d = view.factory_2d
        texts = view.texts
        thin: list = []
        x1, y1 = p1
        x2, y2 = p2

        if vertical:
            tx = float(line_pos)
            sgn1 = 1.0 if tx >= x1 else -1.0
            sgn2 = 1.0 if tx >= x2 else -1.0
            thin.append(f2d.create_line(float(x1 + sgn1 * 0.8), float(y1), float(tx + sgn1 * 1.5), float(y1)))
            thin.append(f2d.create_line(float(x2 + sgn2 * 0.8), float(y2), float(tx + sgn2 * 1.5), float(y2)))
            ya, yb = min(y1, y2), max(y1, y2)
            if yb - ya >= 5.0:
                thin.append(f2d.create_line(tx, float(ya), tx, float(yb)))
                for ye, dy in [(ya, 1.0), (yb, -1.0)]:
                    thin.append(f2d.create_line(tx, float(ye), tx - 0.5, float(ye + dy * 1.7)))
                    thin.append(f2d.create_line(tx, float(ye), tx + 0.5, float(ye + dy * 1.7)))
            else:
                thin.append(f2d.create_line(tx, float(ya - 3.5), tx, float(yb + 3.5)))
                for ye, dy in [(ya, -1.0), (yb, 1.0)]:
                    thin.append(f2d.create_line(tx, float(ye), tx - 0.5, float(ye + dy * 1.7)))
                    thin.append(f2d.create_line(tx, float(ye), tx + 0.5, float(ye + dy * 1.7)))
            _add_text(
                texts,
                label,
                tx + text_offset[0],
                (ya + yb) / 2.0 + text_offset[1],
                size=font_size,
                angle=math.pi / 2.0,
            )
        else:
            ty = float(line_pos)
            sgn1 = 1.0 if ty >= y1 else -1.0
            sgn2 = 1.0 if ty >= y2 else -1.0
            thin.append(f2d.create_line(float(x1), float(y1 + sgn1 * 0.8), float(x1), float(ty + sgn1 * 1.5)))
            thin.append(f2d.create_line(float(x2), float(y2 + sgn2 * 0.8), float(x2), float(ty + sgn2 * 1.5)))
            xa, xb = min(x1, x2), max(x1, x2)
            if xb - xa >= 5.0:
                thin.append(f2d.create_line(float(xa), ty, float(xb), ty))
                for xe, dx in [(xa, 1.0), (xb, -1.0)]:
                    thin.append(f2d.create_line(float(xe), ty, float(xe + dx * 1.7), ty - 0.5))
                    thin.append(f2d.create_line(float(xe), ty, float(xe + dx * 1.7), ty + 0.5))
            else:
                thin.append(f2d.create_line(float(xa - 3.5), ty, float(xb + 3.5), ty))
                for xe, dx in [(xa, -1.0), (xb, 1.0)]:
                    thin.append(f2d.create_line(float(xe), ty, float(xe + dx * 1.7), ty - 0.5))
                    thin.append(f2d.create_line(float(xe), ty, float(xe + dx * 1.7), ty + 0.5))
            _add_text(
                texts,
                label,
                (xa + xb) / 2.0 + text_offset[0],
                ty + text_offset[1],
                size=font_size,
            )

        _set_vis_style(self._sel, thin, width=1, line_type=1)

    def add_leader(
        self,
        view: DrawingView,
        point: tuple[float, float],
        knee: tuple[float, float],
        end: tuple[float, float],
        label: str,
        *,
        font_size: float = 2.6,
        text_dy: float = 1.8,
    ) -> None:
        """Add an ISO leader arrow and text annotation anchored inside ``view``."""
        view.activate()
        f2d = view.factory_2d
        texts = view.texts
        px, py = point
        kx, ky = knee
        ex, ey = end
        dx, dy = kx - px, ky - py
        dist = math.hypot(dx, dy) or 1.0
        ux, uy = dx / dist, dy / dist
        nx, ny = -uy, ux
        thin = [
            f2d.create_line(float(px), float(py), float(kx), float(ky)),
            f2d.create_line(float(kx), float(ky), float(ex), float(ey)),
            f2d.create_line(float(px), float(py), float(px + ux * 1.7 + nx * 0.5), float(py + uy * 1.7 + ny * 0.5)),
            f2d.create_line(float(px), float(py), float(px + ux * 1.7 - nx * 0.5), float(py + uy * 1.7 - ny * 0.5)),
        ]
        _add_text(texts, label, (kx + ex) / 2.0, ey + text_dy, size=font_size)
        _set_vis_style(self._sel, thin, width=1, line_type=1)

    def add_section_hatching(
        self,
        view: DrawingView,
        points: Sequence[tuple[float, float]],
        *,
        step: float = 1.6,
    ) -> list:
        """
        Draw clean ISO 45-degree thin hatching lines inside ``points`` (in
        ``view`` local 2D coordinates) when CATIA's default section hatch pitch
        is too wide for thin-walled parts.
        """
        view.activate()
        f2d = view.factory_2d
        n = len(points)
        c_min = min(x - y for x, y in points) + step * 0.5
        c_max = max(x - y for x, y in points) - step * 0.5
        lines: list = []
        c = c_min
        while c <= c_max:
            ts: list[tuple[float, float, float]] = []
            for i in range(n):
                x1, y1 = points[i]
                x2, y2 = points[(i + 1) % n]
                d1 = x1 - y1 - c
                d2 = x2 - y2 - c
                if (d1 <= 0.0 < d2) or (d2 <= 0.0 < d1):
                    u = -d1 / (d2 - d1)
                    xi = x1 + u * (x2 - x1)
                    yi = y1 + u * (y2 - y1)
                    ts.append((xi + yi, xi, yi))
            ts.sort(key=lambda item: item[0])
            for k in range(0, len(ts) - 1, 2):
                _, xi1, yi1 = ts[k]
                _, xi2, yi2 = ts[k + 1]
                if math.hypot(xi2 - xi1, yi2 - yi1) > 0.25:
                    lines.append(f2d.create_line(float(xi1), float(yi1), float(xi2), float(yi2)))
            c += step
        _set_vis_style(self._sel, lines, width=1, line_type=1)
        return lines

    def add_area_fill(
        self,
        view: DrawingView,
        points: Sequence[tuple[float, float]],
        *,
        pattern: str = "alu 30",
    ):
        """
        Add a native CATIA ``DrawingAreaFill`` hatching region inside ``view``
        using a standard hatching pattern (e.g. ``"alu 30"``).
        """
        view.activate()
        flat: list[float] = []
        for x, y in points:
            flat.extend([float(x), float(y)])
        af = view.area_fills.add((len(points),), tuple(flat))
        if pattern:
            try:
                af.set_pattern(pattern)
            except Exception:
                pass
        return af

    # ------------------------------------------------------------------
    # Direct PDF Export
    # ------------------------------------------------------------------
    def _resolve_pdf_printer(self, printer_name: str | None = "Microsoft Print to PDF"):
        """
        Locate the requested PDF printer, or automatically discover any installed
        PDF virtual printer (e.g. ``Microsoft Print to PDF``, ``Adobe PDF``,
        ``PDFCreator``, localized Windows PDF printers) if the exact name is not found.
        """
        printers = self.app.printers
        if printer_name:
            try:
                return printers.item(printer_name)
            except Exception:
                pass

        available: list[str] = []
        try:
            count = int(printers.count)
        except Exception:
            count = 0

        for idx in range(1, count + 1):
            try:
                pr = printers.item(idx)
                label = str(getattr(pr, "device_name", "") or getattr(pr, "name", "") or "")
                available.append(label)
                if "pdf" in label.lower():
                    return pr
            except Exception:
                continue

        raise RuntimeError(
            f"Could not find PDF printer {printer_name!r} in 3DEXPERIENCE. "
            f"Available printers: {available or ['<none>']}."
        )

    def export_pdf(
        self,
        output_path: str | os.PathLike,
        *,
        printer_name: str | None = "Microsoft Print to PDF",
        monochrome: bool = True,
    ) -> Path:
        """
        Export the active CATIA Drawing Sheet directly to a clean PDF file.

        When ``monochrome=True`` (default), sets ``PageSetup.Color`` to
        ``catColorMonochrome`` so all lines and dimensions print in crisp ISO
        black-on-white without green/cyan analysis colors.
        """
        self.sheet.update()
        out = Path(output_path).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        if out.exists():
            out.unlink()

        pdf_printer = self._resolve_pdf_printer(printer_name)
        self.app.active_printer = pdf_printer

        ps = self.sheet.page_setup
        ps.choose_best_orientation = False
        ps.orientation = self.sheet.orientation
        ps.fit_to_sheet_format = True
        if monochrome:
            try:
                ps.color = CatPrintColor.catColorMonochrome
            except Exception:
                pass

        self.sheet.print_to_file(str(out))
        return out


class DraftingAutomation:
    """
    Entry point exposed as ``dx.drafting`` on :class:`~pycatia3dx.hub.ThreeDExperience`.
    """

    def __init__(self, application=None, client=None):
        self._app = application
        self._client = client

    @property
    def app(self):
        if self._app is None:
            from pycatia3dx import catia3dx

            self._app = catia3dx()
        return self._app

    @property
    def client(self):
        if self._client is None:
            from pycatia3dx.ecosystem.universal_client import UniversalClientController

            self._client = UniversalClientController(application=self.app)
        return self._client

    @staticmethod
    def _has_3d_shape(vpm_ref, depth: int = 0) -> bool:
        if depth > 4:
            return False
        try:
            if vpm_ref.rep_instances.count > 0:
                return True
        except Exception:
            pass
        try:
            insts = vpm_ref.instances
            for idx in range(1, insts.count + 1):
                child_ref = insts.item(idx).reference_instance_of
                if DraftingAutomation._has_3d_shape(child_ref, depth + 1):
                    return True
        except Exception:
            pass
        return False

    def find_active_product(self, name_hint: str | None = None):
        """
        Locate an open Physical Product (``VPMRootOccurrence``) that contains
        at least one 3D representation (directly or in a nested R2027x child
        instance) and passes CATIA's generative view link integrity check.
        """
        dgs = DrawingGenService(self.app.get_session_service("CATDrawingGenService").com_object)
        candidates = []

        for i in range(1, self.app.windows.count + 1):
            win = self.app.windows.item(i)
            if name_hint and name_hint.lower() not in win.name.lower():
                continue
            try:
                win.activate()
                ed = self.app.active_editor
                ps = ed.get_service("PLMProductService")
                root_occ = ps.root_occurrence
                vpm_ref = root_occ.reference_root_occurrence_of
                if self._has_3d_shape(vpm_ref) and dgs.check_view_link_integrity((root_occ,)):
                    candidates.append((win.name, root_occ))
            except Exception:
                continue

        if not candidates:
            raise RuntimeError(
                "No open Physical Product (VPMReference) with a 3DShape was found in 3DEXPERIENCE. "
                "Open or create a Physical Product containing your 3DShape first."
            )
        return candidates[-1][1]

    def create_technical_drawing(
        self,
        *,
        drawing_name: str = "Technical_Drawing",
        product_name_hint: str | None = None,
        root_occurrence=None,
        standard: str = "ISO",
        paper_size: str = "A4",
        orientation: str = "landscape",
        first_angle: bool = True,
        scale: float = 1.0,
    ) -> TechnicalDrawingBuilder:
        """
        Create a new CATIA 3DEXPERIENCE ``Drawing`` linked to the open Physical
        Product and return a :class:`TechnicalDrawingBuilder`.
        """
        if root_occurrence is None:
            root_occurrence = self.find_active_product(name_hint=product_name_hint)

        size_enum, w_mm, h_mm = _PAPER_SIZES[paper_size.upper()]
        is_landscape = orientation.lower().startswith("land")
        if not is_landscape:
            w_mm, h_mm = h_mm, w_mm

        ed_draw = self.client.create_plm_entity("Drawing", name=drawing_name)
        draw_root = DrawingRoot(ed_draw.active_object.com_object)
        draw_root.standard = standard

        sheet = draw_root.active_sheet
        sheet.paper_size = size_enum
        sheet.orientation = (
            CatPaperOrientation.catPaperLandscape if is_landscape else CatPaperOrientation.catPaperPortrait
        )
        sheet.projection_method = (
            CatSheetProjectionMethod.catFirstAngle if first_angle else CatSheetProjectionMethod.catThirdAngle
        )
        sheet.scale = float(scale)
        sheet.activate()

        return TechnicalDrawingBuilder(
            self.app,
            ed_draw,
            draw_root,
            root_occurrence,
            width=w_mm,
            height=h_mm,
        )
