"""The two /appointment follow-ups asked for by the user 2026-11-30.

1. The summary is confirmed with ✅ Send request / ✖️ Cancel buttons instead
   of "Submit? (yes/no)", where any reply but a yes — a typo, a second go at
   the purpose — cancelled the request silently. A typed yes still sends;
   anything else typed now points at the buttons and cancels nothing.

2. The messages exchanged while an appointment is arranged show the time in
   the READER's own timezone. They showed church time to everyone, so a member
   abroad who booked from a calendar in their own time got the official's
   suggestion in New York time.
"""

from __future__ import annotations

import re
import sys
from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytz

sys.path.insert(0, str(Path(__file__).parent.parent))

import handlers.appointments as ha

NY = pytz.timezone("America/New_York")
TOKYO = pytz.timezone("Asia/Tokyo")

MEMBER, OFFICIAL, PROXY = 111, 222, 333

# 2027-02-02 14:00 in New York is 04:00 on the 3rd in Tokyo.
WHEN = NY.localize(datetime(2027, 2, 2, 14, 0))
NY_TEXT = "2:00 PM EST"
TOKYO_TEXT = "4:00 AM JST"


def _prefs(zones: dict[int, pytz.BaseTzInfo]):
    """get_user_prefs for chats whose timezone is in *zones*; church time otherwise."""
    async def fake(chat_id):
        return zones.get(chat_id, NY), "en"
    return fake


# ---------------------------------------------------------------------------
# 1. Send / Cancel on the summary
# ---------------------------------------------------------------------------

def _context(token: str | None = None) -> MagicMock:
    ctx = MagicMock()
    ctx.bot = MagicMock()
    ctx.user_data = {
        "ap_official": {"id": "off1", "name": "First Official"},
        "ap_date": "2027-02-02",
        "ap_time": "14:00",
        "ap_desc": "Prayer",
    }
    if token is not None:
        ctx.user_data[ha.AP_TOKEN_KEY] = token
    return ctx


def _typed(text: str) -> MagicMock:
    upd = MagicMock()
    upd.callback_query = None
    upd.effective_user.id = MEMBER
    upd.effective_user.username = "member"
    upd.effective_user.full_name = "A Member"
    upd.message.text = text
    upd.message.reply_text = AsyncMock()
    return upd


def _tap(data: str) -> MagicMock:
    upd = MagicMock()
    upd.message = None
    upd.effective_user.id = MEMBER
    upd.effective_user.username = "member"
    upd.effective_user.full_name = "A Member"
    q = upd.callback_query
    q.data = data
    q.from_user.id = MEMBER
    q.answer = AsyncMock()
    q.edit_message_text = AsyncMock()
    q.edit_message_reply_markup = AsyncMock()
    q.message.reply_text = AsyncMock()
    return upd


async def _run(handler, upd, ctx, existing=()):
    saved: list = []

    async def fake_save(appts):
        saved[:] = appts

    notify = AsyncMock()
    with patch("storage.get_appointments", AsyncMock(return_value=list(existing))), \
         patch("storage.save_appointments", side_effect=fake_save), \
         patch("permissions.is_admin", return_value=False), \
         patch.object(ha, "get_user_prefs", _prefs({})), \
         patch.object(ha, "_notify_official_of_request", notify), \
         patch.object(ha.activity, "log_command"):
        result = await handler(upd, ctx)
    return result, saved, notify


def _texts(mock) -> list[str]:
    return [c.args[0] for c in mock.await_args_list]


