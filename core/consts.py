"""Enumerations and constant values."""

import re
from datetime import date, timedelta
from enum import IntEnum, StrEnum, auto
from pathlib import Path
from re import Pattern
from typing import Final
from zoneinfo import ZoneInfo

from environs import env, validate
from loguru import logger

if env.read_env(Path(__file__).resolve().parent.parent / ".env", recurse=False):
    logger.success("Loaded environment variables")


class Environment(StrEnum):
    """Enumeration of environment variable names."""

    @staticmethod
    def _generate_next_value_(
        name: str, start: int, count: int, last_values: list[str]
    ) -> str:
        """Transform the value to uppercase."""
        return name.upper()

    LOG_LEVEL = auto()
    LOG_DISCORD_WEBHOOK_URL = auto()
    LOG_DISCORD_WEBHOOK_LEVEL = auto()
    DATABASE_PATH = auto()
    DISCORD_BOT_TOKEN = auto()
    DISCORD_SERVER_IDS = auto()
    WORDLE_BOT_ID = auto()
    WORDLE_CUTOFF_HOUR = auto()
    WORDLE_POINTS_ATTEMPTS_1 = auto()
    WORDLE_POINTS_ATTEMPTS_2 = auto()
    WORDLE_POINTS_ATTEMPTS_3 = auto()
    WORDLE_POINTS_ATTEMPTS_4 = auto()
    WORDLE_POINTS_ATTEMPTS_5 = auto()
    WORDLE_POINTS_ATTEMPTS_6 = auto()
    WORDLE_POINTS_FAIL = auto()
    WORDLE_SEASONS_PER_YEAR = auto()
    DICTIONARY_API_KEY = auto()
    TZ = auto()


LOG_LEVEL: Final[str | None] = env.str(Environment.LOG_LEVEL, default=None)
IS_DEBUG: Final[bool] = LOG_LEVEL in {"DEBUG", "TRACE"}
LOG_DISCORD_WEBHOOK_URL: Final[str | None] = env.str(
    Environment.LOG_DISCORD_WEBHOOK_URL, default=None
)
LOG_DISCORD_WEBHOOK_LEVEL: Final[str] = env.str(
    Environment.LOG_DISCORD_WEBHOOK_LEVEL, default="WARNING"
)
DATABASE_PATH: Final[Path] = env.path(Environment.DATABASE_PATH, Path("./astrocade.db"))
DISCORD_SERVER_IDS: Final[list[int]] = env.list(
    Environment.DISCORD_SERVER_IDS, [], int, delimiter=","
)
WORDLE_BOT_ID: Final[int] = env.int(Environment.WORDLE_BOT_ID, 1211781489931452447)
DISCORD_BOT_TOKEN: Final[str] = env.str(Environment.DISCORD_BOT_TOKEN)


class Colors(StrEnum):
    """Enumeration of generic colors."""

    BLURPLE = "#5865F2"
    YELLOW = "#D1B036"
    RED = "#DA3E44"
    GREEN = "#6AAA64"
    BLACK = "#151515"
    GRAY = "#808080"
    WHITE = "#FBFBFB"


CHART_COLORS: Final[tuple[str, ...]] = (
    "#338CED",  # Blue
    "#E76624",  # Orange
    "#00A888",  # Aqua
    "#D28E05",  # Yellow
    "#E24D8B",  # Magenta
    "#0AAC23",  # Green
    "#9887EF",  # Violet
    "#EB6263",  # Red
)
"""Line colors of charts with several series, ordered so that neighbors are distinct to colorblind viewers in both Discord themes."""

CHART_LINE_STYLES: Final[tuple[str, ...]] = ("solid", "dashed", "dotted", "dashdot")
"""Line styles that tell apart series sharing a color once CHART_COLORS runs out."""


class Direction(StrEnum):
    """Enumeration of sorting directions."""

    @staticmethod
    def _generate_next_value_(
        name: str, start: int, count: int, last_values: list[str]
    ) -> str:
        """Transform the value to titlecase."""
        return name.title()

    ASCENDING = auto()
    DESCENDING = auto()


class WordleLeaderboardType(StrEnum):
    """Enumeration of Wordle leaderboard types."""

    @staticmethod
    def _generate_next_value_(
        name: str, start: int, count: int, last_values: list[str]
    ) -> str:
        """Transform the value to titlecase."""
        return name.title()

    POINTS = auto()
    POINTS_GROSS = "Gross Points"
    AVERAGES = auto()
    FAILS = auto()
    ACES = auto()
    COMPLETIONS = auto()
    SEASONAL_WINS = "Seasonal Wins"


