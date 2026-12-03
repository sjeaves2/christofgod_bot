"""Scheduled announcement broadcasts (/addannouncement → 🕒 Schedule).

The user's decisions (2026-12-03), each pinned below:
  - a scheduled announcement stays OUT of /announcements until its time;
  - the time is picked from calendar and time buttons, not typed;
  - the time is CHURCH time, whoever schedules it.

And the properties a push nobody is watching has to have:
  - the schedule lives on the record, so a restart loses nothing;
  - each delivery is saved as it happens, so a resumed send skips anyone
    already reached;
  - /delannouncement cancels it, even part-way through;
  - failures are retried, then reported to the admin who scheduled it;
  - one that expires before it could go out is not sent late.
"""

from __future__ import annotations

import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytz
from telegram.error import TelegramError

sys.path.insert(0, str(Path(__file__).parent.parent))

import handlers.announcements as han
import handlers.broadcast as hb
import telegram.ext as ext

TZ = pytz.timezone("America/New_York")
# A Thursday morning, so "today" still has times left.
NOW = TZ.localize(datetime(2026, 12, 10, 8, 10))
SCHEDULER = 999000001
MEMBER_A, MEMBER_B = 999000002, 999000003
GROUP = -100999000004


def _ann(ann_id="SCHED1", expires="2026-12-20", **extra):
    rec = {"id": ann_id, "title": "Year-end service", "body": "Details *here*.",
           "lang": "en", "created": NOW.isoformat(), "created_by": "plainadmin",
           "expires": expires, "link": ""}
    rec.update(extra)
    return rec


def _push(at=NOW - timedelta(minutes=1), **extra):
    push = {"status": han.PUSH_SCHEDULED, "at": at.isoformat(), "by": SCHEDULER,
            "targets": [
                {"key": "all", "kind": "all", "chat_id": None, "label": "Individual subscribers"},
                {"key": str(GROUP), "kind": "group", "chat_id": GROUP, "label": "Church group"},
            ],
            "media": None, "delivered": [], "attempts": 0}
    push.update(extra)
    return push


class Store:
    """In-memory announcements store with the cache's semantics: get returns
    the live list, save replaces it."""

    def __init__(self, anns):
        self.anns = anns
        self.saves = 0

    async def get(self):
        return self.anns

    async def save(self, anns):
        self.anns = anns
        self.saves += 1

    def rec(self, ann_id="SCHED1"):
        return next(a for a in self.anns if a["id"] == ann_id)


USERS = [{"chat_id": MEMBER_A, "display_name": "First Official", "language": "en"},
         {"chat_id": MEMBER_B, "display_name": "Second Official", "language": "es"}]


def _patches(store, send=None, users=USERS, now=NOW):
    async def _users():
        return users
    return [
        patch("storage.get_announcements", side_effect=store.get),
        patch("storage.save_announcements", side_effect=store.save),
        patch("storage.get_all_users", side_effect=_users),
        patch("handlers.announcements.now_tz", return_value=now),
        patch("handlers.announcements.send_one", send or AsyncMock()),
    ]


class _Ctx:
    def __init__(self, store, **kw):
        self.ps = _patches(store, **kw)

    def __enter__(self):
        return [p.__enter__() for p in self.ps]

    def __exit__(self, *a):
        for p in reversed(self.ps):
            p.__exit__(*a)


# ---------------------------------------------------------------------------
# Visibility: hidden until sent
# ---------------------------------------------------------------------------

class TestHiddenUntilItsTime:
    def test_a_scheduled_announcement_is_not_active_before_its_time(self):
        a = _ann(publish_at=(NOW + timedelta(hours=2)).isoformat())
        assert han._ann_is_active(a, NOW) is False
        assert han.active_announcements([a], NOW) == []

    def test_it_is_active_from_its_time(self):
        at = NOW + timedelta(hours=2)
        a = _ann(publish_at=at.isoformat())
        assert han._ann_is_active(a, at) is True

    def test_an_unscheduled_announcement_is_unaffected(self):
        assert han._ann_is_active(_ann(), NOW) is True

    def test_an_unreadable_publish_at_does_not_hide_it_forever(self):
        assert han._ann_is_active(_ann(publish_at="not a date"), NOW) is True

    def test_expiry_still_applies_after_publishing(self):
        a = _ann(expires="2026-12-09", publish_at=(NOW - timedelta(days=3)).isoformat())
        assert han._ann_is_active(a, NOW) is False


