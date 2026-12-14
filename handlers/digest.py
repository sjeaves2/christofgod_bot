"""Festival digests — a heads-up before each festival, and a weekly list in festival weeks.

Why: an ordinary week is three services that members already get reminders
for, so a weekly digest would repeat them. A festival is different: five or
six services in a week, combined Sabbath-and-festival titles, and nothing in
any 90-minute reminder tells anyone that Passover is three weeks away.

Decisions made with the user on 2026-12-14:

* Three festivals: Passover with the Feast of Unleavened Bread; Shavuot; and
  the High Holy Days (Rosh Hashanah, Yom Kippur, Succoth) — `FESTIVALS`.
* A HEADS-UP three weeks before a festival's first service, at 9:00 AM church
  time, listing every service of that festival.
* A WEEKLY digest at 9:00 AM church time every Sunday whose coming seven days
  hold a festival service, listing EVERY service in those days — festival
  services starred — so the week reads complete.
* Recipients: the festival services' group chats, plus members who turned on
  "Sabbath and other Holy Convocations" in /notifications, each in their own
  language and time zone. No new setting.

How it is sent: `festival_digest_job` runs every 10 minutes and sends any digest
that is due and not yet expired. A digest is due from its send time and
expires `HEADS_UP_GRACE` / `WEEKLY_GRACE` later, so a bot that was down at
9:00 still sends it when it comes back, but never days late. Deliveries are
recorded per chat in data/digest_state.yaml, so a restart or a partial failure
never sends anyone a second copy; a chat that keeps failing is given up after
`MAX_RUNS` attempts. An entry is deleted once its digest expires, so member
chat ids are kept for days, not forever — the same lifetime as reminder state.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from typing import Any

from telegram.error import TelegramError
from telegram.ext import ContextTypes

import storage
from common import format_dt, md, now_tz, send_markdown, user_lang_of, user_notif_prefs, user_tz_of
from events import all_upcoming
from localization import DEFAULT_LANG, t
from settings import TZ, activity

logger = logging.getLogger(__name__)

#: festival id -> the convocation keys (hebrew_calendar.CONVOCATION_DEFS) it covers.
FESTIVALS: dict[str, frozenset[str]] = {
    "passover": frozenset({"passover", "unleavened_bread_opening",
                           "unleavened_bread_closing"}),
    "shavuot": frozenset({"shavuot"}),
    "high_holy_days": frozenset({"rosh_hashanah", "yom_kippur",
                                 "succoth_opening", "succoth_closing"}),
}

SEND_AT = time(9, 0)
HEADS_UP_WEEKS = 3
HEADS_UP_GRACE = timedelta(days=3)
WEEKLY_GRACE = timedelta(hours=12)
#: Attempts per digest before a chat that keeps failing is given up on.
MAX_RUNS = 6
#: Far enough ahead to see a whole festival from its heads-up: three weeks,
#: plus the High Holy Days' 22 days from Rosh Hashanah Eve to Succoth's close.
LOOKAHEAD_DAYS = 60

#: Prefix of every convocation's name; dropped in the list, where it would
#: otherwise open every line.
_NAME_PREFIX = "God's Holy Convocation—"

#: The /notifications category whose subscribers receive digests.
SUBSCRIBER_CATEGORY = "convocations"

_state_lock = asyncio.Lock()


@dataclass
class Digest:
    key: str
    kind: str                       # "heads_up" | "weekly"
    send_at: datetime
    expires_at: datetime
    festivals: list[str]            # festival ids, in order of first service
    events: list[dict[str, Any]]    # what the message lists
    group_ids: list = field(default_factory=list)


def festival_of(event: dict[str, Any]) -> str | None:
    """The festival an event belongs to, or None. A Sabbath that coincides with
    a festival service (one combined event) belongs to that festival."""
    keys = event.get("convocation_keys") or [event.get("convocation_key")]
    for fid, members in FESTIVALS.items():
        if any(k in members for k in keys):
            return fid
    return None


def _at(day: date) -> datetime:
    return TZ.localize(datetime.combine(day, SEND_AT))


def _groups(events: list[dict[str, Any]]) -> list:
    out: list = []
    for ev in events:
        for cid in ev.get("target_chat_ids") or []:
            if cid not in out:
                out.append(cid)
    return out


def _ordered_festivals(events: list[dict[str, Any]]) -> list[str]:
    out: list[str] = []
    for ev in sorted(events, key=lambda e: e["service_time"]):
        fid = festival_of(ev)
        if fid and fid not in out:
            out.append(fid)
    return out


def plan_digests(events: list[dict[str, Any]]) -> list[Digest]:
    """Every heads-up and weekly digest the given events call for.

    Pure: no clock, no storage. `events` is what events.all_upcoming returns.
    """
    events = sorted(events, key=lambda e: e["service_time"])
    digests: list[Digest] = []

    # One festival occurrence = its services within one Hebrew year.
    occurrences: dict[tuple[str, Any], list[dict[str, Any]]] = {}
    for ev in events:
        fid = festival_of(ev)
        if fid:
            occurrences.setdefault((fid, ev.get("hebrew_year")), []).append(ev)

    for (fid, hebrew_year), services in occurrences.items():
        # `events` holds only services still to come, so once a festival is
        # under way its "first" service moves later. That cannot revive the
        # heads-up: the longest gap between two services of one festival is
        # 9 days (Rosh Hashanah to Yom Kippur), and a heads-up expires 18 days
        # before its first service. The key is per Hebrew year all the same.
        first = services[0]["service_time"]
        send = _at(first.astimezone(TZ).date() - timedelta(weeks=HEADS_UP_WEEKS))
        digests.append(Digest(
            key=f"heads_up_{fid}_{hebrew_year}",
            kind="heads_up", send_at=send,
            expires_at=min(send + HEADS_UP_GRACE, first),
            festivals=[fid], events=services, group_ids=_groups(services)))

    # Weekly: each Sunday whose next seven days hold a festival service.
    sundays: set[date] = set()
    for ev in events:
        if festival_of(ev) is None:
            continue
        local = ev["service_time"].astimezone(TZ)
        # The Sunday at or before the service; a Sunday service before 9:00
        # belongs to the previous week's window.
        sunday = local.date() - timedelta(days=(local.weekday() + 1) % 7)
        if local < _at(sunday):
            sunday -= timedelta(days=7)
        sundays.add(sunday)
    for sunday in sorted(sundays):
        start = _at(sunday)
        end = _at(sunday + timedelta(days=7))
        week = [e for e in events if start <= e["service_time"] < end]
        festival_services = [e for e in week if festival_of(e)]
        digests.append(Digest(
            key=f"weekly_{sunday.isoformat()}", kind="weekly",
            send_at=start, expires_at=min(start + WEEKLY_GRACE,
                                          festival_services[0]["service_time"]),
            festivals=_ordered_festivals(festival_services), events=week,
            group_ids=_groups(festival_services)))

    digests.sort(key=lambda d: d.send_at)
    return digests


def _festival_names(festivals: list[str], lang: str) -> str:
    names = [t(f"digest_festival_{fid}", lang) for fid in festivals]
    return t("digest_and", lang).join(names)


def _service_line(event: dict[str, Any], tz, lang: str, star: bool) -> str:
    name = event["name"]
    if name.startswith(_NAME_PREFIX):
        name = name[len(_NAME_PREFIX):]
    mark = "⭐️ " if star else "• "
    return f"{mark}*{md(name)}* — {format_dt(event['service_time'], tz, lang)}"


def render_digest(digest: Digest, tz, lang: str, now: datetime) -> str:
    """The message for one recipient. Services already begun by `now` are left out."""
    upcoming = [e for e in digest.events if e["service_time"] > now]
    names = _festival_names(digest.festivals, lang)
    if digest.kind == "heads_up":
        lines = [t("digest_heads_up_title", lang, festival=names), "",
                 t("digest_heads_up_intro", lang)]
        lines += [_service_line(e, tz, lang, star=False) for e in upcoming]
    else:
        lines = [t("digest_weekly_title", lang, festival=names), "",
                 t("digest_weekly_intro", lang)]
        lines += [_service_line(e, tz, lang, star=festival_of(e) is not None)
                  for e in upcoming]
    lines += ["", t("digest_footer", lang)]
    return "\n".join(lines)


async def _recipients(digest: Digest) -> dict:
    """chat_id -> (tz, lang): the festival's groups, then convocation subscribers."""
    recipients: dict = {cid: (TZ, DEFAULT_LANG) for cid in digest.group_ids}
    for u in await storage.get_all_users():
        if SUBSCRIBER_CATEGORY in user_notif_prefs(u):
            recipients[u["chat_id"]] = (user_tz_of(u), user_lang_of(u))
    return recipients