class TestTheSummaryHasButtons:
    async def test_the_summary_carries_send_and_cancel(self):
        upd = _typed("Prayer for my family")
        ctx = _context()
        with patch.object(ha, "get_user_prefs", _prefs({})):
            result = await ha.ap_desc(upd, ctx)
        assert result == ha.AP_CONFIRM
        call = upd.message.reply_text.await_args
        text = call.args[0]
        assert "yes/no" not in text
        assert "Send this request?" in text
        keys = call.kwargs["reply_markup"].inline_keyboard[0]
        token = ctx.user_data[ha.AP_TOKEN_KEY]
        assert [k.text for k in keys] == ["✅ Send request", "✖️ Cancel"]
        assert [k.callback_data for k in keys] == [f"apok:s:{token}", f"apok:x:{token}"]

    async def test_each_summary_gets_a_new_token(self):
        tokens = set()
        for _ in range(3):
            ctx = _context()
            with patch.object(ha, "get_user_prefs", _prefs({})):
                await ha.ap_desc(_typed("Prayer"), ctx)
            tokens.add(ctx.user_data[ha.AP_TOKEN_KEY])
        assert len(tokens) == 3

    def test_callback_data_fits_telegrams_64_bytes(self):
        markup = ha._confirm_keyboard("abcdef12", "en")
        for key in markup.inline_keyboard[0]:
            assert len(key.callback_data.encode()) <= 64

    def test_every_language_has_the_new_strings(self):
        for lang in ("en", "es", "fr", "zu"):
            for key in ("appt_btn_send", "appt_confirm_tap_hint"):
                assert ha.t(key, lang) != key
            assert "(" not in ha.t("appt_summary", lang, official="x",
                                   when="y", desc="z").splitlines()[-1]


class TestSend:
    async def test_send_files_the_request(self):
        upd = _tap("apok:s:tok1")
        result, saved, notify = await _run(ha.ap_confirm_tap, upd, _context("tok1"))
        assert result == ha.ConversationHandler.END
        assert [a["status"] for a in saved] == ["pending"]
        assert saved[0]["requested_datetime"] == WHEN.isoformat()
        notify.assert_awaited_once()

    async def test_send_takes_the_buttons_away_and_answers_under_the_summary(self):
        upd = _tap("apok:s:tok1")
        await _run(ha.ap_confirm_tap, upd, _context("tok1"))
        q = upd.callback_query
        q.edit_message_reply_markup.assert_awaited_once_with(reply_markup=None)
        q.edit_message_text.assert_not_awaited()  # the summary's words stay
        assert any("submitted" in t.lower() for t in _texts(q.message.reply_text))

    async def test_a_refusal_after_send_is_answered_under_the_summary(self):
        """The limits are re-checked on Send; a refusal must reach the chat
        through the tapped message — a callback update has no .message."""
        recent = ha.now_tz().isoformat()
        earlier = {"id": "A0", "user_chat_id": MEMBER, "official_id": "off2",
                   "official_name": "Second Official", "status": "cancelled",
                   "requested_datetime": WHEN.isoformat(), "last_action_at": recent}
        upd = _tap("apok:s:tok1")
        result, saved, notify = await _run(ha.ap_confirm_tap, upd, _context("tok1"),
                                           existing=[earlier])
        assert result == ha.ConversationHandler.END
        assert saved == []
        notify.assert_not_awaited()
        assert "wait" in _texts(upd.callback_query.message.reply_text)[-1].lower()


class TestCancel:
    async def test_cancel_files_nothing(self):
        upd = _tap("apok:x:tok1")
        result, saved, notify = await _run(ha.ap_confirm_tap, upd, _context("tok1"))
        assert result == ha.ConversationHandler.END
        assert saved == []
        notify.assert_not_awaited()
        assert _texts(upd.callback_query.edit_message_text) == ["Request cancelled."]


class TestAnOlderSummary:
    async def test_its_send_does_not_file_the_newer_request(self):
        upd = _tap("apok:s:OLDTOKEN")
        result, saved, notify = await _run(ha.ap_confirm_tap, upd, _context("tok1"))
        assert result is None  # the current summary is still open
        assert saved == []
        notify.assert_not_awaited()
        assert "out of date" in _texts(upd.callback_query.edit_message_text)[0]

    async def test_its_cancel_does_not_cancel_the_newer_request(self):
        upd = _tap("apok:x:OLDTOKEN")
        result, _, _ = await _run(ha.ap_confirm_tap, upd, _context("tok1"))
        assert result is None

    async def test_an_unknown_verb_files_nothing(self):
        upd = _tap("apok:q:tok1")
        result, saved, _ = await _run(ha.ap_confirm_tap, upd, _context("tok1"))
        assert result is None and saved == []


