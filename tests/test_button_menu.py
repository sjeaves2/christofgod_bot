"""The member button menu (handlers/menu.py), added 2026-12-09.

Three things can go wrong with a menu, and each has a class here:

* a button that reaches nothing, or the wrong handler, in the REAL
  registration order (TestEveryButtonIsReached);
* a button that reaches the right handler but hands it something it cannot
  reply through — a callback query has no `update.message`
  (TestAButtonActsLikeItsCommand);
* /start no longer showing the menu, or still burying it under the full list
  (TestStart).
"""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from telegram import CallbackQuery, Chat, Message, Update, User
from telegram.ext import ConversationHandler

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import handlers.menu as M  # noqa: E402
import handlers.user_basics as UB  # noqa: E402
from localization import AVAILABLE_LANGUAGES, t  # noqa: E402
from tests.test_board_wiring import _handlers  # noqa: E402

ALL_ROWS = M.MAIN_ROWS + M.SETTINGS_ROWS
ALL_ACTIONS = [action for row in ALL_ROWS for action, _ in row]
PRESSER = User(id=9990001, first_name="A Member", is_bot=False, username="amember")
BOT_USER = User(id=9990002, first_name="Bot", is_bot=True, username="christofgod_bot")


def _press(data: str) -> Update:
    chat = Chat(id=PRESSER.id, type="private")
    msg = Message(message_id=1, date=datetime(2026, 12, 9), chat=chat, from_user=BOT_USER)
    query = CallbackQuery(id="1", from_user=PRESSER, chat_instance="x", data=data,
                          message=msg)
    return Update(update_id=1, callback_query=query)


class TestTheKeyboards:
    def test_every_action_is_unique(self):
        assert len(ALL_ACTIONS) == len(set(ALL_ACTIONS))

    @pytest.mark.parametrize("lang", AVAILABLE_LANGUAGES)
    def test_every_label_is_translated(self, lang):
        for row in ALL_ROWS:
            for _, key in row:
                assert t(key, lang) != key, f"{key} missing in {lang}"

    def test_callback_data_fits_telegrams_64_bytes(self):
        for action in ALL_ACTIONS:
            assert len((M.CB_MENU_PREFIX + action).encode()) <= 64

    def test_the_main_screen_carries_the_three_kinds_the_user_chose(self):
        main = {a for row in M.MAIN_ROWS for a, _ in row}
        assert {"events", "announcements", "help"} <= main          # answer
        assert {"appointment", "myappointments", "prayer"} <= main  # request
        assert "settings" in main
        settings = {a for row in M.SETTINGS_ROWS for a, _ in row}
        assert {"language", "settimezone", "notifications", "privacy", "back"} <= settings


def _first_match(data: str):
    """The group-0 handler PTB would run for a press, in the real order."""
    update = _press(data)
    for group, h in _handlers():
        if group != 0:
            continue
        if h.check_update(update):
            return h
    return None


class TestEveryButtonIsReached:
    """Driven through the real registration order, not the menu's own tables."""

    @pytest.mark.parametrize("action", M.CONVERSATION_ACTIONS)
    def test_a_request_button_opens_its_conversation(self, action):
        h = _first_match(M.CB_MENU_PREFIX + action)
        assert isinstance(h, ConversationHandler), f"{action} reached {h}"
        entry_names = {getattr(e.callback, "__name__", "") for e in h.entry_points}
        assert f"menu_{action}" in entry_names

    @pytest.mark.parametrize("action", [
        a for a in ALL_ACTIONS if a not in M.CONVERSATION_ACTIONS])
    def test_every_other_button_reaches_the_menu_callback(self, action):
        h = _first_match(M.CB_MENU_PREFIX + action)
        assert h is not None and h.callback is M.menu_callback, f"{action} reached {h}"

    def test_every_answer_action_has_a_handler(self):
        answers = M._answer_handlers()
        for action in ALL_ACTIONS:
            if action in M.CONVERSATION_ACTIONS or action in ("settings", "back"):
                continue
            assert action in answers, f"{action} has a button but no handler"

    def test_each_answer_button_runs_the_handler_its_command_runs(self):
        """Compared with the REAL /command registration, so a button and its
        command cannot point at different handlers."""
        from telegram.ext import CommandHandler
        registered = {cmd: h.callback for g, h in _handlers()
                      if isinstance(h, CommandHandler) for cmd in h.commands}
        for action, handler in M._answer_handlers().items():
            assert registered[action] is handler, f"menu:{action} runs {handler.__name__}"

    def test_each_conversation_runs_the_command_its_button_names(self):
        """menu_entry("prayer", cmd_appointment) would pass the tests above."""
        from handlers.appointments import cmd_appointment
        from handlers.prayer import cmd_prayer
        expected = {"appointment": cmd_appointment, "prayer": cmd_prayer,
                    "language": UB.cmd_language, "settimezone": UB.cmd_settimezone}
        for action, command in expected.items():
            h = _first_match(M.CB_MENU_PREFIX + action)
            entry = next(e for e in h.entry_points
                         if getattr(e.callback, "__name__", "") == f"menu_{action}")
            command_entry = next(e for e in h.entry_points
                                 if getattr(e, "commands", None))
            assert command_entry.callback is command
            cells = [c.cell_contents for c in entry.callback.__closure__ or ()]
            assert command in cells, f"menu_{action} does not run {command.__name__}"