# ---------------------------------------------------------------------------
# What the picker offers
# ---------------------------------------------------------------------------

class TestPickerRules:
    def test_times_are_every_30_minutes_from_6am_to_930pm_church_time(self):
        day = date(2026, 12, 11)
        slots = han._schedule_slots(day, NOW)
        assert slots[0] == TZ.localize(datetime(2026, 12, 11, 6, 0))
        assert slots[-1] == TZ.localize(datetime(2026, 12, 11, 21, 30))
        assert len(slots) == 32
        assert all(s.tzinfo.zone == "America/New_York" for s in slots)

    def test_today_offers_only_times_still_ahead(self):
        slots = han._schedule_slots(NOW.date(), NOW)
        assert slots[0] == TZ.localize(datetime(2026, 12, 10, 8, 30))

    def test_days_run_from_today_through_the_expiry_day(self):
        days = han._schedule_days(_ann(expires="2026-12-12"), NOW)
        assert days == [date(2026, 12, 10), date(2026, 12, 11), date(2026, 12, 12)]

    def test_today_is_dropped_once_its_last_time_has_passed(self):
        late = TZ.localize(datetime(2026, 12, 10, 21, 45))
        days = han._schedule_days(_ann(expires="2026-12-11"), late)
        assert days == [date(2026, 12, 11)]

    def test_no_days_for_an_unreadable_expiry(self):
        assert han._schedule_days(_ann(expires="soon"), NOW) == []


# ---------------------------------------------------------------------------
# The conversation
# ---------------------------------------------------------------------------

def _query_update(data: str, uid: int = SCHEDULER):
    upd = MagicMock()
    upd.effective_user.id = uid
    upd.effective_user.username = "plainadmin"
    upd.effective_user.full_name = "plainadmin"
    q = upd.callback_query
    q.data = data
    q.from_user.id = uid
    q.answer = AsyncMock()
    q.edit_message_text = AsyncMock()
    return upd, q


def _conv_ctx(selected=frozenset({"all", str(GROUP)})):
    ctx = MagicMock()
    ctx.user_data = {
        "an_id": "SCHED1",
        "bc_options": _push()["targets"],
        "bc_selected": set(selected),
    }
    return ctx


@pytest.fixture
def prefs():
    with patch("handlers.announcements.get_user_prefs",
               AsyncMock(return_value=(TZ, "en"))):
        yield


@pytest.fixture
def edits():
    m = AsyncMock()
    with patch("handlers.announcements.edit_markdown", m):
        yield m


