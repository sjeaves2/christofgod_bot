"""Board compliance items — the officer-facing commands.

Four things board officers do here:

* ``/boarditems``  — the queue in due-date order, and the way into every other
  action. Drill down to an item, then Complete / Edit / Delete it.
* ``/addboarditem`` — add an obligation.
* ``/setboardofficer`` — turn the flag on or off for a registered user. Gated on
  ``admin_only``, NOT ``board_officer_only``, and that is not an oversight: the
  officer gate would need an officer to already exist, so nobody could ever
  create the first one. An administrator seeds the board; after that the
  officers manage the flag themselves.

The domain logic — the schedule, the ordering, the lifecycle — lives in
``board_items``. This module is conversation and presentation only.

Every action is reached by TWO taps, not one: the list gives a detail view, and
the detail view's destructive buttons confirm. These are corporate records,
there are four people with access, and a mis-tapped "Delete" on the tax
exemption renewal is not a mistake worth optimising keystrokes for.
"""

from __future__ import annotations

import io
import logging
import re
from dataclasses import dataclass
from datetime import date, time, timedelta
from typing import Any

import board_items as bi
import permissions
import storage
from common import (
    _answer_cb,
    _is_affirmative,
    edit_markdown,
    is_button_url,
    md,
    now_tz,
    reply_markdown,
)
from common import send_markdown
from ics_generator import board_items_to_ics
from permissions import admin_only, board_officer_only, user_info
from settings import TZ, activity
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, InputFile, Update
from telegram.error import Forbidden, TelegramError
from telegram.ext import (
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from handlers.shared import cancel_conversation

logger = logging.getLogger(__name__)

#: 6am church time, as the user chose. Early enough that a deadline notice is
#: the first thing an officer sees, and three hours clear of the 3am backup so
#: the two jobs never contend for the same files.
BOARD_NOTICE_HOUR = 6
BOARD_NOTICE_MINUTE = 0
BOARD_NOTICE_TIME = time(hour=BOARD_NOTICE_HOUR, minute=BOARD_NOTICE_MINUTE, tzinfo=TZ)

#: What the exported calendar is called in the officer's client, and the
#: filename they receive.
BOARD_CALENDAR_NAME = "Board Deadlines"
BOARD_CALENDAR_FILENAME = "board_deadlines.ics"

CB_BOARD_PREFIX = "bi:"
CB_BOFF_PREFIX = "bo:"

# Conversation states. Offset clear of the prayer range (40-41).
BI_MENU, BI_EDIT_VALUE, BI_NEXT_DUE = range(60, 63)

# Inline keyboards are capped by Telegram, and a hundred-row list is unusable
# long before that. The congregation has twelve registered users today; this is
# here so a grown roster degrades with a message rather than a failed send.
OFFICER_PICKER_LIMIT = 50

#: Which fields /boarditems can edit, and how each is prompted. Order is the
#: order of the buttons.
EDIT_FIELDS: list[tuple[str, str]] = [
    ("action", "What has to be done"),
    ("due", "Due date"),
    ("notify_days", "Lead time"),
    ("description", "Details"),
    ("url", "Link"),
]
#: Callback verbs for the edit screen are EDIT_FIELD_PREFIX + the field name.
#: Named because three places depend on the same spelling: the buttons _bi_edit
#: builds, the keys registered in _ITEM_VERBS, and the fallback for a field
#: that is no longer editable.
EDIT_FIELD_PREFIX = "ef_"

_EDIT_LABELS = dict(EDIT_FIELDS)

MAX_NOTIFY_DAYS = 3650   # ten years; beyond this it is a typo, not a lead time


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------


def _urgency(item: dict[str, Any], today: date) -> str:
    """A glyph for how close this item is, by the same thresholds the bot
    notifies on — so the list and the notices never disagree."""
    days = bi.days_until(item, today)
    if days is None:
        return "❔"
    if days < 0 or days <= bi.DAILY_WINDOW_DAYS:
        return "🔴"
    return "🟡" if days <= bi.notify_days(item) else "⚪️"


def _when(item: dict[str, Any], today: date) -> str:
    """Human phrasing for the due date's distance, overdue included."""
    days = bi.days_until(item, today)
    if days is None:
        return "no due date set"
    # Single asterisks: Telegram's LEGACY Markdown has no `**bold**`, so a
    # doubled marker is parsed as an empty emphasis followed by an unpaired
    # one — and one unpaired marker makes Telegram reject the whole message.
    if days < 0:
        return f"*OVERDUE by {-days} day{'s' if days != -1 else ''}*"
    if days == 0:
        return "*due today*"
    return f"in {days} day{'s' if days != 1 else ''}"


def _when_notices_start(item: dict[str, Any], today: date) -> str:
    """One sentence telling the officer when the bot will start nagging.

    Worth saying out loud at creation time: an item added 90 days out with a
    60-day lead time stays silent for a month, and without this line that looks
    indistinguishable from a feature that does not work.
    """
    due = bi.due_date(item)
    lead = bi.notify_days(item)
    if due is None:
        return "No due date, so nothing will be sent."
    starts = due - timedelta(days=lead)
    if starts <= today:
        return "Notices start today."
    return f"Notices start on {starts.isoformat()}, {lead} days before it is due."


def _short(text: Any, limit: int = 40) -> str:
    """Trim an action for a button label (Telegram caps button text)."""
    value = str(text or "(untitled)").strip().replace("\n", " ")
    return value if len(value) <= limit else value[: limit - 1] + "…"


def render_queue(items: list[dict[str, Any]], today: date) -> str:
    """The overview message: pending items, soonest first."""
    pending = bi.pending(items)
    if not pending:
        return ("🗂 *Board Items*\n\nNothing pending. "
                "Add one with /addboarditem.")
    lines = ["🗂 *Board Items* — pending, soonest first\n"]
    for n, item in enumerate(pending, 1):
        due = bi.due_date(item)
        lines.append(
            f"{_urgency(item, today)} *{n}. {md(item.get('action'))}*\n"
            f"    {due.isoformat() if due else '?'} — {_when(item, today)}"
        )
    return "\n".join(lines)


def queue_keyboard(items: list[dict[str, Any]], today: date) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(f"{_urgency(item, today)} {n}. {_short(item.get('action'))}",
                              callback_data=f"{CB_BOARD_PREFIX}show:{item.get('id')}")]
        for n, item in enumerate(bi.pending(items), 1)
    ]
    rows.append([InlineKeyboardButton("📋 Completed items",
                                      callback_data=f"{CB_BOARD_PREFIX}completed")])
    rows.append([InlineKeyboardButton("Close", callback_data=f"{CB_BOARD_PREFIX}close")])
    return InlineKeyboardMarkup(rows)