class TestTyping:
    async def test_a_typed_yes_still_sends(self):
        upd = _typed("yes")
        result, saved, _ = await _run(ha.ap_confirm, upd, _context("tok1"))
        assert result == ha.ConversationHandler.END
        assert [a["status"] for a in saved] == ["pending"]

    async def test_anything_else_typed_no_longer_cancels(self):
        """The bug being fixed: 'yse' or a second go at the purpose used to
        end the request with 'Request cancelled.'"""
        for text in ("yse", "Actually, prayer for my mother", "no"):
            upd = _typed(text)
            result, saved, notify = await _run(ha.ap_confirm, upd, _context("tok1"))
            assert result is None, text
            assert saved == [], text
            reply = _texts(upd.message.reply_text)[0]
            assert "Send request" in reply and "cancelled" not in reply.lower()


class TestTapsAfterTheConversation:
    """Taps the conversation no longer takes reach ap_stale_button."""

    async def _stale(self, data, ctx):
        upd = _tap(data)
        with patch.object(ha, "get_user_prefs", _prefs({})):
            result = await ha.ap_stale_button(upd, ctx)
        return result, upd.callback_query

    async def test_a_second_tap_on_a_settled_summary_only_drops_its_buttons(self):
        result, q = await self._stale("apok:s:tok1", _context("tok1"))
        assert result == ha.ConversationHandler.END
        q.edit_message_reply_markup.assert_awaited_once_with(reply_markup=None)
        q.edit_message_text.assert_not_awaited()

    async def test_after_a_restart_the_summary_says_it_is_out_of_date(self):
        ctx = MagicMock()
        ctx.user_data = {}
        _, q = await self._stale("apok:s:tok1", ctx)
        assert "out of date" in _texts(q.edit_message_text)[0]

    async def test_an_older_summary_says_it_is_out_of_date(self):
        _, q = await self._stale("apok:s:OLDTOKEN", _context("tok1"))
        assert "out of date" in _texts(q.edit_message_text)[0]

    def test_the_stale_handler_takes_both_prefixes_and_nothing_else(self):
        pattern = ha.picker_stale_button_handler().pattern
        for data in ("apok:s:tok1", "apcal:m:2027-02"):
            assert pattern.match(data), data
        for data in ("appt:confirm:A1", "apsel:0", "appick:o:A1:m"):
            assert not pattern.match(data), data


class TestWiring:
    def test_the_confirm_state_takes_taps_before_text(self):
        conv = ha.appointment_conversation()
        handlers = conv.states[ha.AP_CONFIRM]
        assert handlers[0].callback is ha.ap_confirm_tap
        assert handlers[0].pattern.pattern == "^" + re.escape(ha.CB_APOK_PREFIX)
        assert handlers[1].callback is ha.ap_confirm


# ---------------------------------------------------------------------------
# 2. Each reader's own timezone
# ---------------------------------------------------------------------------

def _appt(**over) -> dict:
    a = {"id": "A1", "user_chat_id": MEMBER, "user_username": "member",
         "user_display_name": "A Member", "official_id": "off1",
         "official_name": "First Official", "requested_datetime": WHEN.isoformat(),
         "confirmed_datetime": None, "description": "Prayer",
         "status": "pending", "duration_minutes": 30}
    a.update(over)
    return a


OFF = {"id": "off1", "name": "First Official", "chat_id": OFFICIAL}
RECIPIENTS = [{"chat_id": OFFICIAL, "is_proxy": False, "name": "First Official"},
              {"chat_id": PROXY, "is_proxy": True, "name": "plainadmin"}]


def _sent(send) -> dict[int, str]:
    """chat_id -> text, from a patched send_markdown."""
    return {c.args[1]: c.args[2] for c in send.await_args_list}


async def _with_zones(zones, coro_fn):
    send = AsyncMock()
    with patch.object(ha, "get_user_prefs", _prefs(zones)), \
         patch.object(ha, "send_markdown", send), \
         patch("storage.save_appointments", AsyncMock()), \
         patch("permissions._official_by_id", return_value=OFF), \
         patch("permissions._official_side_recipients", return_value=RECIPIENTS), \
         patch("permissions._acting_identity", return_value=("First Official", False)):
        await coro_fn()
    return send