class TestScheduleConversation:
    async def test_schedule_needs_a_target_first(self, prefs, edits):
        upd, q = _query_update("bc:sched")
        ctx = _conv_ctx(selected=frozenset())
        assert await han.an_schedule_start(upd, ctx) == hb.BC_SELECT
        q.answer.assert_awaited_once()
        assert q.answer.call_args.kwargs.get("show_alert") is True
        edits.assert_not_awaited()

    async def test_schedule_opens_the_calendar(self, prefs, edits):
        store = Store([_ann()])
        upd, q = _query_update("bc:sched")
        with _Ctx(store):
            assert await han.an_schedule_start(upd, _conv_ctx()) == han.AN_SCHEDULE
        text = edits.call_args.args[1]
        assert "church time" in text and "EST" in text
        markup = edits.call_args.kwargs["reply_markup"]
        days = [b.callback_data for row in markup.inline_keyboard for b in row
                if b.callback_data.startswith("ansch:d:")]
        assert days[0] == "ansch:d:2026-12-10" and days[-1] == "ansch:d:2026-12-20"

    async def test_a_day_shows_its_times(self, prefs, edits):
        store = Store([_ann()])
        upd, q = _query_update("ansch:d:2026-12-11")
        with _Ctx(store):
            assert await han.an_schedule_pick(upd, _conv_ctx()) == han.AN_SCHEDULE
        markup = edits.call_args.kwargs["reply_markup"]
        times = [b.callback_data for row in markup.inline_keyboard for b in row
                 if b.callback_data.startswith("ansch:t:")]
        assert len(times) == 32

    async def test_picking_a_time_stores_the_schedule_on_the_record(self, prefs, edits):
        store = Store([_ann()])
        slot = TZ.localize(datetime(2026, 12, 11, 9, 0))
        upd, q = _query_update(f"ansch:t:{int(slot.timestamp())}")
        ctx = _conv_ctx()
        ctx.user_data["an_media"] = {"kind": "photo", "file_id": "FILE"}
        with _Ctx(store):
            assert await han.an_schedule_pick(upd, ctx) == ext.ConversationHandler.END
        rec = store.rec()
        assert rec["publish_at"] == slot.isoformat()
        push = rec["push"]
        assert push["status"] == han.PUSH_SCHEDULED
        assert push["at"] == slot.isoformat() and push["by"] == SCHEDULER
        assert {t["key"] for t in push["targets"]} == {"all", str(GROUP)}
        assert push["media"] == {"kind": "photo", "file_id": "FILE"}
        assert push["delivered"] == [] and push["attempts"] == 0
        assert "Scheduled" in edits.call_args.args[1]
        # Hidden until then.
        assert han._ann_is_active(rec, NOW) is False

    async def test_a_time_that_has_passed_is_refused(self, prefs, edits):
        store = Store([_ann()])
        past = TZ.localize(datetime(2026, 12, 10, 7, 0))
        upd, q = _query_update(f"ansch:t:{int(past.timestamp())}")
        with _Ctx(store):
            assert await han.an_schedule_pick(upd, _conv_ctx()) == han.AN_SCHEDULE
        assert "push" not in store.rec()
        assert "passed" in edits.call_args.args[1]

    async def test_a_time_after_expiry_is_refused(self, prefs, edits):
        store = Store([_ann(expires="2026-12-11")])
        late = TZ.localize(datetime(2026, 12, 12, 9, 0))
        upd, q = _query_update(f"ansch:t:{int(late.timestamp())}")
        with _Ctx(store):
            assert await han.an_schedule_pick(upd, _conv_ctx()) == han.AN_SCHEDULE
        assert "push" not in store.rec()

    async def test_cancel_leaves_it_saved_and_unscheduled(self, prefs, edits):
        store = Store([_ann()])
        upd, q = _query_update("ansch:x")
        with _Ctx(store):
            assert await han.an_schedule_pick(upd, _conv_ctx()) == ext.ConversationHandler.END
        assert "push" not in store.rec()
        assert "Not scheduled" in q.edit_message_text.call_args.args[0]

    async def test_an_inert_key_keeps_the_state(self, prefs, edits):
        upd, q = _query_update("ansch:n")
        assert await han.an_schedule_pick(upd, _conv_ctx()) is None

    async def test_the_stored_targets_carry_no_member_names(self):
        options = [
            {"key": "all", "kind": "all", "chat_id": None, "label": "Individual subscribers"},
            {"key": "x", "kind": "group", "chat_id": GROUP, "label": "Church group"},
        ]
        stored = han._stored_targets(options, {"all"})
        assert stored == [options[0]]


# ---------------------------------------------------------------------------
# Delivery
# ---------------------------------------------------------------------------

