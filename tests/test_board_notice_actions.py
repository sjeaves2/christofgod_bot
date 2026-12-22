"""Acting on a board notice: the ✅ button, and several items in one message.

Added 2026-12-21. The case that matters most is TestAnOldNotice: the same
notice sits in four officers' chats, and an item KEEPS ITS ID when it is
requeued for its next due date. A button that carried only the id would let the
second officer to tap mark the NEXT renewal as done, and the bot would then go
quiet about a real filing deadline.
"""

from __future__ import annotations

from datetime import timedelta
from unittest.mock import AsyncMock, MagicMock

import pytest
from telegram.error import BadRequest, Forbidden, TimedOut

import board_items as bi
import handlers.board as hb
from tests.test_board_commands import (
    FakeStore,
    _cb_update,
    _ctx,
    _item,
    _today,
    _update,
    sent_text,
)

ID = "AAA11111"
OFFICERS = [{"chat_id": c, "display_name": f"Officer {c}", "board_officer": True}
            for c in (111, 222)]


def _due(days=10) -> str:
    return (_today() + timedelta(days=days)).isoformat()


def _context():
    ctx = _ctx()
    ctx.bot.send_message = AsyncMock()
    return ctx


async def _tap(data, ctx=None, chat_id=111):
    upd = _cb_update(data, chat_id)
    ctx = ctx or _context()
    return upd, ctx, await hb.board_callback(upd, ctx)


def _new_message(ctx):
    args, kwargs = ctx.bot.send_message.await_args
    return args[0], args[1], kwargs.get("reply_markup")


@pytest.fixture
def store(monkeypatch):
    return FakeStore(items=[_item(due=_due())], users=OFFICERS).install(monkeypatch)


class TestTheButton:
    async def test_it_asks_first_and_leaves_the_notice_alone(self, store):
        upd, ctx, state = await _tap(f"bi:ndone:{ID}:{_due()}")
        chat, text, markup = _new_message(ctx)
        assert chat == 111 and "as completed?" in text
        assert [r[0].callback_data for r in markup.inline_keyboard] == [
            f"bi:ndoney:{ID}:{_due()}", "bi:ncancel"]
        upd.callback_query.edit_message_text.assert_not_awaited()
        assert store.item_saves == 0 and state == hb.BI_MENU

    async def test_confirming_completes_it_and_asks_for_the_next_date(self, store):
        upd, _, state = await _tap(f"bi:ndoney:{ID}:{_due()}")
        assert bi.status_of(store.items[0]) == "completed"
        assert state == hb.BI_NEXT_DUE and "NEXT due date" in sent_text(upd)

    async def test_cancel_changes_nothing(self, store):
        upd, _, _ = await _tap("bi:ncancel")
        assert "nothing was changed" in sent_text(upd) and store.item_saves == 0

    @pytest.mark.parametrize("verb", ["ndone", "ndoney"])
    async def test_someone_no_longer_an_officer_cannot_use_it(self, store, verb):
        upd, ctx, _ = await _tap(f"bi:{verb}:{ID}:{_due()}", chat_id=999000001)
        assert store.item_saves == 0 and "Unknown command" in sent_text(upd)
        ctx.bot.send_message.assert_not_awaited()

    async def test_a_double_tap_keeps_the_next_date_question_open(self, store):
        ctx = _context()
        for data in (f"bi:ndoney:{ID}:{_due()}", f"bi:done_yes:{ID}", f"bi:ndone:{ID}:{_due()}"):
            upd, _, state = await _tap(data, ctx)
            assert state == hb.BI_NEXT_DUE, data
        assert len(store.items[0]["history"]) == 1 and store.item_saves == 1

    async def test_a_repeated_confirm_leaves_the_prompt_on_screen(self, store):
        ctx = _context()
        await _tap(f"bi:ndoney:{ID}:{_due()}", ctx)
        upd, _, _ = await _tap(f"bi:ndoney:{ID}:{_due()}", ctx)
        upd.callback_query.edit_message_text.assert_not_awaited()