class TestTheRequestReachesEachRecipientInTheirTime:
    async def _notify(self, zones, photo=False):
        ctx = MagicMock()
        ctx.bot.send_photo = AsyncMock()
        photos = MagicMock()
        photos.photos = [[MagicMock(file_id="PHOTO")]] if photo else []
        ctx.bot.get_user_profile_photos = AsyncMock(return_value=photos)
        send = await _with_zones(
            zones, lambda: ha._notify_official_of_request(ctx, _appt(), MagicMock()))
        if photo:
            return {c.args[0]: c.kwargs["caption"] for c in ctx.bot.send_photo.await_args_list}
        return _sent(send)

    async def test_official_in_church_time_proxy_in_their_own(self):
        got = await self._notify({PROXY: TOKYO})
        assert NY_TEXT in got[OFFICIAL] and TOKYO_TEXT not in got[OFFICIAL]
        assert TOKYO_TEXT in got[PROXY] and NY_TEXT not in got[PROXY]
        assert "proxy" in got[PROXY] and "proxy" not in got[OFFICIAL]

    async def test_the_same_holds_for_a_photo_request(self):
        got = await self._notify({OFFICIAL: TOKYO}, photo=True)
        assert TOKYO_TEXT in got[OFFICIAL]
        assert NY_TEXT in got[PROXY]


class TestSuggestionsAndReschedules:
    async def test_the_officials_suggestion_reaches_the_member_in_their_time(self):
        appt = _appt()
        send = await _with_zones({MEMBER: TOKYO}, lambda: ha._submit_official_counter(
            MagicMock(), appt, [appt], WHEN))
        assert TOKYO_TEXT in _sent(send)[MEMBER]

    async def test_the_members_suggestion_reaches_the_negotiator_in_theirs(self):
        appt = _appt(negotiator_chat_id=PROXY)
        send = await _with_zones({PROXY: TOKYO, MEMBER: NY}, lambda: ha._submit_user_counter(
            MagicMock(), appt, [appt], WHEN))
        assert list(_sent(send)) == [PROXY]
        assert TOKYO_TEXT in _sent(send)[PROXY]

    async def test_an_official_reschedule_reaches_the_member_in_their_time(self):
        appt = _appt(status="confirmed", confirmed_datetime=WHEN.isoformat())
        send = await _with_zones({MEMBER: TOKYO}, lambda: ha._submit_reschedule(
            MagicMock(), appt, [appt], WHEN, "official", OFFICIAL, "anofficial"))
        assert TOKYO_TEXT in _sent(send)[MEMBER]

    async def test_a_member_reschedule_reaches_each_recipient_in_theirs(self):
        appt = _appt(status="confirmed", confirmed_datetime=WHEN.isoformat())
        send = await _with_zones({PROXY: TOKYO}, lambda: ha._submit_reschedule(
            MagicMock(), appt, [appt], WHEN, "user", MEMBER, "member"))
        got = _sent(send)
        assert NY_TEXT in got[OFFICIAL] and TOKYO_TEXT in got[PROXY]


class TestTheProxysConfirmationNote:
    async def test_the_note_is_in_the_proxys_time(self):
        appt = _appt(status="confirmed", confirmed_datetime=WHEN.isoformat(),
                     negotiator_chat_id=PROXY, negotiator_is_proxy=True)
        ctx = MagicMock()
        ctx.bot.send_document = AsyncMock()
        with patch("permissions.OFFICIALS", [OFF]), \
             patch.object(ha, "appointment_to_ics", return_value=b"ICS"):
            send = await _with_zones({PROXY: TOKYO}, lambda: ha._finalize_appointment(
                ctx, appt, [appt]))
        notes = [c.args[2] for c in send.await_args_list if c.args[1] == PROXY]
        assert len(notes) == 1 and TOKYO_TEXT in notes[0]


class TestNoTimezoneSet:
    async def test_church_time_is_the_fallback(self):
        assert NY_TEXT in await _with_zones_when(MEMBER)


async def _with_zones_when(chat_id) -> str:
    with patch.object(ha, "get_user_prefs", _prefs({})):
        return await ha._when_for(chat_id, WHEN)
