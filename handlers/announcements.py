"""/announcements — congregation announcements.

Users see the active ones; admins create them (with an optional broadcast on
creation, sent now or at a scheduled time), list them, and expire them early.

A SCHEDULED broadcast (added 2026-12-03) is stored on the announcement itself
(`publish_at`, and `push` with its targets and progress) and sent by
scheduled_announcement_job, so it survives a restart. Until its time the
announcement is hidden from /announcements; /delannouncement cancels it.

A reader whose language differs from an announcement's gets a Translate button
— on their DM of the push, and in /announcements in a private chat — whose
link opens Google Translate on THEIR device. The bot makes no request. The
older translate-and-cache path (_announcement_for_lang) is kept as the hook
for a backend, and today always shows the original, since translate() has
none. Expired announcements linger for
ANNOUNCEMENT_PURGE_AFTER_DAYS so admins can still see them, then are deleted.
"""

from __future__ import annotations

import asyncio
import logging
import re
import uuid
from datetime import date, datetime, time, timedelta
from typing import Any

import storage
import translation
from common import (
    _answer_cb,
    _is_affirmative,
    edit_markdown,
    format_dt,
    get_user_prefs,
    is_button_url,
    now_tz,
    reply_markdown,
    validate_markdown,
    with_translate_button,
)
from handlers.appointments import _calendar_keyboard, _time_keyboard
from handlers.notifications import CAPTION_LIMIT
from handlers.broadcast import (
    BC_RETRY,
    BC_SELECT,
    CB_BC_PREFIX,
    _append_sender,
    _bc_expand_recipients,
    _bc_keyboard,
    _broadcast_target_options,
    bc_retry,
    bc_select,
    send_one,
)
from localization import DEFAULT_LANG, t
from permissions import admin_only, user_info
from settings import TZ, activity
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ChatType, ParseMode
from telegram.error import BadRequest, TelegramError
from telegram.ext import (
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from handlers.shared import cancel_conversation
from telegram.helpers import escape_markdown

logger = logging.getLogger(__name__)

# Expired announcements stay in the file (hidden from /announcements) for this
# many days, then the daily maintenance job deletes them.
ANNOUNCEMENT_PURGE_AFTER_DAYS = 30

# A scheduled push, stored on the announcement as `push: {status: ...}`.
PUSH_SCHEDULED = "scheduled"   # waiting for its time, or retrying failures
PUSH_SENT = "sent"             # done (possibly with failures, reported)
PUSH_CANCELLED = "cancelled"   # /delannouncement before or during the send
PUSH_MISSED = "missed"         # expired before it could be sent


def _ann_expiry_dt(ann: dict[str, Any]) -> datetime | None:
    """An announcement expires at the END of its `expires` day, church time."""
    try:
        d = datetime.strptime(str(ann.get("expires", "")), "%Y-%m-%d")
    except (ValueError, TypeError):
        return None
    return TZ.localize(d.replace(hour=23, minute=59, second=59))


def _ann_publish_dt(ann: dict[str, Any]) -> datetime | None:
    """When a scheduled announcement goes public; None if it never waited."""
    raw = ann.get("publish_at")
    if not raw:
        return None
    try:
        dt = datetime.fromisoformat(str(raw))
    except ValueError:
        return None
    return dt if dt.tzinfo else TZ.localize(dt)


def _ann_is_published(ann: dict[str, Any], now: datetime | None = None) -> bool:
    """False only for a SCHEDULED announcement whose time has not come.

    The user chose (2026-12-03) that a scheduled announcement stays out of
    /announcements until it is pushed, so members never read it before it
    arrives. An unparseable publish_at counts as published: hiding a record
    forever because of a typo in a hand-edited file is the worse failure.
    """
    at = _ann_publish_dt(ann)
    return at is None or (now or now_tz()) >= at


def _ann_is_active(ann: dict[str, Any], now: datetime | None = None) -> bool:
    now = now or now_tz()
    exp = _ann_expiry_dt(ann)
    return exp is not None and now <= exp and _ann_is_published(ann, now)


def _ann_is_scheduled(ann: dict[str, Any]) -> bool:
    """A push is still waiting to go out (or to finish going out)."""
    return (ann.get("push") or {}).get("status") == PUSH_SCHEDULED


def active_announcements(anns: list[dict[str, Any]],
                         now: datetime | None = None) -> list[dict[str, Any]]:
    """Active announcements, newest first."""
    now = now or now_tz()
    live = [a for a in anns if _ann_is_active(a, now)]
    return sorted(live, key=lambda a: str(a.get("created", "")), reverse=True)


async def purge_old_announcements() -> int:
    """Delete announcements expired more than the retention window ago.

    Records with unparseable expiry dates are kept (never silently discarded).
    """
    cutoff = now_tz() - timedelta(days=ANNOUNCEMENT_PURGE_AFTER_DAYS)
    anns = await storage.get_announcements()
    keep = []
    for a in anns:
        exp = _ann_expiry_dt(a)
        if exp is None or exp >= cutoff:
            keep.append(a)
    purged = len(anns) - len(keep)
    if purged:
        await storage.save_announcements(keep)
        logger.info("Purged %d announcement(s) expired more than %d days ago.",
                    purged, ANNOUNCEMENT_PURGE_AFTER_DAYS)
    return purged



ANN_TITLE_MAX = 64
ANN_BODY_MAX = 1024

# Conversation states. Offset past the BC_* constants (0-2) because the
# add-announcement conversation re-enters the broadcast target-selection
# states after saving.
AN_TITLE, AN_BODY, AN_MEDIA, AN_LINK, AN_EXPIRES, AN_CONFIRM, AN_SCHEDULE = range(3, 10)
DA_SELECT = 8


def announcement_markup(ann: dict[str, Any], lang: str) -> InlineKeyboardMarkup | None:
    """A tappable button for an announcement's link, or None if it has none.

    The url was validated when the admin entered it (an_link), so this is
    belt-and-braces: an older record predates the field, and a hand-edited
    announcements.yaml could hold anything. Telegram rejects the whole message
    over a bad button url, so never build one from an unchecked value.
    """
    url = is_button_url(ann.get("link"))
    if not url:
        return None
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton(t("ann_link_button", lang), url=url)]])


