"""isiZulu (zu) strings.

NOTE: these translations are a best effort (machine-generated) and should be
reviewed by a native speaker before relying on them in production."""

STRINGS: dict[str, str] = {
    # -- welcome / help --
    "welcome": (
        "👋 Siyakwamukela ku-*{bot_name}*!\n\n"
        "Ngithumela izikhumbuzi zeMihlangano eNgcwele kaNkulunkulu, "
        "izinkonzo ezikhethekile, nemicimbi.\n\n{commands}"
    ),
    "user_commands": (
        "*Imiyalo etholakalayo:*\n"
        "/help — bonisa lo mlayezo\n"
        "/menu — bonisa imenyu yezinkinobho\n"
        "/events — imicimbi ezayo (izinsuku ezingu-30 ezizayo)\n"
        "/exportcalendar — landa ifayela lekhalenda le-ICS\n"
        "/appointment — cela umhlangano nesikhulu sebandla\n"
        "/myappointments — bona ama-aphoyintimenti akho\n"
        "/cancelappointment — khansela i-aphoyintimenti elindile noma eqinisekisiwe\n"
        "/reschedule — phakamisa isikhathi esisha se-aphoyintimenti ezayo\n"
        "/settimezone — setha izoni yesikhathi sakho yezikhathi eziboniswayo\n"
        "/language — khetha ulimi lwakho\n"
        "/notifications — khetha ukuthi yiziphi izikhumbuzo ozitholayo\n"
        "/prayer — thumela isicelo somthandazo\n"
        "/privacy — okugcinwa yibhothi ngawe\n"
        "/donate — sekela ibandla ngomnikelo\n"
        "/announcements — buka izimemezelo zamanje\n"
        "/stop — yekisa ukubhalisa ezaziswayweni"
    ),
    "start_menu_hint": (
        "Thepha inkinobho ngezansi ukuze uqale, "
        "noma uthumele /help ukuze ubone yonke imiyalo."
    ),
    "digest_festival_passover": "iPhasika noMkhosi weSinkwa Esingenamvubelo",
    "digest_festival_shavuot": "iShavuot",
    "digest_festival_high_holy_days": "iMikhosi Engcwele Emikhulu",
    "digest_and": " ne-",
    "digest_heads_up_title": "🗓 *Emasontweni amathathu: {festival}*",
    "digest_heads_up_intro": "Nazi izinkonzo, ukuze uhlele kusenesikhathi:",
    "digest_weekly_title": "🗓 *Kuleli sonto: {festival}*",
    "digest_weekly_intro": "Izinkonzo zesonto elizayo (⭐️ ikhombisa izinkonzo zomkhosi):",
    "digest_footer": "Uzosathola isikhumbuzo esivamile ngaphambi kwenkonzo ngayinye.",
    "menu_prompt": "Ungathanda ukwenzani?",
    "menu_btn_events": "📅 Imicimbi",
    "menu_btn_announcements": "📢 Izaziso",
    "menu_btn_appointment": "🗓 Bhuka isikhathi",
    "menu_btn_myappointments": "📋 Izikhathi zami",
    "menu_btn_prayer": "🙏 Isicelo somthandazo",
    "menu_btn_donate": "💝 Nikela",
    "menu_btn_settings": "⚙️ Izilungiselelo",
    "menu_btn_help": "❓ Usizo",
    "menu_btn_language": "🌐 Ulimi",
    "menu_btn_timezone": "🕒 Izoni yesikhathi",
    "menu_btn_notifications": "🔔 Izaziso zesikhumbuzo",
    "menu_btn_privacy": "🔒 Ubumfihlo",
    "menu_btn_back": "⬅️ Emuva",
    "share_contact_prompt": (
        "Ukuze wenze umuzwa wakho ube ngowakho, sicela wabelane ngoxhumana naye "
        "(thepha inkinobho engezansi). Ungathepha okuthi Yeqa uma ungathandi."
    ),
    "share_contact_button": "📱 Yabelana ngoxhumana nami",
    "unsubscribed": "Ususiwe ekubhaliseni. Thumela /start ukuze ubhalise futhi.",
    "bcast_individual_subscribers": "Ababhalisi ngabanye",

    # -- events --
    "events_header": "*Imicimbi ezayo (izinsuku ezingu-30 ezizayo):*\n",
    "events_none": "Ayikho imicimbi ezinsukwini ezingu-30 ezizayo.",

    # -- my appointments --
    "myappts_header": "*Ama-aphoyintimenti akho:*",
    "myappts_none": "Awunawo ama-aphoyintimenti abhalisiwe.",
    "section_upcoming": "\n*Ezizayo:*",
    "section_past": "\n*Ezedlule:*",
    "myappts_btn_reschedule": "📅 Hlela kabusha {n}",
    "myappts_btn_cancel": "❌ Khansela {n}",
    "myappts_actions_hint": (
        "Sebenzisa izinkinobho ezingezansi ukuze uhlele kabusha noma ukhansele."
    ),
    "myappts_no_longer": "Leyo aphoyintimenti ayisakwazi ukushintshwa.",
    "myappts_yes_cancel": "Yebo, yikhansele",
    "myappts_no_keep": "Cha, yigcine",
    "appt_line": "• No: {counterparty}\n   {when} — *{status}*\n   _I-ID: {id}_",

    "action_cancelled": "✖️ Kukhanseliwe. Akukho okulondoloziwe noma okuthunyelwe.",
    # -- cancel appointment --
    "cancel_none": "Awunawo ama-aphoyintimenti asebenzayo ongawakhansela.",
    "cancel_list_header": "*Ama-aphoyintimenti akho asebenzayo:*\nKhetha elilodwa ukulikhansela:",
    "cancel_confirm_prompt": (
        "Khansela i-aphoyintimenti no-*{official}* ngo-{when}?\n\n"
        "Thepha u-✅ Yebo ukuze uqinisekise ukukhansela, noma u-✖️ Cha ukuze uligcine."
    ),
    "cancel_aborted": "Ukukhansela kuyekisiwe.",
    "cancel_past": "Lelo aphoyintimenti selenzekile futhi ngeke likhanselwe.",

    # -- reschedule appointment --
    "resched_none": "Awunawo ama-aphoyintimenti azayo ongawahlela kabusha.",
    "resched_list_header": "*Hlela kabusha i-aphoyintimenti*\nKhetha elilodwa ukulihlela kabusha:",
    "resched_no_longer": "Lelo aphoyintimenti ngeke lisahlelwa kabusha.",
    "resched_sent": (
        "✅ Isicelo sakho sokuhlela kabusha sithunyeliwe. Uzokwaziswa lapho samukelwa noma "
        "senqatshelwa."
    ),
    "cancel_done_by_official_to_user": (
        "❌ I-aphoyintimenti yakho (I-ID: `{id}`) no-*{official}* "
        "ikhanselwe yisikhulu."
    ),
    "cancel_done_official_ack": (
        "✅ I-aphoyintimenti `{id}` ikhanseliwe. Ocelayo waziswile."
    ),
    "cancel_done_requester_ack": "✅ I-aphoyintimenti `{id}` ikhanseliwe.",
    "cancel_done_requester_ack_notified": (
        "✅ I-aphoyintimenti `{id}` ikhanseliwe. Isikhulu saziswile."
    ),

    # -- appointment request flow --
    "appt_choose_official": "*Cela i-aphoyintimenti*\n\nUngathanda ukuhlangana nobani?",
    "appt_invalid_number": "Ukukhetha okungalungile.",
    "appt_limit_reached": (
        "Usufinyelele umkhawulo wama-aphoyintimenti angu-{max} no-{official} "
        "kunoma yisiphi isikhathi sezinsuku ezingu-{days}.\n\n"
        "Sicela ukhethe usuku olungaphandle kwaleso sikhathi, noma ukhansele "
        "i-aphoyintimenti ekhona nge-/cancelappointment."
    ),
    "appt_pick_day": (
        "Khetha usuku lomhlangano wakho no-*{official}*.\n"
        "Izikhathi ziboniswa ngesikhathi sendawo yakho ({tz})."
    ),
    "appt_pick_time": "*{official}* — {day}\n\nKhetha isikhathi ({tz}):",
    "appt_no_days": (
        "Azikho izikhathi ezitholakalayo no-*{official}* ezinyangeni ezingu-{months} "
        "ezizayo. Sicela ukhulume nehhovisi lesonto."
    ),
    "appt_slot_gone": "⚠️ Leso sikhathi asisatholakali. Sicela ukhethe esinye.",
    "appt_tap_hint": (
        "Sicela usebenzise izinkinobho ezingenhla ukukhetha usuku nesikhathi, "
        "noma uthumele /cancel ukuze uyeke."
    ),
    "appt_stale_buttons": (
        "⚠️ Lezo zinkinobho seziphelelwe yisikhathi. "
        "Thumela /appointment ukuze uqale isicelo esisha."
    ),
    "appt_picker_closed": (
        "Asikho isikhathi esisha esikhethiwe, ngakho akukho okushintshile. "
        "(/cancelappointment ikhansela i-aphoyintimenti ngokuphelele.)"
    ),
    "appt_chosen": "*{official}* — {when}",
    "appt_btn_calendar": "◀️ Ikhalenda",
    "appt_btn_send": "✅ Thumela isicelo",
    "appt_btn_cancel": "✖️ Khansela",
    "appt_ask_desc": "Incazelo emfushane yenjongo yomhlangano (izinhlamvu ezingu-128 ubuningi):",
    "appt_summary": (
        "*Isifinyezo sesicelo se-aphoyintimenti:*\n"
        "No: {official}\n"
        "Nini: {when}\n"
        "Incazelo: {desc}\n\n"
        "Thumela lesi sicelo?"
    ),
    "appt_confirm_tap_hint": (
        "Sicela uthinte ✅ Thumela isicelo noma ✖️ Khansela ngaphansi kwesifinyezo esingenhla."
    ),
    "appt_request_cancelled": "Isicelo sikhanseliwe.",
    "appt_overlap_not_submitted": (
        "Leso sikhathi sigxubha ne-aphoyintimenti yakho no-{official} "
        "(I-ID: `{id}`). Isicelo asithunyelwanga."
    ),
    "appt_limit_not_submitted": (
        "Usufinyelele umkhawulo wama-aphoyintimenti angu-{max} no-{official} "
        "kunoma yisiphi isikhathi sezinsuku ezingu-{days}. Isicelo asithunyelwanga."
    ),
    "appt_cooldown": (
        "⏳ Usanda kwenza ushintsho lwe-aphoyintimenti. Sicela ulinde cishe "
        "amasekhondi angu-{seconds} ngaphambi kokuthumela esinye isicelo."
    ),
    "appt_too_many_pending": (
        "📋 Usuvele une-{max} izicelo ezilindile impendulo. "
        "Sicela ulinde kuze kuqinisekiswe noma kwenqatshelwe esinye ngaphambi kokuthumela."
    ),
    "appt_submitted": (
        "✅ *Isicelo sithunyelwe!* (I-ID: `{id}`)\n"
        "Ngizokwazisa lapho isicelo sakho samukelwa, salahlwa, "
        "noma kuphakanyiswa isikhathi esisha."
    ),
    "appt_confirmed_user": (
        "✅ *I-aphoyintimenti yakho (I-ID: `{id}`) iqinisekisiwe!*\n"
        "No: {official}\n"
        "Nini: {when}\n\n"
        "Kunamathiselwe ifayela lekhalenda le-ICS."
    ),
    "appt_ics_caption": "Ngenisa leli fayela kuhlelo lwakho lwekhalenda.",

    # -- notifications --
    "notif_reminder_title": "🔔 *Isikhumbuzo: {name}*",
    "notif_service_begins": "Inkonzo iqala: {when}",
    "notif_join": "🔗 Joyina: {url}",
    "ann_link_button": "🔗 Vula isixhumanisi",
    "translate_button": "🌐 Humusha",
    "translate_button_titled": "🌐 Humusha: {title}",
    "notif_join_button": "🔗 Joyina inkonzo",
    "notif_announcements_header": "⚠️ *Izaziso:*",

    # -- /settimezone --
    "tz_prompt": (
        "*Setha izoni yakho yesikhathi*\n\n"
        "Thepha izoni engezansi, noma uthayiphe noma yiliphi igama lezoni ye-IANA "
        "(isb. `America/New_York`):"
    ),
    "tz_invalid": "Leyo akuyona izoni yesikhathi eyaziwayo. Sicela uzame futhi (noma /cancel):",
    "tz_set": "✅ Izoni yakho yesikhathi isethelwe ku-*{tz}*.\nIsikhathi sendawo samanje: {now}",

    # -- /language --
    "lang_prompt": "*Khetha ulimi lwakho*",
    "lang_set": "✅ Ulimi lusethelwe ku-*{language}*.",

    # -- /notifications (izikhumbuzo zomuntu siqu ozikhethayo) --
    "notif_cat_convocations": "ISabatha neminye iMihlangano eNgcwele",
    "notif_cat_sunday_prayer": "Umthandazo waNgeSonto Ekuseni",
    "notif_cat_special": "Imicimbi ekhethekile",
    "notif_prefs_prompt": (
        "*Izikhumbuzo zomuntu siqu*\n\n"
        "Khetha izikhumbuzo ofuna ukuzithola ngqo. "
        "Kuwusizo uma ungekho eqenjini lengxoxo lebandla. "
        "Thepha ukuvula/ukuvala ngayinye, bese uthepha okuthi Kwenziwe."
    ),
    "notif_prefs_done": "✔️ Kwenziwe",
    "notif_prefs_none": (
        "Uvale zonke izikhumbuzo zomuntu siqu. "
        "Ungaphinda uzivule noma nini nge-/notifications."
    ),
    "notif_prefs_saved": "✅ Uzothola izikhumbuzo zomuntu siqu ze-:\n{list}",

    # -- izihloko ze-/help --
    "help_topic_hint": (
        "Ukuthola imininingwane ngomyalo, thumela `/help <umyalo>` (isb. `/help appointment`)."
    ),
    "help_unknown_topic": "Anginalo usizo ngalokho. Zama okukodwa kwalokhu: {topics}",
    "prayer_rate_limited": (
        "🙏 Ukuze isicelo ngasinye sithole ukunakwa esikufanele, kunesikhathi "
        "esifushane sokulinda phakathi kwezicelo zomthandazo.\n\nUngathumela "
        "esinye ngo-{when}.\n\nUma kuphuthuma, sicela uxhumane nomfundisi "
        "ngqo."
    ),
    "group_nudge": (
        "Asikugcine lokhu ngaphandle kwengxoxo yeqembu — ngithumele umyalezo "
        "ngasese futhi ngizophendula lapho."
    ),
    "group_nudge_button": "Vula ingxoxo eyimfihlo",
    "edited_message_ignored": (
        "Angiyiphenduli imilayezo ehleliwe. Sicela uyithumele futhi "
        "njengomlayezo omusha."
    ),
    "unknown_command": (
        "{command} akuwona umyalo ovumelekile. "
        "Sicela uthayipha u-/help ukuze ubone imiyalo etholakalayo."
    ),
    "help_appointment": (
        "*/appointment* — Cela umhlangano nesikhulu sebandla.\n\n"
        "Khetha isikhulu, bese uthinta usuku ekhalendeni nesikhathi. Izikhathi ziboniswa "
        "ngesikhathi sendawo yakho, futhi kuboniswa kuphela izikhathi zehhovisi "
        "ezivulekile; izinsuku zemikhosi namaholide kahulumeni wase-US avaliwe. Sona "
        "(noma ummeleli waso) sizoqinisekisa, senqabe, noma siphakamise esinye isikhathi. "
        "Uma sekuqinisekisiwe uthola ifayela lekhalenda."
    ),
    "help_myappointments": (
        "*/myappointments* — Bonisa ama-aphoyintimenti akho azayo nadlule kanye nesimo "
        "sawo. Ngayinye ezayo inezinkinobho zokuyihlela kabusha noma ukuyikhansela."
    ),
    "help_cancelappointment": (
        "*/cancelappointment* — Khansela i-aphoyintimenti ezayo. Yikhethe ohlwini "
        "bese uqinisekisa. "
        "Elinye iqembu liyaziswa. Ama-aphoyintimenti adlule ngeke akhanselwe."
    ),
    "help_reschedule": (
        "*/reschedule* — Phakamisa isikhathi esisha se-aphoyintimenti ezayo. Yikhethe, "
        "uthinte usuku olusha nesikhathi, bese elinye iqembu liyamukela noma linqabe. Uma "
        "kunqatshelwe, kugcinwa isikhathi sokuqala. (Inkinobho ethi Hlela kabusha "
        "ku-/myappointments yenza okufanayo.)"
    ),
    "help_events": (
        "*/events* — Bonisa imihlangano, izinkonzo nemicimbi yezinsuku ezingu-30 ezizayo, "
        "kanye nezixhumanisi zokujoyina."
    ),
    "help_exportcalendar": (
        "*/exportcalendar* — Landa ifayela lekhalenda le-ICS lemicimbi ezayo ukuze ulingenise "
        "kuhlelo lwakho lwekhalenda."
    ),
    "help_settimezone": (
        "*/settimezone* — Setha izoni yesikhathi sakho ukuze izinsuku nezikhathi zibonakale "
        "ngesikhathi sendawo yakho. Thepha izoni evamile noma uthayiphe igama le-IANA "
        "(isb. `America/New_York`)."
    ),
    "help_language": "*/language* — Khetha ulimi i-bhothi elilusebenzisayo uma likhuluma nawe.",
    "help_notifications": (
        "*/notifications* — Khetha izikhumbuzo ozithola njengemilayezo yomuntu siqu "
        "(iSabatha neMihlangano eNgcwele, uMthandazo waNgeSonto Ekuseni, Imicimbi ekhethekile). "
        "Kuwusizo uma ungekho eqenjini lengxoxo lebandla."
    ),
    "help_prayer": (
        "*/prayer* — Thumela isicelo somthandazo kubaholi benkonzo. Sho uhlobo "
        "lomthandazo oludingayo, ukuthi ungowabani, nanoma yiluphi usuku "
        "olubalulekile. Isicelo sakho sabelwana nabaholi kuphela, futhi umbhalo "
        "waso uyasuswa uma sesiphenduliwe."
    ),
    "help_privacy": (
        "*/privacy* — Okugcinwa yibhothi ngawe, ubani ongakubona, kugcinwa "
        "isikhathi esingakanani, nokuthi ungakususa kanjani. Thumela u-/stop "
        "ukuze ususe ukubhalisa kwakho noma nini."
    ),
    "help_donate": (
        "*/donate* — Sekela ibandla ngomnikelo. Kuvula ikhasi lokupha "
        "eliphephile lapho ungakhona ukunikela."
    ),

    # -- /prayer --
    "prayer_prompt": (
        "🙏 *Isicelo Somthandazo*\n\n"
        "Sicela wabelane ngalokho ofuna ukuthandazelwa ngakho. Kusiza "
        "ukufaka:\n\n"
        "• *Uhlobo lomthandazo* — impilo, ezezimali, induduzo, ithemba, "
        "ukuhlakanipha, ukuholwa, inhlalakahle\n"
        "• *Ukuthi ungowabani* — wena, ilungu lomndeni, umngane\n"
        "• *Usuku olubalulekile* — ukuhlinzwa, usuku lwenkantolo, inhlolokhono\n\n"
        "Yabelana ngemininingwane okhululekile ngayo, kufika kumagama "
        "angu-{limit}. Isicelo sakho siyimfihlo: sabelwana nabaholi benkonzo "
        "kuphela, hhayi omunye umuntu.\n\n"
        "Thumela u-/cancel noma nini ukuze uyeke."
    ),
    "prayer_empty": "Sicela uthumele umbhalo wesicelo sakho somthandazo, noma u-/cancel.",
    "prayer_too_long": (
        "Lokho kungamagama angu-{actual}; umkhawulo ungu-{limit}. "
        "Sicela usifushanise kancane bese usithumela futhi."
    ),
    "prayer_confirm": (
        "Sicela uhlole isicelo sakho:\n\n"
        "{request}\n\n"
        "Thumela u-*yebo* ukuze usithumele, u-*modify* ukuze usishintshe, noma "
        "u-*cancel* ukuze usilahle."
    ),
    "prayer_confirm_unclear": (
        "Thumela u-*yebo* ukuze uthumele, u-*modify* ukuze ushintshe, noma u-*cancel*."
    ),
    "prayer_modify": (
        "Nakhu okubhalile. Kukopishe, ukushintshe, bese ukuthumela futhi:\n\n"
        "```\n{request}\n```"
    ),
    "prayer_cancelled": "Isicelo sakho somthandazo silahliwe. Akukho okuthunyelwe.",
    "prayer_received": (
        "🙏 *Isicelo sakho sitholakele.*\n\n"
        "Sibekwe phambi kwabaholi benkonzo, futhi sithwelwe ngomthandazo.\n\n"
        "_UNkulunkulu uyisiphephelo nesivikelo sethu, usizo olukhona ngempela "
        "ezinsizini._ Usizo lwakho luvela eNKOSINI, futhi umthandazo onamandla "
        "wolungileyo usebenza kakhulu.\n\n"
        "Yiba nesiqiniseko sokuthi uzwakele — kithi, nakuYe.\n\n"
        "Inkomba yakho ngu-`{request_id}`."
    ),
    "prayer_response_intro": (
        "🙏 *Impendulo esicelweni sakho somthandazo*\n\n"
        "Ngokuphendula isicelo somthandazo osithumele ngomhla ka-{date} "
        "(`{request_id}`), abaholi benkonzo bakuthumelela lokhu:"
    ),
    # -- /privacy --
    "privacy_message": (
        "🔒 *Ubumfihlo*\n\n"
        "Le bhothi igcina igama lakho le-Telegram, izilungiselelo zakho, "
        "nezicelo zokuhlangana ozenzayo. Ayifundi izingxoxo ezijwayelekile "
        "zamaqembu, futhi ayikaze yabelane ngemininingwane yakho ngaphandle "
        "kobuholi benkonzo.\n\n"
        "Thumela u-/stop noma nini ukuze ususe ukubhalisa kwakho.\n\n"
        "Thepha ngezansi ukuze ufunde inqubomgomo egcwele."
    ),
    "privacy_button": "Funda inqubomgomo yobumfihlo",
    # -- /donate --
    "donate_message": (
        "🙏 *Sekela i-Christ of God Ministries*\n\n"
        "Ukupha kwakho kusiza ukusekela inkonzo yethu nomsebenzi wokufinyelela. "
        "Uma ufisa ukunikela, thepha inkinobho engezansi — "
        "siyabonga, futhi iNKOSI ikubusise!"
    ),
    "donate_button": "💝 Nikela manje",
    "donate_not_configured": (
        "Ukupha nge-inthanethi akukalungiselelwa okwamanje. Sicela ukhulume "
        "noMdala u-L. Williams ngezindlela zokunikela."
    ),

    # -- /announcements --
    "ann_header": "📣 *Izimemezelo*",
    "ann_none": "Azikho izimemezelo okwamanje.",
    "ann_until": "_Isebenza kuze kube ngu-{date}_",
    "help_announcements": (
        "*/announcements* — Buka izimemezelo zamanje zebandla. "
        "Ngasinye siboniswa kuze kudlule usuku laso lokuphelelwa yisikhathi."
    ),

    # -- izikhumbuzo zama-aphoyintimenti --
    "appt_reminder_user": (
        "⏰ *Isikhumbuzo se-aphoyintimenti*\n\n"
        "I-aphoyintimenti yakho no-*{counterparty}* ngo-{when}.\n_I-ID: {id}_"
    ),
    "appt_reminder_official": (
        "⏰ *Isikhumbuzo se-aphoyintimenti*\n\n"
        "I-aphoyintimenti yakho no-*{counterparty}* ngo-{when}.\n_I-ID: {id}_"
    ),

    # -- appointment statuses --
    "status_pending": "kulindile",
    "status_confirmed": "kuqinisekisiwe",
    "status_counter_proposed": "isikhathi siphakanyisiwe",
    "status_cancelled": "kukhanseliwe",
    "status_declined": "kwaliwe",
}
