"""Festival digests (handlers/digest.py), added 2026-12-14.

Planned against the REAL Hebrew calendar for 2027 (pyluach), so a change to a
festival definition or to the week arithmetic shows up as a changed date here,
not as a digest that silently stops going out.
"""

from __future__ import annotations

import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytz
from telegram.error import TelegramError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import handlers.digest as D  # noqa: E402
from hebrew_calendar import (  # noqa: E402
    CONVOCATION_DEFS,
    convocations_for_hebrew_year,
    merge_sabbath_coincidences,
)
from localization import AVAILABLE_LANGUAGES, t  # noqa: E402
from settings import TZ  # noqa: E402

GROUP = -999000101  # synthetic 999… range; see test_no_secrets_committed
OTHER_GROUP = -999000102


def _local(y, m, d, h=0, mi=0):
    return TZ.localize(datetime(y, m, d, h, mi))


def _sabbaths(start: date, end: date) -> list[dict]:
    out, day = [], start
    while day <= end:
        for wd, label, hour in ((4, "Eve", 18), (5, "Morning", 11)):
            if day.weekday() == wd:
                out.append({
                    "key": f"sabbath_{label.lower()}_{day}", "phase_key": f"sabbath::{label}",
                    "name": f"God's Holy Convocation—Sabbath {label}",
                    "convocation_key": "sabbath", "convocation_name": "Sabbath",
                    "phase": None, "label": label, "type": "convocation",
                    "service_time": _local(day.year, day.month, day.day, hour),
                    "notification_time": _local(day.year, day.month, day.day, hour)
                    - timedelta(minutes=90),
                    "duration_minutes": 90, "announcements": []})
        day += timedelta(days=1)
    return out


def _prayers(start: date, end: date) -> list[dict]:
    return [{"key": f"smp_{d}", "name": "Sunday Morning Prayer", "type": "special",
             "service_time": _local(d.year, d.month, d.day, 6)}
            for d in (start + timedelta(days=i) for i in range((end - start).days + 1))
            if d.weekday() == 6]


def calendar_2027() -> list[dict]:
    """Everything all_upcoming would return across the 2027 festivals."""
    start, end = date(2027, 3, 1), date(2027, 11, 1)
    convs = convocations_for_hebrew_year(5787, TZ) + convocations_for_hebrew_year(5788, TZ)
    convs = [e for e in convs if start <= e["service_time"].date() <= end]
    events = merge_sabbath_coincidences(convs + _sabbaths(start, end)) + _prayers(start, end)
    for e in events:
        e["target_chat_ids"] = [GROUP]
    return sorted(events, key=lambda e: e["service_time"])


@pytest.fixture(scope="module")
def plan():
    return D.plan_digests(calendar_2027())


class TestFestivals:
    def test_every_festival_definition_belongs_to_exactly_one_festival(self):
        """A convocation added to CONVOCATION_DEFS must be placed deliberately."""
        for defn in CONVOCATION_DEFS:
            owners = [f for f, keys in D.FESTIVALS.items() if defn["key"] in keys]
            assert len(owners) == 1, f"{defn['key']} belongs to {owners}"

    def test_the_three_festivals_the_user_named(self):
        assert set(D.FESTIVALS) == {"passover", "shavuot", "high_holy_days"}
        assert {"rosh_hashanah", "yom_kippur", "succoth_opening",
                "succoth_closing"} == D.FESTIVALS["high_holy_days"]

    def test_a_sabbath_or_special_is_no_festival(self):
        assert D.festival_of({"convocation_key": "sabbath"}) is None
        assert D.festival_of({"type": "special", "name": "Sunday Morning Prayer"}) is None

    def test_a_sabbath_combined_with_a_festival_belongs_to_it(self):
        assert D.festival_of(
            {"convocation_keys": ["sabbath", "rosh_hashanah"]}) == "high_holy_days"


