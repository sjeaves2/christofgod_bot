"""Spanish (es) strings."""

STRINGS: dict[str, str] = {
    # -- welcome / help --
    "welcome": (
        "👋 ¡Bienvenido a *{bot_name}*!\n\n"
        "Envío recordatorios de las Santas Convocaciones de Dios, "
        "servicios especiales y eventos.\n\n{commands}"
    ),
    "user_commands": (
        "*Comandos disponibles:*\n"
        "/help — mostrar este mensaje\n"
        "/menu — mostrar el menú de botones\n"
        "/events — próximos eventos (próximos 30 días)\n"
        "/exportcalendar — descargar un archivo de calendario ICS\n"
        "/appointment — solicitar una reunión con un oficial de la iglesia\n"
        "/myappointments — ver tus citas\n"
        "/cancelappointment — cancelar una cita pendiente o confirmada\n"
        "/reschedule — proponer una nueva hora para una cita próxima\n"
        "/settimezone — establecer tu zona horaria para las horas mostradas\n"
        "/language — elegir tu idioma\n"
        "/notifications — elegir qué recordatorios recibes\n"
        "/prayer — enviar una petición de oración\n"
        "/privacy — qué guarda el bot sobre ti\n"
        "/donate — apoyar a la congregación con una ofrenda\n"
        "/announcements — ver los anuncios actuales\n"
        "/stop — cancelar la suscripción a las notificaciones"
    ),
    "start_menu_hint": (
        "Toque un botón abajo para comenzar, "
        "o envíe /help para ver todos los comandos."
    ),
    "digest_festival_passover": "la Pascua y la Fiesta de los Panes sin Levadura",
    "digest_festival_shavuot": "Shavuot",
    "digest_festival_high_holy_days": "las Fiestas Solemnes",
    "digest_and": " y ",
    "digest_heads_up_title": "🗓 *En tres semanas: {festival}*",
    "digest_heads_up_intro": "Estos son los servicios, para que pueda planificar:",
    "digest_weekly_title": "🗓 *Esta semana: {festival}*",
    "digest_weekly_intro": "Servicios de la próxima semana (⭐️ indica los servicios de la fiesta):",
    "digest_footer": "Seguirá recibiendo el recordatorio habitual antes de cada servicio.",
    "menu_prompt": "¿Qué desea hacer?",
    "menu_btn_events": "📅 Eventos",
    "menu_btn_announcements": "📢 Anuncios",
    "menu_btn_appointment": "🗓 Pedir una cita",
    "menu_btn_myappointments": "📋 Mis citas",
    "menu_btn_prayer": "🙏 Petición de oración",
    "menu_btn_donate": "💝 Donar",
    "menu_btn_settings": "⚙️ Ajustes",
    "menu_btn_help": "❓ Ayuda",
    "menu_btn_language": "🌐 Idioma",
    "menu_btn_timezone": "🕒 Zona horaria",
    "menu_btn_notifications": "🔔 Notificaciones",
    "menu_btn_privacy": "🔒 Privacidad",
    "menu_btn_back": "⬅️ Volver",
    "share_contact_prompt": (
        "Para personalizar tu experiencia, comparte tu contacto "
        "(toca el botón de abajo). Puedes tocar Omitir si prefieres no hacerlo."
    ),
    "share_contact_button": "📱 Compartir mi contacto",
    "unsubscribed": "Has cancelado la suscripción. Envía /start para volver a suscribirte.",
    "bcast_individual_subscribers": "Suscriptores individuales",

    # -- events --
    "events_header": "*Próximos eventos (próximos 30 días):*\n",
    "events_none": "No hay eventos en los próximos 30 días.",

    # -- my appointments --
    "myappts_header": "*Tus citas:*",
    "myappts_none": "No tienes citas registradas.",
    "section_upcoming": "\n*Próximas:*",
    "section_past": "\n*Pasadas:*",
    "myappts_btn_reschedule": "📅 Reprogramar {n}",
    "myappts_btn_cancel": "❌ Cancelar {n}",
    "myappts_actions_hint": "Usa los botones de abajo para reprogramar o cancelar.",
    "myappts_no_longer": "Esa cita ya no se puede cambiar.",
    "myappts_yes_cancel": "Sí, cancelarla",
    "myappts_no_keep": "No, mantenerla",
    "appt_line": "• Con: {counterparty}\n   {when} — *{status}*\n   _ID: {id}_",

    "action_cancelled": "✖️ Cancelado. No se guardó ni se envió nada.",
    # -- cancel appointment --
    "cancel_none": "No tienes citas activas para cancelar.",
    "cancel_list_header": "*Tus citas activas:*\nElige una para cancelar:",
    "cancel_confirm_prompt": (
        "¿Cancelar la cita con *{official}* el {when}?\n\n"
        "Toca ✅ Sí para confirmar la cancelación, o ✖️ No para conservarla."
    ),
    "cancel_aborted": "Cancelación anulada.",
    "cancel_past": "Esa cita ya tuvo lugar y no se puede cancelar.",

    # -- reschedule appointment --
    "resched_none": "No tienes citas próximas para reprogramar.",
    "resched_list_header": "*Reprogramar una cita*\nElige una para reprogramar:",
    "resched_no_longer": "Esa cita ya no se puede reprogramar.",
    "resched_sent": (
        "✅ Tu solicitud de reprogramación ha sido enviada. Se te notificará cuando sea aceptada o "
        "rechazada."
    ),
    "cancel_done_by_official_to_user": (
        "❌ Tu cita (ID: `{id}`) con *{official}* "
        "ha sido cancelada por el oficial."
    ),
    "cancel_done_official_ack": (
        "✅ Cita `{id}` cancelada. Se ha notificado al solicitante."
    ),
    "cancel_done_requester_ack": "✅ Cita `{id}` cancelada.",
    "cancel_done_requester_ack_notified": (
        "✅ Cita `{id}` cancelada. Se ha notificado al oficial."
    ),

    # -- appointment request flow --
    "appt_choose_official": "*Solicitar una cita*\n\n¿Con quién te gustaría reunirte?",
    "appt_invalid_number": "Selección no válida.",
    "appt_limit_reached": (
        "Has alcanzado el límite de {max} citas con {official} "
        "en cualquier período de {days} días.\n\n"
        "Elige una fecha fuera de ese período, o cancela una cita "
        "existente con /cancelappointment."
    ),
    "appt_pick_day": (
        "Elige un día para tu reunión con *{official}*.\n"
        "Las horas se muestran en tu zona horaria ({tz})."
    ),
    "appt_pick_time": "*{official}* — {day}\n\nElige una hora ({tz}):",
    "appt_no_days": (
        "No hay horarios libres con *{official}* en los próximos {months} meses. "
        "Habla con la oficina de la iglesia."
    ),
    "appt_slot_gone": "⚠️ Esa hora ya no está disponible. Elige otra.",
    "appt_tap_hint": (
        "Usa los botones de arriba para elegir un día y una hora, "
        "o envía /cancel para salir."
    ),
    "appt_stale_buttons": (
        "⚠️ Esos botones ya no están vigentes. "
        "Envía /appointment para empezar una nueva solicitud."
    ),
    "appt_picker_closed": (
        "No se eligió una nueva hora, así que no ha cambiado nada. "
        "(/cancelappointment cancela una cita por completo.)"
    ),
    "appt_chosen": "*{official}* — {when}",
    "appt_btn_calendar": "◀️ Calendario",
    "appt_btn_send": "✅ Enviar solicitud",
    "appt_btn_cancel": "✖️ Cancelar",
    "appt_ask_desc": "Breve descripción del motivo de la reunión (máximo 128 caracteres):",
    "appt_summary": (
        "*Resumen de la solicitud de cita:*\n"
        "Con: {official}\n"
        "Cuándo: {when}\n"
        "Descripción: {desc}\n\n"
        "¿Enviar esta solicitud?"
    ),
    "appt_confirm_tap_hint": (
        "Toca ✅ Enviar solicitud o ✖️ Cancelar debajo del resumen de arriba."
    ),
    "appt_request_cancelled": "Solicitud cancelada.",
    "appt_overlap_not_submitted": (
        "Esa hora se solapa con tu cita con {official} "
        "(ID: `{id}`). Solicitud no enviada."
    ),
    "appt_limit_not_submitted": (
        "Has alcanzado el límite de {max} citas con {official} "
        "en cualquier período de {days} días. Solicitud no enviada."
    ),
    "appt_cooldown": (
        "⏳ Acabas de hacer un cambio de cita. Espera unos "
        "{seconds} segundo(s) más antes de enviar otra solicitud."
    ),
    "appt_too_many_pending": (
        "📋 Ya tienes {max} solicitud(es) pendiente(s) esperando respuesta. "
        "Espera a que una sea confirmada o rechazada antes de enviar otra."
    ),
    "appt_submitted": (
        "✅ *¡Solicitud enviada!* (ID: `{id}`)\n"
        "Te notificaré cuando tu solicitud sea aceptada, rechazada "
        "o se sugiera una nueva hora."
    ),
    "appt_confirmed_user": (
        "✅ *¡Tu cita (ID: `{id}`) ha sido confirmada!*\n"
        "Con: {official}\n"
        "Cuándo: {when}\n\n"
        "Se adjunta un archivo de calendario ICS."
    ),
    "appt_ics_caption": "Importa este archivo en tu aplicación de calendario.",

    # -- notifications --
    "notif_reminder_title": "🔔 *Recordatorio: {name}*",
    "notif_service_begins": "El servicio comienza: {when}",
    "notif_join": "🔗 Unirse: {url}",
    "ann_link_button": "🔗 Abrir enlace",
    "translate_button": "🌐 Traducir",
    "translate_button_titled": "🌐 Traducir: {title}",
    "notif_join_button": "🔗 Unirse al servicio",
    "notif_announcements_header": "⚠️ *Anuncios:*",

    # -- /settimezone --
    "tz_prompt": (
        "*Establece tu zona horaria*\n\n"
        "Toca una zona abajo o escribe cualquier nombre de zona IANA "
        "(p. ej. `America/New_York`):"
    ),
    "tz_invalid": "Esa no es una zona horaria reconocida. Inténtalo de nuevo (o /cancel):",
    "tz_set": "✅ Tu zona horaria se ha establecido a *{tz}*.\nHora local actual: {now}",

    # -- /language --
    "lang_prompt": "*Elige tu idioma*",
    "lang_set": "✅ Idioma establecido a *{language}*.",

    # -- /notifications (recordatorios personales opcionales) --
    "notif_cat_convocations": "Sábado y otras Santas Convocaciones",
    "notif_cat_sunday_prayer": "Oración del domingo por la mañana",
    "notif_cat_special": "Eventos especiales",
    "notif_prefs_prompt": (
        "*Recordatorios personales*\n\n"
        "Elige qué recordatorios quieres recibir directamente. "
        "Es útil si no estás en un chat de grupo de la iglesia. "
        "Toca para activar/desactivar cada uno y luego toca Listo."
    ),
    "notif_prefs_done": "✔️ Listo",
    "notif_prefs_none": (
        "Has desactivado todos los recordatorios personales. "
        "Puedes volver a activarlos en cualquier momento con /notifications."
    ),
    "notif_prefs_saved": "✅ Recibirás recordatorios personales de:\n{list}",

    # -- temas de /help --
    "help_topic_hint": (
        "Para más detalles de un comando, envía `/help <comando>` (p. ej. `/help appointment`)."
    ),
    "help_unknown_topic": "No tengo ayuda para eso. Prueba con: {topics}",
    "prayer_rate_limited": (
        "🙏 Para que cada petición reciba la atención que merece, hay una breve "
        "espera entre peticiones de oración.\n\nPuede enviar otra a las {when}.\n\n"
        "Si es urgente, comuníquese directamente con un ministro."
    ),
    "group_nudge": (
        "Mantengamos esto fuera del chat del grupo: escríbame en privado "
        "y le responderé allí."
    ),
    "group_nudge_button": "Abrir un chat privado",
    "edited_message_ignored": (
        "No respondo a mensajes editados. Envíelo de nuevo como un mensaje nuevo."
    ),
    "unknown_command": (
        "{command} no es un comando válido. "
        "Escriba /help para ver los comandos disponibles."
    ),
    "help_appointment": (
        "*/appointment* — Solicita una reunión con un oficial de la iglesia.\n\n"
        "Elige al oficial y luego toca un día en el calendario y una hora. Las horas se "
        "muestran en tu zona horaria, y solo aparecen horarios de oficina libres; los días "
        "de fiesta y los feriados federales de EE. UU. están cerrados. Él (o su "
        "representante) confirmará, rechazará o sugerirá otra hora. Una vez confirmada "
        "recibes un archivo de calendario."
    ),
    "help_myappointments": (
        "*/myappointments* — Muestra tus citas próximas y pasadas y su estado. Cada cita "
        "próxima tiene botones para reprogramarla o cancelarla."
    ),
    "help_cancelappointment": (
        "*/cancelappointment* — Cancela una cita próxima. Elígela de la lista y confirma. "
        "Se notifica a la otra parte. Las citas pasadas no se pueden cancelar."
    ),
    "help_reschedule": (
        "*/reschedule* — Propone una nueva hora para una cita próxima. Elígela, toca un "
        "nuevo día y una hora, y la otra parte acepta o rechaza. Si se rechaza, se "
        "mantiene la hora original. (El botón Reprogramar de /myappointments hace lo mismo.)"
    ),
    "help_events": (
        "*/events* — Muestra las convocaciones, servicios y eventos de los próximos 30 días, "
        "con sus enlaces para unirse."
    ),
    "help_exportcalendar": (
        "*/exportcalendar* — Descarga un archivo de calendario ICS de los próximos eventos "
        "para importarlo a tu aplicación de calendario."
    ),
    "help_settimezone": (
        "*/settimezone* — Establece tu zona horaria para ver fechas y horas en tu hora local. "
        "Toca una zona común o escribe un nombre IANA (p. ej. `America/New_York`)."
    ),
    "help_language": "*/language* — Elige el idioma que el bot usa contigo.",
    "help_notifications": (
        "*/notifications* — Elige qué recordatorios recibes como mensajes personales "
        "(Sábado y Santas Convocaciones, Oración del domingo por la mañana, Eventos especiales). "
        "Útil si no estás en un chat de grupo de la iglesia."
    ),
    "help_prayer": (
        "*/prayer* — Envía una petición de oración al liderazgo del ministerio. "
        "Indica qué tipo de oración necesitas, por quién es y cualquier fecha "
        "importante. Tu petición se comparte solo con el liderazgo, y su texto se "
        "elimina una vez respondida."
    ),
    "help_privacy": (
        "*/privacy* — Qué guarda el bot sobre ti, quién puede verlo, cuánto "
        "tiempo se conserva y cómo eliminarlo. Envía /stop para borrar tu "
        "registro en cualquier momento."
    ),
    "help_donate": (
        "*/donate* — Apoya a la congregación con una ofrenda. Abre una página "
        "segura de donaciones donde puedes contribuir."
    ),

    # -- /prayer --
    "prayer_prompt": (
        "🙏 *Petición de Oración*\n\n"
        "Comparte aquello por lo que deseas oración. Ayuda incluir:\n\n"
        "• *Qué tipo de oración* — salud, finanzas, consuelo, esperanza, "
        "sabiduría, dirección, bienestar general\n"
        "• *Por quién es* — por ti, un familiar, un amigo\n"
        "• *Alguna fecha importante* — una cirugía, una cita en el tribunal, "
        "una entrevista\n\n"
        "Comparte los detalles que desees, hasta {limit} caracteres. Tu "
        "petición es privada: se comparte únicamente con el liderazgo del "
        "ministerio, y con nadie más.\n\n"
        "Envía /cancel en cualquier momento para detenerte."
    ),
    "prayer_empty": "Envía el texto de tu petición de oración, o /cancel.",
    "prayer_too_long": (
        "Son {actual} caracteres; el límite es {limit}. "
        "Acórtala un poco y envíala de nuevo."
    ),
    "prayer_confirm": (
        "Revisa tu petición:\n\n"
        "{request}\n\n"
        "Envía *sí* para enviarla, *modify* para cambiarla, o *cancel* para descartarla."
    ),
    "prayer_confirm_unclear": (
        "Envía *sí* para enviarla, *modify* para cambiarla, o *cancel*."
    ),
    "prayer_modify": (
        "Esto es lo que escribiste. Cópialo, haz tus cambios y envíalo de nuevo:\n\n"
        "```\n{request}\n```"
    ),
    "prayer_cancelled": "Tu petición de oración fue descartada. No se envió nada.",
    "prayer_received": (
        "🙏 *Tu petición ha sido recibida.*\n\n"
        "Ha sido presentada ante el liderazgo del ministerio, y está siendo "
        "llevada en oración.\n\n"
        "_Dios es nuestro amparo y fortaleza, nuestro pronto auxilio en las "
        "tribulaciones._ Tu socorro viene del SEÑOR, y la oración eficaz del "
        "justo puede mucho.\n\n"
        "Ten la seguridad de que has sido escuchado — por nosotros, y por Él.\n\n"
        "Tu referencia es `{request_id}`."
    ),
    "prayer_response_intro": (
        "🙏 *Una respuesta a tu petición de oración*\n\n"
        "En respuesta a la petición de oración que enviaste el {date} "
        "(`{request_id}`), el liderazgo del ministerio te envía lo siguiente:"
    ),
    # -- /privacy --
    "privacy_message": (
        "🔒 *Privacidad*\n\n"
        "Este bot guarda tu nombre de Telegram, tus preferencias y las citas "
        "que solicites. No lee las conversaciones normales de los grupos y "
        "nunca comparte tu información fuera del liderazgo del ministerio.\n\n"
        "Envía /stop en cualquier momento para eliminar tu registro.\n\n"
        "Toca abajo para leer la política completa."
    ),
    "privacy_button": "Leer la política de privacidad",
    # -- /donate --
    "donate_message": (
        "🙏 *Apoya a Christ of God Ministries*\n\n"
        "Tu generosidad ayuda a sostener nuestro ministerio y alcance. "
        "Si deseas contribuir, toca el botón de abajo — "
        "¡gracias, y que el SEÑOR te bendiga!"
    ),
    "donate_button": "💝 Donar ahora",
    "donate_not_configured": (
        "Las donaciones en línea aún no están configuradas. Habla con el "
        "Anciano L. Williams sobre las formas de contribuir."
    ),

    # -- /announcements --
    "ann_header": "📣 *Anuncios*",
    "ann_none": "No hay anuncios en este momento.",
    "ann_until": "_Válido hasta el {date}_",
    "help_announcements": (
        "*/announcements* — Ver los anuncios actuales de la congregación. "
        "Cada uno se muestra hasta que pase su fecha de expiración."
    ),

    # -- recordatorios de citas --
    "appt_reminder_user": (
        "⏰ *Recordatorio de cita*\n\n"
        "Tu cita con *{counterparty}* es {when}.\n_ID: {id}_"
    ),
    "appt_reminder_official": (
        "⏰ *Recordatorio de cita*\n\n"
        "Tu cita con *{counterparty}* es {when}.\n_ID: {id}_"
    ),

    # -- appointment statuses --
    "status_pending": "pendiente",
    "status_confirmed": "confirmada",
    "status_counter_proposed": "hora propuesta",
    "status_cancelled": "cancelada",
    "status_declined": "rechazada",
}
