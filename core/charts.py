"""Reusable charts rendered as images."""

from dataclasses import dataclass
from io import BytesIO
from threading import Lock
from typing import Callable, Final, Self, Sequence
from unicodedata import normalize

import numpy as np
from loguru import logger
from matplotlib.artist import Artist
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.font_manager import FontProperties, findfont, get_font
from matplotlib.image import BboxImage
from matplotlib.legend import Legend
from matplotlib.legend_handler import HandlerLine2D
from matplotlib.lines import Line2D
from matplotlib.patheffects import AbstractPathEffect, Normal, Stroke
from matplotlib.ticker import MaxNLocator
from matplotlib.transforms import Bbox, Transform, TransformedBbox
from PIL import Image, ImageChops, ImageDraw

from core.consts import Colors

CHART_SIZE: Final[tuple[float, float]] = (5.5, 3)  # Inches
CHART_DPI: Final[int] = 200  # Twice the size Discord displays, for sharp scaling
FONT_SIZE: Final[float] = 9
LINE_WIDTH: Final[float] = 1.5
MIN_LINE_WIDTH: Final[float] = 0.75
DOT_SIZE: Final[float] = 4.5
DENSE_SPAN: Final[int] = 100  # Range of x beyond which lines and dots shrink to fit
ICON_PIXELS: Final[int] = 48
ICON_SIZE: Final[float] = ICON_PIXELS * 72 / CHART_DPI  # Points
LEGEND_LINE_LENGTH: Final[float] = 16
LEGEND_GAP: Final[float] = 6
AXIS_PADDING: Final[float] = 0.08  # Fraction of the axis range left clear at each end
MIN_TICK_GAP: Final[float] = 0.05  # Fraction of the axis range between tick labels
TEXT_SHADOW: Final[list[AbstractPathEffect]] = [
    # Stacked translucent strokes approximate a blur, which matplotlib doesn't offer
    Stroke(linewidth=2.4, foreground=Colors.BLACK, alpha=0.15),
    Stroke(linewidth=1.6, foreground=Colors.BLACK, alpha=0.25),
    Stroke(linewidth=0.8, foreground=Colors.BLACK, alpha=0.35),
    Normal(),
]
"""Path effects that keep light text readable on a light background."""

RENDER_LOCK: Final[Lock] = Lock()
"""Held while rendering, as matplotlib is not thread-safe."""


@dataclass(frozen=True, slots=True)
class ChartSeries:
    """Represents a line of a chart."""

    label: str
    """Display name of the series, shown in the legend."""

    points: Sequence[tuple[int, int]]
    """Coordinates (x, y) of the series, ordered by x."""

    color: str
    """Hex code of the line color."""

    icon: bytes | None = None
    """Image shown beside the label in the legend, cropped to a circle."""


class IconHandler(HandlerLine2D):
    """Draws the legend sample of a series: its line, then its icon."""

    def __init__(self: Self, icon: np.ndarray) -> None:
        """Initialize the handler with the pixels of the icon."""
        super().__init__()

        self.icon: np.ndarray = icon

    def create_artists(
        self: Self,
        legend: Legend,
        orig_handle: Artist,
        xdescent: float,
        ydescent: float,
        width: float,
        height: float,
        fontsize: float,
        trans: Transform,
    ) -> Sequence[Artist]:
        """Return the line and icon that fit the given legend sample area."""
        bounds: Bbox = Bbox.from_bounds(
            width - xdescent - ICON_SIZE,
            (height - ydescent - ICON_SIZE) / 2,
            ICON_SIZE,
            ICON_SIZE,
        )
        image: BboxImage = BboxImage(TransformedBbox(bounds, trans))
        image.set_data(self.icon)

        return [
            *super().create_artists(
                legend,
                orig_handle,
                xdescent,
                ydescent,
                width - ICON_SIZE - LEGEND_GAP,
                height,
                fontsize,
                trans,
            ),
            image,
        ]


