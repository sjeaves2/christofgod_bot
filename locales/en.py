"""English (en) strings."""

STRINGS: dict[str, str] = {
    # -- welcome / help --
    "welcome": (
        "👋 Welcome to *{bot_name}*!\n\n"
        "I send reminders for God's Holy Convocations, special services, "
        "and events.\n\n{commands}"
    ),
    "user_commands": (
        "*Available commands:*\n"
        "/help — show this message\n"
        "/menu — show the button menu\n"
        "/events — upcoming events (next 30 days)\n"
        "/exportcalendar — download an ICS calendar file\n"
        "/appointment — request a meeting with a church official\n"
        "/myappointments — list your appointments\n"
        "/cancelappointment — cancel a pending or confirmed appointment\n"
        "/reschedule — propose a new time for an upcoming appointment\n"
        "/settimezone — set your time zone for displayed times\n"
        "/language — choose your language\n"
        "/notifications — choose which reminders you receive\n"
        "/prayer — submit a prayer request\n"
        "/privacy — what the bot stores about you\n"
        "/donate — support the congregation with a gift\n"
        "/announcements — view current announcements\n"
        "/stop — unsubscribe from notifications"
    ),
    "start_menu_hint": "Tap a button below to get started, or send /help to see every command.",
    "digest_festival_passover": "Passover and the Feast of Unleavened Bread",
    "digest_festival_shavuot": "Shavuot",
    "digest_festival_high_holy_days": "the High Holy Days",
    "digest_and": " and ",
    "digest_heads_up_title": "🗓 *Coming up in three weeks: {festival}*",
    "digest_heads_up_intro": "Here are the services, so you can plan ahead:",
    "digest_weekly_title": "🗓 *This week: {festival}*",
    "digest_weekly_intro": "Services in the coming week (⭐️ marks the festival services):",
    "digest_footer": "You'll still get the usual reminder before each service.",
    "menu_prompt": "What would you like to do?",
    "menu_btn_events": "📅 Events",
    "menu_btn_announcements": "📢 Announcements",
    "menu_btn_appointment": "🗓 Book an appointment",
    "menu_btn_myappointments": "📋 My appointments",
    "menu_btn_prayer": "🙏 Prayer request",
    "menu_btn_donate": "💝 Donate",
    "menu_btn_settings": "⚙️ Settings",
    "menu_btn_help": "❓ Help",
    "menu_btn_language": "🌐 Language",
    "menu_btn_timezone": "🕒 Time zone",
    "menu_btn_notifications": "🔔 Notifications",
    "menu_btn_privacy": "🔒 Privacy",
    "menu_btn_back": "⬅️ Back",
    "share_contact_prompt": (
        "To personalise your experience, please share your contact "
        "(tap the button below). You can tap Skip if you prefer not to."
    ),
    "share_contact_button": "📱 Share my contact",
    "unsubscribed": "You have been unsubscribed. Send /start to re-subscribe.",
    "bcast_individual_subscribers": "Individual subscribers",

    # -- events --
    "events_header": "*Upcoming Events (next 30 days):*\n",
    "events_none": "No events in the next 30 days.",

    # -- my appointments --
    "myappts_header": "*Your Appointments:*",
    "myappts_none": "You have no appointments on record.",
    "section_upcoming": "\n*Upcoming:*",
    "section_past": "\n*Past:*",
    "myappts_btn_reschedule": "📅 Reschedule {n}",
    "myappts_btn_cancel": "❌ Cancel {n}",
    "myappts_actions_hint": "Use the buttons below to reschedule or cancel.",
    "myappts_no_longer": "That appointment can no longer be changed.",
    "myappts_yes_cancel": "Yes, cancel it",
    "myappts_no_keep": "No, keep it",
    "appt_line": "• With: {counterparty}\n   {when} — *{status}*\n   _ID: {id}_",

    "action_cancelled": "✖️ Cancelled. Nothing was saved or sent.",
    # -- cancel appointment --
    "cancel_none": "You have no active appointments to cancel.",
    "cancel_list_header": "*Your Active Appointments:*\nChoose one to cancel:",
    "cancel_confirm_prompt": (
        "Cancel appointment with *{official}* on {when}?\n\n"
        "Tap ✅ Yes to confirm the cancellation, or ✖️ No to keep it."
    ),
    "cancel_aborted": "Cancellation aborted.",
    "cancel_past": "That appointment has already taken place and can't be cancelled.",

    # -- reschedule appointment --
    "resched_none": "You have no upcoming appointments to reschedule.",
    "resched_list_header": "*Reschedule an Appointment*\nChoose one to reschedule:",
    "resched_no_longer": "That appointment can no longer be rescheduled.",
    "resched_sent": (
        "✅ Your reschedule request has been sent. You'll be notified when it's accepted or "
        "declined."
    ),
    "cancel_done_by_official_to_user": (
        "❌ Your appointment (ID: `{id}`) with *{official}* "
        "has been cancelled by the official."
    ),
    "cancel_done_official_ack": (
        "✅ Appointment `{id}` cancelled. The requester has been notified."
    ),
    "cancel_done_requester_ack": "✅ Appointment `{id}` cancelled.",
    "cancel_done_requester_ack_notified": (
        "✅ Appointment `{id}` cancelled. The official has been notified."
    ),

    # -- appointment request flow --
    "appt_choose_official": "*Request an Appointment*\n\nWho would you like to meet with?",
    "appt_invalid_number": "Invalid selection.",
    "appt_limit_reached": (
        "You've reached the limit of {max} appointments with {official} "
        "in any {days}-day period.\n\n"
        "Please choose a date outside that window, or cancel an existing "
        "appointment with /cancelappointment."
    ),
    "appt_pick_day": (
        "Choose a day for your meeting with *{official}*.\n"
        "Times are shown in your time zone ({tz})."
    ),
    "appt_pick_time": "*{official}* — {day}\n\nChoose a time ({tz}):",
    "appt_no_days": (
        "There are no free times with *{official}* in the next {months} months. "
        "Please speak to the church office."
    ),
    "appt_slot_gone": "⚠️ That time is no longer available. Please choose another.",
    "appt_tap_hint": (
        "Please use the buttons above to choose a day and time, "
        "or send /cancel to stop."
    ),
    "appt_stale_buttons": (
        "⚠️ Those buttons are out of date. "
        "Send /appointment to start a new request."
    ),
    "appt_picker_closed": (
        "No new time was chosen, so nothing has changed. "
        "(/cancelappointment cancels an appointment altogether.)"
    ),
    "appt_chosen": "*{official}* — {when}",
    "appt_btn_calendar": "◀️ Calendar",
    "appt_btn_send": "✅ Send request",
    "appt_btn_cancel": "✖️ Cancel",
    "appt_ask_desc": "Brief description of the meeting purpose (128 characters max):",
    "appt_summary": (
        "*Appointment Request Summary:*\n"
        "With: {official}\n"
        "When: {when}\n"
        "Description: {desc}\n\n"
        "Send this request?"
    ),
    "appt_confirm_tap_hint": (
        "Please tap ✅ Send request or ✖️ Cancel under the summary above."
    ),
    "appt_request_cancelled": "Request cancelled.",
    "appt_overlap_not_submitted": (
        "That time overlaps your appointment with {official} "
        "(ID: `{id}`). Request not submitted."
    ),
    "appt_limit_not_submitted": (
        "You've reached the limit of {max} appointments with {official} "
        "in any {days}-day period. Request not submitted."
    ),
    "appt_cooldown": (
        "⏳ You've just made an appointment change. Please wait about "
        "{seconds} more second(s) before submitting another request."
    ),
    "appt_too_many_pending": (
        "📋 You already have {max} pending request(s) awaiting a response. "
        "Please wait for one to be confirmed or declined before submitting another."
    ),
    "appt_submitted": (
        "✅ *Request submitted!* (ID: `{id}`)\n"
        "I will notify you when your request is accepted, declined, "
        "or a new time is suggested."
    ),
    "appt_confirmed_user": (
        "✅ *Your appointment (ID: `{id}`) has been confirmed!*\n"
        "With: {official}\n"
        "When: {when}\n\n"
        "An ICS calendar file is attached."
    ),
    "appt_ics_caption": "Import this file into your calendar app.",

    # -- notifications --
    "notif_reminder_title": "🔔 *Reminder: {name}*",
    "notif_service_begins": "Service begins: {when}",
    "notif_join": "🔗 Join: {url}",
    "ann_link_button": "🔗 Open link",
    "translate_button": "🌐 Translate",
    "translate_button_titled": "🌐 Translate: {title}",
    "notif_join_button": "🔗 Join the service",
    "notif_announcements_header": "⚠️ *Announcements:*",

    # -- /settimezone --
    "tz_prompt": (
        "*Set Your Time Zone*\n\n"
        "Tap a zone below, or type any IANA zone name "
        "(e.g. `America/New_York`):"
    ),
    "tz_invalid": "That isn't a recognised time zone. Please try again (or /cancel):",
    "tz_set": "✅ Your time zone is set to *{tz}*.\nCurrent local time: {now}",

    # -- /language --
    "lang_prompt": "*Choose Your Language*",
    "lang_set": "✅ Language set to *{language}*.",

    # -- /notifications (opt-in personal reminders) --
    "notif_cat_convocations": "Sabbath and other Holy Convocations",
    "notif_cat_sunday_prayer": "Sunday Morning Prayer",
    "notif_cat_special": "Special events",
    "notif_prefs_prompt": (
        "*Personal Reminders*\n\n"
        "Choose which reminders you'd like sent to you directly. "
        "This is handy if you're not in a church group chat. "
        "Tap to turn each on/off, then tap Done."
    ),
    "notif_prefs_done": "✔️ Done",
    "notif_prefs_none": (
        "You've turned off all personal reminders. "
        "You can turn them back on any time with /notifications."
    ),
    "notif_prefs_saved": "✅ You'll receive personal reminders for:\n{list}",

    # -- /help topics --
    "help_topic_hint": (
        "For details on a command, send `/help <command>` (e.g. `/help appointment`)."
    ),
    "help_unknown_topic": "I don't have help for that. Try one of: {topics}",
    "prayer_rate_limited": (
        "🙏 So that every request receives the attention it deserves, there is a "
        "short wait between prayer requests.\n\nYou can send another at {when}.\n\n"
        "If this is urgent, please contact a minister directly."
    ),
    "group_nudge": (
        "Let's keep this out of the group chat — message me privately and "
        "I'll answer there."
    ),
    "group_nudge_button": "Open a private chat",
    "edited_message_ignored": (
        "I don't act on edited messages. Please send it again as a new message."
    ),
    "unknown_command": (
        "{command} is not a valid command. "
        "Please type /help to see the available commands."
    ),
    "help_appointment": (
        "*/appointment* — Request a meeting with a church official.\n\n"
        "Pick the official, then tap a day on the calendar and a time. Times are "
        "shown in your own time zone, and only free office hours are offered; feast "
        "days and US federal holidays are closed. They (or their proxy) will confirm, "
        "decline, or suggest a different time. Once confirmed you get a calendar file."
    ),
    "help_myappointments": (
        "*/myappointments* — List your upcoming and past appointments and their status. "
        "Each upcoming one has buttons to reschedule or cancel it."
    ),
    "help_cancelappointment": (
        "*/cancelappointment* — Cancel an upcoming appointment. Pick it from the "
        "list and confirm. The other party is notified. Past appointments can't be cancelled."
    ),
    "help_reschedule": (
        "*/reschedule* — Propose a new time for an upcoming appointment. Pick it, tap a "
        "new day and time, and the other party accepts or declines. If declined, the "
        "original time is kept. (The Reschedule button in /myappointments does the same.)"
    ),
    "help_events": (
        "*/events* — Show upcoming convocations, services and events for the next 30 days, "
        "with any join links."
    ),
    "help_exportcalendar": (
        "*/exportcalendar* — Download an ICS calendar file of upcoming events to import "
        "into your calendar app."
    ),
    "help_settimezone": (
        "*/settimezone* — Set your time zone so dates and times are shown in your local time. "
        "Tap a common zone or type any IANA name (e.g. `America/New_York`)."
    ),
    "help_language": "*/language* — Choose the language the bot uses when talking to you.",
    "help_notifications": (
        "*/notifications* — Choose which reminders you receive as personal messages "
        "(Sabbath and Holy Convocations, Sunday Morning Prayer, Special events). Useful "
        "if you're not in a church group chat."
    ),
    "help_prayer": (
        "*/prayer* — Send a prayer request to the ministry's leadership. Say what "
        "kind of prayer you need, who it is for, and any date that matters. Your "
        "request is shared only with the leadership, and its text is deleted once "
        "it has been answered."
    ),
    "help_privacy": (
        "*/privacy* — What the bot stores about you, who can see it, how long "
        "it is kept, and how to have it removed. Send /stop to delete your "
        "registration at any time."
    ),
    "help_donate": (
        "*/donate* — Support the congregation with a gift. Opens a secure giving "
        "page where you can contribute."
    ),

    # -- /prayer --
    "prayer_prompt": (
        "🙏 *Prayer Request*\n\n"
        "Please share what you would like prayer for. It helps to include:\n\n"
        "• *What kind of prayer* — health, finances, comfort, hope, wisdom, "
        "guidance, general well-being\n"
        "• *Who it is for* — yourself, a family member, a friend\n"
        "• *Any date that matters* — a surgery, a court date, an interview\n\n"
        "Share whatever details you are comfortable sharing, up to {limit} "
        "characters. Your request is private: it is shared only with the "
        "ministry's leadership, and with no one else.\n\n"
        "Send /cancel at any time to stop."
    ),
    "prayer_empty": "Please send the text of your prayer request, or /cancel.",
    "prayer_too_long": (
        "That is {actual} characters; the limit is {limit}. "
        "Please shorten it a little and send it again."
    ),
    "prayer_confirm": (
        "Please check your request:\n\n"
        "{request}\n\n"
        "Send *yes* to submit it, *modify* to change it, or *cancel* to discard it."
    ),
    "prayer_confirm_unclear": (
        "Please send *yes* to submit, *modify* to change it, or *cancel*."
    ),
    "prayer_modify": (
        "Here is what you wrote. Copy it, make your changes, and send it back:\n\n"
        "```\n{request}\n```"
    ),
    "prayer_cancelled": "Your prayer request has been discarded. Nothing was sent.",
    "prayer_received": (
        "🙏 *Your request has been received.*\n\n"
        "It has been placed before the ministry's leadership, and it is being "
        "carried in prayer.\n\n"
        "_God is our refuge and strength, a very present help in trouble._ "
        "Your help cometh from the LORD, and the effectual fervent prayer of a "
        "righteous man availeth much.\n\n"
        "Be assured that you have been heard — by us, and by Him.\n\n"
        "Your reference is `{request_id}`."
    ),
    "prayer_response_intro": (
        "🙏 *A response to your prayer request*\n\n"
        "In response to the prayer request you submitted on {date} "
        "(`{request_id}`), the ministry's leadership sends you the following:"
    ),
    # -- /privacy --
    "privacy_message": (
        "🔒 *Privacy*\n\n"
        "This bot stores your Telegram name, your settings, and any meeting "
        "requests you make. It does not read ordinary group conversation, and "
        "it never shares your information outside the ministry's leadership.\n\n"
        "Send /stop at any time to delete your registration.\n\n"
        "Tap below for the full policy."
    ),
    "privacy_button": "Read the privacy policy",
    # -- /donate --
    "donate_message": (
        "🙏 *Support Christ of God Ministries*\n\n"
        "Your generosity helps sustain our ministry and outreach. "
        "If you'd like to contribute, tap the button below — "
        "thank you, and may The LORD bless you!"
    ),
    "donate_button": "💝 Donate now",
    "donate_not_configured": (
        "Online giving isn't set up yet. Please speak with Elder L. "
        "Williams about ways to contribute."
    ),

    # -- /announcements --
    "ann_header": "📣 *Announcements*",
    "ann_none": "There are no announcements right now.",
    "ann_until": "_Valid through {date}_",
    "help_announcements": (
        "*/announcements* — View the congregation's current announcements. "
        "Each one is shown until its expiration date passes."
    ),

    # -- appointment reminder DMs --
    "appt_reminder_user": (
        "⏰ *Appointment reminder*\n\n"
        "Your appointment with *{counterparty}* is {when}.\n_ID: {id}_"
    ),
    "appt_reminder_official": (
        "⏰ *Appointment reminder*\n\n"
        "Your appointment with *{counterparty}* is {when}.\n_ID: {id}_"
    ),

    # -- appointment statuses --
    "status_pending": "pending",
    "status_confirmed": "confirmed",
    "status_counter_proposed": "time proposed",
    "status_cancelled": "cancelled",
    "status_declined": "declined",
}