def render_item(item: dict[str, Any], today: date) -> str:
    """The detail view for one item."""
    due = bi.due_date(item)
    done = bi.status_of(item) == bi.STATUS_COMPLETED
    head = "✅ *Completed*" if done else f"{_urgency(item, today)} *Pending*"
    lines = [f"{head}\n", f"*{md(item.get('action'))}*\n"]
    if done:
        lines.append(f"Completed: {md(item.get('completed_at') or '?')}"
                     f" by {md(item.get('completed_by') or '?')}")
        lines.append(f"Was due: {due.isoformat() if due else '?'}")
    else:
        lines.append(f"Due: {due.isoformat() if due else '?'} — {_when(item, today)}")
        lines.append(f"First notice: {bi.notify_days(item)} days before, "
                     f"then weekly, then daily inside {bi.DAILY_WINDOW_DAYS} days")
        last = item.get("last_notified")
        lines.append(f"Last notice sent: {md(last) if last else 'none yet'}")
    if item.get("description"):
        lines.append(f"\n{md(item.get('description'))}")
    url = is_button_url(item.get("url"))
    if item.get("url") and not url:
        # Not a link Telegram will put on a button. Show it as text rather than
        # dropping it — an officer pasted it for a reason.
        lines.append(f"\nLink (not tappable): {md(item.get('url'))}")
    history = item.get("history") or []
    if history:
        lines.append(f"\n_Previous cycles: "
                     f"{md(', '.join(str(h.get('completed_at')) for h in history))}_")
    lines.append(f"\n`{md(item.get('id'))}`")
    return "\n".join(lines)


def item_keyboard(item: dict[str, Any]) -> InlineKeyboardMarkup:
    item_id = item.get("id")
    rows: list[list[InlineKeyboardButton]] = []
    if bi.status_of(item) == bi.STATUS_COMPLETED:
        rows.append([InlineKeyboardButton(
            "♻️ Reopen with a new date",
            callback_data=f"{CB_BOARD_PREFIX}reopen:{item_id}")])
    else:
        rows.append([
            InlineKeyboardButton("✅ Mark completed",
                                 callback_data=f"{CB_BOARD_PREFIX}done:{item_id}"),
            InlineKeyboardButton("✏️ Edit",
                                 callback_data=f"{CB_BOARD_PREFIX}edit:{item_id}"),
        ])
    rows.append([InlineKeyboardButton("🗑 Delete",
                                      callback_data=f"{CB_BOARD_PREFIX}del:{item_id}")])
    url = is_button_url(item.get("url"))
    if url:
        rows.append([InlineKeyboardButton("🔗 Open link", url=url)])
    rows.append([InlineKeyboardButton("← Back",
                                      callback_data=f"{CB_BOARD_PREFIX}list")])
    return InlineKeyboardMarkup(rows)


def _confirm_keyboard(verb: str, item_id: str, label: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(label, callback_data=f"{CB_BOARD_PREFIX}{verb}:{item_id}")],
        [InlineKeyboardButton("Cancel", callback_data=f"{CB_BOARD_PREFIX}show:{item_id}")],
    ])


# ---------------------------------------------------------------------------
# /boarditems
# ---------------------------------------------------------------------------


