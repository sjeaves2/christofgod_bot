# Christ of God Bot

**[Privacy Policy](PRIVACY.md)** — what the bot stores about members, who can see it, how long it is kept, and how to have it removed.

A Telegram bot for the Christ of God Ministries congregation that sends automated reminders for
Hebrew-calendar convocations and special services, manages appointment requests between
congregants and church officials, and provides administrators with tools for calendar
and member management.

---

## Features

### Button Menu
- `/start` and `/menu` show a menu of buttons, so members don't need to type commands:
  📅 Events, 📢 Announcements, 🗓 Book an appointment, 📋 My appointments,
  🙏 Prayer request, 💝 Donate, ❓ Help, and ⚙️ Settings (language, time zone,
  notifications, privacy)
- Each button does exactly what its command does; `/help` still lists every command

### Event Notifications
- Automatically computes upcoming **God's Holy Convocations** from the Hebrew calendar
  and sends reminders 90 minutes before each service
- Reminders go to the church's group chats, and to any member who turns them on
  with `/notifications`, in that member's own time zone and language
- Covers all annual convocations: Passover, Feast of Unleavened Bread, Shavuot,
  Rosh Hashanah, Yom Kippur, and Succoth (Feast of Tabernacles)
- Sends weekly **Sabbath Eve** (Friday 6:00 PM) and **Sabbath Morning** (Saturday 11:00 AM) reminders
- Sends weekly **Sunday Morning Prayer** reminders 12 hours in advance (Saturday 6:00 PM)
- Supports administrator-added **special events** on a one-time or recurring basis
- Urgent announcements (e.g. venue changes) can be attached to any service and are
  included in the outgoing notification
- **Festival digests** for Passover and the Feast of Unleavened Bread, Shavuot, and
  the High Holy Days: a heads-up three weeks before each festival listing all its
  services, and a list every Sunday at 9:00 AM in festival weeks of every service
  in the week ahead (festival services marked ⭐️). Sent to the festival's group
  chats and to members who turned on Holy Convocation reminders

### Appointment Requests
- Congregants can request a meeting with a church official through the bot
- They pick a day from a **month calendar** and a time from buttons, shown in
  their own time zone, type a short purpose, and tap **✅ Send request** on the
  summary
- Only free office hours are offered: by default Monday–Thursday 9:00–5:00 and
  Friday 9:00–1:00 (before the Sabbath), church time, in 30-minute slots.
  Weekday feast days and US federal holidays are closed, and so is any time the
  official or the member is already booked. `appointments.hours` in
  `config/config.yaml` can change the hours
- The request includes the user's display name and profile photo (if available)
- Officials receive the request with **Confirm / Suggest time / Decline** options;
  suggesting a time uses the same calendar
- If an official suggests a different time, the user is notified and can accept
  or suggest another
- Every time in these messages is shown in the reader's own time zone (set with
  `/settimezone`), or church time if they haven't set one
- An official can't be booked into two confirmed appointments at once
- Once both parties agree, each receives a confirmation and an **ICS calendar file**
  to import into their personal calendar app
- `/myappointments` lists every appointment, with **Reschedule** and **Cancel**
  buttons on each upcoming one (`/reschedule` and `/cancelappointment` still work)
- Both parties get a reminder 24 hours and 2 hours before a confirmed appointment
- Officials can let named proxies answer requests for them
  (`/enable_appt_proxies`)
- Every request is assigned a unique ID for tracking

### Prayer Requests
- `/prayer` sends a private prayer request to the ministry's leadership. Only
  admins marked `prayer: true` see or answer it
- The member gets an acknowledgement, and later the leadership's reply
- What the member wrote is deleted as soon as the request is answered or
  dismissed

### Announcements
- Admins create announcements with an optional photo or document and an
  expiration date, and can push each one to the church's groups, to every
  member, or both
- The push can go out now or be **scheduled**: pick a day and time (church
  time) from buttons. A scheduled announcement stays out of `/announcements`
  until it is sent, survives a bot restart, and can be cancelled with
  `/delannouncement`. The admin who scheduled it gets a message once it has
  gone out, including anyone it could not reach
- `/announcements` shows the current ones. A member whose language differs gets
  a **Translate** button, which opens Google Translate on their own device

### Worship Song Lists
- `/songlist` (admins) builds a worship song list from Apple Music. Paste the
  whole list at once or add one song at a time, check each match with a
  preview clip, then send the finished list, with links, to another member

### Languages and Time Zones
- The bot speaks **English, Spanish, French and isiZulu**; each member picks
  theirs with `/language`
- `/settimezone` shows every date and time in the member's own time zone;
  until they set one, the church's is used

### Board Compliance
- Board officers track the corporation's filing and renewal deadlines with
  `/boarditems` and `/addboarditem`, and can download them as a calendar file