class TestAButtonActsLikeItsCommand:
    async def test_an_answer_button_replies_under_the_menu_as_the_presser(self):
        seen = []

        async def fake(u, c):
            seen.append((u, c.args))

        update = _press("menu:events")
        ctx = MagicMock()
        ctx.args = None
        with patch.object(M, "_answer_handlers", lambda: {"events": fake}), \
             patch.object(M, "_answer_cb", AsyncMock()) as answered:
            await M.menu_callback(update, ctx)
        (u, args), = seen
        assert u.message is update.callback_query.message
        assert u.effective_user is PRESSER, "the menu message is from the BOT"
        assert u.callback_query is None
        assert args == [], "/help would read a stale topic from context.args"
        answered.assert_awaited_once()

    async def test_a_real_command_handler_replies_through_it(self):
        """The shim is only as good as what the command reads from it. Passing
        the raw Update instead would hand cmd_donate `update.message is None`."""
        update = MagicMock(spec=Update)
        update.message = None
        update.effective_user = PRESSER
        update.callback_query.message.reply_text = AsyncMock()
        logged = []
        with patch.object(UB, "get_user_prefs", AsyncMock(return_value=(None, "en"))), \
             patch.object(UB.activity, "log_command", lambda *a, **k: logged.append(a)), \
             patch.object(UB, "DONATION_URL", ""):
            await UB.cmd_donate(M.as_command(update), MagicMock())
        update.callback_query.message.reply_text.assert_awaited_once_with(
            t("donate_not_configured", "en"))
        assert logged[0][1] == PRESSER.id, "logged as the bot, not the presser"

    @pytest.mark.parametrize("action,expected", [
        ("settings", "settings_menu_keyboard"), ("back", "main_menu_keyboard")])
    async def test_settings_and_back_swap_the_keyboard_in_place(self, action, expected):
        update = MagicMock()
        update.callback_query.data = M.CB_MENU_PREFIX + action
        update.callback_query.edit_message_reply_markup = AsyncMock()
        update.effective_user = PRESSER
        with patch.object(M, "get_user_prefs", AsyncMock(return_value=(None, "fr"))), \
             patch.object(M, "_answer_cb", AsyncMock()):
            await M.menu_callback(update, MagicMock())
        markup = update.callback_query.edit_message_reply_markup.call_args.kwargs[
            "reply_markup"]
        assert markup == getattr(M, expected)("fr")

    async def test_an_unknown_action_does_nothing_and_does_not_raise(self):
        update = MagicMock()
        update.callback_query.data = "menu:nonsense"
        with patch.object(M, "_answer_cb", AsyncMock()):
            await M.menu_callback(update, MagicMock())

    async def test_a_conversation_entry_returns_the_commands_state(self):
        """A rate-limited /prayer returns END; the button must not override it."""
        update = _press("menu:prayer")

        async def command(u, c):
            assert u.effective_user is PRESSER
            assert u.message is update.callback_query.message, (
                "a raw callback Update has message None; cmd_prayer would crash")
            return 41

        handler = M.menu_entry("prayer", command)
        with patch.object(M, "_answer_cb", AsyncMock()) as answered:
            state = await handler.callback(update, MagicMock())
        assert state == 41
        answered.assert_awaited_once()

    def test_an_entry_matches_only_its_own_button(self):
        handler = M.menu_entry("prayer", AsyncMock())
        assert handler.check_update(_press("menu:prayer"))
        assert not handler.check_update(_press("menu:prayers"))
        assert not handler.check_update(_press("menu:events"))