class TestDelivery:
    async def test_due_push_reaches_every_recipient_and_reports(self):
        store = Store([_ann(push=_push())])
        send = AsyncMock()
        bot = MagicMock(send_message=AsyncMock())
        with _Ctx(store, send=send):
            await han.deliver_scheduled_push(bot, "SCHED1", NOW)
        sent_to = {c.args[1]["chat_id"] for c in send.await_args_list}
        assert sent_to == {MEMBER_A, MEMBER_B, GROUP}
        push = store.rec()["push"]
        assert push["status"] == han.PUSH_SENT
        assert push["delivered_count"] == push["recipient_count"] == 3
        bot.send_message.assert_awaited_once()
        assert bot.send_message.call_args.args[0] == SCHEDULER
        assert "all 3" in bot.send_message.call_args.args[1]

    async def test_recipients_are_resolved_when_it_goes_out(self):
        # Registered after scheduling, still reached.
        store = Store([_ann(push=_push())])
        late_joiner = {"chat_id": 999000009, "display_name": "Late", "language": "en"}
        send = AsyncMock()
        with _Ctx(store, send=send, users=USERS + [late_joiner]):
            await han.deliver_scheduled_push(MagicMock(send_message=AsyncMock()),
                                             "SCHED1", NOW)
        assert 999000009 in {c.args[1]["chat_id"] for c in send.await_args_list}

    async def test_no_chat_ids_are_kept_once_it_is_finished(self):
        # /stop promises to remove a member's id (PRIVACY.md).
        for expires, status in (("2026-12-20", han.PUSH_SENT),
                                ("2026-12-09", han.PUSH_MISSED)):
            store = Store([_ann(expires=expires, push=_push())])
            with _Ctx(store):
                await han.deliver_scheduled_push(
                    MagicMock(send_message=AsyncMock()), "SCHED1", NOW)
            push = store.rec()["push"]
            assert push["status"] == status
            assert "recipients" not in push and "delivered" not in push
            assert str(MEMBER_A) not in str(store.anns)

    async def test_a_cancellation_after_the_last_send_is_not_overwritten(self):
        store = Store([_ann(push=_push())])
        sends = 0

        async def send(bot, r, *a):
            nonlocal sends
            sends += 1
            if sends == 3:  # the last recipient
                store.rec()["push"]["status"] = han.PUSH_CANCELLED

        with _Ctx(store, send=AsyncMock(side_effect=send)):
            await han.deliver_scheduled_push(MagicMock(send_message=AsyncMock()),
                                             "SCHED1", NOW)
        assert store.rec()["push"]["status"] == han.PUSH_CANCELLED

    async def test_member_names_are_not_written_to_the_record(self):
        store = Store([_ann(push=_push())])
        in_flight = []

        async def send(bot, r, *a):
            in_flight.append([dict(x) for x in store.rec()["push"]["recipients"]])

        with _Ctx(store, send=AsyncMock(side_effect=send)):
            await han.deliver_scheduled_push(MagicMock(send_message=AsyncMock()),
                                             "SCHED1", NOW)
        for r in in_flight[0]:
            if r["kind"] == "user":
                assert "label" not in r
            else:
                assert r["label"] == "Church group"

    async def test_it_sends_what_a_push_now_would(self):
        store = Store([_ann(push=_push())])
        send = AsyncMock()
        with _Ctx(store, send=send):
            await han.deliver_scheduled_push(MagicMock(send_message=AsyncMock()),
                                             "SCHED1", NOW)
        expected = han._push_payload(store.rec(), None)
        call = send.await_args_list[0]
        assert call.args[2:] == (expected["message"], expected["media"],
                                 expected["markup"], expected["translatable"])
        assert "— posted by plainadmin" in expected["message"]
        assert "*here*" in expected["message"]  # the admin's Markdown, unescaped

    async def test_a_resumed_send_skips_anyone_already_reached(self):
        push = _push(recipients=[{"kind": "user", "chat_id": MEMBER_A, "lang": "en"},
                                 {"kind": "user", "chat_id": MEMBER_B, "lang": "es"}],
                     delivered=[MEMBER_A])
        store = Store([_ann(push=push)])
        send = AsyncMock()
        with _Ctx(store, send=send):
            await han.deliver_scheduled_push(MagicMock(send_message=AsyncMock()),
                                             "SCHED1", NOW)
        assert [c.args[1]["chat_id"] for c in send.await_args_list] == [MEMBER_B]

    async def test_each_delivery_is_saved_as_it_happens(self):
        store = Store([_ann(push=_push())])
        seen = []

        async def send(bot, r, *a):
            seen.append(list(store.rec()["push"].get("delivered") or []))

        with _Ctx(store, send=AsyncMock(side_effect=send)):
            await han.deliver_scheduled_push(MagicMock(send_message=AsyncMock()),
                                             "SCHED1", NOW)
        # Before the second and third sends, the earlier ones are on record.
        assert [len(s) for s in seen] == [0, 1, 2]

    async def test_cancelling_mid_send_stops_it(self):
        store = Store([_ann(push=_push())])
        calls = 0

        async def send(bot, r, *a):
            nonlocal calls
            calls += 1
            store.rec()["push"]["status"] = han.PUSH_CANCELLED

        bot = MagicMock(send_message=AsyncMock())
        with _Ctx(store, send=AsyncMock(side_effect=send)):
            await han.deliver_scheduled_push(bot, "SCHED1", NOW)
        assert calls == 1
        assert store.rec()["push"]["status"] == han.PUSH_CANCELLED
        bot.send_message.assert_not_awaited()

    async def test_failures_are_retried_later_then_reported(self):
        store = Store([_ann(push=_push())])

        async def send(bot, r, *a):
            if r["chat_id"] in (GROUP, MEMBER_B):
                raise TelegramError("blocked")

        bot = MagicMock(send_message=AsyncMock())
        with _Ctx(store, send=AsyncMock(side_effect=send)):
            await han.deliver_scheduled_push(bot, "SCHED1", NOW)
        push = store.rec()["push"]
        assert push["status"] == han.PUSH_SCHEDULED and push["attempts"] == 1
        assert push["retry_at"] == (NOW + han.SCHED_RETRY_DELAY).isoformat()
        assert han._push_is_due(store.rec(), NOW) is False
        assert han._push_is_due(store.rec(), NOW + han.SCHED_RETRY_DELAY) is True
        bot.send_message.assert_not_awaited()

        with _Ctx(store, send=AsyncMock(side_effect=send)):
            for _ in range(han.SCHED_MAX_ATTEMPTS - 1):
                await han.deliver_scheduled_push(bot, "SCHED1", NOW)
        push = store.rec()["push"]
        assert push["status"] == han.PUSH_SENT
        assert push["attempts"] == han.SCHED_MAX_ATTEMPTS
        report = bot.send_message.call_args.args[1]
        assert "1 of 3" in report and "Church group" in report
        assert "1 member(s)" in report
        assert "Second Official" not in report

    async def test_an_expired_push_is_not_sent_late(self):
        store = Store([_ann(expires="2026-12-09", push=_push())])
        send = AsyncMock()
        bot = MagicMock(send_message=AsyncMock())
        with _Ctx(store, send=send):
            await han.deliver_scheduled_push(bot, "SCHED1", NOW)
        send.assert_not_awaited()
        assert store.rec()["push"]["status"] == han.PUSH_MISSED
        assert "expired" in bot.send_message.call_args.args[1]

    async def test_a_push_not_scheduled_is_left_alone(self):
        for status in (han.PUSH_SENT, han.PUSH_CANCELLED, han.PUSH_MISSED):
            store = Store([_ann(push=_push(status=status))])
            send = AsyncMock()
            with _Ctx(store, send=send):
                await han.deliver_scheduled_push(MagicMock(), "SCHED1", NOW)
            send.assert_not_awaited()

    async def test_a_report_the_scheduler_cannot_receive_is_not_fatal(self):
        store = Store([_ann(push=_push())])
        bot = MagicMock(send_message=AsyncMock(side_effect=TelegramError("blocked")))
        with _Ctx(store):
            await han.deliver_scheduled_push(bot, "SCHED1", NOW)
        assert store.rec()["push"]["status"] == han.PUSH_SENT