- The bot sends each officer daily notices as a deadline approaches
- Items due a notice on the same morning arrive as one message, and each has a
  **✅ button** to mark it completed. The button is tied to that deadline, so an old
  notice can't complete the next renewal
- When an officer completes, deletes or edits an item, or sets its next due date,
  the other officers are told

### Calendar Export
- Users can download an **ICS file** containing all upcoming events (convocations,
  special services, and recurring events) for import into Apple Calendar, Google
  Calendar, Outlook, or any standard calendar app

### Admin Tools
- Add, modify, or delete special events through guided bot conversations
- Attach urgent announcements to convocation services without deleting them
- Set the join link for a convocation or Sabbath service (`/setservicelink`)
- Usage and system statistics (`/stats`)
- A nightly backup of the bot's data, sent to the operations admins, or one on
  demand with `/backup`
- View a formatted list of all events in the next 30 days, including notification times
- Get a count of registered users
- List all registered users by display name and username; automatically generates a
  **PDF file** when the list exceeds 100 users

### Access Control
- Admin commands are restricted to users listed in `config/admins.yaml`
- Admins and officials can be identified by **Telegram username, phone number, or both**
- Users who are phone-number-only (no Telegram username) are identified when they
  share their contact via a one-time prompt on `/start`
- Prayer requests and board items have their own, narrower roles (`prayer: true`
  in `admins.yaml`, and the board-officer flag set with `/setboardofficer`)
- Non-admins who attempt admin commands see an "Unknown command" response, and
  `/help` lists only the commands each person can use
- `/privacy` and [PRIVACY.md](PRIVACY.md) explain what is stored; `/stop`
  deletes a member's registration

### Activity Logging
- Every command, new user registration, and unsubscription is written to a
  human-readable activity log
- Log entries include timestamp, display name, username, and relevant details
- Log records are retained for **six months** and pruned automatically

---

## Convocation Schedule

Convocation events follow the Hebrew calendar. Service times and notification windows:

| Convocation | Hebrew Date | Service | Time | Notification |
|---|---|---|---|---|
| Sabbath | Every Friday | Eve | 6:00 PM | 90 min before |
| Sabbath | Every Saturday | Morning | 11:00 AM | 90 min before |
| Passover | Abib 14 | at Even | 3:00 PM | 90 min before |
| Feast of Unleavened Bread | Abib 15 | Opening Day | 11:00 AM | 90 min before |
| Feast of Unleavened Bread | Abib 21 | Closing Eve | 6:00 PM | 90 min before |
| Feast of Unleavened Bread | Abib 21 | Closing Day | 11:00 AM | 90 min before |
| Shavuot | Sivan 6 | Eve | 6:00 PM | 90 min before |
| Shavuot | Sivan 6 | Morning | 11:00 AM | 90 min before |
| Rosh Hashanah | Ethanim 1 | Eve | 6:00 PM | 90 min before |
| Rosh Hashanah | Ethanim 1 | Morning | 11:00 AM | 90 min before |
| Yom Kippur | Ethanim 10 | Eve | 6:00 PM | 90 min before |
| Yom Kippur | Ethanim 10 | Morning | 11:00 AM | 90 min before |
| Succoth | Ethanim 15 | Opening Eve | 6:00 PM | 90 min before |
| Succoth | Ethanim 15 | Opening Day | 11:00 AM | 90 min before |
| Succoth | Ethanim 22 | Closing Eve | 6:00 PM | 90 min before |
| Succoth | Ethanim 22 | Closing Day | 11:00 AM | 90 min before |
| Sunday Morning Prayer | Every Sunday | — | 6:00 AM | 12 hours before |

> Biblical month names are used in announcements (Abib, Ethanim) while modern Hebrew
> month names (Nisan, Tishri) are used internally for calendar library compatibility.

---

## Bot Commands

### User Commands
| Command | Description |
|---|---|
| `/start` | Register with the bot and show the button menu |
| `/menu` | Show the button menu |
| `/help` | Show available commands; `/help <command>` explains one |
| `/events` | List upcoming events in the next 30 days |
| `/exportcalendar` | Download an ICS file of all upcoming events |
| `/announcements` | View current announcements |
| `/appointment` | Request a meeting with a church official |
| `/myappointments` | List your appointments, with Reschedule and Cancel buttons |
| `/cancelappointment` | Cancel an upcoming appointment |
| `/reschedule` | Propose a new time for an upcoming appointment |
| `/prayer` | Send a private prayer request to the leadership |
| `/notifications` | Choose which reminders you receive as personal messages |
| `/settimezone` | Set your time zone for displayed times |
| `/language` | Choose your language |
| `/sharecontact` | Share your phone contact so the bot can recognise you |
| `/privacy` | What the bot stores about you |
| `/donate` | Support the congregation with a gift |
| `/stop` | Unsubscribe and delete your registration |