class TestStart:
    @staticmethod
    async def _start(*, official=False, payload=None):
        upd = MagicMock()
        upd.effective_user.id = 9990003
        upd.effective_user.username = "member"
        upd.effective_user.full_name = "A Member"
        upd.message.reply_text = AsyncMock()
        ctx = MagicMock()
        ctx.args = [payload] if payload else []
        order = []

        async def fake_events(u, c):
            order.append("events")

        async def fake_menu(message, lang):
            order.append("menu")

        async def fake_md(message, text, **kw):
            order.append(("welcome", text))

        with patch.object(UB.storage, "get_all_users", AsyncMock(return_value=[])), \
             patch.object(UB.storage, "save_users", AsyncMock()), \
             patch.object(UB, "get_user_prefs", AsyncMock(return_value=(None, "en"))), \
             patch.object(UB, "_register_official_if_known", AsyncMock()), \
             patch.object(UB.permissions, "_register_admin_by_username", AsyncMock()), \
             patch.object(UB.permissions, "is_admin", lambda _u: False), \
             patch.object(UB.permissions, "is_prayer_admin", lambda _u: False), \
             patch.object(UB.permissions, "is_board_officer", AsyncMock(return_value=False)), \
             patch.object(UB.permissions, "_is_known_official", lambda *a: official), \
             patch.object(UB.activity, "log_command", lambda *a, **k: None), \
             patch.object(UB.activity, "log_user_joined", lambda *a, **k: None), \
             patch.object(UB, "reply_markdown", fake_md), \
             patch.object(UB, "send_menu", fake_menu), \
             patch.dict(UB.DEEP_LINK_FOLLOW_UPS, {"events": fake_events}):
            await UB.cmd_start(upd, ctx)
        return order

    async def test_a_member_gets_the_hint_and_the_menu_not_the_list(self):
        order = await self._start()
        (_, welcome), = [o for o in order if isinstance(o, tuple)]
        assert t("start_menu_hint", "en") in welcome
        assert "/exportcalendar" not in welcome, "the full list is /help's job now"
        assert order[-1] == "menu"

    async def test_an_official_still_sees_their_block_at_start(self):
        order = await self._start(official=True)
        (_, welcome), = [o for o in order if isinstance(o, tuple)]
        assert "/sharecontact" in welcome

    async def test_the_menu_comes_after_a_deep_link_answer(self):
        order = await self._start(payload="events")
        assert order[-2:] == ["events", "menu"]

    async def test_help_still_lists_every_member_command(self):
        upd = MagicMock()
        upd.effective_user.id = 9990003
        upd.effective_user.username = "member"
        ctx = MagicMock()
        ctx.args = []
        with patch.object(UB, "get_user_prefs", AsyncMock(return_value=(None, "en"))), \
             patch.object(UB.permissions, "is_admin", lambda _u: False), \
             patch.object(UB.permissions, "is_prayer_admin", lambda _u: False), \
             patch.object(UB.permissions, "is_board_officer", AsyncMock(return_value=False)), \
             patch.object(UB.permissions, "_is_known_official", lambda *a: False), \
             patch.object(UB.activity, "log_command", lambda *a, **k: None), \
             patch.object(UB, "reply_markdown", AsyncMock()) as md:
            await UB.cmd_help(upd, ctx)
        text = md.call_args.args[1]
        assert "/exportcalendar" in text and "/menu" in text


class TestMenuCommand:
    async def test_menu_posts_the_main_keyboard(self):
        upd = MagicMock()
        upd.effective_user = PRESSER
        upd.message.reply_text = AsyncMock()
        with patch.object(M, "get_user_prefs", AsyncMock(return_value=(None, "es"))), \
             patch.object(M.activity, "log_command", lambda *a, **k: None):
            await M.cmd_menu(upd, MagicMock())
        call = upd.message.reply_text.call_args
        assert call.args[0] == t("menu_prompt", "es")
        assert call.kwargs["reply_markup"] == M.main_menu_keyboard("es")

    def test_menu_is_in_telegrams_command_list(self):
        import bot
        assert "menu" in {c.command for c in bot.PUBLIC_COMMANDS}