@board_officer_only
async def cmd_boarditems(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    uid, uname, dname = user_info(update)
    activity.log_command("boarditems", uid, uname, dname)
    items = await storage.get_board_items()
    today = now_tz().date()
    await reply_markdown(update.message, render_queue(items, today),
                         reply_markup=queue_keyboard(items, today))
    return BI_MENU


async def _show_queue(query, items: list[dict[str, Any]], today: date) -> int:
    await edit_markdown(query, render_queue(items, today),
                        reply_markup=queue_keyboard(items, today))
    return BI_MENU


async def _show_item(query, item: dict[str, Any], today: date) -> int:
    await edit_markdown(query, render_item(item, today),
                        reply_markup=item_keyboard(item))
    return BI_MENU


@dataclass(frozen=True)
class _Tap:
    """One `bi:` button press, with everything a verb handler can need.

    Assembled once by board_callback so the handlers below take no arguments
    they do not use and share no mutable router state. `items` is the live
    list — handlers that write call storage.save_board_items(tap.items), which
    is why it is the whole list and not just the one item.
    """

    query: Any
    context: ContextTypes.DEFAULT_TYPE
    items: list[dict]
    today: date
    item_id: str
    uid: int
    uname: str
    dname: str


def _back_to_list(label: str = "← Back") -> InlineKeyboardMarkup:
    """The one-button "give me a way out" keyboard, used by every dead end."""
    return InlineKeyboardMarkup([[InlineKeyboardButton(
        label, callback_data=f"{CB_BOARD_PREFIX}list")]])


# ---------------------------------------------------------------------------
# Queue verbs — reached WITHOUT an item, so they carry no id
# ---------------------------------------------------------------------------

async def _bi_close(tap: _Tap) -> int:
    await edit_markdown(tap.query, "🗂 Closed. /boarditems to reopen.")
    return ConversationHandler.END


async def _bi_list(tap: _Tap) -> int:
    return await _show_queue(tap.query, tap.items, tap.today)


async def _bi_completed(tap: _Tap) -> int:
    done = bi.completed(tap.items)
    if not done:
        await edit_markdown(tap.query, "No completed items yet.",
                            reply_markup=_back_to_list())
        return BI_MENU
    rows = [[InlineKeyboardButton(
        f"✅ {_short(i.get('action'))}",
        callback_data=f"{CB_BOARD_PREFIX}show:{i.get('id')}")]
        for i in done]
    rows.append([InlineKeyboardButton(
        "← Back", callback_data=f"{CB_BOARD_PREFIX}list")])
    await edit_markdown(
        tap.query,
        "📋 *Completed items*\n\nReopen one with a new due date rather than "
        "adding a fresh item — it keeps the renewal history.",
        reply_markup=InlineKeyboardMarkup(rows))
    return BI_MENU


# ---------------------------------------------------------------------------
# Item verbs — reached only AFTER the item has been found
# ---------------------------------------------------------------------------

async def _bi_show(tap: _Tap, item: dict) -> int:
    return await _show_item(tap.query, item, tap.today)


async def _bi_done(tap: _Tap, item: dict) -> int:
    await edit_markdown(
        tap.query,
        f"Mark *{md(item.get('action'))}* as completed?",
        reply_markup=_confirm_keyboard("done_yes", tap.item_id,
                                       "✅ Yes, it is done"))
    return BI_MENU


async def _tell_other_officers(bot, actor_id: int, text: str) -> None:
    """Send `text` to every board officer except the one who just acted.

    Call it only AFTER the change is saved. Each send stands alone: one officer
    blocking the bot costs neither the others their message nor the change.
    """
    for chat_id in await permissions.board_officer_chat_ids():
        if chat_id == actor_id:
            continue
        try:
            await send_markdown(bot, chat_id, text)
        except TelegramError as exc:
            logger.warning("Board update to %s failed: %s", chat_id, exc)


def _awaiting_next_due(tap: _Tap, item: dict | None) -> bool:
    """Whether THIS officer just completed the item and is being asked for its
    next due date — so a double tap must not end that question."""
    return (item is not None and bi.status_of(item) == bi.STATUS_COMPLETED
            and tap.context.user_data.get("bi_next_due_id") == tap.item_id)


async def _bi_done_yes(tap: _Tap, item: dict) -> int:
    if _awaiting_next_due(tap, item):
        return BI_NEXT_DUE
    if bi.status_of(item) != bi.STATUS_PENDING:
        # Another officer got there first. Completing it again would add a
        # second entry to its renewal history.
        await edit_markdown(tap.query, _no_longer_pending(item),
                            reply_markup=_back_to_list())
        return BI_MENU
    bi.complete(item, tap.today, tap.dname)
    await storage.save_board_items(tap.items)
    activity.log_command("boarditems", tap.uid, tap.uname, tap.dname,
                         details=f"completed {tap.item_id}")
    tap.context.user_data["bi_next_due_id"] = tap.item_id
    due = bi.due_date(item)
    try:
        await edit_markdown(
            tap.query,
            f"✅ *{md(item.get('action'))}* marked completed.\n\n"
            "Most of these come round again. Send the NEXT due date "
            "(YYYY-MM-DD) to queue it up now, or /skip to leave it retired — "
            "you can reopen it any time from *Completed items*.")
    finally:
        # Even if that edit failed: it is saved, and the others should know.
        await _tell_other_officers(
            tap.context.bot, tap.uid,
            f"✅ *{md(item.get('action'))}* was marked completed by {md(tap.dname)}.\n"
            f"It was due {due.isoformat() if due else '?'}. "
            "No more notices will be sent for this deadline.")
    return BI_NEXT_DUE


async def _bi_reopen(tap: _Tap, item: dict) -> int:
    tap.context.user_data["bi_next_due_id"] = tap.item_id
    await edit_markdown(
        tap.query,
        f"♻️ Reopening *{md(item.get('action'))}*.\n\n"
        "Send the new due date (YYYY-MM-DD), or /skip to leave it retired:")
    return BI_NEXT_DUE


async def _bi_del(tap: _Tap, item: dict) -> int:
    await edit_markdown(
        tap.query,
        f"Delete *{md(item.get('action'))}*?\n\n"
        f"It stops appearing and stops notifying. Recoverable by hand for "
        f"{bi.DELETED_PURGE_AFTER_DAYS} days, then gone.\n\n"
        "If the obligation was *met*, use ✅ Mark completed instead — that "
        "keeps the renewal history.",
        reply_markup=_confirm_keyboard("del_yes", tap.item_id,
                                       "🗑 Yes, delete it"))
    return BI_MENU


async def _bi_del_yes(tap: _Tap, item: dict) -> int:
    if bi.status_of(item) == bi.STATUS_DELETED:
        # A second tap, or another officer got there first: nothing to do, and
        # nobody needs telling twice.
        await edit_markdown(tap.query, _no_longer_pending(item),
                            reply_markup=_back_to_list("← Back to the list"))
        return BI_MENU
    was = bi.status_of(item)
    bi.soft_delete(item, tap.today, tap.dname)
    await storage.save_board_items(tap.items)
    activity.log_command("boarditems", tap.uid, tap.uname, tap.dname,
                         details=f"deleted {tap.item_id}")
    due = bi.due_date(item)
    try:
        await edit_markdown(
            tap.query, f"🗑 Deleted *{md(item.get('action'))}*.",
            reply_markup=_back_to_list("← Back to the list"))
    finally:
        # Deleting stops the notices, so without this the others would simply
        # stop hearing about a deadline and not know why.
        stopped = ("No more notices will be sent for it. "
                   if was == bi.STATUS_PENDING else "")
        await _tell_other_officers(
            tap.context.bot, tap.uid,
            f"🗑 *{md(item.get('action'))}* was deleted by {md(tap.dname)}.\n"
            f"It was due {due.isoformat() if due else '?'}. {stopped}"
            f"If that was a mistake, it can be recovered by hand for "
            f"{bi.DELETED_PURGE_AFTER_DAYS} days.")
    return BI_MENU


async def _bi_edit(tap: _Tap, item: dict) -> int:
    rows = [[InlineKeyboardButton(
        label, callback_data=f"{CB_BOARD_PREFIX}{EDIT_FIELD_PREFIX}{field}:{tap.item_id}")]
        for field, label in EDIT_FIELDS]
    rows.append([InlineKeyboardButton(
        "← Back", callback_data=f"{CB_BOARD_PREFIX}show:{tap.item_id}")])
    await edit_markdown(tap.query,
                        f"✏️ Editing *{md(item.get('action'))}*\n\n"
                        "Which field?",
                        reply_markup=InlineKeyboardMarkup(rows))
    return BI_MENU


def _edit_field_handler(field: str):
    """The handler for one `ef_<field>` button.

    One per editable field, built at import from EDIT_FIELDS, so the table
    lists the legal fields instead of a handler re-deriving them from the verb
    at every tap. The old code sliced `verb[3:]` and then checked the result
    against _EDIT_LABELS; registering each field makes the check structural —
    an illegal field simply is not in the table.
    """
    async def handler(tap: _Tap, item: dict) -> int:
        tap.context.user_data["bi_edit"] = {"id": tap.item_id, "field": field}
        await edit_markdown(tap.query, _edit_prompt(field, item))
        return BI_EDIT_VALUE

    handler.__name__ = f"_bi_ef_{field}"
    return handler


# ---------------------------------------------------------------------------
# Notice verbs — the ✅ button on the 6am notice
# ---------------------------------------------------------------------------

def _no_longer_pending(item: dict[str, Any] | None) -> str:
    if item is None:
        return "That item is no longer on the list."
    action = md(item.get("action"))
    if bi.status_of(item) == bi.STATUS_COMPLETED:
        return (f"✅ *{action}* was already marked completed"
                f" on {md(item.get('completed_at') or '?')}"
                f" by {md(item.get('completed_by') or '?')}. Nothing was changed.")
    return f"*{action}* was deleted from the list. Nothing was changed."


def _notice_is_stale(item: dict[str, Any] | None, cycle: str) -> str | None:
    """Why this notice's ✅ no longer applies, or None if it still does.

    The same notice sits in four officers' chats, and an item keeps its id when
    it is requeued for its next due date. Without the date check, the second
    officer to tap an old notice would mark the NEXT renewal as done and the
    bot would go quiet about it — for years, on some of these.
    """
    if item is None or bi.status_of(item) != bi.STATUS_PENDING:
        return _no_longer_pending(item)
    due = bi.due_date(item)
    if due is not None and due.isoformat() == cycle:
        return None
    action, now_due = md(item.get("action")), due.isoformat() if due else "not set"
    past = next((h for h in item.get("history") or [] if str(h.get("due")) == cycle), None)
    if past:
        return (f"✅ *{action}* was already completed for {md(cycle)}"
                f" by {md(past.get('completed_by') or '?')}. It is next due {now_due}."
                " Nothing was changed.")
    return (f"The due date of *{action}* has changed since that notice: it was "
            f"{md(cycle)} and is now {now_due}. Nothing was changed — use "
            "/boarditems to mark it completed.")


async def _bi_notice_done(tap: _Tap, item: dict | None, cycle: str) -> int:
    """✅ on a notice: ask first, in a NEW message.

    The notice itself is left alone, unlike every other button here: it may
    list other items the officer still needs to read and act on. Sent to the
    officer's own chat rather than as a reply, because Telegram can withhold
    the original message once it is old, and notices are tapped days later.
    """
    stale = _notice_is_stale(item, cycle)
    if stale:
        await send_markdown(tap.context.bot, tap.uid, stale)
        return BI_NEXT_DUE if _awaiting_next_due(tap, item) else BI_MENU
    await send_markdown(
        tap.context.bot, tap.uid,
        f"Mark *{md(item.get('action'))}* (due {md(cycle)}) as completed?",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton(
                "✅ Yes, it is done",
                callback_data=f"{CB_BOARD_PREFIX}ndoney:{tap.item_id}:{cycle}")],
            [InlineKeyboardButton("Cancel", callback_data=f"{CB_BOARD_PREFIX}ncancel")],
        ]))
    return BI_MENU


