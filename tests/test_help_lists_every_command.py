"""Every command the bot registers must be listed in some help block.

/songlist shipped in v0.26.0 as an admin-only command and was never added to
ADMIN_COMMANDS_TEXT, so /adminhelp did not mention it for four weeks: an
admin could only learn it existed by being told. /enable_appt_proxies had the
same fate until v0.28.9 (see OFFICIAL_COMMANDS_TEXT). Both slipped in the same
way: a new command needs a line written in a different file, and nothing
noticed when it was missing.

This collects every command `main()` registers, either as a top-level
CommandHandler or as a conversation's entry point, and requires each one to
start a line of one of the help blocks: the English member list, or the
admin, officials, prayer or board block. Commands used only inside a
conversation (/cancel, /end, /undo, /list, /skip) are not entry points and so
are not collected; each conversation's own prompts explain them.
"""

from __future__ import annotations

import re

from telegram.ext import CommandHandler, ConversationHandler

from handlers.user_basics import (
    ADMIN_COMMANDS_TEXT,
    BOARD_COMMANDS_TEXT,
    OFFICIAL_COMMANDS_TEXT,
    PRAYER_COMMANDS_TEXT,
)
from locales.en import STRINGS
from tests.test_board_wiring import _handlers

# /start is what shows the list, so a line in the list would describe itself.
NOT_LISTED = {"start"}

HELP_BLOCKS = {
    "user_commands (en)": STRINGS["user_commands"],
    "ADMIN_COMMANDS_TEXT": ADMIN_COMMANDS_TEXT,
    "OFFICIAL_COMMANDS_TEXT": OFFICIAL_COMMANDS_TEXT,
    "PRAYER_COMMANDS_TEXT": PRAYER_COMMANDS_TEXT,
    "BOARD_COMMANDS_TEXT": BOARD_COMMANDS_TEXT,
}

# A command a block lists starts a line, optionally inside a code span:
# "/songlist — ..." or "`/enable_appt_proxies` — ...". A command mentioned
# mid-sentence ("/start offers it automatically") is not a listing.
_LISTED_LINE = re.compile(r"^`?/([a-z_]+)", re.MULTILINE)


def _registered_commands() -> set[str]:
    names: set[str] = set()
    for _group, handler in _handlers():
        candidates = (handler.entry_points
                      if isinstance(handler, ConversationHandler) else [handler])
        for h in candidates:
            if isinstance(h, CommandHandler):
                names |= set(h.commands)
    return names


def _listed_commands(text: str) -> set[str]:
    return set(_LISTED_LINE.findall(text))


def test_every_registered_command_is_in_a_help_block():
    listed: set[str] = set()
    for text in HELP_BLOCKS.values():
        listed |= _listed_commands(text)
    missing = _registered_commands() - listed - NOT_LISTED
    assert not missing, (
        f"registered but in no help block: {sorted(missing)}. Add a line to "
        f"the block for the people who can run it: {sorted(HELP_BLOCKS)}"
    )


def test_songlist_is_in_the_admin_block():
    # /songlist is @admin_only; the member list must not advertise it.
    assert "songlist" in _listed_commands(ADMIN_COMMANDS_TEXT)
    assert "songlist" not in _listed_commands(STRINGS["user_commands"])


def test_the_collector_finds_commands_of_both_kinds():
    # Positive control: an empty collector would pass the main test vacuously.
    names = _registered_commands()
    assert "help" in names          # a top-level CommandHandler
    assert "songlist" in names      # a conversation entry point
    assert "appointment" in names   # another entry point
    assert len(names) >= 35


def test_a_mid_sentence_mention_is_not_a_listing():
    assert _listed_commands("/start offers it automatically") == {"start"}
    assert _listed_commands("re-offer it. /start offers it") == set()
    assert _listed_commands("`/enable_appt_proxies` — allow") == {"enable_appt_proxies"}