# ---------------------------------------------------------------------------
# The job
# ---------------------------------------------------------------------------

class TestJob:
    def test_due_only_at_or_after_its_time(self):
        a = _ann(push=_push(at=NOW + timedelta(minutes=1)))
        assert han._push_is_due(a, NOW) is False
        assert han._push_is_due(a, NOW + timedelta(minutes=1)) is True

    def test_never_due_without_a_scheduled_push(self):
        assert han._push_is_due(_ann(), NOW) is False

    async def test_the_job_sends_only_what_is_due(self):
        store = Store([_ann("DUE", push=_push()),
                       _ann("LATER", push=_push(at=NOW + timedelta(hours=1)))])
        ctx = MagicMock()
        with _Ctx(store), patch("handlers.announcements.deliver_scheduled_push",
                                AsyncMock()) as deliver:
            await han.scheduled_announcement_job(ctx)
        assert [c.args[1] for c in deliver.await_args_list] == ["DUE"]

    async def test_one_failing_push_does_not_hold_up_the_rest(self):
        store = Store([_ann("BAD", push=_push()), _ann("GOOD", push=_push())])
        done = []

        async def deliver(bot, ann_id, now):
            if ann_id == "BAD":
                raise RuntimeError("boom")
            done.append(ann_id)

        with _Ctx(store), patch("handlers.announcements.deliver_scheduled_push",
                                AsyncMock(side_effect=deliver)):
            # Re-raised afterwards, so error_handler still reports it.
            with pytest.raises(RuntimeError):
                await han.scheduled_announcement_job(MagicMock())
        assert done == ["GOOD"]


# ---------------------------------------------------------------------------
# /listannouncements and /delannouncement
# ---------------------------------------------------------------------------

