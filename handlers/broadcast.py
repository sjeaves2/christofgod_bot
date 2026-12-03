"""/broadcast — admin sends an ad-hoc message (text or media) to selected
groups/channels and/or every individual subscriber, with retry on failures.

The target-selection states (BC_SELECT/BC_RETRY) are also re-entered by the
announcements flow so a new announcement can be pushed out on creation.
"""

from __future__ import annotations

import logging
from typing import Any

from permissions import user_info
import storage
from common import _answer_cb, send_markdown, user_lang_of, with_translate_button
from handlers.notifications import _send_media
from localization import DEFAULT_LANG, t
from settings import activity
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ChatType
from telegram.error import TelegramError
from telegram.ext import ContextTypes, ConversationHandler
from telegram.helpers import escape_markdown

logger = logging.getLogger(__name__)

# BC_MESSAGE is gone with /broadcast; these two states still drive the
# announcement push (target selection, then failure retry).
BC_SELECT, BC_RETRY = range(2)

CB_BC_PREFIX = "bc:"
BC_MAX_RETRIES = 3


async def _reconcile_registry_into_known_groups(bot) -> dict[str, Any]:
    """Ensure every valid notification_targets chat is recorded in known_groups.

    For each registry target not already tracked, fetch its real chat (title,
    type) via the API and add it to known_groups so broadcasts can show the
    group's pretty name. Invalid/unreachable ids are skipped. Returns the
    (possibly updated) known_groups map.
    """
    groups = await storage._load_known_groups()
    evdata = await storage.get_all_events_data()
    registry: dict = evdata.get("notification_targets", {}) or {}

    added = False
    for name, cid in registry.items():
        if str(cid) in groups:
            continue
        try:
            chat = await bot.get_chat(cid)
        except TelegramError as exc:
            logger.warning("notification_targets '%s' (%s) not reachable: %s", name, cid, exc)
            continue
        if chat.type in (ChatType.GROUP, ChatType.SUPERGROUP, ChatType.CHANNEL):
            groups[str(chat.id)] = {
                "chat_id": chat.id,
                "title": chat.title or name,
                "type": str(chat.type),
                "status": "member",
            }
            added = True
    if added:
        await storage._save_known_groups(groups)
    return groups


async def _broadcast_target_options(bot, lang: str = DEFAULT_LANG) -> list[dict[str, Any]]:
    """Build the selectable target list from known groups (using their pretty
    titles), plus any registry target we couldn't resolve, plus individual subscribers.

    Each option: {"key": str, "kind": "all"|"group", "chat_id": ..., "label": str}.
    """
    options: list[dict[str, Any]] = [
        {"key": "all", "kind": "all", "chat_id": None,
         "label": t("bcast_individual_subscribers", lang)}
    ]
    seen: set[str] = set()

    # Pull titles for any configured targets we haven't recorded yet.
    groups = await _reconcile_registry_into_known_groups(bot)
    for g in groups.values():
        cid = g.get("chat_id")
        k = str(cid)
        if k in seen:
            continue
        seen.add(k)
        options.append({"key": k, "kind": "group", "chat_id": cid,
                        "label": g.get("title") or k})

    # Registry targets that couldn't be resolved to a title — still offer them,
    # labelled with the registry name so they remain selectable.
    evdata = await storage.get_all_events_data()
    registry: dict = evdata.get("notification_targets", {}) or {}
    for name, cid in registry.items():
        k = str(cid)
        if k in seen:
            continue
        seen.add(k)
        options.append({"key": k, "kind": "group", "chat_id": cid, "label": name})

    return options


def _append_sender(body: str, sender_name: str) -> str:
    """Append a '— posted by <name>' attribution line to a broadcast body/caption."""
    footer = f"— posted by {escape_markdown(sender_name, version=1)}"
    return f"{body}\n\n{footer}" if body else footer