async def _bi_notice_done_yes(tap: _Tap, item: dict | None, cycle: str) -> int:
    """Checked again: another officer may have confirmed in the meantime."""
    if _awaiting_next_due(tap, item):
        return BI_NEXT_DUE
    stale = _notice_is_stale(item, cycle)
    if stale:
        await edit_markdown(tap.query, stale)
        return BI_MENU
    return await _bi_done_yes(tap, item)


async def _bi_notice_cancel(tap: _Tap) -> int:
    await edit_markdown(tap.query, "OK, nothing was changed.")
    return BI_MENU


#: Data is `<verb>:<item id>:<due date>`. A third table because these need the
#: due date, and must answer about a missing item without overwriting a notice.
_NOTICE_VERBS = {
    "ndone": _bi_notice_done,
    "ndoney": _bi_notice_done_yes,
}

#: Verbs answered before the item is looked up. These carry no id, which is
#: why they cannot live in the table below: `bi:list` has nothing to find.
_QUEUE_VERBS = {
    "close": _bi_close,
    "list": _bi_list,
    "completed": _bi_completed,
    "ncancel": _bi_notice_cancel,
}

#: Verbs that need the item. Separate table AND a different signature —
#: (tap, item) rather than (tap) — so the item-is-None guard lives in exactly
#: one place and no handler can be reached without an item. That is the whole
#: reason this is two tables instead of one: flattening them would mean either
#: re-checking for None in eleven handlers or passing an Optional and hoping.
_ITEM_VERBS = {
    "show": _bi_show,
    "done": _bi_done,
    "done_yes": _bi_done_yes,
    "reopen": _bi_reopen,
    "del": _bi_del,
    "del_yes": _bi_del_yes,
    "edit": _bi_edit,
    **{f"{EDIT_FIELD_PREFIX}{field}": _edit_field_handler(field)
       for field, _ in EDIT_FIELDS},
}


