"""French (fr) strings."""

STRINGS: dict[str, str] = {
    # -- welcome / help --
    "welcome": (
        "👋 Bienvenue sur *{bot_name}* !\n\n"
        "J'envoie des rappels pour les Saintes Convocations de Dieu, "
        "les services spéciaux et les événements.\n\n{commands}"
    ),
    "user_commands": (
        "*Commandes disponibles :*\n"
        "/help — afficher ce message\n"
        "/menu — afficher le menu de boutons\n"
        "/events — événements à venir (30 prochains jours)\n"
        "/exportcalendar — télécharger un fichier de calendrier ICS\n"
        "/appointment — demander un rendez-vous avec un responsable de l'église\n"
        "/myappointments — voir vos rendez-vous\n"
        "/cancelappointment — annuler un rendez-vous en attente ou confirmé\n"
        "/reschedule — proposer une nouvelle heure pour un rendez-vous à venir\n"
        "/settimezone — définir votre fuseau horaire pour les heures affichées\n"
        "/language — choisir votre langue\n"
        "/notifications — choisir les rappels que vous recevez\n"
        "/prayer — envoyer une demande de prière\n"
        "/privacy — ce que le bot conserve à votre sujet\n"
        "/donate — soutenir la congrégation par un don\n"
        "/announcements — voir les annonces en cours\n"
        "/stop — vous désabonner des notifications"
    ),
    "start_menu_hint": (
        "Touchez un bouton ci-dessous pour commencer, "
        "ou envoyez /help pour voir toutes les commandes."
    ),
    "digest_festival_passover": "la Pâque et la Fête des Pains sans levain",
    "digest_festival_shavuot": "Chavouot",
    "digest_festival_high_holy_days": "les Grandes Fêtes",
    "digest_and": " et ",
    "digest_heads_up_title": "🗓 *Dans trois semaines : {festival}*",
    "digest_heads_up_intro": "Voici les services, pour vous organiser à l'avance :",
    "digest_weekly_title": "🗓 *Cette semaine : {festival}*",
    "digest_weekly_intro": "Services de la semaine à venir (⭐️ indique les services de la fête) :",
    "digest_footer": "Vous recevrez toujours le rappel habituel avant chaque service.",
    "menu_prompt": "Que souhaitez-vous faire ?",
    "menu_btn_events": "📅 Événements",
    "menu_btn_announcements": "📢 Annonces",
    "menu_btn_appointment": "🗓 Prendre rendez-vous",
    "menu_btn_myappointments": "📋 Mes rendez-vous",
    "menu_btn_prayer": "🙏 Demande de prière",
    "menu_btn_donate": "💝 Faire un don",
    "menu_btn_settings": "⚙️ Paramètres",
    "menu_btn_help": "❓ Aide",
    "menu_btn_language": "🌐 Langue",
    "menu_btn_timezone": "🕒 Fuseau horaire",
    "menu_btn_notifications": "🔔 Notifications",
    "menu_btn_privacy": "🔒 Confidentialité",
    "menu_btn_back": "⬅️ Retour",
    "share_contact_prompt": (
        "Pour personnaliser votre expérience, veuillez partager votre contact "
        "(appuyez sur le bouton ci-dessous). Vous pouvez appuyer sur Ignorer "
        "si vous préférez ne pas le faire."
    ),
    "share_contact_button": "📱 Partager mon contact",
    "unsubscribed": "Vous avez été désabonné. Envoyez /start pour vous réabonner.",
    "bcast_individual_subscribers": "Abonnés individuels",

    # -- events --
    "events_header": "*Événements à venir (30 prochains jours) :*\n",
    "events_none": "Aucun événement dans les 30 prochains jours.",

    # -- my appointments --
    "myappts_header": "*Vos rendez-vous :*",
    "myappts_none": "Vous n'avez aucun rendez-vous enregistré.",
    "section_upcoming": "\n*À venir :*",
    "section_past": "\n*Passés :*",
    "myappts_btn_reschedule": "📅 Reprogrammer {n}",
    "myappts_btn_cancel": "❌ Annuler {n}",
    "myappts_actions_hint": "Utilisez les boutons ci-dessous pour reprogrammer ou annuler.",
    "myappts_no_longer": "Ce rendez-vous ne peut plus être modifié.",
    "myappts_yes_cancel": "Oui, l'annuler",
    "myappts_no_keep": "Non, le garder",
    "appt_line": "• Avec : {counterparty}\n   {when} — *{status}*\n   _ID : {id}_",

    "action_cancelled": "✖️ Annulé. Rien n'a été enregistré ni envoyé.",
    # -- cancel appointment --
    "cancel_none": "Vous n'avez aucun rendez-vous actif à annuler.",
    "cancel_list_header": "*Vos rendez-vous actifs :*\nChoisissez-en un à annuler :",
    "cancel_confirm_prompt": (
        "Annuler le rendez-vous avec *{official}* le {when} ?\n\n"
        "Appuyez sur ✅ Oui pour confirmer l'annulation, ou ✖️ Non pour le conserver."
    ),
    "cancel_aborted": "Annulation abandonnée.",
    "cancel_past": "Ce rendez-vous a déjà eu lieu et ne peut pas être annulé.",

    # -- reschedule appointment --
    "resched_none": "Vous n'avez aucun rendez-vous à venir à reprogrammer.",
    "resched_list_header": "*Reprogrammer un rendez-vous*\nChoisissez-en un à reprogrammer :",
    "resched_no_longer": "Ce rendez-vous ne peut plus être reprogrammé.",
    "resched_sent": (
        "✅ Votre demande de reprogrammation a été envoyée. Vous serez informé de son acceptation "
        "ou de son refus."
    ),
    "cancel_done_by_official_to_user": (
        "❌ Votre rendez-vous (ID : `{id}`) avec *{official}* "
        "a été annulé par le responsable."
    ),
    "cancel_done_official_ack": (
        "✅ Rendez-vous `{id}` annulé. Le demandeur a été informé."
    ),
    "cancel_done_requester_ack": "✅ Rendez-vous `{id}` annulé.",
    "cancel_done_requester_ack_notified": (
        "✅ Rendez-vous `{id}` annulé. Le responsable a été informé."
    ),

    # -- appointment request flow --
    "appt_choose_official": (
        "*Demander un rendez-vous*\n\nAvec qui souhaitez-vous vous rencontrer ?"
    ),
    "appt_invalid_number": "Sélection non valide.",
    "appt_limit_reached": (
        "Vous avez atteint la limite de {max} rendez-vous avec {official} "
        "sur toute période de {days} jours.\n\n"
        "Veuillez choisir une date en dehors de cette période, ou annuler "
        "un rendez-vous existant avec /cancelappointment."
    ),
    "appt_pick_day": (
        "Choisissez un jour pour votre rendez-vous avec *{official}*.\n"
        "Les heures sont affichées dans votre fuseau horaire ({tz})."
    ),
    "appt_pick_time": "*{official}* — {day}\n\nChoisissez une heure ({tz}) :",
    "appt_no_days": (
        "Il n'y a aucun créneau libre avec *{official}* dans les {months} prochains "
        "mois. Veuillez vous adresser au secrétariat de l'église."
    ),
    "appt_slot_gone": "⚠️ Ce créneau n'est plus disponible. Veuillez en choisir un autre.",
    "appt_tap_hint": (
        "Utilisez les boutons ci-dessus pour choisir un jour et une heure, "
        "ou envoyez /cancel pour arrêter."
    ),
    "appt_stale_buttons": (
        "⚠️ Ces boutons ne sont plus à jour. "
        "Envoyez /appointment pour faire une nouvelle demande."
    ),
    "appt_picker_closed": (
        "Aucune nouvelle heure n'a été choisie : rien n'a changé. "
        "(/cancelappointment annule complètement un rendez-vous.)"
    ),
    "appt_chosen": "*{official}* — {when}",
    "appt_btn_calendar": "◀️ Calendrier",
    "appt_btn_send": "✅ Envoyer la demande",
    "appt_btn_cancel": "✖️ Annuler",
    "appt_ask_desc": "Brève description de l'objet de la réunion (128 caractères maximum) :",
    "appt_summary": (
        "*Récapitulatif de la demande de rendez-vous :*\n"
        "Avec : {official}\n"
        "Quand : {when}\n"
        "Description : {desc}\n\n"
        "Envoyer cette demande ?"
    ),
    "appt_confirm_tap_hint": (
        "Touchez ✅ Envoyer la demande ou ✖️ Annuler sous le récapitulatif ci-dessus."
    ),
    "appt_request_cancelled": "Demande annulée.",
    "appt_overlap_not_submitted": (
        "Cette heure chevauche votre rendez-vous avec {official} "
        "(ID : `{id}`). Demande non envoyée."
    ),
    "appt_limit_not_submitted": (
        "Vous avez atteint la limite de {max} rendez-vous avec {official} "
        "sur toute période de {days} jours. Demande non envoyée."
    ),
    "appt_cooldown": (
        "⏳ Vous venez de modifier un rendez-vous. Veuillez patienter environ "
        "{seconds} seconde(s) de plus avant d'envoyer une autre demande."
    ),
    "appt_too_many_pending": (
        "📋 Vous avez déjà {max} demande(s) en attente de réponse. "
        "Attendez qu'une soit confirmée ou refusée avant d'en envoyer une autre."
    ),
    "appt_submitted": (
        "✅ *Demande envoyée !* (ID : `{id}`)\n"
        "Je vous informerai lorsque votre demande sera acceptée, refusée "
        "ou qu'une nouvelle heure sera proposée."
    ),
    "appt_confirmed_user": (
        "✅ *Votre rendez-vous (ID : `{id}`) a été confirmé !*\n"
        "Avec : {official}\n"
        "Quand : {when}\n\n"
        "Un fichier de calendrier ICS est joint."
    ),
    "appt_ics_caption": "Importez ce fichier dans votre application de calendrier.",

    # -- notifications --
    "notif_reminder_title": "🔔 *Rappel : {name}*",
    "notif_service_begins": "Le service commence : {when}",
    "notif_join": "🔗 Rejoindre : {url}",
    "ann_link_button": "🔗 Ouvrir le lien",
    "translate_button": "🌐 Traduire",
    "translate_button_titled": "🌐 Traduire : {title}",
    "notif_join_button": "🔗 Rejoindre le service",
    "notif_announcements_header": "⚠️ *Annonces :*",

    # -- /settimezone --
    "tz_prompt": (
        "*Définir votre fuseau horaire*\n\n"
        "Appuyez sur un fuseau ci-dessous ou saisissez un nom de fuseau IANA "
        "(p. ex. `America/New_York`) :"
    ),
    "tz_invalid": "Ce fuseau horaire n'est pas reconnu. Veuillez réessayer (ou /cancel) :",
    "tz_set": "✅ Votre fuseau horaire est défini sur *{tz}*.\nHeure locale actuelle : {now}",

    # -- /language --
    "lang_prompt": "*Choisissez votre langue*",
    "lang_set": "✅ Langue définie sur *{language}*.",

    # -- /notifications (rappels personnels optionnels) --
    "notif_cat_convocations": "Sabbat et autres Saintes Convocations",
    "notif_cat_sunday_prayer": "Prière du dimanche matin",
    "notif_cat_special": "Événements spéciaux",
    "notif_prefs_prompt": (
        "*Rappels personnels*\n\n"
        "Choisissez les rappels que vous souhaitez recevoir directement. "
        "Pratique si vous n'êtes pas dans un groupe de discussion de l'église. "
        "Appuyez pour activer/désactiver chacun, puis appuyez sur Terminé."
    ),
    "notif_prefs_done": "✔️ Terminé",
    "notif_prefs_none": (
        "Vous avez désactivé tous les rappels personnels. "
        "Vous pouvez les réactiver à tout moment avec /notifications."
    ),
    "notif_prefs_saved": "✅ Vous recevrez des rappels personnels pour :\n{list}",

    # -- rubriques de /help --
    "help_topic_hint": (
        "Pour les détails d'une commande, envoyez `/help <commande>` (p. ex. `/help appointment`)."
    ),
    "help_unknown_topic": "Je n'ai pas d'aide pour cela. Essayez : {topics}",
    "prayer_rate_limited": (
        "🙏 Pour que chaque demande reçoive l'attention qu'elle mérite, il y a un "
        "court délai entre les demandes de prière.\n\nVous pourrez en envoyer une "
        "autre à {when}.\n\nSi c'est urgent, contactez directement un ministre."
    ),
    "group_nudge": (
        "Gardons cela hors du groupe — écrivez-moi en privé et je vous "
        "répondrai là-bas."
    ),
    "group_nudge_button": "Ouvrir une discussion privée",
    "edited_message_ignored": (
        "Je ne réponds pas aux messages modifiés. Veuillez l'envoyer à nouveau "
        "comme un nouveau message."
    ),
    "unknown_command": (
        "{command} n'est pas une commande valide. "
        "Tapez /help pour voir les commandes disponibles."
    ),
    "help_appointment": (
        "*/appointment* — Demandez un rendez-vous avec un responsable de l'église.\n\n"
        "Choisissez le responsable, puis touchez un jour dans le calendrier et une heure. "
        "Les heures sont affichées dans votre fuseau horaire, et seuls les créneaux libres "
        "des heures de bureau sont proposés ; les jours de fête et les jours fériés "
        "fédéraux américains sont fermés. Lui (ou son délégué) confirmera, refusera ou "
        "proposera un autre horaire. Une fois confirmé, vous recevez un fichier de calendrier."
    ),
    "help_myappointments": (
        "*/myappointments* — Affiche vos rendez-vous à venir et passés ainsi que leur "
        "statut. Chaque rendez-vous à venir a des boutons pour le reprogrammer ou l'annuler."
    ),
    "help_cancelappointment": (
        "*/cancelappointment* — Annulez un rendez-vous à venir. Choisissez-le dans la liste "
        "et confirmez. L'autre partie est prévenue. Les rendez-vous passés ne peuvent "
        "pas être annulés."
    ),
    "help_reschedule": (
        "*/reschedule* — Proposez un nouvel horaire pour un rendez-vous à venir. "
        "Choisissez-le, touchez un nouveau jour et une heure, et l'autre partie accepte "
        "ou refuse. En cas de refus, l'horaire d'origine est conservé. (Le bouton "
        "Reprogrammer de /myappointments fait de même.)"
    ),
    "help_events": (
        "*/events* — Affiche les convocations, services et événements des 30 prochains jours, "
        "avec leurs liens de connexion."
    ),
    "help_exportcalendar": (
        "*/exportcalendar* — Téléchargez un fichier de calendrier ICS des prochains événements "
        "à importer dans votre application de calendrier."
    ),
    "help_settimezone": (
        "*/settimezone* — Définissez votre fuseau horaire pour afficher dates et heures en heure "
        "locale. Appuyez sur un fuseau courant ou saisissez un nom IANA "
        "(p. ex. `America/New_York`)."
    ),
    "help_language": "*/language* — Choisissez la langue que le bot utilise avec vous.",
    "help_notifications": (
        "*/notifications* — Choisissez les rappels que vous recevez en messages personnels "
        "(Sabbat et Saintes Convocations, Prière du dimanche matin, Événements spéciaux). "
        "Utile si vous n'êtes pas dans un groupe de discussion de l'église."
    ),
    "help_prayer": (
        "*/prayer* — Envoyez une demande de prière aux responsables du ministère. "
        "Précisez le type de prière, pour qui elle est, et toute date importante. "
        "Votre demande n'est partagée qu'avec les responsables, et son texte est "
        "supprimé une fois qu'elle a reçu une réponse."
    ),
    "help_privacy": (
        "*/privacy* — Ce que le bot conserve à votre sujet, qui peut le voir, "
        "combien de temps c'est gardé, et comment le faire supprimer. Envoyez "
        "/stop pour supprimer votre inscription à tout moment."
    ),
    "help_donate": (
        "*/donate* — Soutenez la congrégation par un don. Ouvre une page "
        "de don sécurisée où vous pouvez contribuer."
    ),

    # -- /prayer --
    "prayer_prompt": (
        "🙏 *Demande de Prière*\n\n"
        "Partagez ce pour quoi vous souhaitez la prière. Il est utile "
        "d'indiquer :\n\n"
        "• *Le type de prière* — santé, finances, consolation, espérance, "
        "sagesse, direction, bien-être général\n"
        "• *Pour qui* — vous-même, un proche, un ami\n"
        "• *Une date importante* — une opération, une audience, un entretien\n\n"
        "Partagez les détails que vous souhaitez, jusqu'à {limit} caractères. "
        "Votre demande est privée : elle n'est partagée qu'avec les "
        "responsables du ministère, et avec personne d'autre.\n\n"
        "Envoyez /cancel à tout moment pour arrêter."
    ),
    "prayer_empty": "Envoyez le texte de votre demande de prière, ou /cancel.",
    "prayer_too_long": (
        "Cela fait {actual} caractères ; la limite est de {limit}. "
        "Raccourcissez-la un peu et renvoyez-la."
    ),
    "prayer_confirm": (
        "Veuillez vérifier votre demande :\n\n"
        "{request}\n\n"
        "Envoyez *oui* pour la soumettre, *modify* pour la modifier, ou "
        "*cancel* pour l'annuler."
    ),
    "prayer_confirm_unclear": (
        "Envoyez *oui* pour soumettre, *modify* pour modifier, ou *cancel*."
    ),
    "prayer_modify": (
        "Voici ce que vous avez écrit. Copiez-le, modifiez-le et renvoyez-le :\n\n"
        "```\n{request}\n```"
    ),
    "prayer_cancelled": "Votre demande de prière a été annulée. Rien n'a été envoyé.",
    "prayer_received": (
        "🙏 *Votre demande a été reçue.*\n\n"
        "Elle a été présentée aux responsables du ministère, et elle est "
        "portée dans la prière.\n\n"
        "_Dieu est pour nous un refuge et un appui, un secours qui ne manque "
        "jamais dans la détresse._ Votre secours vient de l'Éternel, et la "
        "prière fervente du juste a une grande efficacité.\n\n"
        "Soyez assuré d'avoir été entendu — par nous, et par Lui.\n\n"
        "Votre référence est `{request_id}`."
    ),
    "prayer_response_intro": (
        "🙏 *Une réponse à votre demande de prière*\n\n"
        "En réponse à la demande de prière que vous avez envoyée le {date} "
        "(`{request_id}`), les responsables du ministère vous adressent ceci :"
    ),
    # -- /privacy --
    "privacy_message": (
        "🔒 *Confidentialité*\n\n"
        "Ce bot conserve votre nom Telegram, vos préférences et les rendez-vous "
        "que vous demandez. Il ne lit pas les conversations ordinaires des "
        "groupes et ne partage jamais vos informations en dehors des "
        "responsables du ministère.\n\n"
        "Envoyez /stop à tout moment pour supprimer votre inscription.\n\n"
        "Appuyez ci-dessous pour lire la politique complète."
    ),
    "privacy_button": "Lire la politique de confidentialité",
    # -- /donate --
    "donate_message": (
        "🙏 *Soutenez Christ of God Ministries*\n\n"
        "Votre générosité aide à soutenir notre ministère et notre mission. "
        "Si vous souhaitez contribuer, appuyez sur le bouton ci-dessous — "
        "merci, et que l'Éternel vous bénisse !"
    ),
    "donate_button": "💝 Faire un don",
    "donate_not_configured": (
        "Les dons en ligne ne sont pas encore configurés. Parlez à "
        "l'Ancien L. Williams des façons de contribuer."
    ),

    # -- /announcements --
    "ann_header": "📣 *Annonces*",
    "ann_none": "Il n'y a aucune annonce pour le moment.",
    "ann_until": "_Valable jusqu'au {date}_",
    "help_announcements": (
        "*/announcements* — Voir les annonces en cours de la congrégation. "
        "Chacune est affichée jusqu'à sa date d'expiration."
    ),

    # -- rappels de rendez-vous --
    "appt_reminder_user": (
        "⏰ *Rappel de rendez-vous*\n\n"
        "Votre rendez-vous avec *{counterparty}* est {when}.\n_ID : {id}_"
    ),
    "appt_reminder_official": (
        "⏰ *Rappel de rendez-vous*\n\n"
        "Votre rendez-vous avec *{counterparty}* est {when}.\n_ID : {id}_"
    ),

    # -- appointment statuses --
    "status_pending": "en attente",
    "status_confirmed": "confirmé",
    "status_counter_proposed": "horaire proposé",
    "status_cancelled": "annulé",
    "status_declined": "refusé",
}