def _bc_keyboard(options: list[dict], selected: set[str]) -> InlineKeyboardMarkup:
    rows = []
    for opt in options:
        mark = "✅ " if opt["key"] in selected else "▫️ "
        rows.append([InlineKeyboardButton(
            f"{mark}{opt['label']}", callback_data=f"{CB_BC_PREFIX}toggle:{opt['key']}"
        )])
    rows.append([InlineKeyboardButton("📤 Send now", callback_data=f"{CB_BC_PREFIX}send")])
    # Handled by handlers/announcements.py (an_schedule_start), which owns the
    # announcement record the schedule is stored on. bc_select ignores it.
    rows.append([InlineKeyboardButton("🕒 Schedule", callback_data=f"{CB_BC_PREFIX}sched")])
    rows.append([InlineKeyboardButton("✖️ Cancel", callback_data=f"{CB_BC_PREFIX}cancel")])
    return InlineKeyboardMarkup(rows)


async def bc_select(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await _answer_cb(query)
    action = query.data[len(CB_BC_PREFIX):]
    options: list[dict] = context.user_data.get("bc_options", [])
    selected: set[str] = context.user_data.get("bc_selected", set())

    if action == "cancel":
        await query.edit_message_text("Broadcast cancelled.")
        return ConversationHandler.END

    if action.startswith("toggle:"):
        key = action.split(":", 1)[1]
        if key in selected:
            selected.discard(key)
        else:
            selected.add(key)
        context.user_data["bc_selected"] = selected
        await query.edit_message_reply_markup(reply_markup=_bc_keyboard(options, selected))
        return BC_SELECT

    if action == "send":
        if not selected:
            await query.answer("Select at least one target first.", show_alert=True)
            return BC_SELECT
        # Expand selection into a concrete recipient list.
        recipients = await _bc_expand_recipients(options, selected)
        context.user_data["bc_recipients"] = recipients
        context.user_data["bc_done"] = set()
        context.user_data["bc_retries"] = 0
        await query.edit_message_text(f"Sending to {len(recipients)} recipient(s)…")
        return await _bc_attempt_and_prompt(update, context)

    return BC_SELECT


async def _bc_expand_recipients(options: list[dict], selected: set[str]) -> list[dict]:
    """Turn the selected option keys into concrete (kind, chat_id, label) recipients."""
    recipients: list[dict] = []
    seen: set = set()
    opt_by_key = {o["key"]: o for o in options}
    for key in selected:
        opt = opt_by_key.get(key)
        if not opt:
            continue
        if opt["kind"] == "all":
            for u in await storage.get_all_users():
                cid = u["chat_id"]
                if cid in seen:
                    continue
                seen.add(cid)
                # lang rides along so the send can offer this member a
                # Translate button; a group recipient has no language.
                recipients.append({"kind": "user", "chat_id": cid,
                                   "label": u.get("display_name") or str(cid),
                                   "lang": user_lang_of(u)})
        else:
            cid = opt["chat_id"]
            if cid in seen:
                continue
            seen.add(cid)
            recipients.append({"kind": "group", "chat_id": cid, "label": opt["label"]})
    return recipients


async def send_one(bot, r: dict, message: str, media: dict | None,
                   shared_markup, translatable: dict | None) -> None:
    """Deliver one push to one recipient. Raises TelegramError on failure.

    *media* is {"kind", "file_id", "caption"} or None for a text push.
    *shared_markup* is the announcement's link button, or None.
    *translatable* is {"lang": source language, "text": what to translate}
    for an announcement, or None.

    Shared by the interactive push (_bc_send_pending) and the scheduled one
    (handlers/announcements.py), so a scheduled announcement arrives exactly
    as one sent by hand would.
    """
    markup = shared_markup
    # A Translate button only on a DM: in a group, one member's language
    # would choose the button every member sees.
    if translatable and r.get("kind") == "user" and r.get("lang"):
        markup = with_translate_button(shared_markup, translatable["text"],
                                       translatable["lang"], r["lang"])
    if media:
        await _send_media(bot, r["chat_id"], media["kind"], media["file_id"],
                          caption=media["caption"] or None,
                          reply_markup=markup if media["caption"] else None)
    else:
        await send_markdown(bot, r["chat_id"], message, reply_markup=markup)


async def _bc_send_pending(bot, context) -> list[dict]:
    """Send the message/media to all recipients not yet delivered. Returns failures."""
    media: dict | None = context.user_data.get("bc_media")
    # An announcement may carry a link, shown as a button. None for a plain
    # /broadcast, and for a media send whose caption went elsewhere.
    shared_markup = context.user_data.get("bc_markup")
    # {"lang": source language, "text": what to translate} for an announcement;
    # absent for anything else. Set (or popped) on every announcement push, so
    # a previous push's text can never ride on this one.
    translatable: dict | None = context.user_data.get("bc_translate")
    message: str = context.user_data.get("bc_message", "")
    recipients: list[dict] = context.user_data["bc_recipients"]
    done: set = context.user_data["bc_done"]
    failures: list[dict] = []
    for r in recipients:
        if r["chat_id"] in done:
            continue
        try:
            await send_one(bot, r, message, media, shared_markup, translatable)
            done.add(r["chat_id"])
        except TelegramError as exc:
            failures.append(r)
            logger.warning("Broadcast send failed for %s (%s): %s",
                           r["label"], r["chat_id"], exc)
    context.user_data["bc_done"] = done
    return failures


async def _bc_attempt_and_prompt(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Send the pending recipients once, then report / prompt for retry."""
    bot = context.application.bot
    failures = await _bc_send_pending(bot, context)
    total = len(context.user_data["bc_recipients"])
    sent = len(context.user_data["bc_done"])
    chat_id = update.effective_chat.id

    uid, uname, dname = user_info(update)
    activity.log_command(
        "broadcast", uid, uname, dname,
        details=f"sent={sent}/{total}, failures={len(failures)}",
    )
    logger.info("Broadcast: delivered=%d/%d, failures=%d", sent, total, len(failures))

    if not failures:
        await bot.send_message(chat_id, f"✅ Broadcast delivered to all {total} recipient(s).")
        return ConversationHandler.END

    retries = context.user_data["bc_retries"]
    failed_labels = ", ".join(f["label"] for f in failures[:10])
    more = "" if len(failures) <= 10 else f" (+{len(failures) - 10} more)"
    summary = (
        f"⚠️ Delivered to {sent}/{total}. "
        f"{len(failures)} failed: {failed_labels}{more}."
    )
    if retries >= BC_MAX_RETRIES:
        await bot.send_message(
            chat_id, summary + f"\n\nRetry limit ({BC_MAX_RETRIES}) reached. Stopping."
        )
        return ConversationHandler.END

    kb = InlineKeyboardMarkup([[
        InlineKeyboardButton("🔁 Retry", callback_data=f"{CB_BC_PREFIX}retry:yes"),
        InlineKeyboardButton("🛑 Stop", callback_data=f"{CB_BC_PREFIX}retry:no"),
    ]])
    await bot.send_message(
        chat_id,
        summary + f"\n\nRetry the {len(failures)} failed recipient(s)? "
        f"(attempt {retries + 1} of {BC_MAX_RETRIES})",
        reply_markup=kb,
    )
    return BC_RETRY


async def bc_retry(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await _answer_cb(query)
    action = query.data[len(CB_BC_PREFIX):]
    if action == "retry:no":
        sent = len(context.user_data["bc_done"])
        total = len(context.user_data["bc_recipients"])
        await query.edit_message_text(
            f"Stopped. Broadcast delivered to {sent}/{total} recipient(s)."
        )
        return ConversationHandler.END

    # retry:yes
    context.user_data["bc_retries"] += 1
    await query.edit_message_text(
        f"Retrying… (attempt {context.user_data['bc_retries']} of {BC_MAX_RETRIES})"
    )
    return await _bc_attempt_and_prompt(update, context)