### Admin-Only Commands
| Command | Description |
|---|---|
| `/addevent` | Add a one-time or recurring special event |
| `/modifyevent` | Modify an existing special event |
| `/deleteevent` | Delete a special event, or add an urgent announcement to a convocation |
| `/setservicelink` | Set the join link for a convocation or Sabbath service |
| `/listevents` | View all events in the next 30 days with notification times |
| `/addannouncement` | Create an announcement and push it out now or at a scheduled time |
| `/listannouncements` | List active, scheduled and recently expired announcements |
| `/delannouncement` | Expire an announcement now, cancelling any scheduled push |
| `/songlist` | Build a worship song list and send it to a member |
| `/usercount` | Display the number of registered users |
| `/userlist` | List all registered users (PDF generated if > 100 users) |
| `/stats` | Usage and system statistics |
| `/backup` | Send a data backup now (it also runs nightly) |
| `/setboardofficer` | Turn the board-officer flag on or off for a member |
| `/adminhelp` | Show the admin command list |

### Role Commands
Shown in `/help` only to the people who can use them.

| Command | Who | Description |
|---|---|---|
| `/prayerrequests` | Prayer admins | List prayer requests waiting for a response |
| `/respondprayer` | Prayer admins | Reply to a prayer request |
| `/dismissprayer` | Prayer admins | Close a prayer request without replying |
| `/boarditems` | Board officers | Pending corporate deadlines; complete, edit or delete them |
| `/addboarditem` | Board officers | Add a filing or renewal obligation |
| `/boardcalendar` | Board officers | Download pending deadlines as a calendar file |
| `/enable_appt_proxies` | Officials | Let named proxies act on your appointment requests |

---

## Project Structure

```
christofgod_bot/
├── bot.py                  # Entry point: builds the application, registers handlers
├── handlers/               # One module per feature area
│   ├── user_basics.py      # /start, /help, /events, /settimezone, /language, admin lists
│   ├── menu.py             # /menu and the button menu under the /start welcome
│   ├── appointments.py     # Appointment requests, responses, rescheduling, /myappointments
│   ├── notifications.py    # Event reminder delivery and scheduling
│   ├── digest.py           # Festival digests: heads-up and festival-week lists
│   ├── events_admin.py     # /addevent, /modifyevent, /deleteevent
│   ├── announcements.py    # Congregation announcements
│   ├── prayer.py           # Prayer requests and prayer-admin replies
│   ├── worship.py          # /songlist — worship song lists
│   ├── broadcast.py        # Delivery to groups and members (used by announcements)
│   ├── board.py            # Board compliance items (officer commands)
│   ├── stats.py            # Operational and usage reporting for admins
│   ├── backup.py           # Nightly data backup sent to ops admins
│   └── shared.py           # Pieces every conversation needs
├── locales/                # Translated strings: en, es, fr, zu
├── settings.py             # Boot-time configuration: config.yaml, paths, logging
├── storage.py              # File-backed data stores and their accessors
├── cache.py                # File-backed in-memory cache with 60-second hot-reload
├── permissions.py          # Admins, church officials and their proxies
├── common.py               # Shared primitives used by every feature area
├── localization.py         # String lookup per language, with English fallback
├── translation.py          # Best-effort machine translation of admin-typed text
├── hebrew_calendar.py      # Hebrew-to-Gregorian date conversion
├── events.py               # Convocations merged with special and recurring events
├── appointment_slots.py    # Office hours, feast days and clashes for appointments
├── board_items.py          # Board compliance items and renewal deadlines
├── apple_music.py          # Song search against Apple's public iTunes Search API
├── song_matching.py        # Reading pasted song lists and checking matches
├── ics_generator.py        # ICS files for events, appointments and board deadlines
├── pdf_generator.py        # PDF user list generation (for lists > 100 users)
├── activity_logger.py      # Human-readable activity log with 6-month retention
├── error_reporting.py      # Exception traces on disk and alerts to ops admins
├── network_watchdog.py     # Exits on sustained loss of Telegram so systemd restarts
├── requirements.txt        # Runtime dependencies
├── requirements-dev.txt    # Adds pytest and ruff for development
├── config/                 # config.yaml, admins.yaml, officials.yaml (all gitignored;
│                           #   copy each from its .example)
├── data/                   # Runtime data stores (gitignored; see Data Files below)
├── deploy/                 # Server setup, update and backup scripts (see DEPLOY.md)
├── media/                  # Local media files for notifications and broadcasts
├── logs/                   # Bot, error and activity logs (auto-managed)
├── generated/              # Temporary ICS and PDF files
└── tests/                  # pytest suite (over 3,000 tests)
```

---

## Setup