async def deliver_digest(bot, digest: Digest, now: datetime) -> int:
    """Send `digest` to everyone not yet sent it. Returns how many were sent."""
    async with _state_lock:
        state = await storage.load_digest_state()
        entry = state.get(digest.key) or {"delivered": [], "runs": 0}
        if entry["runs"] >= MAX_RUNS:
            return 0
        delivered = set(entry.get("delivered") or [])

    recipients = await _recipients(digest)
    pending = [c for c in recipients if c not in delivered]
    if not pending:
        return 0

    sent: set = set()
    for chat_id in pending:
        tz, lang = recipients[chat_id]
        try:
            await send_markdown(bot, chat_id, render_digest(digest, tz, lang, now))
            sent.add(chat_id)
        except TelegramError as exc:
            logger.warning("Festival digest %s to %s failed: %s", digest.key, chat_id, exc)

    # Re-read and merge: never write back the snapshot from before the sends.
    async with _state_lock:
        state = await storage.load_digest_state()
        current = state.get(digest.key) or {"delivered": [], "runs": 0}
        current["delivered"] = sorted(set(current.get("delivered") or []) | sent, key=str)
        current["runs"] = int(current.get("runs") or 0) + 1
        current["expires_at"] = digest.expires_at.isoformat()
        state[digest.key] = current
        await storage.save_digest_state(state)

    if sent:
        activity.log_notification_sent(f"Festival digest {digest.key}", len(sent))
    return len(sent)


async def _prune(now: datetime) -> None:
    """Drop entries whose digest has expired: it can never be sent again, and
    its delivered list holds member chat ids."""
    async with _state_lock:
        state = await storage.load_digest_state()
        kept = {}
        for key, entry in state.items():
            try:
                expires = datetime.fromisoformat(entry.get("expires_at") or "")
            except (TypeError, ValueError):
                continue
            if expires > now:
                kept[key] = entry
        if kept != state:
            await storage.save_digest_state(kept)


async def festival_digest_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    now = now_tz()
    events = await all_upcoming(days_ahead=LOOKAHEAD_DAYS)
    for digest in plan_digests(events):
        if digest.send_at <= now < digest.expires_at:
            await deliver_digest(context.bot, digest, now)
    await _prune(now)