class Charts:
    """Reusable charts rendered as images."""

    @staticmethod
    def line(
        series: Sequence[ChartSeries],
        x_label: str,
        y_label: str,
        y_ticks: Sequence[int],
        x_format: Callable[[int], str] = str,
    ) -> bytes:
        """Render a line chart as a transparent PNG. The y axis spans the given ticks, and x_format returns the tick label of an x value.

        Blocking, so call it through asyncio.to_thread.
        """
        with RENDER_LOCK:
            # pyplot keeps global state and is not meant for use off the main thread
            figure: Figure = Figure(
                figsize=CHART_SIZE, dpi=CHART_DPI, layout="constrained"
            )
            axes: Axes = figure.add_subplot()
            x: list[int] = [point[0] for entry in series for point in entry.points]
            scale: float = min(1, DENSE_SPAN / max(max(x) - min(x), 1))
            lines: list[Line2D] = [
                Charts._draw_series(axes, entry, scale) for entry in series
            ]

            Charts._style_axes(axes, x, x_label, y_label, y_ticks, x_format)

            Charts._add_legend(figure, series, lines)

            buffer: BytesIO = BytesIO()
            figure.savefig(buffer, format="png", transparent=True)

        image: bytes = buffer.getvalue()

        logger.debug(f"Rendered line chart of {len(series):,} series")
        logger.trace(f"{series=}")

        return image

    @staticmethod
    def drawable(text: str) -> str:
        """Return the text without the characters missing from the chart font, such as emoji."""
        glyphs: set[int] = set(get_font(findfont(FontProperties())).get_charmap())

        # Reduces stylized letters, e.g. fullwidth or cursive, to ones the font has
        text = "".join(char for char in normalize("NFKC", text) if ord(char) in glyphs)

        return " ".join(text.split())

    @staticmethod
    def _draw_series(axes: Axes, series: ChartSeries, scale: float) -> Line2D:
        """Draw a series at the given scale, marking each point with a dot."""
        x, y = zip(*series.points)

        return axes.plot(
            x,
            y,
            color=series.color,
            linewidth=max(LINE_WIDTH * scale, MIN_LINE_WIDTH),
            solid_capstyle="round",
            solid_joinstyle="round",
            marker="o",
            markersize=DOT_SIZE * scale,
            markeredgewidth=0,
        )[0]

    @staticmethod
    def _add_legend(
        figure: Figure, series: Sequence[ChartSeries], lines: Sequence[Line2D]
    ) -> None:
        """Add a legend of each series' line, icon, and label above the axes."""
        icons: dict[Line2D, IconHandler] = {
            line: IconHandler(Charts._crop_circle(entry.icon))
            for line, entry in zip(lines, series)
            if entry.icon
        }
        length: float = LEGEND_LINE_LENGTH + (LEGEND_GAP + ICON_SIZE if icons else 0)
        legend: Legend = figure.legend(
            lines,
            [entry.label for entry in series],
            handler_map=icons,
            loc="outside upper center",
            ncols=4,
            frameon=False,
            fontsize=FONT_SIZE,
            labelcolor=Colors.WHITE,
            handlelength=length / FONT_SIZE,
            handletextpad=LEGEND_GAP / FONT_SIZE,
        )

        for text in legend.get_texts():
            text.set_path_effects(TEXT_SHADOW)
            text.set_parse_math(False)  # Labels may contain dollar signs

    @staticmethod
    def _style_axes(
        axes: Axes,
        x: Sequence[int],
        x_label: str,
        y_label: str,
        y_ticks: Sequence[int],
        x_format: Callable[[int], str],
    ) -> None:
        """Set the range, ticks, labels, and gridlines of the axes. The x axis spans the given values."""
        x_ticks: list[int] = sorted(
            {
                round(tick)
                for tick in MaxNLocator(nbins=8, integer=True).tick_values(
                    min(x), max(x)
                )
                if min(x) <= round(tick) <= max(x)
            }
        )
        x_padding: float = max((max(x) - min(x)) * AXIS_PADDING / 2, 0.5)
        y_padding: float = max((max(y_ticks) - min(y_ticks)) * AXIS_PADDING, 0.5)

        axes.set_xlim(min(x) - x_padding, max(x) + x_padding)
        axes.set_ylim(min(y_ticks) - y_padding, max(y_ticks) + y_padding)
        axes.set_xticks(x_ticks, [x_format(tick) for tick in x_ticks])
        axes.set_yticks(Charts._space_ticks(y_ticks))
        axes.yaxis.set_major_formatter("{x:,.0f}")
        axes.set_xlabel(x_label, fontsize=FONT_SIZE)
        axes.set_ylabel(y_label, fontsize=FONT_SIZE)
        axes.tick_params(length=0, labelsize=FONT_SIZE)
        axes.spines[:].set_visible(False)
        axes.grid(axis="y", color=Colors.GRAY, alpha=0.3, linewidth=0.5)
        axes.set_axisbelow(True)

        for text in (
            axes.xaxis.label,
            axes.yaxis.label,
            *axes.get_xticklabels(),
            *axes.get_yticklabels(),
        ):
            text.set_color(Colors.WHITE)
            text.set_path_effects(TEXT_SHADOW)

    @staticmethod
    def _space_ticks(ticks: Sequence[int]) -> list[int]:
        """Drop the ticks whose labels would overlap, always keeping the lowest and highest."""
        lowest, *others = sorted(set(ticks))

        if not others:
            return [lowest]

        highest: int = others.pop()
        gap: float = (highest - lowest) * MIN_TICK_GAP
        spaced: list[int] = [lowest]

        for tick in others:
            if tick - spaced[-1] >= gap and highest - tick >= gap:
                spaced.append(tick)

        return [*spaced, highest]

    @staticmethod
    def _crop_circle(data: bytes) -> np.ndarray:
        """Scale an image to the icon size and crop it to a circle."""
        size: tuple[int, int] = (ICON_PIXELS, ICON_PIXELS)

        with Image.open(BytesIO(data)) as source:
            image: Image.Image = source.convert("RGBA").resize(
                size, Image.Resampling.LANCZOS
            )

        # Drawn at 4x and scaled down, as Pillow doesn't smooth the edges of shapes
        mask: Image.Image = Image.new("L", (ICON_PIXELS * 4, ICON_PIXELS * 4))
        ImageDraw.Draw(mask).ellipse(
            (0, 0, *(side - 1 for side in mask.size)), fill=255
        )
        mask = mask.resize(size, Image.Resampling.LANCZOS)

        image.putalpha(ImageChops.multiply(image.getchannel("A"), mask))

        return np.asarray(image)