class TestThe2027Plan:
    def test_the_whole_schedule(self, plan):
        got = [(d.kind, d.send_at.strftime("%a %Y-%m-%d %H:%M"), d.festivals) for d in plan]
        assert got == [
            ("heads_up", "Wed 2027-03-31 09:00", ["passover"]),
            ("weekly", "Sun 2027-04-18 09:00", ["passover"]),
            ("weekly", "Sun 2027-04-25 09:00", ["passover"]),
            ("heads_up", "Thu 2027-05-20 09:00", ["shavuot"]),
            ("weekly", "Sun 2027-06-06 09:00", ["shavuot"]),
            ("heads_up", "Fri 2027-09-10 09:00", ["high_holy_days"]),
            ("weekly", "Sun 2027-09-26 09:00", ["high_holy_days"]),
            ("weekly", "Sun 2027-10-10 09:00", ["high_holy_days"]),
            ("weekly", "Sun 2027-10-17 09:00", ["high_holy_days"]),
        ]

    def test_a_heads_up_is_three_weeks_before_the_first_service(self, plan):
        for d in plan:
            if d.kind == "heads_up":
                first = d.events[0]["service_time"]
                assert d.send_at.date() == first.date() - timedelta(weeks=3)
                assert d.send_at.hour == 9 and d.send_at.minute == 0
                assert all(D.festival_of(e) == d.festivals[0] for e in d.events)

    def test_the_passover_heads_up_lists_all_four_services(self, plan):
        heads_up = plan[0]
        assert [e["service_time"].strftime("%m-%d %H:%M") for e in heads_up.events] == [
            "04-21 15:00", "04-22 11:00", "04-27 18:00", "04-28 11:00"]

    def test_the_high_holy_days_heads_up_spans_to_succoths_close(self, plan):
        hhd = next(d for d in plan if d.kind == "heads_up" and d.festivals == ["high_holy_days"])
        assert len(hhd.events) == 8
        assert hhd.events[-1]["service_time"].date() == date(2027, 10, 23)

    def test_a_weekly_lists_every_service_in_the_seven_days(self, plan):
        week = next(d for d in plan if d.key == "weekly_2027-04-18")
        names = [e["name"].split("—")[-1] for e in week.events]
        assert names == ["Passover at Even", "Feast of Unleavened Bread Opening Day",
                         "Sabbath Eve", "Sabbath Morning", "Sunday Morning Prayer"]
        assert week.events[-1]["service_time"] < D._at(date(2027, 4, 25))

    def test_a_week_without_festival_services_gets_nothing(self, plan):
        """Rosh Hashanah 2027 is Sat Oct 2; Yom Kippur Eve Sun Oct 10. The week
        between holds only ordinary services."""
        assert "weekly_2027-10-03" not in {d.key for d in plan}

    def test_a_weekly_expires_by_its_first_festival_service(self, plan):
        """Yom Kippur Eve is 6 PM Sunday Oct 10: a 9 PM expiry would list it late."""
        week = next(d for d in plan if d.key == "weekly_2027-10-10")
        assert week.expires_at == _local(2027, 10, 10, 18)

    def test_the_sabbath_rosh_hashanah_service_is_one_line(self, plan):
        week = next(d for d in plan if d.key == "weekly_2027-09-26")
        assert [D.festival_of(e) for e in week.events].count("high_holy_days") == 2
        assert any("Sabbath & Rosh Hashanah" in e["name"] for e in week.events)


class TestWeekBoundaries:
    @staticmethod
    def _fest(y, m, d, h):
        return {"key": f"f{m}{d}{h}", "name": "God's Holy Convocation—Succoth Opening Day",
                "convocation_key": "succoth_opening", "hebrew_year": 1,
                "service_time": _local(y, m, d, h), "target_chat_ids": [GROUP]}

    def test_a_sunday_service_after_nine_starts_its_own_week(self):
        plan = D.plan_digests([self._fest(2027, 10, 17, 11)])  # a Sunday
        assert "weekly_2027-10-17" in {d.key for d in plan}

    def test_a_sunday_service_before_nine_belongs_to_the_week_before(self):
        plan = D.plan_digests([self._fest(2027, 10, 17, 8)])
        keys = {d.key for d in plan}
        assert "weekly_2027-10-10" in keys and "weekly_2027-10-17" not in keys

    def test_groups_come_from_the_festival_services_only(self):
        fest = self._fest(2027, 10, 20, 11)
        sabbath = {"key": "s", "name": "Sabbath Eve", "convocation_key": "sabbath",
                   "service_time": _local(2027, 10, 22, 18),
                   "target_chat_ids": [OTHER_GROUP]}
        week = next(d for d in D.plan_digests([fest, sabbath]) if d.kind == "weekly")
        assert week.group_ids == [GROUP]