async def board_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Router for every button in the /boarditems flow.

    Re-checks the officer flag. The entry point is gated, but a button from a
    session days ago is still tappable, and the board can change between the
    two — the flag is a runtime value precisely so it can.

    Two tables, in the order the two phases run: the queue verbs need no item,
    then the item is looked up once, then the verbs that need it. See
    _ITEM_VERBS on why that is not one table.

    tests/board_callback_dispatch.snapshot pins what every verb does. It did
    not change when this became tables, which is the claim that matters.
    """
    query = update.callback_query
    await _answer_cb(query)
    if not await permissions.is_board_officer(update):
        await edit_markdown(query, "⛔ Unknown command.")
        return ConversationHandler.END

    uid, uname, dname = user_info(update)
    verb, _, item_id = query.data[len(CB_BOARD_PREFIX):].partition(":")
    cycle = ""
    if verb in _NOTICE_VERBS:
        item_id, _, cycle = item_id.rpartition(":")
    items = await storage.get_board_items()
    tap = _Tap(query=query, context=context, items=items,
               today=now_tz().date(), item_id=item_id,
               uid=uid, uname=uname, dname=dname)

    queue_handler = _QUEUE_VERBS.get(verb)
    if queue_handler is not None:
        return await queue_handler(tap)

    item = bi.by_id(items, item_id)
    if verb in _NOTICE_VERBS:
        return await _NOTICE_VERBS[verb](tap, item, cycle)
    if item is None:
        # The item was deleted or completed from another officer's phone while
        # this keyboard sat on screen. Say so instead of failing silently.
        await edit_markdown(
            query, "That item is no longer on the list — it may have been "
                   "changed by another officer.",
            reply_markup=_back_to_list())
        return BI_MENU

    item_handler = _ITEM_VERBS.get(verb)
    if item_handler is None and verb.startswith(EDIT_FIELD_PREFIX):
        # An ef_ verb naming a field that is no longer editable — a keyboard
        # from before EDIT_FIELDS changed. The item view is a truthful answer
        # and keeps the officer where they were, so it is preserved rather
        # than being allowed to fall through to the message below.
        item_handler = _bi_show
    if item_handler is not None:
        return await item_handler(tap, item)

    # Reached by a verb no branch claims — a keyboard older than a deploy that
    # renamed one, or a bug. The log line has always been here; the reply has
    # not, so the officer saw nothing at all while _answer_cb had already
    # cleared the spinner, making the tap look accepted.
    #
    # Unlike appointments' equivalent this offers a way back rather than
    # naming a command: the conversation is still alive and still in BI_MENU,
    # so a button works and is one tap instead of typing. Same shape as the
    # vanished-item branch above, for the same reason.
    logger.warning("Unrecognised board callback %r", query.data)
    await edit_markdown(
        query,
        "⚠️ That button no longer works — it is probably from an older "
        "message.",
        reply_markup=_back_to_list())
    return BI_MENU


def _edit_prompt(field: str, item: dict[str, Any]) -> str:
    current = item.get(field)
    prompts = {
        "action": f"Send the new wording (max {bi.ACTION_MAX} characters):",
        "due": "Send the new due date (YYYY-MM-DD):",
        "notify_days": ("Send the lead time in days — how far ahead the first "
                        "notice goes out:"),
        "description": (f"Send the new details (max {bi.DESCRIPTION_MAX} "
                        "characters), or /skip to clear them:"),
        "url": "Send the new link, or /skip to remove it:",
    }
    shown = f"\n\nCurrently: {md(current)}" if current not in (None, "") else ""
    return f"*{_EDIT_LABELS[field]}*{shown}\n\n{prompts[field]}"


# ---------------------------------------------------------------------------
# Applying an edit
# ---------------------------------------------------------------------------


def _validate(field: str, text: str) -> tuple[Any, str | None]:
    """Return (value, error). A non-None error is shown and the state repeats."""
    if field == "action":
        if not text or len(text) > bi.ACTION_MAX:
            return None, f"Please send 1–{bi.ACTION_MAX} characters:"
        return text, None
    if field == "due":
        parsed = bi.parse_date(text)
        if parsed is None:
            return None, "Please use YYYY-MM-DD:"
        return parsed.isoformat(), None
    if field == "notify_days":
        try:
            days = int(text)
        except ValueError:
            return None, "Please send a whole number of days:"
        if not 1 <= days <= MAX_NOTIFY_DAYS:
            return None, f"Please send a number between 1 and {MAX_NOTIFY_DAYS}:"
        return days, None
    if field == "description":
        if len(text) > bi.DESCRIPTION_MAX:
            return None, f"Too long — max {bi.DESCRIPTION_MAX} characters:"
        return text, None
    if field == "url":
        url = is_button_url(text)
        if not url:
            return None, ("That is not a link Telegram will accept — it needs "
                          "http:// or https:// and no spaces. Send another, or "
                          "/skip to remove it:")
        return url, None
    return None, "Unknown field."


async def bi_edit_value(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    pending_edit = context.user_data.get("bi_edit") or {}
    field, item_id = pending_edit.get("field"), pending_edit.get("id")
    if not field or not item_id:
        await update.message.reply_text("Nothing to edit. /boarditems to start again.")
        return ConversationHandler.END

    value, error = _validate(field, (update.message.text or "").strip())
    if error:
        await update.message.reply_text(error)
        return BI_EDIT_VALUE
    return await _apply_edit(update, context, item_id, field, value)


async def bi_skip_edit(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """/skip — clear the field, for the two that may legitimately be empty."""
    pending_edit = context.user_data.get("bi_edit") or {}
    field, item_id = pending_edit.get("field"), pending_edit.get("id")
    if field not in ("description", "url"):
        await update.message.reply_text(
            "This field cannot be left empty. Send a value, or /cancel:")
        return BI_EDIT_VALUE
    return await _apply_edit(update, context, item_id, field, "")


async def _apply_edit(update: Update, context: ContextTypes.DEFAULT_TYPE,
                      item_id: str, field: str, value: Any) -> int:
    uid, uname, dname = user_info(update)
    items = await storage.get_board_items()
    item = bi.by_id(items, item_id)
    if item is None:
        await update.message.reply_text(
            "That item is no longer on the list. /boarditems to start again.")
        return ConversationHandler.END

    # The lead time is compared as the bot reads it: a missing one means the
    # default, so setting the default explicitly is not news.
    old = bi.notify_days(item) if field == "notify_days" else item.get(field)
    item[field] = value
    if field == "due":
        # A calendar client that already holds this item ignores an incoming
        # copy with the same SEQUENCE, so without this an officer who
        # re-imports after a date change keeps seeing the old date.
        bi.bump_sequence(item)
    if field in ("due", "notify_days"):
        # The schedule is recomputed from the due date and the lead time, and
        # last_notified is what suppresses a repeat within the same day. Moving
        # either without clearing it would hold the first notice of the NEW
        # schedule back by up to a week.
        item.pop("last_notified", None)
    await storage.save_board_items(items)
    activity.log_command("boarditems", uid, uname, dname,
                         details=f"edited {item_id}.{field}")
    context.user_data.pop("bi_edit", None)
    today = now_tz().date()
    await reply_markdown(
        update.message,
        f"✅ Updated *{md(_EDIT_LABELS[field])}*.\n\n{render_item(item, today)}",
        reply_markup=item_keyboard(item))
    if str(old or "") != str(value or ""):
        await _tell_other_officers(context.bot, uid,
                                   _edit_announcement(item, field, old, value, dname, today))
    return BI_MENU


def _edit_announcement(item: dict[str, Any], field: str, old: Any, new: Any,
                       by: str, today: date) -> str:
    """What the other officers are told about an edit: what it was, what it is.

    The old value is included because the point is a second pair of eyes — a
    mistyped year in a due date silences an item until that year.
    """
    action, who = md(item.get("action")), md(by)
    if field == "action":
        return f"✏️ *{md(old)}* was renamed *{action}* by {who}."
    if field in ("description", "url"):
        what = ("The details of", "were") if field == "description" else ("The link for", "was")
        if not new:
            return f"✏️ {what[0]} *{action}* {what[1]} removed by {who}."
        return f"✏️ {what[0]} *{action}* {what[1]} changed by {who}:\n{md(new)}"
    if field == "due":
        change = f"The due date of *{action}* was changed from {md(old)} to {md(new)}"
    else:
        change = (f"The lead time of *{action}* was changed from {md(old)} "
                  f"to {md(new)} days")
    after = (f"\n{_when_notices_start(item, today)}"
             if bi.status_of(item) == bi.STATUS_PENDING else "")
    return f"✏️ {change} by {who}.{after}"


# ---------------------------------------------------------------------------
# The next due date (after completing, or when reopening)
# ---------------------------------------------------------------------------


async def bi_next_due(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    item_id = context.user_data.get("bi_next_due_id")
    new_due = bi.parse_date((update.message.text or "").strip())
    if new_due is None:
        await update.message.reply_text(
            "Please use YYYY-MM-DD, or /skip to leave it retired:")
        return BI_NEXT_DUE

    uid, uname, dname = user_info(update)
    items = await storage.get_board_items()
    item = bi.by_id(items, item_id)
    if item is None:
        await update.message.reply_text(
            "That item is no longer on the list. /boarditems to start again.")
        return ConversationHandler.END

    bi.reopen(item, new_due)
    await storage.save_board_items(items)
    activity.log_command("boarditems", uid, uname, dname,
                         details=f"reopened {item_id} due {new_due.isoformat()}")
    context.user_data.pop("bi_next_due_id", None)
    today = now_tz().date()
    note = ""
    if new_due < today:
        note = ("\n\n⚠️ That date is in the past, so this will notify every day "
                "from now. Edit the due date if that was not intended.")
    await reply_markdown(
        update.message,
        f"♻️ *{md(item.get('action'))}* is queued again for "
        f"{new_due.isoformat()} ({_when(item, today)}).{note}",
        reply_markup=item_keyboard(item))
    # The bot stays quiet until this date is near, so a mistyped year would go
    # unseen. Four people reading it is the check on that.
    await _tell_other_officers(
        context.bot, uid,
        f"🔁 *{md(item.get('action'))}* is next due {new_due.isoformat()}, "
        f"set by {md(dname)}.\n{_when_notices_start(item, today)}")
    return BI_MENU


async def bi_skip_next_due(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.pop("bi_next_due_id", None)
    await update.message.reply_text(
        "Left retired. Reopen it any time from /boarditems → Completed items.")
    return ConversationHandler.END


# ---------------------------------------------------------------------------
# /addboarditem
# ---------------------------------------------------------------------------

AB_ACTION, AB_DUE, AB_NOTIFY, AB_DESC, AB_URL, AB_CONFIRM = range(63, 69)


@board_officer_only
async def cmd_addboarditem(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    uid, uname, dname = user_info(update)
    activity.log_command("addboarditem", uid, uname, dname)
    context.user_data.clear()
    await reply_markdown(
        update.message,
        "🗂 *Add a board item*\n\nWhat has to be done or renewed? "
        f"(max {bi.ACTION_MAX} characters)")
    return AB_ACTION


async def ab_action(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if not text or len(text) > bi.ACTION_MAX:
        await update.message.reply_text(f"Please send 1–{bi.ACTION_MAX} characters:")
        return AB_ACTION
    context.user_data["ab_action"] = text
    await update.message.reply_text("Due date (YYYY-MM-DD):")
    return AB_DUE


async def ab_due(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    parsed = bi.parse_date((update.message.text or "").strip())
    if parsed is None:
        await update.message.reply_text("Please use YYYY-MM-DD:")
        return AB_DUE
    context.user_data["ab_due"] = parsed.isoformat()
    # A past date is accepted on purpose: an obligation already overdue is
    # exactly the kind of thing the board needs on this list. Say what it will
    # do, rather than refusing it.
    if parsed < now_tz().date():
        await update.message.reply_text(
            "⚠️ Noted — that date has passed, so this will notify every day "
            "until it is marked completed.")
    await reply_markdown(
        update.message,
        "How many days ahead should the first notice go out?\n\n"
        f"Send a number, or /skip for the usual {bi.NOTIFY_DAYS_DEFAULT}. "
        f"After the first notice it repeats weekly, then every day once "
        f"inside {bi.DAILY_WINDOW_DAYS} days.")
    return AB_NOTIFY


async def ab_notify(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    value, error = _validate("notify_days", (update.message.text or "").strip())
    if error:
        await update.message.reply_text(error)
        return AB_NOTIFY
    context.user_data["ab_notify"] = value
    return await _prompt_description(update)


async def ab_skip_notify(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["ab_notify"] = bi.NOTIFY_DAYS_DEFAULT
    return await _prompt_description(update)


async def _prompt_description(update: Update) -> int:
    await update.message.reply_text(
        "Details — registration numbers, who files it, what it costs. "
        "Send /skip for none:")
    return AB_DESC


async def ab_desc(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    value, error = _validate("description", (update.message.text or "").strip())
    if error:
        await update.message.reply_text(error)
        return AB_DESC
    context.user_data["ab_desc"] = value
    return await _prompt_url(update)


async def ab_skip_desc(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["ab_desc"] = ""
    return await _prompt_url(update)


async def _prompt_url(update: Update) -> int:
    await update.message.reply_text(
        "A link for this item — the renewal portal or the filing page — and "
        "every notice gets a tappable button. Send /skip for none:")
    return AB_URL


async def ab_url(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    value, error = _validate("url", (update.message.text or "").strip())
    if error:
        # Validated here rather than at send time: Telegram rejects the ENTIRE
        # message when a button's url is unacceptable, so a bad one would cost
        # the whole notice — months later, with nobody watching.
        await update.message.reply_text(error)
        return AB_URL
    context.user_data["ab_url"] = value
    return await _prompt_confirm(update, context)


async def ab_skip_url(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["ab_url"] = ""
    return await _prompt_confirm(update, context)


def _draft(context: ContextTypes.DEFAULT_TYPE) -> dict[str, Any]:
    return {
        "action": context.user_data.get("ab_action", ""),
        "due": context.user_data.get("ab_due", ""),
        "notify_days": context.user_data.get("ab_notify", bi.NOTIFY_DAYS_DEFAULT),
        "description": context.user_data.get("ab_desc", ""),
        "url": context.user_data.get("ab_url", ""),
        "status": bi.STATUS_PENDING,
    }


async def _prompt_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    today = now_tz().date()
    await reply_markdown(
        update.message,
        f"{render_item(_draft(context), today)}\n\nSave this item? (yes/no)")
    return AB_CONFIRM


async def ab_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    uid, uname, dname = user_info(update)
    if not _is_affirmative(update.message.text):
        await update.message.reply_text("Discarded — nothing was saved.")
        return ConversationHandler.END

    item = {**_draft(context), "id": bi.new_id(),
            "created": now_tz().date().isoformat(), "created_by": dname,
            "history": []}
    items = await storage.get_board_items()
    items.append(item)
    await storage.save_board_items(items)
    activity.log_command("addboarditem", uid, uname, dname,
                         details=f"created {item['id']} due {item['due']}")
    today = now_tz().date()
    when = _when_notices_start(item, today)
    await reply_markdown(
        update.message,
        f"✅ Saved *{md(item['action'])}* (`{item['id']}`).\n\n{when}\n\n"
        "/boarditems to see the queue.")
    return ConversationHandler.END


# ---------------------------------------------------------------------------
# /boardcalendar
# ---------------------------------------------------------------------------


@board_officer_only
async def cmd_boardcalendar(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send the pending items as an .ics file the officer can import.

    Pending only. A completed item has no deadline left to warn about, and
    exporting it would put a dead entry in the officer's calendar — the entry
    they already have simply stops being updated, which is right.
    """
    uid, uname, dname = user_info(update)
    activity.log_command("boardcalendar", uid, uname, dname)
    items = bi.pending(await storage.get_board_items())
    datable = [i for i in items if bi.due_date(i) is not None]
    if not datable:
        await update.message.reply_text(
            "Nothing pending to put on a calendar. /addboarditem to add one.")
        return

    ics_bytes = board_items_to_ics(datable, calendar_name=BOARD_CALENDAR_NAME)
    bio = io.BytesIO(ics_bytes)
    bio.name = BOARD_CALENDAR_FILENAME
    await update.message.reply_document(
        document=InputFile(bio, filename=BOARD_CALENDAR_FILENAME),
        caption=(f"🏛 {len(datable)} pending board deadline"
                 f"{'s' if len(datable) != 1 else ''}, as all-day entries with "
                 "reminders. Re-import after a change and your calendar "
                 "updates in place rather than duplicating."),
    )