class TestTheOthersAreTold:
    THREE = [*OFFICERS, {"chat_id": 333, "display_name": "Officer 333", "board_officer": True},
             {"chat_id": 444, "display_name": "A Member"}]

    @pytest.fixture(autouse=True)
    def _three_officers(self, store):
        store.users = self.THREE

    @pytest.mark.parametrize("data", [f"bi:ndoney:{ID}:{{due}}", f"bi:done_yes:{ID}"])
    async def test_of_a_completion_from_a_notice_or_the_list(self, store, data):
        store.items[0]["action"] = "File Form_990"
        _, ctx, _ = await _tap(data.format(due=_due()))
        calls = ctx.bot.send_message.await_args_list
        assert [c.args[0] for c in calls] == [222, 333], "not the actor, nor a plain member"
        text = calls[0].args[1]
        assert "File Form\\_990" in text and "completed by Board Officer" in text
        assert _due() in text

    async def test_once_even_on_a_double_tap(self, store):
        ctx = _context()
        for _ in range(2):
            await _tap(f"bi:ndoney:{ID}:{_due()}", ctx)
        assert ctx.bot.send_message.await_count == 2

    async def test_asking_or_cancelling_tells_nobody_else(self, store):
        ctx = _context()
        await _tap(f"bi:ndone:{ID}:{_due()}", ctx)
        await _tap("bi:ncancel", ctx)
        assert [c.args[0] for c in ctx.bot.send_message.await_args_list] == [111]

    async def test_one_unreachable_officer_costs_nothing(self, store):
        ctx = _context()
        ctx.bot.send_message.side_effect = [Forbidden("blocked"), None]
        _, _, state = await _tap(f"bi:ndoney:{ID}:{_due()}", ctx)
        assert state == hb.BI_NEXT_DUE and store.item_saves == 1
        assert ctx.bot.send_message.await_args.args[0] == 333

    async def test_even_if_the_officers_own_confirmation_fails(self, store):
        upd, ctx = _cb_update(f"bi:ndoney:{ID}:{_due()}"), _context()
        upd.callback_query.edit_message_text.side_effect = TimedOut()
        with pytest.raises(TimedOut):
            await hb.board_callback(upd, ctx)
        assert store.item_saves == 1 and ctx.bot.send_message.await_count == 2

    async def test_of_the_next_due_date(self, store):
        bi.complete(store.items[0], _today(), "Board Officer")
        ctx = _context()
        ctx.user_data["bi_next_due_id"] = ID
        await hb.bi_next_due(_update(_due(400)), ctx)
        calls = ctx.bot.send_message.await_args_list
        assert [c.args[0] for c in calls] == [222, 333]
        text = calls[0].args[1]
        assert f"next due {_due(400)}, set by Board Officer" in text
        assert f"Notices start on {_due(340)}" in text

    async def test_nothing_is_sent_for_a_date_it_could_not_read(self, store):
        ctx = _context()
        ctx.user_data["bi_next_due_id"] = ID
        await hb.bi_next_due(_update("next spring"), ctx)
        ctx.bot.send_message.assert_not_awaited()