class TestAdminViews:
    def test_list_marks_a_scheduled_one_with_its_time(self):
        mark = han._admin_mark(_ann(push=_push(at=NOW + timedelta(hours=1)),
                                    publish_at=(NOW + timedelta(hours=1)).isoformat()), NOW)
        assert mark.startswith("🕒 sends ") and "EST" in mark

    def test_delannouncement_offers_a_scheduled_one(self):
        hidden = _ann("HIDDEN", push=_push(at=NOW + timedelta(hours=1)),
                      publish_at=(NOW + timedelta(hours=1)).isoformat())
        assert [a["id"] for a in han._removable([hidden], NOW)] == ["HIDDEN"]

    def test_delannouncement_does_not_offer_finished_ones(self):
        gone = _ann("GONE", expires="2026-12-01", push=_push(status=han.PUSH_MISSED))
        assert han._removable([gone], NOW) == []

    async def test_removing_a_scheduled_one_cancels_its_push(self):
        rec = _ann(push=_push(at=NOW + timedelta(hours=1)),
                   publish_at=(NOW + timedelta(hours=1)).isoformat())
        store = Store([rec])
        ctx = MagicMock()
        ctx.user_data = {"da_anns": [dict(rec)]}
        upd = MagicMock()
        upd.effective_user.id = SCHEDULER
        upd.effective_user.username = "plainadmin"
        upd.effective_user.full_name = "plainadmin"
        upd.message.text = "1"
        upd.message.reply_text = AsyncMock()
        with _Ctx(store), patch("handlers.announcements.reply_markdown",
                                AsyncMock()) as reply:
            assert await han.da_select(upd, ctx) == ext.ConversationHandler.END
        assert store.rec()["push"]["status"] == han.PUSH_CANCELLED
        assert "nothing was sent" in reply.call_args.args[1]

    async def test_removing_one_part_sent_says_how_far_it_got(self):
        rec = _ann(push=_push(delivered=[MEMBER_A]))
        store = Store([rec])
        ctx = MagicMock()
        ctx.user_data = {"da_anns": [dict(rec)]}
        upd = MagicMock()
        upd.effective_user.id = SCHEDULER
        upd.effective_user.username = "plainadmin"
        upd.effective_user.full_name = "plainadmin"
        upd.message.text = "1"
        with _Ctx(store), patch("handlers.announcements.reply_markdown",
                                AsyncMock()) as reply:
            await han.da_select(upd, ctx)
        assert "reached 1 recipient(s)" in reply.call_args.args[1]


# ---------------------------------------------------------------------------
# Wiring
# ---------------------------------------------------------------------------

class TestWiring:
    def test_schedule_button_is_on_the_target_keyboard(self):
        kb = hb._bc_keyboard([], set())
        data = [b.callback_data for row in kb.inline_keyboard for b in row]
        assert "bc:sched" in data and "bc:send" in data

    def test_the_schedule_tap_is_routed_before_bc_select(self):
        conv = han.add_announcement_conversation()
        first, second = conv.states[hb.BC_SELECT][:2]
        assert first.callback is han.an_schedule_start
        assert first.pattern.match("bc:sched") and not first.pattern.match("bc:send")
        assert second.callback is hb.bc_select

    async def test_bc_select_ignores_the_schedule_tap(self):
        upd, q = _query_update("bc:sched")
        q.answer = AsyncMock()
        ctx = MagicMock()
        ctx.user_data = {"bc_options": [], "bc_selected": set()}
        with patch("handlers.broadcast._answer_cb", AsyncMock()):
            assert await hb.bc_select(upd, ctx) == hb.BC_SELECT
        q.edit_message_text.assert_not_called()

    def test_the_job_runs_every_minute(self):
        import bot as botmod

        app = MagicMock()
        botmod._register_jobs(app)
        calls = [c for c in app.job_queue.run_repeating.call_args_list
                 if c.args and c.args[0] is han.scheduled_announcement_job]
        assert len(calls) == 1, "scheduled_announcement_job is not registered"
        assert calls[0].kwargs["interval"] == timedelta(minutes=1)

    async def test_an_old_picker_tap_says_nothing_was_scheduled(self):
        upd, q = _query_update("ansch:d:2026-12-11")
        with patch("handlers.announcements._answer_cb", AsyncMock()):
            await han.an_schedule_stale(upd, MagicMock())
        assert "nothing was scheduled" in q.edit_message_text.call_args.args[0]

    def test_the_stale_handler_is_registered_after_the_conversation(self):
        from tests.test_board_wiring import _handlers

        names = [getattr(getattr(h, "callback", None), "__name__", None)
                 for _g, h in _handlers()]
        convs = [i for i, (_g, h) in enumerate(_handlers())
                 if isinstance(h, ext.ConversationHandler)
                 and any("addannouncement" in getattr(e, "commands", ())
                         for e in h.entry_points)]
        assert convs and names.index("an_schedule_stale") > convs[0]