# ---------------------------------------------------------------------------
# The daily notice
# ---------------------------------------------------------------------------


#: Telegram's message limit is 4096; past this, items are sent one by one.
NOTICE_TEXT_LIMIT = 4000
#: Telegram's limit on a button's callback data, in bytes.
CALLBACK_DATA_LIMIT = 64


def _notice_body(item: dict[str, Any], today: date) -> list[str]:
    """Due date, details and any untappable link — shared by both layouts."""
    due = bi.due_date(item)
    lines = [f"Due {due.isoformat() if due else '?'} — {_when(item, today)}"]
    if item.get("description"):
        lines.append(f"\n{md(item.get('description'))}")
    if item.get("url") and not is_button_url(item.get("url")):
        lines.append(f"\nLink: {md(item.get('url'))}")
    return lines


def render_notice(item: dict[str, Any], today: date) -> str:
    """The message a board officer receives about one item."""
    return "\n".join([
        "🏛 *Board deadline*\n",
        f"*{md(item.get('action'))}*\n",
        *_notice_body(item, today),
        "\n_Mark it done with the ✅ button or /boarditems._",
    ])


def render_combined_notice(items: list[dict[str, Any]], today: date) -> str:
    """One message for a morning when several items are due a notice.

    Inside the daily window every item is due every day, so three items due
    together used to mean three messages a day to each officer. `items` is
    already soonest first; the numbers match the buttons underneath.
    """
    lines = [f"🏛 *Board deadlines* — {len(items)} items, soonest first"]
    for n, item in enumerate(items, 1):
        lines.append(f"\n{_urgency(item, today)} *{n}. {md(item.get('action'))}*")
        lines.extend(_notice_body(item, today))
    lines.append("\n_Mark one done with its ✅ button or /boarditems._")
    return "\n".join(lines)


