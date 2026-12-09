"""The member button menu — /menu, and the buttons under the /start welcome.

Why it exists: members do not type commands. Of 14 registered members one
had ever run one, while every reminder POSTED to them lands. A row of buttons
asks nothing of them that a reminder's Join button does not already.

Decisions made with the user on 2026-12-09:

* Inline buttons under a message, NOT a persistent reply keyboard. A reply
  keyboard replaces the phone's keyboard in this chat for good, collides with
  the "Share my contact" keyboard /start already uses, and would have to be
  matched as typed text in every language.
* Three kinds of button: ones that ANSWER (events, announcements, donate,
  help, privacy), ones that start a REQUEST (book an appointment, my
  appointments, prayer), and SETTINGS (language, time zone, notifications)
  behind one ⚙️ button so the first screen stays short.
* /start shows the menu and a one-line pointer to /help instead of the full
  member command list. Admins and officials still get THEIR blocks in the
  welcome — see user_basics._welcome_commands.
* Group posts are unchanged.

How a button reaches a command: every button runs the very handler its
command runs, through `as_command`, so a button and its command cannot drift
apart. The answer buttons go through `menu_callback`; the four that open a
conversation are extra ENTRY POINTS on that conversation (`menu_entry`),
because only the ConversationHandler itself can enter its first state.

Every button is stateless — the callback data names a command and nothing
else — so a menu from before a restart works exactly like a fresh one.
"""

from __future__ import annotations

import re
from collections.abc import Awaitable, Callable

from common import _answer_cb, get_user_prefs
from localization import t
from permissions import user_info
from settings import activity
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import CallbackQueryHandler, ContextTypes

CB_MENU_PREFIX = "menu:"

#: Buttons that open a conversation. Each is an entry point on its own
#: ConversationHandler (see `menu_entry`), NOT handled by `menu_callback`.
CONVERSATION_ACTIONS = ("appointment", "prayer", "language", "settimezone")

#: (action, catalog key) rows of the first screen.
MAIN_ROWS = (
    (("events", "menu_btn_events"), ("announcements", "menu_btn_announcements")),
    (("appointment", "menu_btn_appointment"), ("myappointments", "menu_btn_myappointments")),
    (("prayer", "menu_btn_prayer"), ("donate", "menu_btn_donate")),
    (("settings", "menu_btn_settings"), ("help", "menu_btn_help")),
)

#: Rows of the ⚙️ Settings screen. Privacy lives here: "what the bot keeps
#: about me" sits naturally beside the other things about me.
SETTINGS_ROWS = (
    (("language", "menu_btn_language"), ("settimezone", "menu_btn_timezone")),
    (("notifications", "menu_btn_notifications"), ("privacy", "menu_btn_privacy")),
    (("back", "menu_btn_back"),),
)


def _keyboard(rows, lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(t(key, lang), callback_data=CB_MENU_PREFIX + action)
         for action, key in row]
        for row in rows
    ])


def main_menu_keyboard(lang: str) -> InlineKeyboardMarkup:
    return _keyboard(MAIN_ROWS, lang)


def settings_menu_keyboard(lang: str) -> InlineKeyboardMarkup:
    return _keyboard(SETTINGS_ROWS, lang)


async def send_menu(message, lang: str) -> None:
    """Post the menu as its own message under `message`'s chat."""
    await message.reply_text(t("menu_prompt", lang), reply_markup=main_menu_keyboard(lang))


async def cmd_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    uid, uname, dname = user_info(update)
    _, lang = await get_user_prefs(uid)
    activity.log_command("menu", uid, uname, dname)
    await send_menu(update.message, lang)


class _ButtonPress:
    """A button press presented to a command handler as if the command were typed.

    The command handlers read `update.message` to reply and
    `update.effective_user` / `effective_chat` to know who asked. On a
    callback query `update.message` is None and the menu message's own
    `from_user` is the BOT, so neither the raw Update nor the menu message
    alone will do: this carries the menu message to reply under and the
    person who pressed.

    `callback_query` is None on purpose, so nothing downstream mistakes the
    call for a button handler and tries to edit the menu.
    """

    callback_query = None
    edited_message = None

    def __init__(self, update: Update) -> None:
        self.message = update.callback_query.message
        self.effective_message = self.message
        self.effective_user = update.effective_user
        self.effective_chat = update.effective_chat


def as_command(update: Update) -> _ButtonPress:
    return _ButtonPress(update)


def menu_entry(action: str, command: Callable[..., Awaitable]) -> CallbackQueryHandler:
    """An entry point for a conversation, fired by its menu button.

    Returns whatever `command` returns, so the conversation enters the same
    first state as when the command is typed — or does not, when the command
    declines (a rate-limited /prayer returns END).
    """
    async def _entry(update: Update, context: ContextTypes.DEFAULT_TYPE):
        await _answer_cb(update.callback_query)
        return await command(as_command(update), context)

    _entry.__name__ = f"menu_{action}"
    return CallbackQueryHandler(_entry, pattern=f"^{re.escape(CB_MENU_PREFIX + action)}$")


def _answer_handlers() -> dict[str, Callable[..., Awaitable]]:
    """Buttons that answer, mapped to the handler of the command they stand for.

    Imported here, not at module top: user_basics imports this module for
    /start, and appointments and prayer import it for `menu_entry`, so a
    top-level import of them would be circular.
    """
    from handlers.announcements import cmd_announcements
    from handlers.appointments import cmd_myappointments
    from handlers.user_basics import (
        cmd_donate,
        cmd_events,
        cmd_help,
        cmd_notifications,
        cmd_privacy,
    )
    return {
        "events": cmd_events,
        "announcements": cmd_announcements,
        "myappointments": cmd_myappointments,
        "donate": cmd_donate,
        "help": cmd_help,
        "notifications": cmd_notifications,
        "privacy": cmd_privacy,
    }


async def menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    action = query.data[len(CB_MENU_PREFIX):]
    await _answer_cb(query)

    if action in ("settings", "back"):
        uid, _, _ = user_info(update)
        _, lang = await get_user_prefs(uid)
        keyboard = (settings_menu_keyboard(lang) if action == "settings"
                    else main_menu_keyboard(lang))
        await query.edit_message_reply_markup(reply_markup=keyboard)
        return

    handler = _answer_handlers().get(action)
    if handler is None:
        # A conversation button the conversation declined (it cannot, today:
        # every one is an entry point), or hand-made callback data. Nothing to do.
        return
    # /help reads context.args for a topic; a button has none.
    context.args = []
    await handler(as_command(update), context)


def menu_callback_handler() -> CallbackQueryHandler:
    """Registered AFTER the four conversations, so their menu entry points
    are offered the press first."""
    return CallbackQueryHandler(menu_callback, pattern=f"^{re.escape(CB_MENU_PREFIX)}")