class TestDeletesAndEditsAreAnnounced:
    """Added 2026-12-22: deleting stops an item's notices, and a mistyped date
    silences it until that date, so neither should happen unseen."""

    @pytest.fixture(autouse=True)
    def _three_officers(self, store):
        store.users = TestTheOthersAreTold.THREE

    @staticmethod
    def _told(ctx):
        calls = ctx.bot.send_message.await_args_list
        assert [c.args[0] for c in calls] == [222, 333], "the others, and only them"
        return calls[0].args[1]

    async def test_a_deletion(self, store):
        store.items[0]["action"] = "File Form_990"
        _, ctx, _ = await _tap(f"bi:del_yes:{ID}")
        text = self._told(ctx)
        assert "File Form\\_990* was deleted by Board Officer" in text
        assert _due() in text and "No more notices" in text
        assert f"for {bi.DELETED_PURGE_AFTER_DAYS} days" in text

    async def test_a_second_delete_tap_changes_and_tells_nothing(self, store):
        ctx = _context()
        await _tap(f"bi:del_yes:{ID}", ctx)
        upd, _, _ = await _tap(f"bi:del_yes:{ID}", ctx)
        assert ctx.bot.send_message.await_count == 2 and store.item_saves == 1
        assert "was deleted" in sent_text(upd)
        assert store.items[0]["deleted_by"] == "Board Officer"

    async def test_deleting_a_completed_item_does_not_claim_notices_stop(self, store):
        bi.complete(store.items[0], _today(), "Officer 222")
        _, ctx, _ = await _tap(f"bi:del_yes:{ID}")
        assert "No more notices" not in self._told(ctx)

    async def test_a_deletion_is_announced_even_if_the_screen_update_fails(self, store):
        upd, ctx = _cb_update(f"bi:del_yes:{ID}"), _context()
        upd.callback_query.edit_message_text.side_effect = TimedOut()
        with pytest.raises(TimedOut):
            await hb.board_callback(upd, ctx)
        assert store.item_saves == 1 and ctx.bot.send_message.await_count == 2

    async def test_asking_to_delete_tells_nobody(self, store):
        _, ctx, _ = await _tap(f"bi:del:{ID}")
        ctx.bot.send_message.assert_not_awaited()

    @staticmethod
    async def _edit(field, text, ctx=None):
        ctx = ctx or _context()
        ctx.user_data["bi_edit"] = {"field": field, "id": ID}
        await hb.bi_edit_value(_update(text), ctx)
        return ctx

    async def test_a_new_due_date_shows_both_dates_and_when_notices_start(self, store):
        ctx = await self._edit("due", _due(400))
        text = self._told(ctx)
        assert f"changed from {_due()} to {_due(400)} by Board Officer" in text
        assert f"Notices start on {_due(340)}" in text

    async def test_a_new_lead_time(self, store):
        ctx = await self._edit("notify_days", "5")
        text = self._told(ctx)
        assert "lead time" in text and "from 60 to 5 days" in text
        assert f"Notices start on {_due(5)}" in text

    async def test_a_rename_shows_the_old_name(self, store):
        ctx = await self._edit("action", "Renew *logo* trademark")
        text = self._told(ctx)
        assert "*Renew logo registration* was renamed *Renew \\*logo\\* trademark*" in text

    @pytest.mark.parametrize("field,label,verb", [("description", "The details of", "were"),
                                                  ("url", "The link for", "was")])
    async def test_details_and_links_show_the_new_value(self, store, field, label, verb):
        value = "See https://example.test/a_b" if field == "description" else "https://example.test/a_b"
        text = self._told(await self._edit(field, value))
        assert f"{label} *Renew logo registration* {verb} changed by Board Officer" in text
        assert "example.test/a\\_b" in text

    async def test_removing_a_link(self, store):
        store.items[0]["url"] = "https://example.test/x"
        ctx = _context()
        ctx.user_data["bi_edit"] = {"field": "url", "id": ID}
        await hb.bi_skip_edit(_update("/skip"), ctx)
        assert "The link for *Renew logo registration* was removed" in self._told(ctx)

    @pytest.mark.parametrize("field,text", [("notify_days", "60"),
                                            ("action", "Renew logo registration")])
    async def test_an_edit_that_changes_nothing_tells_nobody(self, store, field, text):
        ctx = await self._edit(field, text)
        ctx.bot.send_message.assert_not_awaited()

    async def test_an_unset_lead_time_is_read_as_the_default(self, store):
        """Hand-added items may have none; the bot then uses the default."""
        del store.items[0]["notify_days"]
        ctx = await self._edit("notify_days", str(bi.NOTIFY_DAYS_DEFAULT))
        ctx.bot.send_message.assert_not_awaited()
        del store.items[0]["notify_days"]
        text = self._told(await self._edit("notify_days", "90"))
        assert f"from {bi.NOTIFY_DAYS_DEFAULT} to 90 days" in text

    async def test_a_value_it_rejected_tells_nobody(self, store):
        ctx = await self._edit("due", "next spring")
        ctx.bot.send_message.assert_not_awaited()

    async def test_a_retired_items_date_change_promises_no_notices(self, store):
        bi.complete(store.items[0], _today(), "Officer 222")
        assert "Notices start" not in self._told(await self._edit("due", _due(400)))


