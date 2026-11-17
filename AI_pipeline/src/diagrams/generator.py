import os
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
import matplotlib
matplotlib.use("Agg")  # Non-interactive background backend
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

from src.diagrams.paths import diagram_output_path, is_short_colliding_stem, sanitize_diagram_stem
from src.schemas.question import DiagramMetadata

class DiagramGenerator:
    """
    High-fidelity programmatic diagram generator for ExamIQ cognitive questions.
    Generates publication-quality figures at 300 DPI accurately matching question specs.
    """
    @classmethod
    def generate_diagram(
        cls,
        question_id: str,
        diag_meta: DiagramMetadata
    ) -> Optional[DiagramMetadata]:
        stem = sanitize_diagram_stem(question_id)
        if is_short_colliding_stem(stem):
            # Legacy short names (THINK_001) overwrite across papers — refuse silently
            # by suffixing a content hash of the description so files stay unique.
            import hashlib
            digest = hashlib.sha1(
                f"{diag_meta.description}|{diag_meta.type}|{diag_meta.spec}".encode("utf-8", errors="ignore")
            ).hexdigest()[:10]
            stem = f"{stem}_{digest}"
        out_path = diagram_output_path(stem)
        spec = diag_meta.spec or {}
        kind = str(spec.get("kind", diag_meta.type)).lower()
        desc = (diag_meta.description or "").lower()

        # Decide figure layout based on diagram category
        if kind in ("arrow_series", "figure_series_arrow") or ("arrow" in kind and "series" in kind):
            fig, ax = plt.subplots(figsize=(8, 2.2), dpi=300)
            cls._render_arrow_series(ax, spec)
        elif kind in ("counting_figures", "count_figures") or "counting" in kind:
            fig, ax = plt.subplots(figsize=(4.5, 4.5), dpi=300)
            cls._render_counting_figures(ax, spec)
        elif kind in ("matchstick", "matchsticks"):
            fig, ax = plt.subplots(figsize=(7, 2.4), dpi=300)
            cls._render_matchstick(ax, spec)
        elif kind in ("paper_fold", "paper_folding"):
            fig, ax = plt.subplots(figsize=(7.5, 2.8), dpi=300)
            cls._render_paper_fold(ax, spec)
        elif kind in ("mirror_clock", "clock_mirror"):
            fig, ax = plt.subplots(figsize=(6.5, 3.2), dpi=300)
            cls._render_mirror_clock(ax, spec)
        elif kind in ("painted_cube", "cube_paint"):
            fig, ax = plt.subplots(figsize=(4.2, 4.2), dpi=300)
            cls._render_painted_cube(ax, spec)
        elif kind in ("dice_views", "dice"):
            fig, ax = plt.subplots(figsize=(8.5, 3.0), dpi=300)
            cls._render_dice_views(ax, spec)
        elif kind in ("odd_one_out", "odd_one"):
            fig, ax = plt.subplots(figsize=(8, 2.6), dpi=300)
            cls._render_odd_one_out(ax, spec)
        elif kind in ("mirror_arrow",):
            fig, ax = plt.subplots(figsize=(6.5, 3.0), dpi=300)
            cls._render_mirror_arrow(ax, spec)
        elif kind in ("cube_stacking", "cube_stack"):
            fig, ax = plt.subplots(figsize=(5.5, 4.0), dpi=300)
            cls._render_cube_stacking(ax, spec)
        elif kind in ("shape_number",):
            fig, ax = plt.subplots(figsize=(9.5, 3.6), dpi=300)
            cls._render_shape_number(ax, spec)
        elif kind in ("triangle", "geometry_triangle", "triangle_number"):
            # Only render when explicit triangle data is present — never invent a
            # default number puzzle that can disagree with stem/options.
            tri_data = (spec.get("data") or {}).get("triangles") if isinstance(spec.get("data"), dict) else None
            if not tri_data:
                print(f"Error generating diagram for {question_id}: triangle kind missing data.triangles")
                return None
            fig, ax = plt.subplots(figsize=(7, 2.5), dpi=300)
            cls._render_triangles(ax, spec, desc)
        elif "line" in kind or "trajectory" in desc or ("graph" in kind and "bar" not in kind and "bar" not in desc):
            fig, ax = plt.subplots(figsize=(5.5, 3.5), dpi=300)
            cls._render_line_graph(ax, spec, desc)
        elif "grouped" in kind or "comparative" in kind or ("series" in str(spec) and ("team" in desc or "comparative" in desc or "grouped" in desc)):
            fig, ax = plt.subplots(figsize=(6, 3.5), dpi=300)
            cls._render_grouped_bar_chart(ax, spec, desc)
        elif "bar" in kind or "chart" in kind or "bar" in desc:
            fig, ax = plt.subplots(figsize=(5.5, 3.5), dpi=300)
            cls._render_bar_chart(ax, spec, desc)
        elif kind in ("tile_matrix", "tile") or (
            "tile" in kind and "matrix" in (kind + " " + desc)
        ):
            # Hardcoded tile matrix must be explicitly requested by kind, not by
            # fuzzy description match to unrelated stems.
            fig, ax = plt.subplots(figsize=(5, 5), dpi=300)
            cls._render_tile_matrix(ax, spec, desc)
        elif "parallel" in kind and "angle" in desc:
            fig, ax = plt.subplots(figsize=(5, 3.5), dpi=300)
            cls._render_parallel_lines(ax, spec)
        else:
            # Unknown kinds must not silently become Alice/Bob bar charts.
            print(
                f"Error generating diagram for {question_id}: "
                f"unsupported diagram kind '{kind}' (no silent fallback)."
            )
            return None

        try:
            plt.tight_layout()
            fig.savefig(str(out_path), bbox_inches="tight", dpi=300, facecolor="white")
            plt.close(fig)

            diag_meta.file_path = str(out_path)
            diag_meta.validated = True
            return diag_meta

        except Exception as e:
            plt.close(fig)
            print(f"Error generating diagram for {question_id}: {e}")
            return None

    @staticmethod
    def _draw_arrow(ax, cx, cy, angle_deg, length=0.55, color="#1A365D"):
        """Draw a directional arrow centered at (cx, cy). angle_deg: 0=right, 90=up (math convention)."""
        rad = np.deg2rad(angle_deg)
        dx, dy = length * np.cos(rad), length * np.sin(rad)
        ax.annotate(
            "",
            xy=(cx + dx, cy + dy),
            xytext=(cx - dx * 0.55, cy - dy * 0.55),
            arrowprops=dict(arrowstyle="-|>", color=color, lw=2.4, mutation_scale=16),
        )

    @classmethod
    def _render_arrow_series(cls, ax, spec: Dict[str, Any]):
        ax.set_aspect("equal")
        ax.axis("off")
        data = spec.get("data", {}) if isinstance(spec.get("data"), dict) else {}
        start = float(data.get("start_angle", 90))
        step = float(data.get("step_deg", -45))
        shown = int(data.get("shown", 4))
        ask = int(data.get("ask", 5))
        n = max(shown, ask)
        for i in range(n):
            ox = i * 1.7
            box = patches.FancyBboxPatch(
                (ox - 0.65, -0.75), 1.3, 1.5,
                boxstyle="round,pad=0.05", edgecolor="#2B6CB0", facecolor="#F7FAFC", lw=1.5
            )
            ax.add_patch(box)
            if i < shown:
                cls._draw_arrow(ax, ox, 0.0, start + i * step)
            else:
                ax.text(ox, 0.0, "?", fontsize=22, fontweight="bold", ha="center", va="center", color="#C53030")
            ax.text(ox, -1.05, f"Fig {i+1}", fontsize=9, ha="center", color="#4A5568")
        ax.set_xlim(-1.0, n * 1.7)
        ax.set_ylim(-1.4, 1.1)
        ax.set_title("Figure Series (Arrow Rotation)", fontsize=11, fontweight="bold", pad=8)

    @classmethod
    def _render_counting_figures(cls, ax, spec: Dict[str, Any]):
        ax.set_aspect("equal")
        ax.axis("off")
        data = spec.get("data", {}) if isinstance(spec.get("data"), dict) else {}
        style = data.get("style", "square_diagonals")
        shape_type = str(data.get("shape_type", "")).lower()
        h_div = int(data.get("horizontal_dividers") or 0)
        v_div = int(data.get("vertical_dividers") or 0)

        # Triangle ABC with horizontal parallels (+ optional median from apex)
        if (
            style in ("triangle_parallel_levels", "triangle_levels")
            or shape_type == "triangle"
            or (h_div > 0 and "triangle" in shape_type)
        ):
            A, B, C = (2.0, 3.5), (0.0, 0.0), (4.0, 0.0)
            outer = patches.Polygon([A, B, C], closed=True, edgecolor="#1A365D", facecolor="#EBF8FF", lw=2)
            ax.add_patch(outer)
            levels = max(h_div, int(data.get("total_levels") or 0) - 1, 1)
            for i in range(1, levels + 1):
                t = i / (levels + 1)
                # interpolate along AB and AC
                left = (A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t)
                right = (A[0] + (C[0] - A[0]) * t, A[1] + (C[1] - A[1]) * t)
                ax.plot([left[0], right[0]], [left[1], right[1]], color="#2B6CB0", lw=1.8)
            if v_div > 0:
                mid_base = ((B[0] + C[0]) / 2, (B[1] + C[1]) / 2)
                ax.plot([A[0], mid_base[0]], [A[1], mid_base[1]], color="#C53030", lw=1.8)
            ax.text(A[0], A[1] + 0.2, "A", fontsize=10, ha="center", fontweight="bold")
            ax.text(B[0] - 0.15, B[1] - 0.2, "B", fontsize=10, ha="right", fontweight="bold")
            ax.text(C[0] + 0.15, C[1] - 0.2, "C", fontsize=10, ha="left", fontweight="bold")
            ax.set_xlim(-0.5, 4.5)
            ax.set_ylim(-0.5, 4.0)
            ax.set_title("Count Triangles in Figure", fontsize=11, fontweight="bold")
        elif style == "triangle_midpoints":
            A, B, C = (0.0, 0.0), (4.0, 0.0), (2.0, 3.464)
            M_ab = ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2)
            M_bc = ((B[0] + C[0]) / 2, (B[1] + C[1]) / 2)
            M_ca = ((C[0] + A[0]) / 2, (C[1] + A[1]) / 2)
            outer = patches.Polygon([A, B, C], closed=True, edgecolor="#1A365D", facecolor="#EBF8FF", lw=2)
            ax.add_patch(outer)
            for p, q in [(M_ab, M_bc), (M_bc, M_ca), (M_ca, M_ab)]:
                ax.plot([p[0], q[0]], [p[1], q[1]], color="#2B6CB0", lw=1.8)
            ax.set_xlim(-0.4, 4.4)
            ax.set_ylim(-0.4, 3.9)
            ax.set_title("Count Equilateral Triangles", fontsize=11, fontweight="bold")
        elif style == "square_grid_2x2":
            for i in range(2):
                for j in range(2):
                    ax.add_patch(patches.Rectangle(
                        (j * 1.4, i * 1.4), 1.4, 1.4,
                        edgecolor="#1A365D", facecolor="#F0FFF4", lw=2
                    ))
            ax.set_xlim(-0.3, 3.1)
            ax.set_ylim(-0.3, 3.1)
            ax.set_title("Count Squares", fontsize=11, fontweight="bold")
        else:
            square = patches.Rectangle((0, 0), 3, 3, edgecolor="#1A365D", facecolor="#F0FFF4", lw=2.2)
            ax.add_patch(square)
            ax.plot([0, 3], [0, 3], color="#2B6CB0", lw=1.8)
            ax.plot([0, 3], [3, 0], color="#2B6CB0", lw=1.8)
            ax.set_xlim(-0.4, 3.4)
            ax.set_ylim(-0.4, 3.4)
            ax.set_title("Count Triangles", fontsize=11, fontweight="bold")

    @classmethod
    def _render_matchstick(cls, ax, spec: Dict[str, Any]):
        ax.set_aspect("equal")
        ax.axis("off")
        data = spec.get("data", {}) if isinstance(spec.get("data"), dict) else {}
        layout = data.get("layout", "row")
        n = int(data.get("squares", 4))
        size = 1.15
        stick = dict(color="#B7791F", lw=5, solid_capstyle="round")

        def hseg(x1, x2, y):
            ax.plot([x1, x2], [y, y], **stick)

        def vseg(x, y1, y2):
            ax.plot([x, x], [y1, y2], **stick)

        if layout == "grid_2x2":
            # 3 horizontal × 2 cells, 3 vertical × 2 cells
            for row in range(3):
                for col in range(2):
                    hseg(col * size, (col + 1) * size, row * size)
            for col in range(3):
                for row in range(2):
                    vseg(col * size, row * size, (row + 1) * size)
            ax.set_xlim(-0.3, 2 * size + 0.3)
            ax.set_ylim(-0.35, 2 * size + 0.4)
            ax.set_title("2×2 Matchstick Grid", fontsize=11, fontweight="bold")
        else:
            for i in range(n):
                x = i * size
                hseg(x, x + size, 0)
                hseg(x, x + size, size)
                vseg(x, 0, size)
            vseg(n * size, 0, size)
            ax.set_xlim(-0.3, n * size + 0.3)
            ax.set_ylim(-0.4, size + 0.5)
            ax.set_title(f"{n} Squares in a Row (Matchsticks)", fontsize=11, fontweight="bold")

    @classmethod
    def _render_paper_fold(cls, ax, spec: Dict[str, Any]):
        """Compact packet diagram; folds==1 has no extra dashed fold line; labels do not overlap."""
        ax.set_aspect("equal")
        ax.axis("off")
        data = spec.get("data", {}) if isinstance(spec.get("data"), dict) else {}
        folds = int(data.get("folds", 2))

        ax.add_patch(patches.Rectangle((0.0, 0.8), 1.5, 1.5, edgecolor="#2D3748", facecolor="#FFFAF0", lw=1.8))
        ax.text(0.75, 0.35, "Open", fontsize=9, ha="center", va="top", color="#4A5568")
        ax.annotate("", xy=(2.0, 1.55), xytext=(1.65, 1.55),
                    arrowprops=dict(arrowstyle="->", color="#718096", lw=1.4))

        if folds == 1:
            ax.add_patch(patches.Rectangle((2.2, 0.8), 0.85, 1.5, edgecolor="#2D3748", facecolor="#FBD38D", lw=1.8))
            ax.add_patch(patches.Circle((2.7, 1.85), 0.1, facecolor="#1A202C"))
            ax.text(2.65, 0.35, "Fold once + punch", fontsize=9, ha="center", va="top", color="#4A5568")
            ax.set_xlim(-0.2, 3.5)
        else:
            ax.add_patch(patches.Rectangle((2.2, 0.8), 0.85, 1.5, edgecolor="#2D3748", facecolor="#FEEBC8", lw=1.8))
            ax.text(2.65, 0.35, "Fold x1", fontsize=9, ha="center", va="top", color="#4A5568")
            ax.annotate("", xy=(3.5, 1.55), xytext=(3.15, 1.55),
                        arrowprops=dict(arrowstyle="->", color="#718096", lw=1.4))
            ax.add_patch(patches.Rectangle((3.7, 1.05), 0.85, 1.0, edgecolor="#2D3748", facecolor="#FBD38D", lw=1.8))
            ax.add_patch(patches.Circle((4.25, 1.7), 0.09, facecolor="#1A202C"))
            ax.text(4.15, 0.35, "Fold x2 + punch", fontsize=9, ha="center", va="top", color="#4A5568")
            ax.set_xlim(-0.2, 5.0)
        ax.set_ylim(0.0, 2.7)
        ax.set_title("Paper Folding (Packet View)", fontsize=11, fontweight="bold", pad=6)

    @classmethod
    def _render_mirror_clock(cls, ax, spec: Dict[str, Any]):
        ax.set_aspect("equal")
        ax.axis("off")
        data = spec.get("data", {}) if isinstance(spec.get("data"), dict) else {}
        hour = int(data.get("hour", 3))
        minute = int(data.get("minute", 40))

        def draw_clock(cx, cy, h, m, label):
            circ = patches.Circle((cx, cy), 1.15, edgecolor="#1A365D", facecolor="#F7FAFC", lw=2)
            ax.add_patch(circ)
            for t in range(12):
                ang = np.deg2rad(90 - t * 30)
                ax.plot(
                    [cx + 0.95 * np.cos(ang), cx + 1.05 * np.cos(ang)],
                    [cy + 0.95 * np.sin(ang), cy + 1.05 * np.sin(ang)],
                    color="#2D3748", lw=1.2,
                )
            mang = np.deg2rad(90 - m * 6)
            ax.plot([cx, cx + 0.85 * np.cos(mang)], [cy, cy + 0.85 * np.sin(mang)], color="#2B6CB0", lw=2.2)
            hang = np.deg2rad(90 - (h % 12) * 30 - m * 0.5)
            ax.plot([cx, cx + 0.55 * np.cos(hang)], [cy, cy + 0.55 * np.sin(hang)], color="#C53030", lw=2.6)
            ax.text(cx, cy - 1.45, label, fontsize=9, ha="center", color="#4A5568")

        draw_clock(0.0, 0.0, hour, minute, f"Shows {hour}:{minute:02d}")
        ax.plot([1.7, 1.7], [-1.5, 1.5], color="#718096", lw=2, ls="-")
        ax.text(1.7, 1.65, "mirror", fontsize=8, ha="center", color="#718096")
        blank = patches.Circle((3.5, 0.0), 1.15, edgecolor="#A0AEC0", facecolor="#F7FAFC", lw=2, ls="--")
        ax.add_patch(blank)
        ax.text(3.5, 0.0, "?", fontsize=26, fontweight="bold", ha="center", va="center", color="#C53030")
        ax.text(3.5, -1.45, "Mirror image ?", fontsize=9, ha="center", color="#4A5568")
        ax.set_xlim(-1.6, 5.1)
        ax.set_ylim(-1.8, 2.0)
        ax.set_title("Clock Mirror Image", fontsize=11, fontweight="bold")

    @classmethod
    def _render_painted_cube(cls, ax, spec: Dict[str, Any]):
        """Solid isometric cube (not a scattered lattice of unit cells)."""
        ax.set_aspect("equal")
        ax.axis("off")
        data = spec.get("data", {}) if isinstance(spec.get("data"), dict) else {}
        n = int(data.get("n", 3))

        # Isometric cube faces
        # Front, top, right — single solid cube with light grid marks suggesting n×n
        front = patches.Polygon(
            [(0.0, 0.0), (2.2, 0.0), (2.2, 2.2), (0.0, 2.2)],
            closed=True, edgecolor="#1A365D", facecolor="#90CDF4", lw=2
        )
        top = patches.Polygon(
            [(0.0, 2.2), (2.2, 2.2), (3.1, 3.0), (0.9, 3.0)],
            closed=True, edgecolor="#1A365D", facecolor="#63B3ED", lw=2
        )
        right = patches.Polygon(
            [(2.2, 0.0), (3.1, 0.8), (3.1, 3.0), (2.2, 2.2)],
            closed=True, edgecolor="#1A365D", facecolor="#4299E1", lw=2
        )
        ax.add_patch(front)
        ax.add_patch(top)
        ax.add_patch(right)

        # Subtle division lines to suggest n×n without scattering
        for i in range(1, n):
            t = i / n
            # front face grid
            ax.plot([0, 2.2], [t * 2.2, t * 2.2], color="#2C5282", lw=0.7, alpha=0.55)
            ax.plot([t * 2.2, t * 2.2], [0, 2.2], color="#2C5282", lw=0.7, alpha=0.55)
        ax.text(1.55, -0.45, f"Painted {n}×{n}×{n} cube", fontsize=10, ha="center", color="#2D3748")
        ax.set_xlim(-0.4, 3.5)
        ax.set_ylim(-0.7, 3.4)
        ax.set_title("Painted Cube", fontsize=11, fontweight="bold")

    @classmethod
    def _render_dice_views(cls, ax, spec: Dict[str, Any]):
        ax.set_aspect("equal")
        ax.axis("off")
        data = spec.get("data", {}) if isinstance(spec.get("data"), dict) else {}
        view_keys = [k for k in ("view1", "view2", "view3") if k in data]
        if not view_keys:
            view_keys = ["view1", "view2"]
        views = []
        for i, key in enumerate(view_keys):
            views.append((f"View {i + 1}", data.get(key, {"front": 2, "top": 1, "right": 3}), i * 3.6))

        def draw_die(ox, faces, label):
            front = patches.Polygon(
                [(ox, 0), (ox + 1.4, 0), (ox + 1.4, 1.4), (ox, 1.4)],
                closed=True, edgecolor="#1A365D", facecolor="#FFFAF0", lw=1.6
            )
            top = patches.Polygon(
                [(ox, 1.4), (ox + 1.4, 1.4), (ox + 1.9, 1.9), (ox + 0.5, 1.9)],
                closed=True, edgecolor="#1A365D", facecolor="#EBF8FF", lw=1.6
            )
            right = patches.Polygon(
                [(ox + 1.4, 0), (ox + 1.9, 0.5), (ox + 1.9, 1.9), (ox + 1.4, 1.4)],
                closed=True, edgecolor="#1A365D", facecolor="#F0FFF4", lw=1.6
            )
            ax.add_patch(front)
            ax.add_patch(top)
            ax.add_patch(right)
            ax.text(ox + 0.7, 0.7, str(faces.get("front", "")), fontsize=14, fontweight="bold", ha="center", va="center")
            ax.text(ox + 0.95, 1.65, str(faces.get("top", "")), fontsize=12, fontweight="bold", ha="center", va="center")
            ax.text(ox + 1.65, 0.95, str(faces.get("right", "")), fontsize=12, fontweight="bold", ha="center", va="center")
            ax.text(ox + 0.95, -0.35, label, fontsize=9, ha="center", color="#4A5568")

        for label, faces, ox in views:
            draw_die(ox, faces, label)
        ax.set_xlim(-0.4, max(7.0, len(views) * 3.6))
        ax.set_ylim(-0.7, 2.4)
        ax.set_title("Views of the Same Die", fontsize=11, fontweight="bold")

    @classmethod
    def _render_odd_one_out(cls, ax, spec: Dict[str, Any]):
        ax.set_aspect("equal")
        ax.axis("off")
        data = spec.get("data", {}) if isinstance(spec.get("data"), dict) else {}
        odd_index = int(data.get("odd_index", 2))
        prop = data.get("property", "symmetry")
        positions = [0.0, 2.4, 4.8, 7.2]

        # Default shapes: square, triangle, irregular, circle — swap odd one based on property
        shapes = ["square", "triangle", "circle", "diamond"]
        if prop == "sides":
            shapes = ["square", "rectangle", "pentagon", "diamond"]  # pentagon odd if asking 4 sides
            # Make odd_index the non-4-sided one
            shapes = ["square", "rectangle", "diamond", "triangle"]
            # Ensure shapes[odd_index] is the odd one (triangle = 3 sides)
            base = ["square", "rectangle", "diamond"]
            shapes = base.copy()
            shapes.insert(odd_index, "triangle")
            shapes = shapes[:4]
        elif prop == "shading":
            shapes = ["square_shaded", "triangle_shaded", "circle_shaded", "diamond_open"]
            # rebuild so odd_index is open
            base = ["square_shaded", "triangle_shaded", "circle_shaded"]
            shapes = base.copy()
            shapes.insert(odd_index, "diamond_open")
            shapes = shapes[:4]
        else:
            # symmetry: irregular at odd_index
            base = ["square", "triangle", "circle"]
            shapes = base.copy()
            shapes.insert(odd_index, "irregular")
            shapes = shapes[:4]

        for i, (ox, shape) in enumerate(zip(positions, shapes)):
            edge = "#C53030" if i == odd_index else "#1A365D"
            if shape == "square" or shape == "square_shaded":
                face = "#BEE3F8" if "shaded" in shape else "#EBF8FF"
                ax.add_patch(patches.Rectangle((ox, 0.3), 1.6, 1.6, edgecolor=edge, facecolor=face, lw=2))
            elif shape == "rectangle":
                ax.add_patch(patches.Rectangle((ox, 0.5), 1.6, 1.2, edgecolor=edge, facecolor="#EBF8FF", lw=2))
            elif shape.startswith("triangle"):
                face = "#C6F6D5" if "shaded" in shape else "#F0FFF4"
                ax.add_patch(patches.Polygon(
                    [(ox + 0.8, 2.0), (ox, 0.3), (ox + 1.6, 0.3)],
                    closed=True, edgecolor=edge, facecolor=face, lw=2
                ))
            elif shape.startswith("circle"):
                face = "#E9D8FD" if "shaded" in shape else "#FAF5FF"
                ax.add_patch(patches.Circle((ox + 0.8, 1.1), 0.85, edgecolor=edge, facecolor=face, lw=2))
            elif shape == "diamond" or shape == "diamond_open":
                face = "#FFFAF0" if "open" in shape else "#FEEBC8"
                ax.add_patch(patches.Polygon(
                    [(ox + 0.8, 2.0), (ox + 1.6, 1.1), (ox + 0.8, 0.2), (ox, 1.1)],
                    closed=True, edgecolor=edge, facecolor=face, lw=2
                ))
            elif shape == "pentagon":
                verts = [(ox + 0.8 + 0.85 * np.cos(np.deg2rad(90 + k * 72)),
                          1.1 + 0.85 * np.sin(np.deg2rad(90 + k * 72))) for k in range(5)]
                ax.add_patch(patches.Polygon(verts, closed=True, edgecolor=edge, facecolor="#FED7D7", lw=2))
            else:  # irregular
                ax.add_patch(patches.Polygon(
                    [(ox + 0.2, 0.3), (ox + 1.5, 0.5), (ox + 1.1, 1.9), (ox + 0.1, 1.4)],
                    closed=True, edgecolor=edge, facecolor="#FFF5F5", lw=2
                ))
            ax.text(ox + 0.8, -0.25, f"Figure {i + 1}", fontsize=9, ha="center", color="#4A5568")
        ax.set_xlim(-0.3, 9.0)
        ax.set_ylim(-0.6, 2.4)
        ax.set_title("Odd One Out", fontsize=11, fontweight="bold")

    @classmethod
    def _render_mirror_arrow(cls, ax, spec: Dict[str, Any]):
        ax.set_aspect("equal")
        ax.axis("off")
        data = spec.get("data", {}) if isinstance(spec.get("data"), dict) else {}
        angle = float(data.get("source_angle", 135))
        cls._draw_arrow(ax, 0.0, 0.0, angle, length=0.7, color="#2B6CB0")
        ax.add_patch(patches.FancyBboxPatch((-1.0, -1.0), 2.0, 2.0, boxstyle="round,pad=0.05",
                                            edgecolor="#A0AEC0", facecolor="none", lw=1.2, ls="--"))
        ax.plot([1.4, 1.4], [-1.2, 1.2], color="#718096", lw=2)
        ax.text(1.4, 1.35, "mirror", fontsize=8, ha="center", color="#718096")
        ax.text(3.0, 0.0, "?", fontsize=22, fontweight="bold", ha="center", va="center", color="#C53030")
        ax.text(0.0, -1.35, "Original", fontsize=9, ha="center", color="#4A5568")
        ax.text(3.0, -1.35, "Mirror image", fontsize=9, ha="center", color="#4A5568")
        ax.set_xlim(-1.5, 4.2)
        ax.set_ylim(-1.7, 1.7)
        ax.set_title("Mirror Image of Arrow Figure", fontsize=11, fontweight="bold")

    @classmethod
    def _render_cube_stacking(cls, ax, spec: Dict[str, Any]):
        ax.set_aspect("equal")
        ax.axis("off")
        data = spec.get("data", {}) if isinstance(spec.get("data"), dict) else {}
        rows = data.get("rows", [3, 2, 1])
        size = 0.7
        # Draw rows from back to front for occlusion
        for r_i, count in enumerate(reversed(rows)):
            depth = len(rows) - 1 - r_i
            for c in range(count):
                ox = c * size * 1.05 + depth * size * 0.35
                oy = depth * size * 0.45
                front = patches.Polygon(
                    [(ox, oy), (ox + size, oy), (ox + size, oy + size), (ox, oy + size)],
                    closed=True, edgecolor="#1A365D", facecolor="#BEE3F8", lw=1.2
                )
                top = patches.Polygon(
                    [(ox, oy + size), (ox + size, oy + size),
                     (ox + size + 0.28, oy + size + 0.28), (ox + 0.28, oy + size + 0.28)],
                    closed=True, edgecolor="#1A365D", facecolor="#90CDF4", lw=1.2
                )
                right = patches.Polygon(
                    [(ox + size, oy), (ox + size + 0.28, oy + 0.28),
                     (ox + size + 0.28, oy + size + 0.28), (ox + size, oy + size)],
                    closed=True, edgecolor="#1A365D", facecolor="#63B3ED", lw=1.2
                )
                ax.add_patch(front)
                ax.add_patch(top)
                ax.add_patch(right)
        ax.set_xlim(-0.4, max(rows) * size * 1.2 + 1.0)
        ax.set_ylim(-0.4, len(rows) * size * 0.7 + 1.2)
        ax.set_title("Cube Stack", fontsize=11, fontweight="bold")

    @classmethod
    def _render_shape_number(cls, ax, spec: Dict[str, Any]):
        """Find-the-rule layout: Example 1 | Example 2 | Question. Hexagon fills all 6 corners."""
        ax.set_aspect("equal")
        ax.axis("off")
        data = spec.get("data", {}) if isinstance(spec.get("data"), dict) else {}
        shape = data.get("shape", "square")
        examples = data.get("examples") or []
        ask_corners = data.get("ask_corners") or data.get("corners") or [2, 4, 6, 8]
        centre = data.get("centre", "?")

        def draw_one(ox, oy, corners, centre_val, title, scale=0.85):
            if shape == "hexagon":
                verts = [(ox + 1.15 * scale * np.cos(np.deg2rad(90 + k * 60)),
                          oy + 1.15 * scale * np.sin(np.deg2rad(90 + k * 60))) for k in range(6)]
                ax.add_patch(patches.Polygon(verts, closed=True, edgecolor="#1A365D", facecolor="#EBF8FF", lw=1.6))
                for i, v in enumerate(verts):
                    label = str(corners[i]) if i < len(corners) else ""
                    ax.text(v[0], v[1], label, fontsize=8, fontweight="bold", ha="center", va="center",
                            bbox=dict(boxstyle="circle,pad=0.12", facecolor="white", edgecolor="#2B6CB0", lw=0.8))
            elif shape in ("diamond", "wheel"):
                pts = [(ox, oy + 1.2 * scale), (ox + 1.2 * scale, oy), (ox, oy - 1.2 * scale), (ox - 1.2 * scale, oy)]
                ax.add_patch(patches.Polygon(pts, closed=True, edgecolor="#1A365D", facecolor="#EBF8FF", lw=1.6))
                for i, p in enumerate(pts):
                    ax.text(p[0], p[1], str(corners[i] if i < len(corners) else ""), fontsize=8, fontweight="bold",
                            ha="center", va="center",
                            bbox=dict(boxstyle="circle,pad=0.12", facecolor="white", edgecolor="#2B6CB0", lw=0.8))
            elif shape == "cross":
                s = 0.95 * scale
                ax.add_patch(patches.Rectangle((ox - s * 0.35, oy - s), s * 0.7, 2 * s, edgecolor="#1A365D", facecolor="#EBF8FF", lw=1.6))
                ax.add_patch(patches.Rectangle((ox - s, oy - s * 0.35), 2 * s, s * 0.7, edgecolor="#1A365D", facecolor="#EBF8FF", lw=1.6))
                pts = [(ox, oy + s), (ox + s, oy), (ox, oy - s), (ox - s, oy)]
                for i, p in enumerate(pts):
                    ax.text(p[0], p[1], str(corners[i] if i < len(corners) else ""), fontsize=8, fontweight="bold",
                            ha="center", va="center",
                            bbox=dict(boxstyle="circle,pad=0.12", facecolor="white", edgecolor="#2B6CB0", lw=0.8))
            else:
                s = 1.05 * scale
                ax.add_patch(patches.Rectangle((ox - s, oy - s), 2 * s, 2 * s, edgecolor="#1A365D", facecolor="#EBF8FF", lw=1.6))
                pts = [(ox - s, oy + s), (ox + s, oy + s), (ox + s, oy - s), (ox - s, oy - s)]
                for i, p in enumerate(pts):
                    ax.text(p[0], p[1], str(corners[i] if i < len(corners) else ""), fontsize=8, fontweight="bold",
                            ha="center", va="center",
                            bbox=dict(boxstyle="circle,pad=0.12", facecolor="white", edgecolor="#2B6CB0", lw=0.8))
            ax.add_patch(patches.Circle((ox, oy), 0.28 * scale, edgecolor="#C53030", facecolor="#FFF5F5", lw=1.2))
            ax.text(ox, oy, str(centre_val), fontsize=11, fontweight="bold", ha="center", va="center", color="#C53030")
            ax.text(ox, oy - 1.6 * scale, title, fontsize=8, ha="center", color="#4A5568")

        positions = [(-3.6, 0.3), (0.0, 0.3), (3.6, 0.3)]
        for i, ex in enumerate(examples[:2]):
            draw_one(positions[i][0], positions[i][1], ex.get("corners", []), ex.get("centre", ""), f"Example {i+1}")
        draw_one(positions[2][0], positions[2][1], ask_corners, centre, "Find centre")
        ax.set_xlim(-5.5, 5.5)
        ax.set_ylim(-2.2, 2.2)
        ax.set_title(f"{str(shape).title()} Number Puzzle — Find the Rule", fontsize=11, fontweight="bold")

    @staticmethod
    def _render_triangles(ax, spec: Dict[str, Any], desc: str):
        """
        Renders numbered triangles with vertex values and central values.
        Requires spec.data.triangles — no hardcoded default puzzle.
        """
        ax.set_aspect("equal")
        ax.axis("off")

        triangles_data = (spec.get("data") or {}).get("triangles") or []
        if not triangles_data:
            raise ValueError("triangle diagram requires spec.data.triangles")

        n = len(triangles_data)
        spacing = 3.8

        for i, t in enumerate(triangles_data):
            ox = i * spacing
            oy = 0.0

            # Equilateral triangle vertices
            p_top = (ox + 1.2, oy + 2.0)
            p_left = (ox + 0.1, oy + 0.3)
            p_right = (ox + 2.3, oy + 0.3)

            # Draw triangle outline
            tri = patches.Polygon([p_left, p_right, p_top], closed=True,
                                  edgecolor="#1A365D", facecolor="#F0F4F8", lw=2)
            ax.add_patch(tri)

            # Center circle
            c_pos = (ox + 1.2, oy + 0.9)
            center_circle = patches.Circle(c_pos, 0.35, edgecolor="#2B6CB0", facecolor="#EBF8FF", lw=1.5)
            ax.add_patch(center_circle)
            ax.text(c_pos[0], c_pos[1], str(t.get("center", "")),
                    fontsize=12, fontweight="bold", ha="center", va="center", color="#2C5282")

            # Vertices numbers
            verts = t.get("vertices", ["", "", ""])
            # Top vertex
            ax.text(p_top[0], p_top[1] + 0.22, str(verts[0]),
                    fontsize=11, fontweight="bold", ha="center", va="bottom", color="#1A202C")
            # Bottom-left vertex
            ax.text(p_left[0] - 0.18, p_left[1], str(verts[1]),
                    fontsize=11, fontweight="bold", ha="right", va="center", color="#1A202C")
            # Bottom-right vertex
            val_right = str(verts[2])
            color_right = "#C53030" if val_right == "?" else "#1A202C"
            ax.text(p_right[0] + 0.18, p_right[1], val_right,
                    fontsize=11, fontweight="bold", ha="left", va="center", color=color_right)

            # Triangle label below
            ax.text(ox + 1.2, oy - 0.25, f"Figure {i+1}", fontsize=10, ha="center", va="top", color="#4A5568")

        ax.set_xlim(-0.5, n * spacing)
        ax.set_ylim(-0.5, 2.5)

    @staticmethod
    def _render_grouped_bar_chart(ax, spec: Dict[str, Any], desc: str):
        """
        Renders a dynamic grouped bar chart supporting any categories and series.
        """
        data = spec.get("data", {}) if isinstance(spec.get("data"), dict) else {}
        categories = spec.get("categories") or data.get("categories") or ["April", "May", "June"]
        
        # Check for series structure
        series = spec.get("series") or data.get("series")
        if not series:
            series = []
            if "team_a" in spec or "team_a" in data:
                series.append({"name": "Team A", "values": spec.get("team_a") or data.get("team_a")})
            if "team_b" in spec or "team_b" in data:
                series.append({"name": "Team B", "values": spec.get("team_b") or data.get("team_b")})
            if "team_c" in spec or "team_c" in data:
                series.append({"name": "Team C", "values": spec.get("team_c") or data.get("team_c")})
                
        if not series:
            if "tree" in desc.lower() or "team" in desc.lower():
                series = [
                    {"name": "Team A", "values": [15, 30, 25]},
                    {"name": "Team B", "values": [20, 10, 20]}
                ]
            else:
                series = [
                    {"name": "Team A", "values": [15, 25, 20, 30]},
                    {"name": "Team B", "values": [20, 15, 30, 25]}
                ]

        x = np.arange(len(categories))
        n_series = len(series)
        width = min(0.35, 0.75 / max(1, n_series))
        palette = ["#3182CE", "#38B2AC", "#DD6B20", "#805AD5", "#E53E3E"]

        max_val = 0
        for i, s in enumerate(series):
            vals = s.get("values", [])
            s_name = s.get("name", f"Series {i+1}")
            c = palette[i % len(palette)]
            offset = (i - (n_series - 1) / 2) * width
            rects = ax.bar(x + offset, vals, width, label=s_name, color=c)
            for bar in rects:
                y = bar.get_height()
                if y > max_val:
                    max_val = y
                ax.text(bar.get_x() + bar.get_width() / 2.0, y + 0.8, f"{int(y)}",
                        ha="center", va="bottom", fontsize=8, fontweight="bold")

        title = spec.get("title") or data.get("title")
        if not title:
            if "tree" in desc.lower():
                title = "Trees Planted Across Months"
            else:
                title = desc.title() if desc else "Comparative Data Chart"

        ylabel = spec.get("ylabel") or data.get("ylabel") or ("Trees Planted" if "tree" in desc.lower() else "Count")
        ax.set_ylabel(ylabel, fontsize=10, fontweight="bold")
        ax.set_title(title, fontsize=11, fontweight="bold", pad=10)
        ax.set_xticks(x)
        ax.set_xticklabels(categories, fontsize=10, fontweight="bold")
        ax.legend(frameon=True, fontsize=9)
        ax.grid(axis="y", linestyle="--", alpha=0.5)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.set_ylim(0, max(max_val * 1.25, 35))

    @staticmethod
    def _apply_tile_step_1(tl, tr, bl, br):
        """Step 1: Rotate 90 deg clockwise, then invert top two quadrants (TL, TR)."""
        # 90 deg CW: (TL, TR, BL, BR) -> (BL, TL, BR, TR)
        r_tl, r_tr, r_bl, r_br = bl, tl, br, tr
        return (1 - r_tl, 1 - r_tr, r_bl, r_br)

    @staticmethod
    def _apply_tile_step_2(tl, tr, bl, br):
        """Step 2: Rotate 180 deg, then invert main diagonal quadrants (TL, BR)."""
        # 180 deg: (TL, TR, BL, BR) -> (BR, BL, TR, TL)
        r_tl, r_tr, r_bl, r_br = br, bl, tr, tl
        return (1 - r_tl, r_tr, r_bl, 1 - r_br)

    @classmethod
    def _render_tile_matrix(cls, ax, spec: Dict[str, Any], desc: str):
        """
        Renders a 3x3 matrix of geometric square tiles where rows 1 and 2 rigorously
        demonstrate the two-step transformation rule, and Row 3 poses the mystery tile at Col 3.
        """
        ax.set_aspect("equal")
        ax.axis("off")

        # Row 1 and Row 2 base tiles:
        r1_c1 = (0, 1, 0, 1)  # Right half shaded
        r1_c2 = cls._apply_tile_step_1(*r1_c1)  # (1, 1, 1, 1) All four shaded
        r1_c3 = cls._apply_tile_step_2(*r1_c2)  # (0, 1, 1, 0) Off-diagonal shaded

        r2_c1 = (0, 0, 1, 1)  # Bottom half shaded
        r2_c2 = cls._apply_tile_step_1(*r2_c1)  # (0, 1, 1, 0) Off-diagonal shaded
        r2_c3 = cls._apply_tile_step_2(*r2_c2)  # (1, 1, 1, 1) All four shaded

        # Row 3 (problem row):
        r3_c1 = (1, 0, 0, 1)  # Main diagonal shaded (stated in question)
        # R3, C2 is masked with '?' so it does NOT hand students the intermediate step!
        # R3, C3 is the target question tile '?'

        tile_grid = [
            [r1_c1, r1_c2, r1_c3],
            [r2_c1, r2_c2, r2_c3],
            [r3_c1, "?", "?"]
        ]

        tile_size = 1.0
        gap = 0.35

        for r in range(3):
            for c in range(3):
                ox = c * (tile_size + gap)
                oy = (2 - r) * (tile_size + gap)
                t_data = tile_grid[r][c]

                if t_data == "?":
                    is_target = (r == 2 and c == 2)
                    edge_c = "#C53030" if is_target else "#A0AEC0"
                    face_c = "#FFF5F5" if is_target else "#F7FAFC"
                    ls = "-" if is_target else "--"
                    outer = patches.Rectangle((ox, oy), tile_size, tile_size,
                                              edgecolor=edge_c, facecolor=face_c,
                                              lw=2, linestyle=ls)
                    ax.add_patch(outer)
                    q_color = "#C53030" if is_target else "#718096"
                    ax.text(ox + 0.5, oy + 0.5, "?", fontsize=28, fontweight="bold",
                            ha="center", va="center", color=q_color)
                    lbl = "R3, C3 (Target)" if is_target else f"R{r+1}, C{c+1}"
                    ax.text(ox + 0.5, oy - 0.2, lbl, fontsize=8.5, ha="center", color="#4A5568")
                    continue

                outer = patches.Rectangle((ox, oy), tile_size, tile_size,
                                          edgecolor="#1A202C", facecolor="white", lw=2)
                ax.add_patch(outer)

                tl, tr, bl, br = t_data
                half = tile_size / 2.0

                sh_c = "#2D3748"
                un_c = "#FFFFFF"

                # 4 quadrants
                q_tl = patches.Rectangle((ox, oy + half), half, half, facecolor=sh_c if tl else un_c, edgecolor="#CBD5E0", lw=0.5)
                q_tr = patches.Rectangle((ox + half, oy + half), half, half, facecolor=sh_c if tr else un_c, edgecolor="#CBD5E0", lw=0.5)
                q_bl = patches.Rectangle((ox, oy), half, half, facecolor=sh_c if bl else un_c, edgecolor="#CBD5E0", lw=0.5)
                q_br = patches.Rectangle((ox + half, oy), half, half, facecolor=sh_c if br else un_c, edgecolor="#CBD5E0", lw=0.5)

                for patch in [q_tl, q_tr, q_bl, q_br]:
                    ax.add_patch(patch)

                # Cross dividers
                ax.plot([ox, ox + tile_size], [oy + half, oy + half], color="#1A202C", lw=1)
                ax.plot([ox + half, ox + half], [oy, oy + tile_size], color="#1A202C", lw=1)

                ax.text(ox + 0.5, oy - 0.2, f"R{r+1}, C{c+1}", fontsize=8.5, ha="center", color="#718096")

        ax.set_title("3×3 Transformation Tile Matrix", fontsize=11, fontweight="bold", pad=15)
        ax.set_xlim(-0.2, 3 * (tile_size + gap))
        ax.set_ylim(-0.4, 3 * (tile_size + gap))

    @staticmethod
    def _render_parallel_lines(ax, spec: Dict[str, Any]):
        ax.set_aspect("equal")
        ax.axis("off")
        ax.plot([0, 5], [3, 3], 'k-', lw=2)
        ax.plot([0, 5], [1, 1], 'k-', lw=2)
        ax.text(5.2, 3, "L₁", fontsize=11, va="center")
        ax.text(5.2, 1, "L₂", fontsize=11, va="center")
        ax.plot([1, 4], [4, 0], 'r-', lw=2)
        ax.set_xlim(-0.5, 6.0)
        ax.set_ylim(-0.5, 4.5)

    @staticmethod
    def _render_line_graph(ax, spec: Dict[str, Any], desc: str = ""):
        data = spec.get("data", {}) if isinstance(spec.get("data"), dict) else {}
        x = spec.get("x") or data.get("x") or data.get("x_axis") or [0, 1, 2, 3, 4]
        y = spec.get("y") or data.get("y") or data.get("y_axis") or [0, 20, 30, 55, 60]
        xlabel = spec.get("xlabel") or data.get("xlabel") or ("Time (Hours)" if "hour" in desc.lower() else "Time Interval (t)")
        ylabel = spec.get("ylabel") or data.get("ylabel") or ("Volume (L)" if "water" in desc.lower() or "tank" in desc.lower() else "Value")
        title = spec.get("title") or data.get("title") or ("Water Volume in Tank Over Time" if "water" in desc.lower() or "tank" in desc.lower() else "Trend Graph")
        
        ax.plot(x, y, marker="o", color="#2E86C1", lw=2.5, markersize=7, label=ylabel)
        for xi, yi in zip(x, y):
            ax.text(xi, yi + (max(y) * 0.04), f"{int(yi)}", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#1A365D")
            
        ax.set_xlabel(xlabel, fontsize=10, fontweight="bold")
        ax.set_ylabel(ylabel, fontsize=10, fontweight="bold")
        ax.set_title(title, fontsize=11, fontweight="bold", pad=10)
        ax.set_xticks(x)
        if all(isinstance(xi, int) for xi in x):
            ax.set_xticklabels([f"Hour {xi}" if "hour" in xlabel.lower() and xi > 0 else str(xi) for xi in x], fontsize=9)
        ax.grid(True, linestyle="--", alpha=0.5)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.set_ylim(min(0, min(y)), max(y) * 1.25)

    @staticmethod
    def _render_bar_chart(ax, spec: Dict[str, Any], desc: str = ""):
        data = spec.get("data", {}) if isinstance(spec.get("data"), dict) else {}
        categories = spec.get("categories") or data.get("categories") or []
        values = spec.get("values") or data.get("values") or []

        # LLM / ANALYSE specs often use series: [{label, value}, ...]
        series = spec.get("series") or data.get("series") or []
        if (not categories or not values) and isinstance(series, list) and series:
            if all(isinstance(item, dict) for item in series):
                if any("values" in item for item in series):
                    # Grouped multi-series payload — defer categories from first list
                    categories = (
                        categories
                        or spec.get("categories")
                        or data.get("categories")
                        or [f"Item {i + 1}" for i in range(len(series[0].get("values") or []))]
                    )
                    # Fall through to grouped renderer-style single stack: use first series only
                    # when this method is the simple bar chart path.
                    if not values and series:
                        values = list(series[0].get("values") or [])
                else:
                    categories = [
                        str(item.get("label") or item.get("name") or f"Item {i + 1}")
                        for i, item in enumerate(series)
                    ]
                    values = [
                        float(item.get("value") or item.get("y") or 0)
                        for item in series
                    ]

        # Never invent named people / unrelated samples — use neutral segment labels
        # only when the question omitted chart data (still better than Alice/Bob).
        if not categories or not values or len(categories) != len(values):
            n = max(len(categories), len(values), 4)
            if not categories:
                categories = [f"Segment {i + 1}" for i in range(n)]
            if not values:
                values = [0] * len(categories)
            if len(values) != len(categories):
                values = (list(values) + [0] * len(categories))[: len(categories)]
        ylabel = (
            spec.get("ylabel")
            or data.get("ylabel")
            or data.get("y_axis")
            or "Value"
        )
        # Prefer explicit chart title; avoid using long prose descriptions as titles
        title = spec.get("title") or data.get("title") or ""
        if not title:
            title = "Bar Chart"
        elif len(str(title)) > 80:
            title = str(title)[:77] + "…"
        colors_list = ["#3182CE", "#38B2AC", "#DD6B20", "#805AD5", "#E53E3E"]

        bars = ax.bar(categories, values, color=colors_list[:len(categories)], width=0.45)
        ax.set_ylabel(ylabel, fontsize=10, fontweight="bold")
        if title:
            ax.set_title(title, fontsize=11, fontweight="bold", pad=8)
        ax.grid(axis="y", linestyle="--", alpha=0.5)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)

        for bar in bars:
            yval = bar.get_height()
            label_val = f"{int(yval)}" if isinstance(yval, (int, float)) and float(yval).is_integer() else f"{yval}"
            ax.text(bar.get_x() + bar.get_width()/2.0, yval + 0.5, label_val, ha="center", va="bottom", fontsize=9, fontweight="bold")
        ymax = max(values) if values else 1
        ax.set_ylim(0, max(ymax, 1) * 1.25)

    @classmethod
    def verify_chart_matches_question(
        cls,
        question_text: str,
        diag_meta: DiagramMetadata,
        options: Any = None,
        section: str = "",
    ) -> Tuple[bool, str]:
        """
        Automated check that compares chart/diagram metadata against question text
        (and THINK options) before paper export.
        """
        if not diag_meta or not diag_meta.file_path:
            return True, ""

        from src.quality_gates.think_visual_coherence import verify_think_visual_coherence

        ok_think, reason_think = verify_think_visual_coherence(
            question_text, options, diag_meta, section=section or "THINK"
        )
        if not ok_think:
            return False, reason_think
        
        q_lower = (question_text or "").lower()
        desc_lower = (diag_meta.description or "").lower()
        spec_str = str(diag_meta.spec or {}).lower()
        
        # Check 1: Tree planting vs Software modules
        if "tree" in q_lower and ("software module" in desc_lower or "software module" in spec_str or "dept" in desc_lower or "dept" in spec_str):
            return False, "Chart semantic mismatch: Question asks about trees planted, but chart references software modules or department counts."
            
        # Check 2: Water tank / volume over hours vs Department counts
        if ("tank" in q_lower or "water" in q_lower) and ("dept p" in desc_lower or "dept p" in spec_str):
            return False, "Chart semantic mismatch: Question asks about water volume over hours, but chart displays department counts."
            
        # Check 3: Month range vs Quarters
        if "april" in q_lower and "june" in q_lower and ("q1" in spec_str and "q4" in spec_str and "april" not in spec_str):
            return False, "Chart semantic mismatch: Question specifies months April to June, but chart contains quarters Q1-Q4."
            
        return True, ""