def _done_button(item: dict[str, Any], label: str) -> InlineKeyboardButton | None:
    """The ✅ button, tied to the due date this notice is about.

    The date is there because the item's id outlives the deadline: see
    _notice_is_stale. None when the data would exceed Telegram's limit (a very
    long hand-typed id) — Telegram would reject the whole message.
    """
    due = bi.due_date(item)
    if due is None or not item.get("id"):
        return None
    data = f"{CB_BOARD_PREFIX}ndone:{item['id']}:{due.isoformat()}"
    # One byte spare, for the "ndoney" button this one leads to.
    if len(data.encode()) + 1 > CALLBACK_DATA_LIMIT:
        return None
    return InlineKeyboardButton(label, callback_data=data)


def notice_markup(items: list[dict[str, Any]],
                  links: bool = True) -> InlineKeyboardMarkup | None:
    """One row per item: ✅, then 🔗 if it has a link Telegram will accept.

    Telegram rejects the ENTIRE message over an unacceptable button url, so
    only a url that passed is_button_url is used, and `links=False` leaves them
    out for the retry when Telegram refuses one anyway.
    """
    rows = []
    for n, item in enumerate(items, 1):
        many = len(items) > 1
        done = _done_button(item, f"✅ {n}. {_short(item.get('action'), 28)}"
                            if many else "✅ Mark completed")
        row = [done] if done else []
        url = is_button_url(item.get("url")) if links else None
        if url:
            row.append(InlineKeyboardButton(f"🔗 Open {n}" if many else "🔗 Open", url=url))
        if row:
            rows.append(row)
    return InlineKeyboardMarkup(rows) if rows else None


async def _send_one_notice(bot, chat_id: int, item: dict[str, Any], today: date) -> bool:
    """Send one item's notice to one officer. Whether it arrived.

    The deadline matters more than the buttons, so a refused message is retried
    without its link button, then without any.
    """
    text = render_notice(item, today)
    layouts = [notice_markup([item])]
    for fallback in (notice_markup([item], links=False), None):
        if fallback != layouts[-1]:
            layouts.append(fallback)
    for markup in layouts:
        try:
            await send_markdown(bot, chat_id, text, reply_markup=markup)
            return True
        except TelegramError as exc:
            logger.warning("Board notice to %s failed (%s): %s", chat_id,
                           "with buttons" if markup else "plain", exc)
            if isinstance(exc, Forbidden):
                return False
    return False


async def _deliver_notices(bot, chat_ids: list[int], items: list[dict[str, Any]],
                           today: date) -> set[str]:
    """Send every due item to every officer. Returns the ids that reached anyone.

    Several items go as one message. If that message is refused or too long,
    that officer gets them one by one, so one bad item can never cost the
    others their notice — and one officer blocking the bot never costs the
    other three theirs.
    """
    combined = render_combined_notice(items, today) if len(items) > 1 else ""
    reached: set[str] = set()
    for chat_id in chat_ids:
        if combined and len(combined) <= NOTICE_TEXT_LIMIT:
            try:
                await send_markdown(bot, chat_id, combined, reply_markup=notice_markup(items))
                reached |= {str(i.get("id")) for i in items}
                continue
            except Forbidden as exc:
                logger.warning("Board notice to %s failed: %s", chat_id, exc)
                continue
            except TelegramError as exc:
                logger.warning("Combined board notice to %s failed (%s); "
                               "sending the items separately.", chat_id, exc)
        for item in items:
            if await _send_one_notice(bot, chat_id, item, today):
                reached.add(str(item.get("id")))
    return reached


async def board_notice_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    """Daily at 6am: notify board officers about every item that is due a notice.

    The schedule itself lives in board_items.notice_due(). This function's only
    judgements are about delivery.

    **An item is marked notified only if at least one officer received it.** If
    every send fails — Telegram unreachable, which has happened here for 87
    minutes — the item keeps its old `last_notified` and is tried again
    tomorrow, rather than being recorded as delivered and going quiet. The cost
    of the other choice is a notice silently lost; the cost of this one is a
    possible duplicate, which is the right way round for a legal deadline.
    """
    items = await storage.get_board_items()
    if not items:
        return
    today = now_tz().date()
    due_now = [i for i in bi.pending(items) if bi.notice_due(i, today)]
    if not due_now:
        return

    chat_ids = await permissions.board_officer_chat_ids()
    if not chat_ids:
        # Nothing can be delivered, so nothing is marked. This is a real
        # configuration fault — obligations are being tracked and nobody is
        # being told — so it is logged at WARNING, where /stats and the ops
        # error path will surface it.
        logger.warning("%d board item(s) are due a notice but no user has "
                       "board_officer: true. Set it with /setboardofficer.",
                       len(due_now))
        return

    cycles = {str(i.get("id")): bi.due_date(i) for i in due_now}
    reached = await _deliver_notices(context.bot, chat_ids, due_now, today)
    for item_id in cycles:
        if item_id not in reached:
            logger.warning("Board notice for %s reached nobody; will retry "
                           "tomorrow.", item_id)
    sent = len(reached)
    if reached:
        # Read again: an officer can tap ✅ while the others are still being
        # sent theirs, and saving the list from before would undo it. Only an
        # item still pending for the same deadline is marked. Saved once for
        # the whole run — the file is one document.
        items = await storage.get_board_items()
        for item in bi.pending(items):
            item_id = str(item.get("id"))
            if item_id in reached and bi.due_date(item) == cycles[item_id]:
                bi.mark_notified(item, today)
        await storage.save_board_items(items)
    activity.log_command("board_notices", 0, None, "system",
                         details=f"{sent}/{len(due_now)} item(s) to "
                                 f"{len(chat_ids)} officer(s)")
    logger.info("Board notices: %d of %d due item(s) delivered to %d officer(s).",
                sent, len(due_now), len(chat_ids))