def translatable_text(ann: dict[str, Any]) -> str:
    """What a reader's Translate button hands the translator: title and body.

    Not the rendered message: the 📢, the sender line and the link would only
    be noise to a translator, and the link is better left untranslated. The
    admin's * and _ go through as typed; a translator shows them literally,
    which is legible, where escaping them would add backslashes.
    """
    title = str(ann.get("title", "")).strip()
    body = str(ann.get("body", "")).strip()
    return "\n\n".join(part for part in (title, body) if part)


# A Translate button in /announcements names its announcement, since one
# message holds several. Long titles are clipped to keep the button readable.
TRANSLATE_LABEL_TITLE_MAX = 40


def _clip(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def _render_announcement(ann: dict[str, Any], escape: bool = True,
                        show_link: bool = True) -> str:
    """'📢 title + body' block, with the link as text unless a button carries it.

    show_link=False is for the push, where announcement_markup() puts the link
    on a tappable button. /announcements renders several announcements into ONE
    message, so it keeps the links as text: a column of buttons there would be
    noise, and a button Telegram refused would cost the whole list.

    escape=False passes the admin's own Markdown straight through, so *bold* and
    _italic_ work as typed. That is only safe for text the admin wrote and we
    validated at entry (see an_body): Telegram rejects an entire message over one
    unbalanced marker.

    escape=True is used for MACHINE-TRANSLATED copies. A translator treats * and
    _ as ordinary punctuation and may move, drop or duplicate them — and in an
    agglutinative language like isiZulu an emphasised English phrase often maps
    onto a single prefixed word, so the span has nowhere sensible to land.
    Escaping means a translated announcement arrives correct but unemphasised,
    which beats arriving broken or not at all.
    """
    title = str(ann.get("title", ""))
    body = str(ann.get("body", ""))
    if escape:
        title = escape_markdown(title, version=1)
        body = escape_markdown(body, version=1)
    out = f"📢 *{title}*\n\n{body}"
    link = str(ann.get("link") or "").strip()
    if link and show_link:
        # Always escaped, whatever `escape` says: a url is never the admin's
        # formatting, and one underscore in it would reject the whole message.
        out += f"\n\n🔗 {escape_markdown(link, version=1)}"
    return out




async def _announcement_for_lang(ann: dict[str, Any], lang: str) -> dict[str, Any]:
    """The announcement with title/body in *lang*, machine-translating and
    caching on first request.

    Returns the record itself when no translation is needed (same language, or
    a legacy record without a source lang), and falls back to the original text
    whenever translation fails — announcements must never break because the
    translator did.
    """
    src = ann.get("lang")
    if not src or src == lang:
        return ann
    cached = (ann.get("translations") or {}).get(lang)
    if cached:
        return {**ann, "title": cached.get("title") or ann.get("title"),
                "body": cached.get("body") or ann.get("body")}

    # to_thread rather than get_event_loop().run_in_executor(): translate() is a
    # blocking network call, and this says so in one line without a loop handle.
    # get_event_loop() is also the loose idiom — it works inside a coroutine but
    # is deprecated where no loop is running.
    title = await asyncio.to_thread(
        translation.translate, str(ann.get("title", "")), src, lang)
    body = await asyncio.to_thread(
        translation.translate, str(ann.get("body", "")), src, lang)
    if title is None and body is None:
        return ann  # translator unavailable — show the original

    entry = {"title": title or ann.get("title"), "body": body or ann.get("body")}
    # Persist the translation on the stored record so it's done once per language.
    anns = await storage.get_announcements()
    for a in anns:
        if a.get("id") == ann.get("id"):
            a.setdefault("translations", {})[lang] = entry
            await storage.save_announcements(anns)
            break
    return {**ann, **entry}


async def cmd_announcements(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    uid, uname, dname = user_info(update)
    activity.log_command("announcements", uid, uname, dname)
    _, lang = await get_user_prefs(uid)
    live = active_announcements(await storage.get_announcements())
    if not live:
        await update.message.reply_text(t("ann_none", lang))
        return
    def _build(force_escape: bool) -> str:
        parts = [t("ann_header", lang)]
        for a, localized in rendered:
            # Show the admin's own formatting only in the language they wrote in.
            # A machine-translated copy has been through a translator that treats
            # * and _ as punctuation, so its markers can no longer be trusted.
            translated = bool(a.get("lang")) and a.get("lang") != lang
            parts.append(
                _render_announcement(localized, escape=force_escape or translated) + "\n"
                + t("ann_until", lang, date=a.get("expires", "?"))
            )
        return "\n\n".join(parts)

    rendered = [(a, await _announcement_for_lang(a, lang)) for a in live]
    markup = _translate_markup(rendered, lang, update)
    # NB: raw on purpose. This has a BETTER fallback than plain text — it
    # re-renders with everything escaped, so the list keeps its structure. A
    # generic plain-text retry would swallow the BadRequest and lose that.
    try:
        await update.message.reply_text(_build(False), parse_mode=ParseMode.MARKDOWN,
                                        reply_markup=markup)
    except BadRequest:
        # One announcement's markup is unparseable — most likely a record created
        # before formatting was supported, whose literal asterisks were stored
        # escaped-on-render and are now taken as markup. Escaping everything
        # loses emphasis but is far better than showing nobody anything.
        logger.warning("Announcement Markdown failed to render; retrying escaped.")
        await reply_markdown(update.message, _build(True), reply_markup=markup)


def _translate_markup(rendered: list[tuple[dict[str, Any], dict[str, Any]]],
                      lang: str, update: Update) -> InlineKeyboardMarkup | None:
    """One Translate button per announcement still in another language.

    Private chats only: in a group the reply is read by everyone, and the
    caller's language would decide the buttons for the rest.

    "Still": _announcement_for_lang returns the record ITSELF when it did not
    translate. If a backend is ever added and it does translate, the reader
    already has their language and needs no button — so identity, not the
    source language, is what decides.
    """
    chat = update.effective_chat
    if chat is None or chat.type != ChatType.PRIVATE:
        return None
    markup = None
    for ann, localized in rendered:
        if localized is not ann:
            continue
        label = t("translate_button_titled", lang,
                  title=_clip(str(ann.get("title", "")), TRANSLATE_LABEL_TITLE_MAX))
        markup = with_translate_button(markup, translatable_text(ann),
                                       ann.get("lang"), lang, label=label)
    return markup


@admin_only
async def cmd_addannouncement(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    uid, uname, dname = user_info(update)
    activity.log_command("addannouncement", uid, uname, dname)
    context.user_data.clear()
    await reply_markdown(update.message,
        f"📢 *Add Announcement*\n\nTitle (max {ANN_TITLE_MAX} characters):")
    return AN_TITLE


async def an_title(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    title = update.message.text.strip()
    if not title or len(title) > ANN_TITLE_MAX:
        await update.message.reply_text(
            f"Please send a title of 1–{ANN_TITLE_MAX} characters:")
        return AN_TITLE
    context.user_data["an_title"] = title
    await update.message.reply_text(f"Body (max {ANN_BODY_MAX} characters):")
    return AN_BODY


async def an_body(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    body = update.message.text.strip()
    if not body or len(body) > ANN_BODY_MAX:
        await update.message.reply_text(
            f"Please send a body of 1–{ANN_BODY_MAX} characters:")
        return AN_BODY
    # Validate the admin's Markdown now, by rendering it back to them, rather
    # than at send time. One unbalanced * or _ makes Telegram reject the whole
    # message, and finding that out mid-broadcast is far worse than here.
    # NB: this send must stay raw. A plain-text fallback here would swallow the
    # BadRequest that IS the validation, and every body would be accepted.
    if not await validate_markdown(
            update.message,
            _render_announcement({"title": context.user_data["an_title"], "body": body},
                                 escape=False)):
        return AN_BODY

    context.user_data["an_body"] = body
    await update.message.reply_text(
        "Attach a photo or document now, or send /skip for a text-only announcement:")
    return AN_MEDIA


_EXPIRES_PROMPT = ("Expiration date (YYYY-MM-DD) — the announcement "
                   "shows through the end of that day:")


_LINK_PROMPT = ("Send a link for this announcement and members get a tappable "
                "button, or /skip for none:")


async def an_link(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Optional link, shown to members as a button rather than a raw URL.

    Validated here rather than at send time: Telegram rejects the ENTIRE
    message if a button's url is unacceptable, so a bad one would silently cost
    the whole announcement. Better to say so now, while the admin is still here
    and can paste a different one.
    """
    text = (update.message.text or "").strip()
    url = is_button_url(text)
    if not url:
        await update.message.reply_text(
            "That does not look like a link Telegram will accept — it needs to "
            "start with http:// or https:// and contain no spaces.\n\n"
            "Send the link again, or /skip for none:")
        return AN_LINK
    context.user_data["an_link"] = url
    await update.message.reply_text(_EXPIRES_PROMPT)
    return AN_EXPIRES


async def an_skip_link(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["an_link"] = ""
    await update.message.reply_text(_EXPIRES_PROMPT)
    return AN_EXPIRES


async def an_media(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Optional photo/document for the announcement push.

    Telegram sends media *with* a caption rather than as a separate message, so
    the whole announcement has to fit CAPTION_LIMIT. Rather than silently
    truncating the body, say so and let the admin shorten it or skip the media.
    """
    msg = update.message
    if msg.photo:
        kind, file_id = "photo", msg.photo[-1].file_id
    elif msg.document:
        kind, file_id = "document", msg.document.file_id
    else:
        await msg.reply_text("Please send a photo or document, or /skip:")
        return AN_MEDIA

    rendered = _render_announcement(
        {"title": context.user_data["an_title"], "body": context.user_data["an_body"]},
        escape=False)
    if len(rendered) > CAPTION_LIMIT:
        await msg.reply_text(
            f"⚠️ With an attachment the whole announcement becomes the caption, "
            f"and Telegram caps that at {CAPTION_LIMIT} characters "
            f"(yours is {len(rendered)}).\n\n"
            "Send /skip to post it as text without the attachment, or /cancel and "
            "start again with a shorter body:"
        )
        return AN_MEDIA

    context.user_data["an_media"] = {"kind": kind, "file_id": file_id}
    await msg.reply_text(_LINK_PROMPT)
    return AN_LINK


async def an_skip_media(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """/skip — post the announcement as text only."""
    context.user_data.pop("an_media", None)
    await update.message.reply_text(_LINK_PROMPT)
    return AN_LINK


async def an_expires(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = update.message.text.strip()
    try:
        d = datetime.strptime(text, "%Y-%m-%d")
    except ValueError:
        await update.message.reply_text("Please use YYYY-MM-DD format:")
        return AN_EXPIRES
    if TZ.localize(d.replace(hour=23, minute=59, second=59)) < now_tz():
        await update.message.reply_text(
            "That date is in the past. Please enter today or a future date (YYYY-MM-DD):")
        return AN_EXPIRES
    context.user_data["an_expires"] = text
    preview = _render_announcement(
        {"title": context.user_data["an_title"], "body": context.user_data["an_body"]},
        escape=False)
    await reply_markdown(update.message,
        f"{preview}\n\n_Expires: {text} (end of day)_\n\nSave this announcement? (yes/no)")
    return AN_CONFIRM


async def an_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    uid, uname, dname = user_info(update)
    _, lang = await get_user_prefs(uid)
    if not _is_affirmative(update.message.text):
        await update.message.reply_text("Announcement discarded.")
        return ConversationHandler.END

    ann = {
        "id": uuid.uuid4().hex[:8].upper(),
        "title": context.user_data["an_title"],
        "body": context.user_data["an_body"],
        "lang": lang,  # source language; viewers in other languages get a
                       # cached machine translation (see _announcement_for_lang)
        "created": now_tz().isoformat(),
        "created_by": dname,
        "expires": context.user_data["an_expires"],
        "link": context.user_data.get("an_link", ""),
    }
    anns = await storage.get_announcements()
    anns.append(ann)
    await storage.save_announcements(anns)
    activity.log_command("addannouncement", uid, uname, dname,
                         details=f"Created announcement {ann['id']}")

    # Hand off to the broadcast target-selection flow so the new announcement
    # can be pushed out now or at a scheduled time (Cancel skips the push; it
    # is already saved).
    payload = _push_payload(ann, context.user_data.get("an_media"))
    if payload["media"]:
        context.user_data["bc_media"] = payload["media"]
        context.user_data.pop("bc_message", None)
    else:
        context.user_data["bc_message"] = payload["message"]
        context.user_data.pop("bc_media", None)
    context.user_data["bc_markup"] = payload["markup"]
    # Always SET here, never left over from a previous push.
    context.user_data["bc_translate"] = payload["translatable"]
    context.user_data["an_id"] = ann["id"]
    options = await _broadcast_target_options(context.bot, lang)
    context.user_data["bc_options"] = options
    context.user_data["bc_selected"] = set()
    await reply_markdown(update.message, f"✅ Announcement saved (ID: `{ann['id']}`).\n\n"
        "Now choose where to broadcast it, then tap *Send now* or *Schedule* "
        "(or *Cancel* to skip broadcasting — it will still appear in /announcements):",
        reply_markup=_bc_keyboard(options, set()))
    return BC_SELECT


def _push_payload(ann: dict[str, Any], media: dict | None) -> dict[str, Any]:
    """What a push of *ann* sends: the same for a push now and a scheduled one.

    Returns {"message", "media", "markup", "translatable"}, the arguments
    handlers/broadcast.send_one takes. *media* is the stored {"kind",
    "file_id"} or None.

    The body keeps the admin's Markdown; escape=False so *bold* reaches the
    congregation as typed (it was validated in an_body). The sender line names
    the announcement's author, `created_by`.
    """
    lang = ann.get("lang") or DEFAULT_LANG
    # The link rides as a button on the pushed message. Group recipients are
    # rendered in the church default language, so one markup serves them all.
    markup = announcement_markup(ann, lang)
    rendered = _append_sender(
        _render_announcement(ann, escape=False, show_link=markup is None),
        str(ann.get("created_by") or ""))
    push_media = None
    if media:
        # Media carries the text as its caption — Telegram has no "photo plus
        # separate message" primitive in a single send.
        caption = rendered if len(rendered) <= CAPTION_LIMIT else None
        push_media = {"kind": media["kind"], "file_id": media["file_id"],
                      "caption": caption}
    return {
        "message": "" if push_media else rendered,
        "media": push_media,
        "markup": markup,
        # Members whose language differs get a Translate button on their DM
        # (groups never do — see broadcast.send_one).
        "translatable": {"lang": lang, "text": translatable_text(ann)},
    }


# ---------------------------------------------------------------------------
# Scheduling a push
# ---------------------------------------------------------------------------
#
# 🕒 Schedule on the target screen opens a day/time picker — the appointment
# calendar's own keyboards, with the announcement's rules: any day from today
# to the expiration date, every 30 minutes from SCHEDULE_FIRST to
# SCHEDULE_LAST, always CHURCH time (the user's choice, 2026-12-03: one
# reference for every admin, as for service times and expiration dates).
#
# The schedule is stored ON the announcement (`push`, `publish_at`), never in
# the job queue alone, so it survives a restart: scheduled_announcement_job
# looks for due pushes every minute, the way notification_catchup_job does for
# event reminders.

CB_ANSCHED_PREFIX = "ansch:"
SCHEDULE_FIRST = time(6, 0)
SCHEDULE_LAST = time(21, 30)
SCHEDULE_STEP_MIN = 30
# How many times the job tries a recipient that failed, and how long apart.
SCHED_MAX_ATTEMPTS = 3
SCHED_RETRY_DELAY = timedelta(minutes=5)


def _schedule_slots(day: date, now: datetime) -> list[datetime]:
    """The schedulable times of *day*, church time, later than *now*."""
    out = []
    t_ = datetime.combine(day, SCHEDULE_FIRST)
    last = datetime.combine(day, SCHEDULE_LAST)
    while t_ <= last:
        slot = TZ.localize(t_)
        if slot > now:
            out.append(slot)
        t_ += timedelta(minutes=SCHEDULE_STEP_MIN)
    return out


def _schedule_days(ann: dict[str, Any], now: datetime) -> list[date]:
    """Days with at least one schedulable time: today through the expiry day."""
    exp = _ann_expiry_dt(ann)
    if exp is None:
        return []
    days, d = [], now.date()
    while d <= exp.date():
        if _schedule_slots(d, now):
            days.append(d)
        d += timedelta(days=1)
    return days


async def _find_ann(ann_id: str | None) -> dict[str, Any] | None:
    for a in await storage.get_announcements():
        if a.get("id") == ann_id:
            return a
    return None


async def _show_schedule_calendar(query, ann: dict[str, Any], month: tuple[int, int],
                                  lang: str, notice: str = "") -> None:
    now = now_tz()
    days = _schedule_days(ann, now)
    if not days:
        await query.edit_message_text(
            "There is no time left to schedule before this announcement expires. "
            "Nothing was sent; it still shows in /announcements.")
        return
    first = (days[0].year, days[0].month)
    last = (days[-1].year, days[-1].month)
    month = min(max(month, first), last)
    text = ((notice + "\n\n") if notice else "") + (
        "🕒 *Schedule the broadcast*\n\nPick the day it should go out "
        f"(church time, {now.strftime('%Z')}). It stays out of /announcements "
        "until then:")
    await edit_markdown(query, text, reply_markup=_calendar_keyboard(
        *month, set(days), lang, first, last, prefix=CB_ANSCHED_PREFIX))


async def an_schedule_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """🕒 Schedule on the target screen: open the picker for the chosen targets."""
    query = update.callback_query
    if not context.user_data.get("bc_selected"):
        await query.answer("Select at least one target first.", show_alert=True)
        return BC_SELECT
    await _answer_cb(query)
    ann = await _find_ann(context.user_data.get("an_id"))
    if ann is None:
        await query.edit_message_text("That announcement is no longer on record.")
        return ConversationHandler.END
    _, lang = await get_user_prefs(query.from_user.id)
    today = now_tz().date()
    await _show_schedule_calendar(query, ann, (today.year, today.month), lang)
    return AN_SCHEDULE


async def an_schedule_pick(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int | None:
    """Every tap on the schedule picker: n(oop), x, m(onth), d(ay), t(ime)."""
    query = update.callback_query
    await _answer_cb(query)
    _, lang = await get_user_prefs(query.from_user.id)
    verb, _, arg = query.data[len(CB_ANSCHED_PREFIX):].partition(":")
    if verb == "n":
        return None
    ann = await _find_ann(context.user_data.get("an_id"))
    if verb == "x" or ann is None:
        await query.edit_message_text(
            "Not scheduled. The announcement is saved and shows in "
            "/announcements; nothing was sent.")
        return ConversationHandler.END

    now = now_tz()
    if verb == "m":
        try:
            year, month = (int(x) for x in arg.split("-"))
        except ValueError:
            year, month = now.year, now.month
        await _show_schedule_calendar(query, ann, (year, month), lang)
        return AN_SCHEDULE

    if verb == "d":
        try:
            day = date.fromisoformat(arg)
        except ValueError:
            day = now.date()
        free = _schedule_slots(day, now) if day in _schedule_days(ann, now) else []
        if not free:
            await _show_schedule_calendar(query, ann, (day.year, day.month), lang,
                                          notice="That day has no times left.")
            return AN_SCHEDULE
        await _show_schedule_times(query, day, free, lang)
        return AN_SCHEDULE

    if verb == "t" and arg.isdigit():
        slot = datetime.fromtimestamp(int(arg), TZ)
        if slot not in _schedule_slots(slot.date(), now) or \
                slot.date() not in _schedule_days(ann, now):
            await _show_schedule_calendar(query, ann, (slot.year, slot.month), lang,
                                          notice="That time has passed. Pick another.")
            return AN_SCHEDULE
        return await _save_schedule(update, context, ann, slot)

    logger.warning("Unrecognised schedule picker callback %r", query.data)
    await _show_schedule_calendar(query, ann, (now.year, now.month), lang)
    return AN_SCHEDULE


async def _show_schedule_times(query, day: date, free: list[datetime], lang: str) -> None:
    await edit_markdown(
        query,
        f"🕒 *Schedule the broadcast*\n\n{day.strftime('%A, %B')} {day.day} — "
        f"pick the time (church time, {free[0].strftime('%Z')}):",
        reply_markup=_time_keyboard(free, TZ, lang, prefix=CB_ANSCHED_PREFIX))


def _stored_targets(options: list[dict], selected: set[str]) -> list[dict]:
    """The chosen target options, as stored on the announcement.

    Options, not recipients: "Individual subscribers" is expanded when the
    push goes out, so members who register in the meantime receive it too.
    Group labels are the groups' own titles; no member's name is stored.
    """
    return [{"key": o["key"], "kind": o["kind"], "chat_id": o["chat_id"],
             "label": o["label"]}
            for o in options if o["key"] in selected]


async def _save_schedule(update: Update, context, ann: dict[str, Any],
                         slot: datetime) -> int:
    query = update.callback_query
    uid, uname, dname = user_info(update)
    targets = _stored_targets(context.user_data.get("bc_options", []),
                              context.user_data.get("bc_selected", set()))
    media = context.user_data.get("an_media")
    anns = await storage.get_announcements()
    for a in anns:
        if a.get("id") == ann["id"]:
            a["publish_at"] = slot.isoformat()
            a["push"] = {
                "status": PUSH_SCHEDULED,
                "at": slot.isoformat(),
                "by": uid,
                "targets": targets,
                "media": ({"kind": media["kind"], "file_id": media["file_id"]}
                          if media else None),
                "delivered": [],
                "attempts": 0,
            }
            break
    else:
        await query.edit_message_text("That announcement is no longer on record.")
        return ConversationHandler.END
    await storage.save_announcements(anns)
    activity.log_command("addannouncement", uid, uname, dname,
                         details=f"Scheduled announcement {ann['id']} for {slot.isoformat()}")
    where = ", ".join(escape_markdown(str(tg["label"]), version=1) for tg in targets)
    await edit_markdown(
        query,
        f"🕒 *Scheduled* for {format_dt(slot, TZ)}\nTo: {where}\n\n"
        "It stays out of /announcements until then, and I'll message you when "
        "it has gone out. To cancel it, use /delannouncement.")
    return ConversationHandler.END


async def an_schedule_stale(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """A schedule-picker tap the conversation did not take (after a restart,
    or from an older picker). MUST be registered after the conversation."""
    query = update.callback_query
    await _answer_cb(query)
    await query.edit_message_text(
        "These buttons have expired, so nothing was scheduled. The announcement "
        "itself is saved and shows in /announcements. To schedule a broadcast, "
        "remove it with /delannouncement and create it again with /addannouncement.")


def schedule_stale_button_handler() -> CallbackQueryHandler:
    """Registered in bot.py AFTER add_announcement_conversation(), never before:
    with allow_reentry=True, a handler ahead of it would swallow live taps."""
    return CallbackQueryHandler(an_schedule_stale,
                                pattern=f"^{re.escape(CB_ANSCHED_PREFIX)}")


# ---------------------------------------------------------------------------
# Sending a scheduled push
# ---------------------------------------------------------------------------

async def _update_push(ann_id: str, mutate) -> dict[str, Any] | None:
    """Re-read the store, apply *mutate(ann)* to the record, save. Returns it.

    Always a fresh read: /delannouncement can cancel a push while it is being
    sent, and a stale copy saved over it would undo the cancellation.
    """
    anns = await storage.get_announcements()
    for a in anns:
        if a.get("id") == ann_id:
            mutate(a)
            await storage.save_announcements(anns)
            return a
    return None


def _close_push(push: dict, status: str, **extra) -> None:
    """Give *push* its final status, keeping counts but no chat ids.

    While a push is going out its record lists every recipient's chat id, so
    a restart can resume it. Once it is finished nothing needs them, and
    PRIVACY.md promises that /stop removes a member's id — so they go, and
    only the numbers stay for /listannouncements and the record.
    """
    push["recipient_count"] = len(push.get("recipients") or [])
    push["delivered_count"] = len(push.get("delivered") or [])
    push.pop("recipients", None)
    push.pop("delivered", None)
    push.pop("retry_at", None)
    push["status"] = status
    push.update(extra)


async def _notify_scheduler(bot, push: dict, text: str) -> None:
    by = push.get("by")
    if not by:
        return
    try:
        await bot.send_message(by, text)
    except TelegramError as exc:
        logger.warning("Could not tell the scheduler about a push: %s", exc)


async def deliver_scheduled_push(bot, ann_id: str, now: datetime | None = None) -> None:
    """Send one due scheduled push to every recipient not yet delivered.

    Each delivery is saved as it happens, so a restart mid-send resumes where
    it stopped instead of sending twice. (A crash between a send and its save
    can still repeat that one message; nothing narrower is possible without
    Telegram telling us what arrived.) Failures are retried SCHED_MAX_ATTEMPTS
    times, SCHED_RETRY_DELAY apart, and then reported to the admin who
    scheduled it, who is not at the keyboard to tap Retry.
    """
    now = now or now_tz()
    ann = await _find_ann(ann_id)
    if ann is None or not _ann_is_scheduled(ann):
        return
    push = ann["push"]
    title = str(ann.get("title", ""))

    exp = _ann_expiry_dt(ann)
    if exp is None or now > exp:
        await _update_push(ann_id, lambda a: _close_push(a["push"], PUSH_MISSED))
        logger.warning("Scheduled announcement %s expired before it was sent.", ann_id)
        await _notify_scheduler(bot, push,
            f"⚠️ The announcement \"{title}\" (ID: {ann_id}) expired before its "
            "scheduled broadcast could go out, so it was not sent.")
        return

    if "recipients" not in push:
        targets = push.get("targets") or []
        expanded = await _bc_expand_recipients(targets, {tg["key"] for tg in targets})
        # Members' names are not kept on the record; groups keep their titles
        # for the failure report.
        recipients = [{k: v for k, v in r.items() if r["kind"] == "group" or k != "label"}
                      for r in expanded]
        ann = await _update_push(ann_id,
                                 lambda a: a["push"].update(recipients=recipients))
        if ann is None:
            return
        push = ann["push"]

    payload = _push_payload(ann, push.get("media"))
    failures: list[dict] = []
    for r in push["recipients"]:
        cur = await _find_ann(ann_id)
        if cur is None or not _ann_is_scheduled(cur):
            logger.info("Scheduled announcement %s was cancelled mid-send.", ann_id)
            return
        if r["chat_id"] in (cur["push"].get("delivered") or []):
            continue
        try:
            await send_one(bot, r, payload["message"], payload["media"],
                           payload["markup"], payload["translatable"])
        except TelegramError as exc:
            failures.append(r)
            logger.warning("Scheduled announcement %s failed for %s: %s",
                           ann_id, r["chat_id"], exc)
            continue
        cid = r["chat_id"]
        await _update_push(ann_id, lambda a: a["push"].setdefault(
            "delivered", []).append(cid))

    ann = await _update_push(ann_id, lambda a: a["push"].update(
        attempts=int(a["push"].get("attempts", 0)) + 1))
    if ann is None:
        return
    push = ann["push"]
    total = len(push["recipients"])
    sent = len(push.get("delivered") or [])
    if failures and push["attempts"] < SCHED_MAX_ATTEMPTS:
        retry_at = (now + SCHED_RETRY_DELAY).isoformat()
        await _update_push(ann_id, lambda a: a["push"].update(retry_at=retry_at))
        return

    def close(a):
        # Only if nothing else settled it meanwhile: a /delannouncement that
        # landed after the last send must stay a cancellation.
        if _ann_is_scheduled(a):
            _close_push(a["push"], PUSH_SENT, sent_at=now.isoformat())

    await _update_push(ann_id, close)
    activity.log_notification_sent(f"Announcement: {title}", sent)
    logger.info("Scheduled announcement %s: delivered=%d/%d", ann_id, sent, total)
    if not failures:
        await _notify_scheduler(bot, push,
            f"✅ Your scheduled announcement \"{title}\" went out to all "
            f"{total} recipient(s).")
        return
    groups = [str(f.get("label") or f["chat_id"]) for f in failures if f["kind"] == "group"]
    members = sum(1 for f in failures if f["kind"] == "user")
    parts = groups + ([f"{members} member(s)"] if members else [])
    await _notify_scheduler(bot, push,
        f"⚠️ Your scheduled announcement \"{title}\" went out to {sent} of {total} "
        f"recipient(s). After {push['attempts']} attempts these still failed: "
        f"{', '.join(parts)}.")


def _push_is_due(ann: dict[str, Any], now: datetime) -> bool:
    if not _ann_is_scheduled(ann):
        return False
    push = ann["push"]
    for key in ("at", "retry_at"):
        raw = push.get(key)
        if not raw:
            continue
        try:
            when = datetime.fromisoformat(str(raw))
        except ValueError:
            continue
        if now < when:
            return False
    return True


async def scheduled_announcement_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Every minute: send each scheduled push whose time has come."""
    now = now_tz()
    due = [a["id"] for a in await storage.get_announcements() if _push_is_due(a, now)]
    first_error: Exception | None = None
    for ann_id in due:
        try:
            await deliver_scheduled_push(context.bot, ann_id, now)
        except Exception as exc:
            # One bad record must not hold up the others. The first error is
            # re-raised afterwards so the application's error_handler still
            # records it and alerts the ops admins.
            logger.warning("Scheduled announcement %s failed: %r", ann_id, exc)
            first_error = first_error or exc
    if first_error is not None:
        raise first_error


@admin_only
async def cmd_listannouncements(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    uid, uname, dname = user_info(update)
    activity.log_command("listannouncements", uid, uname, dname)
    anns = await storage.get_announcements()
    if not anns:
        await update.message.reply_text("No announcements on record.")
        return
    now = now_tz()
    lines = ["*Announcements (admin view):*\n"]
    for a in sorted(anns, key=lambda x: str(x.get("created", "")), reverse=True):
        mark = _admin_mark(a, now)
        title = escape_markdown(str(a.get("title", "?")), version=1)
        lines.append(f"{mark} *{title}* — until {a.get('expires', '?')} (ID: `{a.get('id')}`)")
    await reply_markdown(update.message, "\n".join(lines))


def _admin_mark(ann: dict[str, Any], now: datetime) -> str:
    """The status an admin sees in /listannouncements and /delannouncement."""
    if _ann_is_scheduled(ann):
        at = _ann_publish_dt(ann)
        return f"🕒 sends {format_dt(at, TZ)}" if at else "🕒 scheduled"
    if _ann_is_active(ann, now):
        return "🟢"
    return "⚪️ expired"


def _removable(anns: list[dict[str, Any]], now: datetime) -> list[dict[str, Any]]:
    """What /delannouncement offers: the active ones, and any still scheduled."""
    keep = [a for a in anns
            if _ann_is_active(a, now) or (_ann_is_scheduled(a) and _ann_expiry_dt(a)
                                          and now <= _ann_expiry_dt(a))]
    return sorted(keep, key=lambda a: str(a.get("created", "")), reverse=True)


@admin_only
async def cmd_delannouncement(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    uid, uname, dname = user_info(update)
    activity.log_command("delannouncement", uid, uname, dname)
    now = now_tz()
    live = _removable(await storage.get_announcements(), now)
    if not live:
        await update.message.reply_text("There are no active announcements to remove.")
        return ConversationHandler.END
    context.user_data["da_anns"] = live
    lines = ["*Remove an Announcement*\nReply with the number to expire it now "
             "(a scheduled one is also cancelled):\n"]
    for i, a in enumerate(live, 1):
        title = escape_markdown(str(a.get("title", "?")), version=1)
        sched = f" — {_admin_mark(a, now)}" if _ann_is_scheduled(a) else ""
        lines.append(f"{i}. *{title}* — until {a.get('expires', '?')}{sched}")
    await reply_markdown(update.message, "\n".join(lines))
    return DA_SELECT


async def da_select(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    uid, uname, dname = user_info(update)
    live: list = context.user_data.get("da_anns", [])
    text = update.message.text.strip()
    if not text.isdigit() or not (1 <= int(text) <= len(live)):
        await update.message.reply_text("Please reply with one of the listed numbers:")
        return DA_SELECT
    target = live[int(text) - 1]
    anns = await storage.get_announcements()
    yesterday = (now_tz() - timedelta(days=1)).strftime("%Y-%m-%d")
    cancelled_push: dict | None = None
    for a in anns:
        if a.get("id") == target.get("id"):
            a["expires"] = yesterday  # expires immediately; purged after 30 days
            # Re-read here, not from `target`: the push may have started (or
            # finished) since the list was shown.
            if _ann_is_scheduled(a):
                _close_push(a["push"], PUSH_CANCELLED)
                cancelled_push = a["push"]
            break
    await storage.save_announcements(anns)
    detail = f"Expired announcement {target.get('id')}"
    note = ""
    if cancelled_push is not None:
        sent = cancelled_push["delivered_count"]
        detail += " and cancelled its scheduled broadcast"
        note = ("\n\nIts scheduled broadcast is cancelled; nothing was sent."
                if not sent else
                f"\n\nIts scheduled broadcast is cancelled. It had already "
                f"reached {sent} recipient(s); no more will be sent.")
    activity.log_command("delannouncement", uid, uname, dname, details=detail)
    await reply_markdown(update.message,
        f"✅ Announcement `{target.get('id')}` is no longer shown. "
        f"It will be permanently deleted after {ANNOUNCEMENT_PURGE_AFTER_DAYS} days."
        + note)
    return ConversationHandler.END




# ---------------------------------------------------------------------------
# Conversation assembly
# ---------------------------------------------------------------------------
#
# Built here rather than in bot.main(). See handlers/events_admin.py for why
# these are functions and not module-level constants, and why allow_reentry is
# set on both.
#
# This module is the reason handlers/shared.py exists. handlers/user_basics.py
# imports cmd_announcements from here, so importing the /cancel fallback back
# out of user_basics would close the cycle
# announcements -> user_basics -> announcements. shared.py is a leaf and
# imports no feature code, which tests/test_handlers_shared.py enforces.


def add_announcement_conversation() -> ConversationHandler:
    """/addannouncement — compose, then hand off to broadcast target selection.

    The last two states belong to handlers/broadcast.py: once the announcement
    is saved the flow continues straight into choosing who receives it, rather
    than making the admin run a second command. That is why this conversation
    holds BC_SELECT and BC_RETRY, and why BC_RETRY's pattern is narrower than
    BC_SELECT's — a retry tap must not be read as a fresh target choice.

    AN_MEDIA and AN_LINK are skippable, so each takes a /skip CommandHandler
    ahead of its message handlers. AN_MEDIA accepts a photo, a document, or
    text, in that order.
    """
    return ConversationHandler(
        entry_points=[CommandHandler("addannouncement", cmd_addannouncement)],
        states={
            AN_TITLE: [MessageHandler(filters.TEXT & ~filters.COMMAND, an_title)],
            AN_BODY: [MessageHandler(filters.TEXT & ~filters.COMMAND, an_body)],
            AN_MEDIA: [
                CommandHandler("skip", an_skip_media),
                MessageHandler(filters.PHOTO | filters.Document.ALL, an_media),
                MessageHandler(filters.TEXT & ~filters.COMMAND, an_media),
            ],
            AN_LINK: [
                CommandHandler("skip", an_skip_link),
                MessageHandler(filters.TEXT & ~filters.COMMAND, an_link),
            ],
            AN_EXPIRES: [MessageHandler(filters.TEXT & ~filters.COMMAND, an_expires)],
            AN_CONFIRM: [MessageHandler(filters.TEXT & ~filters.COMMAND, an_confirm)],
            # After saving, the flow re-uses the broadcast target selection.
            # 🕒 Schedule first: bc_select's pattern would take it too.
            BC_SELECT: [
                CallbackQueryHandler(
                    an_schedule_start, pattern=f"^{re.escape(CB_BC_PREFIX)}sched$"),
                CallbackQueryHandler(
                    bc_select, pattern=f"^{re.escape(CB_BC_PREFIX)}"),
            ],
            AN_SCHEDULE: [CallbackQueryHandler(
                an_schedule_pick, pattern=f"^{re.escape(CB_ANSCHED_PREFIX)}")],
            BC_RETRY: [CallbackQueryHandler(
                bc_retry, pattern=f"^{re.escape(CB_BC_PREFIX)}retry:")],
        },
        fallbacks=[CommandHandler("cancel", cancel_conversation)],
        allow_reentry=True,
    )


def delete_announcement_conversation() -> ConversationHandler:
    """/delannouncement — pick the announcement to remove."""
    return ConversationHandler(
        entry_points=[CommandHandler("delannouncement", cmd_delannouncement)],
        states={
            DA_SELECT: [MessageHandler(filters.TEXT & ~filters.COMMAND, da_select)],
        },
        fallbacks=[CommandHandler("cancel", cancel_conversation)],
        allow_reentry=True,
    )