### Prerequisites
- Python 3.12 or later (CI tests 3.12 and 3.13)
- A Telegram bot token from [@BotFather](https://t.me/BotFather)

### Installation

```bash
git clone git@github.com:sjeaves2/christofgod_bot.git
cd christofgod_bot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Configuration

**1. Copy the example config and set your bot token:**
```bash
cp config/config.yaml.example config/config.yaml
```
Then edit `config/config.yaml`:
```yaml
bot:
  token: "YOUR_BOT_TOKEN_HERE"
  timezone: "America/New_York"
```

**2. Add administrators** in `config/admins.yaml`. Copy the template first —
the file is gitignored, so a fresh checkout does not have one:
```bash
cp config/admins.yaml.example config/admins.yaml
```
Each entry may use a Telegram username, a phone number, or both:
```yaml
admins:
  - username: "your_telegram_username"
    display_name: "Your Name"

  - phone: "7575550000"       # digits only; country code optional for US/Canada
    display_name: "Pastor Name"
```
Punctuation is ignored, and for a US or Canadian number the `1` country code is
optional — `"7575550000"`, `"17575550000"` and `"+1 (757) 555-0000"` all match
the same person. Numbers outside the NANP must include their country code,
because that is what Telegram sends and nothing can infer it. Until v0.28.6
only the exact digits Telegram sent would match, so a US number written the way
this example shows it matched nothing at all.

**3. Add officials** available for appointment requests in `config/officials.yaml`,
also gitignored and also copied from its template:
```bash
cp config/officials.yaml.example config/officials.yaml
```
Leave `chat_id` out — the bot fills it in when each official runs `/start`:
```yaml
officials:
  - id: "pastor_example"
    name: "Pastor Jane Smith"
    phone: "7575550001"

  - id: "bishop_example"
    name: "Bishop John Doe"
    telegram_username: "bishopjohn"
```

> Officials must send `/start` to the bot at least once so the bot can capture
> their Telegram chat ID and forward appointment requests to them.

### Running

```bash
source .venv/bin/activate
python bot.py
```

The bot uses long polling — no web server or open port is required.

---

## Data Files

All data is stored as human-readable YAML and can be manually edited. The bot
detects file changes and reloads the cache within 60 seconds automatically.

| File | Purpose | Committed to git |
|---|---|---|
| `config/config.yaml` | Bot configuration (live token) | ❌ (gitignored) |
| `config/config.yaml.example` | Safe template for the repo | ✅ (token placeholder only) |
| `config/admins.yaml` | Admin user list | ❌ (names real people) |
| `config/admins.yaml.example` | Safe template for the repo | ✅ (placeholders only) |
| `config/officials.yaml` | Officials list | ❌ (names and chat_ids) |
| `config/officials.yaml.example` | Safe template for the repo | ✅ (placeholders only) |
| `data/events.yaml` | Special events and announcements | ❌ (join links embed passcodes) |
| `data/events.yaml.example` | Safe template for the repo | ✅ (placeholders only) |
| `data/users.yaml` | Registered user records | ❌ (personal data) |
| `data/appointments.yaml` | Appointment requests | ❌ (personal data) |
| `data/appointments_archive.yaml` | Past appointments | ❌ (personal data) |
| `data/announcements.yaml` | Congregation announcements | ❌ |
| `data/prayer_requests.yaml` | Prayer requests | ❌ (most sensitive file the bot holds) |
| `data/board_items.yaml` | Board compliance items | ❌ (registration numbers, portal links) |
| `data/board_items.yaml.example` | Safe template for the repo | ✅ (placeholders only) |
| `data/notification_state.yaml` | Notification retry state | ❌ (contains chat IDs) |
| `data/known_groups.yaml` | Groups the bot belongs to, for announcement pushes | ❌ (contains chat IDs) |
| `data/digest_state.yaml` | Which chats each festival digest reached | ❌ (contains chat IDs) |

---

## Running the Tests

```bash
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest tests/ -v
```

The tests need the three `config/*.yaml` files to exist; copying each from its
`.example`, as in Configuration above, is enough. They never contact Telegram.

The suite (over 3,000 tests) covers every feature area: the Hebrew calendar and
reminder scheduling, appointments and their calendar, /songlist, prayer
requests, announcements, broadcasts, board items, translations in all four
languages, permissions, error reporting, and the order in which handlers are
registered.

---

## Dependencies

| Package | Purpose |
|---|---|
| `python-telegram-bot` | Telegram Bot API client and job queue |
| `pyluach` | Hebrew calendar date conversion |
| `PyYAML` | YAML configuration and data file handling |
| `ruamel.yaml` | Saving YAML files without losing their comments |
| `Babel` | Localized day and month names |
| `icalendar` | ICS calendar file generation |
| `reportlab` | PDF generation for large user lists |
| `pytz` | Timezone handling for service times |