class TestAnOldNotice:
    @pytest.mark.parametrize("verb", ["ndone", "ndoney"])
    async def test_it_never_completes_the_next_cycle(self, store, verb):
        item = store.items[0]
        bi.complete(item, _today(), "Officer 222")
        bi.reopen(item, _today() + timedelta(days=1000))
        upd, ctx, _ = await _tap(f"bi:{verb}:{ID}:{_due()}")
        text = _new_message(ctx)[1] if verb == "ndone" else sent_text(upd)
        assert "already completed" in text and "Officer 222" in text and _due(1000) in text
        assert bi.status_of(item) == "pending" and len(item["history"]) == 1
        assert store.item_saves == 0

    @pytest.mark.parametrize("verb", ["ndone", "ndoney", "done_yes"])
    async def test_an_item_another_officer_completed_is_not_completed_twice(self, store, verb):
        bi.complete(store.items[0], _today(), "Officer 222")
        data = f"bi:{verb}:{ID}" + ("" if verb == "done_yes" else f":{_due()}")
        upd, ctx, _ = await _tap(data)
        text = _new_message(ctx)[1] if verb == "ndone" else sent_text(upd)
        assert "already marked completed" in text and "Officer 222" in text
        assert len(store.items[0]["history"]) == 1 and store.item_saves == 0

    async def test_a_deleted_item_stays_deleted(self, store):
        bi.soft_delete(store.items[0], _today(), "Officer 222")
        upd, _, _ = await _tap(f"bi:ndoney:{ID}:{_due()}")
        assert "was deleted" in sent_text(upd)
        assert bi.status_of(store.items[0]) == "deleted"

    async def test_an_item_gone_altogether_does_not_overwrite_the_notice(self, store):
        store.items = []
        upd, ctx, _ = await _tap(f"bi:ndone:{ID}:{_due()}")
        assert "no longer on the list" in _new_message(ctx)[1]
        upd.callback_query.edit_message_text.assert_not_awaited()

    async def test_an_edited_due_date_is_explained(self, store):
        store.items[0]["due"] = _due(20)
        _, ctx, _ = await _tap(f"bi:ndone:{ID}:{_due()}")
        text = _new_message(ctx)[1]
        assert "has changed" in text and _due(20) in text