class TestRendering:
    def test_the_weekly_stars_festival_services_only(self, plan):
        week = next(d for d in plan if d.key == "weekly_2027-04-18")
        text = D.render_digest(week, TZ, "en", week.send_at)
        lines = text.splitlines()
        assert lines[0] == "🗓 *This week: Passover and the Feast of Unleavened Bread*"
        starred = [line for line in lines if line.startswith("⭐️")]
        bullets = [line for line in lines if line.startswith("• ")]
        assert len(starred) == 2 and len(bullets) == 3
        assert "God's Holy Convocation" not in text
        assert lines[-1] == t("digest_footer", "en")

    def test_the_heads_up_has_no_stars(self, plan):
        text = D.render_digest(plan[0], TZ, "en", plan[0].send_at)
        assert "⭐️" not in text and text.count("\n• ") == 4
        assert text.startswith("🗓 *Coming up in three weeks: Passover")

    def test_services_already_begun_are_left_out(self, plan):
        week = next(d for d in plan if d.key == "weekly_2027-04-18")
        later = _local(2027, 4, 21, 16)  # after Passover at Even
        text = D.render_digest(week, TZ, "en", later)
        assert "Passover at Even" not in text and "Opening Day" in text

    def test_times_are_in_the_readers_zone_and_language(self, plan):
        week = next(d for d in plan if d.key == "weekly_2027-04-18")
        text = D.render_digest(week, pytz.timezone("Africa/Johannesburg"), "fr", week.send_at)
        assert text.startswith("🗓 *Cette semaine : la Pâque")
        assert "21:00" in text  # Passover at Even, 3 PM EDT

    def test_a_name_with_markdown_is_escaped(self):
        ev = {"name": "God's Holy Convocation—Succoth_Opening Day", "service_time":
              _local(2027, 10, 16, 11), "convocation_key": "succoth_opening"}
        line = D._service_line(ev, TZ, "en", star=True)
        assert "Succoth\\_Opening" in line

    @pytest.mark.parametrize("lang", AVAILABLE_LANGUAGES)
    def test_every_string_exists_in_every_language(self, lang):
        for key in ("digest_heads_up_title", "digest_heads_up_intro", "digest_weekly_title",
                    "digest_weekly_intro", "digest_footer", "digest_and",
                    *(f"digest_festival_{f}" for f in D.FESTIVALS)):
            assert t(key, lang) != key, f"{key} missing in {lang}"


class _Store:
    def __init__(self, data=None):
        self.data = data or {}
        self.saves = 0

    async def load(self):
        return {k: dict(v) for k, v in self.data.items()}

    async def save(self, digests):
        self.saves += 1
        self.data = {k: dict(v) for k, v in digests.items()}


def _patches(store, users=()):
    return [patch.object(D.storage, "load_digest_state", store.load),
            patch.object(D.storage, "save_digest_state", store.save),
            patch.object(D.storage, "get_all_users", AsyncMock(return_value=list(users))),
            patch.object(D.activity, "log_notification_sent", lambda *a, **k: None)]