class WordlePoints(IntEnum):
    """Enumeration of Wordle point values."""

    ATTEMPTS_1 = env.int(Environment.WORDLE_POINTS_ATTEMPTS_1, 10)
    ATTEMPTS_2 = env.int(Environment.WORDLE_POINTS_ATTEMPTS_2, 5)
    ATTEMPTS_3 = env.int(Environment.WORDLE_POINTS_ATTEMPTS_3, 4)
    ATTEMPTS_4 = env.int(Environment.WORDLE_POINTS_ATTEMPTS_4, 3)
    ATTEMPTS_5 = env.int(Environment.WORDLE_POINTS_ATTEMPTS_5, 2)
    ATTEMPTS_6 = env.int(Environment.WORDLE_POINTS_ATTEMPTS_6, 1)
    FAIL = env.int(Environment.WORDLE_POINTS_FAIL, -5)


REGEX_WORDLE_STREAK: Final[Pattern[str]] = re.compile(
    r"Your\s+group\s+is\s+on\s+an?\s+([\d,]+)\s+day\s+streak"
)
REGEX_WORDLE_STREAK_ATTEMPT: Final[Pattern[str]] = re.compile(r"([a-zA-Z0-9]+)/\d+:")
# A mention (<@ID>) or a plain display name (@Name), which may contain spaces and
# punctuation, running until the next tag or the end of the line
REGEX_WORDLE_STREAK_TAG: Final[Pattern[str]] = re.compile(
    r"<@!?(\d+)>|@(\S(?:.*?\S)?)(?=\s+<?@|\s*$)"
)
# Wordle Activity session messages, e.g. "Name was playing", "A and B are playing"
REGEX_WORDLE_PLAYING: Final[Pattern[str]] = re.compile(
    r"(?P<players>.+?)\s+(?P<verb>was|is|were|are)\s+playing"
)
REGEX_WORDLE_PLAYING_OTHERS: Final[Pattern[str]] = re.compile(
    r"\s+and\s+[\d,]+\s+others?$"
)
REGEX_WORDLE_PLAYING_SEPARATOR: Final[Pattern[str]] = re.compile(r"\s+and\s+")
REGEX_MESSAGE_LINK: Final[Pattern[str]] = re.compile(
    r"https?://(?:\w+\.)?discord(?:app)?\.com/channels/([0-9]+)/([0-9]+)/([0-9]+)/?(?:\?\S*)?"
)
REGEX_MARKDOWN_ESCAPE: Final[Pattern[str]] = re.compile(r"\\([^\w\s])")
WORDLE_NAME_LOOKBACK: Final[timedelta] = timedelta(days=2)
REGEX_WORDLE_SHARE: Final[Pattern[str]] = re.compile(r"Wordle\s+(\d+)\s+([0-6X])/6")
WORDLE_SHARE_REACTION: Final[str] = "✅"
WORDLE_CUTOFF_HOUR: Final[int] = env.int(Environment.WORDLE_CUTOFF_HOUR, 3)
WORDLE_EPOCH: Final[date] = date(2021, 6, 19)  # Day of Wordle puzzle 0
WORDLE_SEASONS_PER_YEAR: Final[int] = env.int(
    Environment.WORDLE_SEASONS_PER_YEAR,
    4,
    validate=validate.OneOf(
        [1, 2, 3, 4, 6, 12], error="Must be one of 1, 2, 3, 4, 6, or 12"
    ),
)
MAX_MESSAGE_TEXT: Final[int] = 4000  # Discord limit across a message's text displays
MAX_RESULTS_IMAGE_BYTES: Final[int] = 5 * 1024 * 1024
MAX_IMPORT_DATABASE_BYTES: Final[int] = 25 * 1024 * 1024
WORDLE_ICON: Final[Path] = (
    Path(__file__).resolve().parent.parent / "assets" / "wordle_icon.png"
)
ASTROCADE_ICON: Final[Path] = (
    Path(__file__).resolve().parent.parent / "assets" / "astrocade_icon.png"
)
ASTROCADE_LOGO: Final[Path] = (
    Path(__file__).resolve().parent.parent / "assets" / "astrocade_logo.png"
)
DICTIONARY_API_KEY: Final[str | None] = env.str(Environment.DICTIONARY_API_KEY, None)
TZ: Final[ZoneInfo] = ZoneInfo(env.str(Environment.TZ, "UTC"))