class TestTheCombinedNotice:
    ITEMS = staticmethod(lambda: [
        _item(id="A", action="First_one", due=_due(3), url="https://example.test/a"),
        _item(id="B", action="Second", due=_due(9), description="File *early*"),
    ])

    def test_it_lists_each_item_with_its_own_buttons(self):
        items = self.ITEMS()
        text = hb.render_combined_notice(items, _today())
        assert "2 items" in text and "1. First\\_one" in text and "2. Second" in text
        assert _due(3) in text and _due(9) in text and "File \\*early\\*" in text
        rows = hb.notice_markup(items).inline_keyboard
        assert [b.callback_data or b.url for r in rows for b in r] == [
            f"bi:ndone:A:{_due(3)}", "https://example.test/a", f"bi:ndone:B:{_due(9)}"]

    @staticmethod
    async def _deliver(items, send, chats=(111,)):
        bot = MagicMock()
        bot.send_message = AsyncMock(side_effect=send)
        reached = await hb._deliver_notices(bot, list(chats), items, _today())
        return reached, bot.send_message.await_args_list

    async def test_too_long_for_one_message_goes_item_by_item(self):
        items = self.ITEMS()
        for i in items:
            i["description"] = "x" * 2500
        reached, calls = await self._deliver(items, None)
        assert reached == {"A", "B"} and len(calls) == 2
        assert all(len(c.args[1]) <= 4096 for c in calls)

    async def test_a_refused_combined_message_goes_item_by_item(self):
        async def send(chat_id, text, **kw):
            if "2 items" in text:
                raise BadRequest("Message is too long")
        reached, _ = await self._deliver(self.ITEMS(), send)
        assert reached == {"A", "B"}

    async def test_a_blocked_officer_is_tried_once_only(self):
        async def send(chat_id, text, **kw):
            if chat_id == 111:
                raise Forbidden("bot was blocked by the user")
        reached, calls = await self._deliver(self.ITEMS(), send, chats=(111, 222))
        assert reached == {"A", "B"}
        assert [c.args[0] for c in calls] == [111, 222]


class TestOneNotice:
    async def test_a_refused_link_keeps_the_done_button(self):
        shown = []

        async def send(chat_id, text, reply_markup=None, **kw):
            if reply_markup and any(b.url for r in reply_markup.inline_keyboard for b in r):
                raise BadRequest("BUTTON_URL_INVALID")
            shown.append(reply_markup)

        bot = MagicMock()
        bot.send_message = send
        assert await hb._send_one_notice(
            bot, 111, _item(due=_due(), url="https://example.test/x"), _today())
        assert shown[0].inline_keyboard[0][0].callback_data == f"bi:ndone:{ID}:{_due()}"

    async def test_nothing_arriving_is_reported(self):
        bot = MagicMock()
        bot.send_message = AsyncMock(side_effect=TimedOut())
        assert not await hb._send_one_notice(bot, 111, _item(due=_due()), _today())

    async def test_a_blocked_officer_is_tried_once(self):
        """Without its buttons the message would be refused just the same."""
        bot = MagicMock()
        bot.send_message = AsyncMock(side_effect=Forbidden("bot was blocked by the user"))
        assert not await hb._send_one_notice(bot, 111, _item(due=_due()), _today())
        assert bot.send_message.await_count == 1

    def test_an_id_too_long_for_a_button_gets_none(self):
        """Telegram allows 64 bytes, and the follow-up verb is one longer."""
        room = 64 - len(f"bi:ndoney::{_due()}")
        assert hb.notice_markup([_item(id="x" * room, due=_due())]) is not None
        assert hb.notice_markup([_item(id="x" * (room + 1), due=_due())]) is None


class TestTappingWhileNoticesAreStillGoingOut:
    async def test_a_completion_made_meanwhile_survives(self, store):
        """The job must not save the list it read before the sends."""
        stale = [dict(store.items[0])]
        fresh = store.items
        bi.complete(fresh[0], _today(), "Officer 111")
        reads = iter([stale, fresh])

        async def read():
            return next(reads)

        ctx = _context()
        hb.storage.get_board_items = read   # restored by the store fixture
        await hb.board_notice_job(ctx)
        assert store.items is fresh and bi.status_of(store.items[0]) == "completed"
        assert "last_notified" not in store.items[0]

    async def test_the_next_cycle_is_not_marked_as_notified(self, store):
        """Completed AND requeued while the others were being sent theirs."""
        stale, fresh = [dict(store.items[0])], store.items
        bi.complete(fresh[0], _today(), "Officer 111")
        bi.reopen(fresh[0], _today() + timedelta(days=50))
        reads = iter([stale, fresh])

        async def read():
            return next(reads)

        hb.storage.get_board_items = read   # restored by the store fixture
        await hb.board_notice_job(_context())
        assert "last_notified" not in fresh[0], "the next cycle's first notice would be delayed"