class TestDelivery:
    SUBSCRIBER = {"chat_id": 9990011, "notif_prefs": ["convocations"],
                  "language": "es", "timezone": "Europe/Madrid"}
    OTHER = {"chat_id": 9990012, "notif_prefs": ["special"]}
    NOBODY = {"chat_id": 9990013}

    @staticmethod
    async def _deliver(digest, store, users=(), send=None, now=None):
        sent = []

        async def fake_send(bot, chat_id, text, **kw):
            if send:
                await send(chat_id)
            sent.append((chat_id, text))

        with patch.object(D, "send_markdown", fake_send):
            from contextlib import ExitStack
            with ExitStack() as stack:
                for p in _patches(store, users):
                    stack.enter_context(p)
                n = await D.deliver_digest(MagicMock(), digest, now or digest.send_at)
        return n, sent

    async def test_groups_and_convocation_subscribers_only(self, plan):
        store = _Store()
        n, sent = await self._deliver(plan[0], store,
                                      [self.SUBSCRIBER, self.OTHER, self.NOBODY])
        assert {c for c, _ in sent} == {GROUP, 9990011} and n == 2
        texts = dict(sent)
        assert texts[GROUP].startswith("🗓 *Coming up in three weeks")
        assert texts[9990011].startswith("🗓 *En tres semanas")

    async def test_a_second_run_sends_nothing(self, plan):
        store = _Store()
        await self._deliver(plan[0], store, [self.SUBSCRIBER])
        n, sent = await self._deliver(plan[0], store, [self.SUBSCRIBER])
        assert n == 0 and sent == []

    async def test_a_failed_chat_is_retried_and_the_rest_are_not(self, plan):
        store = _Store()

        async def fail_group(chat_id):
            if chat_id == GROUP:
                raise TelegramError("Bad Gateway")

        n, _ = await self._deliver(plan[0], store, [self.SUBSCRIBER], send=fail_group)
        assert n == 1
        n, sent = await self._deliver(plan[0], store, [self.SUBSCRIBER])
        assert [c for c, _ in sent] == [GROUP]

    async def test_a_chat_that_keeps_failing_is_given_up_on(self, plan):
        store = _Store()

        async def always(chat_id):
            raise TelegramError("Forbidden")

        for _ in range(D.MAX_RUNS):
            await self._deliver(plan[0], store, send=always)
        n, sent = await self._deliver(plan[0], store)
        assert n == 0 and sent == [], "a seventh attempt was made"

    async def test_the_record_carries_its_expiry(self, plan):
        store = _Store()
        await self._deliver(plan[0], store)
        entry = store.data[plan[0].key]
        assert datetime.fromisoformat(entry["expires_at"]) == plan[0].expires_at
        assert entry["delivered"] == [GROUP]

    async def test_a_delivery_recorded_meanwhile_is_not_lost(self, plan):
        """The state is re-read after the sends, not overwritten from a snapshot."""
        store = _Store()

        async def meanwhile(chat_id):
            store.data.setdefault("other_digest", {"delivered": [1], "runs": 1,
                                                   "expires_at": "2099-01-01T00:00:00+00:00"})

        await self._deliver(plan[0], store, send=meanwhile)
        assert "other_digest" in store.data


class TestTheJob:
    @staticmethod
    async def _run(now, store, events):
        delivered = []

        async def fake_deliver(bot, digest, at):
            delivered.append(digest.key)
            return 1

        from contextlib import ExitStack
        with ExitStack() as stack:
            for p in _patches(store):
                stack.enter_context(p)
            stack.enter_context(patch.object(D, "now_tz", lambda: now))
            stack.enter_context(patch.object(D, "all_upcoming", AsyncMock(return_value=events)))
            stack.enter_context(patch.object(D, "deliver_digest", fake_deliver))
            await D.festival_digest_job(MagicMock())
        return delivered

    async def test_due_digests_are_sent(self):
        events = calendar_2027()
        assert await self._run(_local(2027, 3, 31, 9, 5), _Store(), events) == [
            "heads_up_passover_5787"]

    async def test_nothing_before_its_time(self):
        assert await self._run(_local(2027, 3, 31, 8, 55), _Store(), calendar_2027()) == []

    async def test_a_late_start_still_sends_within_the_grace(self):
        assert await self._run(_local(2027, 4, 2, 20), _Store(), calendar_2027()) == [
            "heads_up_passover_5787"]

    async def test_never_days_late(self):
        assert await self._run(_local(2027, 4, 3, 9, 1), _Store(), calendar_2027()) == []

    async def test_a_weekly_on_its_sunday(self):
        assert await self._run(_local(2027, 4, 18, 9, 10), _Store(), calendar_2027()) == [
            "weekly_2027-04-18"]

    async def test_expired_records_are_pruned_and_live_ones_kept(self):
        store = _Store({
            "old": {"delivered": [9990011], "runs": 1,
                    "expires_at": _local(2027, 3, 1).isoformat()},
            "live": {"delivered": [GROUP], "runs": 1,
                     "expires_at": _local(2027, 12, 1).isoformat()},
            "broken": {"delivered": [9990012], "runs": 1},
        })
        await self._run(_local(2027, 3, 10), store, [])
        assert set(store.data) == {"live"}, "member chat ids outlived their digest"


class TestWiring:
    def test_the_job_is_registered(self):
        import bot
        app = MagicMock()
        bot._register_jobs(app)
        calls = [c for c in app.job_queue.run_repeating.call_args_list
                 if c.args and c.args[0] is D.festival_digest_job]
        assert len(calls) == 1
        assert calls[0].kwargs["interval"] == timedelta(minutes=10)