async def purge_deleted_board_items() -> int:
    """Drop soft-deleted items past their retention window. Called daily."""
    items = await storage.get_board_items()
    keep = bi.purge_deleted(items, now_tz().date())
    removed = len(items) - len(keep)
    if removed:
        await storage.save_board_items(keep)
        logger.info("Purged %d board item(s) deleted more than %d days ago.",
                    removed, bi.DELETED_PURGE_AFTER_DAYS)
    return removed


# ---------------------------------------------------------------------------
# /setboardofficer
# ---------------------------------------------------------------------------


def _officer_keyboard(users: list[dict[str, Any]]) -> InlineKeyboardMarkup:
    rows = []
    for user in users[:OFFICER_PICKER_LIMIT]:
        mark = "✅ " if user.get("board_officer") is True else "▫️ "
        name = _short(user.get("display_name") or user.get("username")
                      or user.get("chat_id"), 50)
        rows.append([InlineKeyboardButton(
            mark + name,
            callback_data=f"{CB_BOFF_PREFIX}toggle:{user.get('chat_id')}")])
    rows.append([InlineKeyboardButton("Done", callback_data=f"{CB_BOFF_PREFIX}done")])
    return InlineKeyboardMarkup(rows)


def _sorted_users(users: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(users, key=lambda u: str(u.get("display_name")
                                           or u.get("username") or "").lower())


def _officer_prompt(users: list[dict[str, Any]]) -> str:
    text = ("🏛 *Board officers*\n\nTap a name to turn the flag on or off. "
            "Officers can see and manage board items; nobody else can.")
    if len(users) > OFFICER_PICKER_LIMIT:
        text += (f"\n\n⚠️ Showing the first {OFFICER_PICKER_LIMIT} of "
                 f"{len(users)} registered users.")
    return text


@admin_only
async def cmd_setboardofficer(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Toggle the board_officer flag. ADMIN-gated, deliberately — see module docstring."""
    uid, uname, dname = user_info(update)
    activity.log_command("setboardofficer", uid, uname, dname)
    users = _sorted_users(await storage.get_all_users())
    if not users:
        await update.message.reply_text("No registered users yet.")
        return
    await reply_markdown(update.message, _officer_prompt(users),
                         reply_markup=_officer_keyboard(users))


async def board_officer_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await _answer_cb(query)
    if not permissions.is_admin(update):
        await edit_markdown(query, "⛔ Unknown command.")
        return
    uid, uname, dname = user_info(update)
    action = query.data[len(CB_BOFF_PREFIX):]

    if action == "done":
        names = await permissions.board_officer_names()
        listed = "\n".join(f"• {md(n)}" for n in sorted(names)) or "_nobody_"
        await edit_markdown(query, f"🏛 *Board officers*\n\n{listed}")
        return

    if not action.startswith("toggle:"):
        return
    try:
        target = int(action.split(":", 1)[1])
    except ValueError:
        return

    users = await storage.get_all_users()
    record = next((u for u in users if u.get("chat_id") == target), None)
    if record is None:
        return
    # Written as a real boolean, never a string: is_board_officer() checks
    # `is True`, so a "true" stored here would read as not-an-officer.
    now_officer = record.get("board_officer") is not True
    if now_officer:
        record["board_officer"] = True
    else:
        # Removed rather than set to False, so a user record carries the flag
        # only while it means something.
        record.pop("board_officer", None)
    await storage.save_users(users)
    activity.log_command("setboardofficer", uid, uname, dname,
                         details=f"{target} board_officer="
                                 f"{'on' if now_officer else 'off'}")
    await query.edit_message_reply_markup(
        reply_markup=_officer_keyboard(_sorted_users(users)))


# ---------------------------------------------------------------------------
# Conversation assembly
# ---------------------------------------------------------------------------
#
# Built here rather than in bot.main(). See handlers/events_admin.py for why
# these are functions and not module-level constants, and why allow_reentry is
# set on both.


def _skippable(skip_callback, value_callback) -> list:
    """An optional step: /skip to leave it unset, or type a value.

    The /skip CommandHandler must come FIRST. The message handler is
    TEXT & ~COMMAND so it would not match /skip anyway, but relying on that
    puts the behaviour of this step in the filter rather than in the order,
    and the order is what reads correctly.
    """
    return [
        CommandHandler("skip", skip_callback),
        MessageHandler(filters.TEXT & ~filters.COMMAND, value_callback),
    ]


def board_items_conversation() -> ConversationHandler:
    """/boarditems — the pending queue, with drill-down and edit actions.

    The callback router is an ENTRY POINT as well as a state handler.
    user_data does not survive a restart and every deploy restarts the bot, so
    without this a keyboard already on an officer's screen would go dead:
    tapping it would do nothing at all — no error, no reply. As an entry point
    the tap re-enters the conversation at the right place instead.
    """
    return ConversationHandler(
        entry_points=[
            CommandHandler("boarditems", cmd_boarditems),
            CallbackQueryHandler(board_callback,
                                 pattern=f"^{re.escape(CB_BOARD_PREFIX)}"),
        ],
        states={
            BI_MENU: [CallbackQueryHandler(
                board_callback, pattern=f"^{re.escape(CB_BOARD_PREFIX)}")],
            BI_EDIT_VALUE: _skippable(bi_skip_edit, bi_edit_value),
            BI_NEXT_DUE: _skippable(bi_skip_next_due, bi_next_due),
        },
        fallbacks=[CommandHandler("cancel", cancel_conversation)],
        allow_reentry=True,
    )


def add_board_item_conversation() -> ConversationHandler:
    """/addboarditem — action and due date are required; the rest are optional.

    Notify-days, description and URL are each skippable, so an officer can add
    a bare deadline in two answers and fill the detail in later via /boarditems.
    """
    return ConversationHandler(
        entry_points=[CommandHandler("addboarditem", cmd_addboarditem)],
        states={
            AB_ACTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, ab_action)],
            AB_DUE: [MessageHandler(filters.TEXT & ~filters.COMMAND, ab_due)],
            AB_NOTIFY: _skippable(ab_skip_notify, ab_notify),
            AB_DESC: _skippable(ab_skip_desc, ab_desc),
            AB_URL: _skippable(ab_skip_url, ab_url),
            AB_CONFIRM: [MessageHandler(filters.TEXT & ~filters.COMMAND, ab_confirm)],
        },
        fallbacks=[CommandHandler("cancel", cancel_conversation)],
        allow_reentry=True,
    )
