#!/usr/bin/env python3
"""Generate the Amano landing pages: English root + six localized folders,
the guides from src/guides/ with a hub per language, sitemap.xml (with each
page's lastmod), robots.txt and llms.txt; then run scripts/check-site.py.

One template, one strings table. Copy follows the approved App Store
metadata voice (docs/localization/app-store-metadata.json in the app repo).
Run `python3 build.py` after editing, then commit the generated files.
"""
import datetime
import html
import json
import pathlib
import re
import subprocess
import sys
import unicodedata

import qr

ROOT = pathlib.Path(__file__).resolve().parent
BASE = "https://getamano.app/"
APP_ID = "6809212902"
PROVIDER_TOKEN = "128749840"

# locale key -> (folder, html lang, hreflang, storefront path, App Store link label).
# hreflang may be a tuple: Mexico also takes the generic "es", so Spanish
# speakers outside Spain land on Mexican Spanish (the owner, 13 Dec 2026).
LOCALES = {
    "en": ("", "en", "en", "", "Download on the App Store"),
    "es": ("es/", "es-ES", "es-ES", "es/", "Consíguelo en el App Store"),
    "mx": ("mx/", "es-MX", ("es-MX", "es"), "mx/", "Descárgalo en el App Store"),
    "fr": ("fr/", "fr", "fr", "fr/", "Télécharger dans l’App Store"),
    "de": ("de/", "de", "de", "de/", "Laden im App Store"),
    "it": ("it/", "it", "it", "it/", "Scarica su App Store"),
    "pt": ("pt/", "pt-PT", "pt-PT", "pt/", "Descarregar na App Store"),
    "tr": ("tr/", "tr", "tr", "tr/", "App Store’dan indir"),
}

S = {
"en": dict(
    title="Amano: PDF Scanner &amp; Signer for iPhone, No Subscription",
    desc="Scan, sign and share documents on iPhone. Every copy says what it’s for, and your original never changes. No account. No subscription: pay once.",
    getapp="Get the app",
    h1="Scan, sign and share. <em>Privately.</em> No&nbsp;subscription.",
    lede="Scan paper into a clean PDF, sign the copy you send, and share only the pages needed, marked with what they’re for. Your original never changes.",
    ctanote="Try every feature free for 7 days, with no automatic charge. Then <strong>pay once. No subscription.</strong> The App Store shows your price before you buy.",
    figcap="Thirty-five seconds: three photos become one PDF, watermarked, shared.",
    f1h="Private by design", f1p="No Amano account needed. Your documents stay on your iPhone or iPad, with an encrypted copy in your own iCloud unless you turn sync off. You can lock Amano with Face&nbsp;ID.",
    f2h="Keep track of renewal dates", f2p="Amano looks for expiry dates when you save a document. Check the suggested date and set a reminder for your passport, permit or policy.",
    f3h="Sign it on your phone", f3p="Draw or type your signature, place it on the page, and send a signed copy. The original stays untouched.",
    f4h="Watermark every copy", f4p="Mark a copy with its recipient and purpose: “For the gym”, “Rental only”. Your original stays unchanged.",
    f5h="Many files, one PDF", f5p="Photos and PDFs become one ordered document — contracts, receipts, school forms — ready to share.",
    f6h="Review before you share", f6p="Choose the pages and files to include, check your watermark or signature, then share the copy. Your original stays unchanged.",
    ph2="Your documents stay yours.",
    price="7 days free &middot; pay once &middot; no subscription",
    made="made by M&amp;D in Madrid", privacy="Privacy", terms="Terms", support="Support", review="Write a review", heroalt="Amano document vault with private folders and search on iPhone", tagfree="Included in your 7-day trial", tagunl="Included in your 7-day trial", alsoh="Also in Amano", freeh="Copy key details without retyping", freep="Extract useful details from a document, then copy one item or everything at once. Check the results against the original before using them. Requires a supported iPhone with Apple Intelligence enabled and its on-device model downloaded and ready.", store="App&nbsp;Store",
    videolabel="Amano turning three photos into one watermarked PDF and sharing it",
    shotsh2="A look inside",
    shotsalt=["Renewals screen reminding about an expiring passport", "Placing a signature on a document page", "Reviewing a watermarked copy before sharing"],
    shotcaps=["Confirm the expiry date Amano finds. Set a reminder to renew.", "Draw or type your signature, place it on the page, and share a signed copy.", "Review the copy before sharing. Your original stays unchanged."],
    faqh2="Questions, answered",
    faq=[
        ("How does the free trial work?", "New customers can try every feature for seven days, with no document or folder limits. Smart extraction requires a supported device with Apple Intelligence enabled and its on-device model ready. After the trial, choose a one-time purchase to keep full access. No subscription and no automatic charge."),
        ("What happens when my trial ends?", "You can still view your saved documents and export plain copies, without signatures or watermarks added by Amano. You can also copy details already extracted from your documents. A one-time purchase unlocks adding documents and using the full set of features again."),
        ("Can I buy before the trial ends?", "Yes. You can unlock Amano at any time during your trial. Pay once for permanent full access, with no subscription."),
        ("What if I already had Amano?", "Customers who first downloaded Amano before the seven-day-trial release keep full access forever, at no extra cost. This includes existing free customers. Existing purchases remain valid."),
        ("Where are my documents stored?", "On your iPhone or iPad, encrypted, with an encrypted copy in your own iCloud unless you turn sync off."),
        ("What happens if I lose my phone?", "With iCloud sync on, your vault is waiting on your next iPhone. Without it, documents live only on the device — that is the trade-off of fully local storage."),
        ("What does the one-time purchase unlock?", "Permanent full access: unlimited documents and private folders, watermarked or signed copies, renewal reminders, personal iCloud backup, document kits and Home Screen widgets. Smart extraction is included on supported devices with Apple Intelligence enabled and its on-device model ready. The app shows your local price before you buy."),
        ("Do I need to create an account?", "No. Amano works the moment you open it. There is nothing to sign up for."),
    ],
    painh2="Sound familiar?",
    pains=[
        ("&ldquo;Where&rsquo;s the passport?&rdquo;",
         "At a counter, scrolling months of camera roll for a document you know you photographed. In Amano it&rsquo;s one search away — behind Face&nbsp;ID, in folders that make sense."),
        ("&ldquo;It expired last month.&rdquo;",
         "Check the expiry date Amano suggests when you save, then set an advance reminder for your ID, policy or permit."),
        ("&ldquo;I emailed my ID&hellip; who has it now?&rdquo;",
         "Add a visible purpose to the copy you share, such as &ldquo;rental application only&rdquo;. Your original stays unchanged."),
    ],
    priceh2="Try it for a week. Keep it with one payment.",
    freecolh="7-day free trial", unlcolh="Amano forever",
    pricefree=["Every feature for seven days", "Unlimited documents and private folders", "Watermarked and signed copies", "No automatic charge"],
    pricenum="€7.99", priceonce="One payment. Permanent full access.",
    priceunl=["Unlimited scanning and document storage", "Watermarked and signed copies", "Renewal reminders", "Personal iCloud backup", "Kits and Home Screen widgets", "Smart extraction on supported devices"],
    pricenote="Buy at any time, during or after your trial. Your local price is shown in the app before purchase. No subscription. After the trial, saved documents remain viewable and exportable as plain copies, without signatures or watermarks added by Amano.",
    scanh="Scan it once. Find it forever.",
    scanp="Point the camera at any paper — or import from Photos, Files and other apps. Several photos become one tidy PDF, filed where you&rsquo;ll actually find it, behind Face&nbsp;ID.",
    wmh="Share a copy with a clear purpose.",
    wmp="Add the recipient and intended use as a visible watermark: &ldquo;rental application only&rdquo;, &ldquo;for the gym&rdquo;. Your original stays unchanged.",
    wmalt="A shared ID copy with a personal watermark across it",

),
"es": dict(
    title="Amano: DNI y documentos — Carnet, tarjeta sanitaria, PDF",
    desc="DNI, carnet, tarjeta sanitaria y papeles de casa en una app privada. Escanéalos, fírmalos y comparte copias seguras. Sin cuenta ni suscripción: pagas una vez.",
    getapp="Descargar la app",
    h1="Lo importante, <em>a mano.</em> Sin&nbsp;suscripción.",
    lede="Tu DNI, el carnet de conducir, la tarjeta sanitaria, el pasaporte, los seguros y los papeles del colegio en una app privada. Encuéntralos en segundos cuando te los pidan y pon un aviso meses antes de cada renovación.",
    ctanote="Prueba todas las funciones gratis durante 7 días. Después, desbloquea Amano para siempre con un pago de <strong>7,99 €</strong> (el precio puede variar según el país). Consulta tu precio en la app. Sin suscripción ni cobro automático.",
    figcap="Treinta y cinco segundos: tres fotos se convierten en un PDF, con marca de agua, compartido.",
    f1h="Privacidad desde el principio", f1p="Sin cuenta de Amano. Tus documentos se quedan en tu dispositivo, con una copia cifrada en tu propio iCloud salvo que desactives la sincronización. Puedes bloquear Amano con Face&nbsp;ID.",
    f2h="Renovado a tiempo", f2p="Al guardar un documento, comprueba la fecha de caducidad que sugiere Amano y activa un recordatorio para pasaportes, permisos y pólizas.",
    f3h="Fírmalo desde el móvil", f3p="Haz tu firma, colócala en la página y envía una copia firmada. El original no cambia.",
    f4h="Marca de agua en cada copia", f4p="Añade el destinatario y el propósito a una copia. El original no cambia.",
    f5h="Varios archivos, un solo PDF", f5p="Fotos y PDF se convierten en un único documento ordenado: contratos, recibos, papeles del cole, listos para compartir.",
    f6h="Comparte seguro desde el móvil", f6p="Revisa cada página y cada archivo antes de que salga de tu iPhone. Las carpetas familiares reúnen el papeleo compartido.",
    ph2="Tus documentos siguen siendo tuyos.",
    price="7 días gratis &middot; un pago para desbloquearla para siempre &middot; sin suscripción",
    made="hecho por M&amp;D en Madrid", privacy="Privacidad", terms="Condiciones", support="Ayuda", review="Escribe una reseña", heroalt="El espacio de Amano en un iPhone", tagfree="Incluido en tu prueba de 7 días", tagunl="Incluido en tu prueba de 7 días", alsoh="Y además, en Amano", freeh="Prueba todas las funciones", freep="Durante 7 días puedes escanear, importar, organizar y compartir tus documentos sin límites. Después puedes comprar el acceso completo para siempre con un solo pago. Sin suscripción ni cobro automático.", store="App&nbsp;Store",
    videolabel="Amano convirtiendo tres fotos en un PDF con marca de agua y compartiéndolo",
    shotsh2="Un vistazo por dentro",
    shotsalt=["Pantalla de renovaciones avisando de un pasaporte a punto de caducar", "Colocando una firma en la página de un documento", "Una carpeta familiar compartida con documentos de viaje"],
    shotcaps=["Confirma la fecha que detecta Amano. Activa un recordatorio para renovar.", "Haz tu firma, colócala en la página y comparte una copia limpia.", "Comparte una carpeta con tu familia. Tus archivos privados, por separado."],
    faqh2="Preguntas, respondidas",
    faq=[
        ("¿Cómo funciona la prueba gratuita?", "Las personas nuevas pueden probar todas las funciones durante siete días, sin límites de documentos ni carpetas. Después pueden desbloquear el acceso completo para siempre con un solo pago. No hay suscripción ni cobro automático."),
        ("¿Qué pasa cuando termina la prueba?", "Puedes seguir viendo tus documentos guardados y exportarlos como copias simples. Los detalles ya extraídos siguen disponibles para copiar. Para añadir documentos y usar todas las funciones necesitas desbloquear Amano con un solo pago."),
        ("¿Puedo comprar antes de que termine la prueba?", "Sí. Puedes desbloquear Amano en cualquier momento durante la prueba. El acceso completo empieza inmediatamente y el pago es único."),
        ("¿Dónde se guardan mis documentos?", "En tu iPhone o iPad, cifrados, con una copia cifrada en tu propio iCloud salvo que desactives la sincronización."),
        ("¿Qué pasa si pierdo el móvil?", "Con la sincronización de iCloud activada, tu espacio te espera en tu siguiente iPhone. Sin ella, los documentos viven solo en el dispositivo: es la contrapartida del almacenamiento totalmente local."),
        ("¿Qué incluye exactamente el pago único?", "Acceso completo para siempre: documentos y carpetas privadas ilimitados, copias con firma o marca de agua, recordatorios de caducidad, copia personal en iCloud, kits y widgets. La extracción inteligente requiere un iPhone compatible. Sin suscripción."),
        ("¿Necesito crear una cuenta?", "No. Amano funciona desde el momento en que lo abres. No hay nada que registrar."),
    ],
),
"mx": dict(
    # Mexico (13 Dec 2026): the professionals' persona, signing first, in
    # Mexican Spanish. Title, description and lede from amano-aso's es-MX
    # listing for 1.7.1; the heading is the store creative's.
    title="Amano: Escáner PDF y firma para iPhone, sin suscripción",
    desc="Escanea, firma y comparte tus documentos en el iPhone. Cada copia dice para qué es y el original no cambia. Sin cuenta ni suscripción: un pago de $149 MXN.",
    getapp="Descargar la app",
    h1="Escanea, firma y comparte. <em>En privado.</em> Sin&nbsp;suscripción.",
    lede="Todos tus documentos en una app privada. Escanea papeles y conviértelos en un PDF limpio, firma la copia que envías y comparte solo las páginas necesarias, con una marca que dice para qué son. El original no cambia.",
    ctanote="Prueba todas las funciones gratis durante 7 días. Después, pagas una sola vez <strong>$149 MXN</strong> para usar Amano para siempre. Consulta tu precio en la app. Sin suscripción ni cobro automático.",
    heroalt="Los documentos de Amano en un iPhone",
    f1p="Sin cuenta de Amano. Tus documentos se quedan en tu dispositivo, con una copia cifrada en tu propio iCloud a menos que desactives la sincronización. Puedes bloquear Amano con Face&nbsp;ID.",
    ph2="Tus documentos siguen siendo tuyos.",
    price="7 días gratis &middot; un solo pago de $149 MXN &middot; sin suscripción",
    made="hecho por M&amp;D en Madrid", privacy="Privacidad", terms="Términos", support="Ayuda", review="Escribe una reseña", store="App&nbsp;Store",
    faqh2="Preguntas frecuentes",
    faq=[
        ("¿Cómo funciona la prueba gratis?", "Si es la primera vez que usas Amano, puedes probar todas las funciones durante siete días, sin límite de documentos ni de carpetas. Después puedes comprar el acceso completo para siempre con un solo pago. No hay suscripción ni cobro automático."),
        ("¿Qué pasa cuando termina la prueba?", "Puedes seguir viendo tus documentos guardados y exportarlos como copias simples, sin firma ni marca de agua. También puedes copiar los datos que ya se extrajeron. Para agregar documentos y usar todas las funciones, desbloqueas Amano con un solo pago."),
        ("¿Puedo comprar antes de que termine la prueba?", "Sí. Puedes desbloquear Amano en cualquier momento de la prueba. El acceso completo empieza de inmediato y pagas una sola vez."),
        ("¿Dónde se guardan mis documentos?", "En tu iPhone o iPad, cifrados, con una copia cifrada en tu propio iCloud a menos que desactives la sincronización."),
        ("¿Qué pasa si pierdo mi celular?", "Con la sincronización de iCloud activada, tus documentos te esperan en tu siguiente iPhone. Si la desactivas, solo están en ese dispositivo."),
        ("¿Qué incluye el pago único?", "Acceso completo para siempre: documentos y carpetas privadas sin límite, copias con firma o marca de agua, avisos de vencimiento, copia cifrada en tu iCloud, kits y widgets. La extracción inteligente necesita un iPhone compatible. Sin suscripción."),
        ("¿Necesito crear una cuenta?", "No. Amano funciona desde que lo abres. No te registras ni das tu correo."),
    ],
),
"fr": dict(
    title="Amano : Scanner et signer — Papiers privés, sans compte",
    desc="Scanne, signe et partage tes papiers depuis un seul endroit privé. Chaque copie dit à quoi elle sert et l’original ne change pas. Sans compte ni abonnement.",
    getapp="Obtenir l’app",
    h1="Scanne, signe, partage. <em>En privé.</em> Sans&nbsp;abonnement.",
    lede="Scanne le papier en un PDF net, signe la copie que tu envoies et partage seulement les pages utiles, avec une mention qui dit à quoi elles servent. L’original ne change pas.",
    ctanote="Essaie toutes les fonctions gratuitement pendant 7 jours. Ensuite, débloque tout à vie avec un seul paiement de <strong>7,99 €</strong> (le prix peut varier selon le pays). Vérifie ton prix dans l’app. Aucun abonnement ni prélèvement automatique.",
    figcap="Trente-cinq secondes : trois photos deviennent un PDF, filigrané, partagé.",
    f1h="Privé dès la conception", f1p="Pas de compte Amano. Tes documents restent sur ton appareil, avec une copie chiffrée dans ton propre iCloud, sauf si tu désactives la synchronisation. Tu peux verrouiller Amano avec Face&nbsp;ID.",
    f2h="Renouvelé à temps", f2p="Quand tu enregistres un document, vérifie la date d’échéance suggérée par Amano et active un rappel pour tes passeports, permis et contrats.",
    f3h="Signe depuis ton iPhone", f3p="Dessine ou tape ta signature, place-la sur la page et envoie une copie signée. L’original ne change pas.",
    f4h="Un filigrane sur chaque copie", f4p="Indique le destinataire et l’usage sur la copie. L’original ne change pas.",
    f5h="Plusieurs fichiers, un seul PDF", f5p="Photos et PDF deviennent un document unique et ordonné : contrats, reçus, papiers d’école, prêts à partager.",
    f6h="Partage en sécurité, depuis le téléphone", f6p="Vérifie chaque page et chaque fichier avant qu’il quitte ton iPhone. Les dossiers familiaux réunissent les papiers partagés.",
    ph2="Tes documents restent les tiens.",
    price="7 jours gratuits &middot; un paiement pour tout débloquer à vie &middot; aucun abonnement",
    made="fait par M&amp;D à Madrid", privacy="Confidentialité", terms="Conditions", support="Assistance", review="Laisser un avis", heroalt="Le coffre Amano sur un iPhone", tagfree="Inclus dans ton essai de 7 jours", tagunl="Inclus dans ton essai de 7 jours", alsoh="Et aussi, dans Amano", freeh="Essaie toutes les fonctions", freep="Pendant 7 jours, scanne, importe, organise et partage tes documents sans limites. Ensuite, débloque l’accès complet à vie avec un seul paiement. Aucun abonnement ni prélèvement automatique.", store="App&nbsp;Store",
    videolabel="Amano transforme trois photos en un PDF filigrané et le partage",
    shotsh2="Un aperçu de l’intérieur",
    shotsalt=["Écran des renouvellements signalant un passeport bientôt expiré", "Pose d’une signature sur la page d’un document", "Un dossier familial partagé avec des documents de voyage"],
    shotcaps=["Confirmez la date repérée par Amano. Activez un rappel de renouvellement.", "Dessine ou tape ta signature, place-la sur la page et partage une copie propre.", "Partagez un dossier avec votre famille. Gardez vos fichiers privés à part."],
    faqh2="Vos questions, nos réponses",
    faq=[
        ("Comment fonctionne l’essai gratuit ?", "Les nouveaux utilisateurs peuvent essayer toutes les fonctions pendant sept jours, sans limite de documents ni de dossiers. Ensuite, un seul paiement débloque l’accès complet à vie. Aucun abonnement ni prélèvement automatique."),
        ("Que se passe-t-il à la fin de l’essai ?", "Tu peux continuer à consulter tes documents enregistrés et les exporter en copies simples. Les informations déjà extraites restent copiables. Pour ajouter des documents et utiliser toutes les fonctions, il faut débloquer Amano avec un seul paiement."),
        ("Où mes documents sont-ils stockés ?", "Sur ton iPhone ou iPad, chiffrés, avec une copie chiffrée dans ton propre iCloud, sauf si tu désactives la synchronisation."),
        ("Que se passe-t-il si je perds mon téléphone ?", "Avec la synchronisation iCloud activée, ton espace t’attend sur ton prochain iPhone. Sans elle, les documents ne vivent que sur l’appareil — c’est la contrepartie d’un stockage entièrement local."),
        ("Que comprend exactement le paiement unique ?", "Accès complet à vie : documents et dossiers privés illimités, copies signées ou filigranées, rappels d’échéance, sauvegarde personnelle iCloud, kits et widgets. L’extraction intelligente nécessite un iPhone compatible. Aucun abonnement."),
        ("Dois-je créer un compte ?", "Non. Amano fonctionne dès l’ouverture. Il n’y a rien à créer."),
    ],
),
"de": dict(
    title="Amano: PDF unterschreiben — Scannen, teilen, ohne Konto",
    desc="Scannen, unterschreiben und teilen, alles an einem privaten Ort. Jede Kopie sagt, wofür sie ist. Das Original bleibt unverändert. Kein Konto, kein Abo.",
    getapp="App laden",
    h1="Scannen, unterschreiben, teilen. <em>Privat.</em> Kein&nbsp;Abo.",
    lede="Scanne Papier zu einem sauberen PDF, unterschreibe die Kopie, die du verschickst, und teile nur die nötigen Seiten, mit einem Vermerk, wofür sie sind. Das Original bleibt unverändert.",
    ctanote="Teste alle Funktionen 7 Tage kostenlos. Danach schaltest du alles für einmalig <strong>7,99 €</strong> dauerhaft frei (der Preis kann je nach Land variieren). Prüfe deinen Preis in der App. Kein Abo und keine automatische Abbuchung.",
    figcap="Fünfunddreißig Sekunden: Drei Fotos werden ein PDF, mit Wasserzeichen, geteilt.",
    f1h="Privat von Grund auf", f1p="Kein Amano-Konto. Deine Dokumente bleiben auf deinem Gerät, mit einer verschlüsselten Kopie in deiner eigenen iCloud, außer du schaltest die Synchronisierung aus. Du kannst Amano mit Face&nbsp;ID sperren.",
    f2h="Rechtzeitig verlängert", f2p="Prüfe beim Speichern das von Amano vorgeschlagene Ablaufdatum und stelle eine Erinnerung für Reisepässe, Ausweise und Policen ein.",
    f3h="Unterschreibe am iPhone", f3p="Zeichne oder tippe deine Unterschrift, platziere sie auf der Seite und sende eine signierte Kopie. Das Original bleibt unverändert.",
    f4h="Wasserzeichen auf jeder Kopie", f4p="Kennzeichne eine Kopie mit Empfänger und Zweck. Das Original bleibt unverändert.",
    f5h="Viele Dateien, ein PDF", f5p="Fotos und PDFs werden ein geordnetes Dokument – Verträge, Belege, Schulunterlagen – bereit zum Teilen.",
    f6h="Sicher teilen, direkt vom Handy", f6p="Prüfe jede Seite und jede Datei, bevor sie dein iPhone verlässt. Familienordner halten gemeinsame Unterlagen an einem Ort.",
    ph2="Deine Dokumente bleiben deine.",
    price="7 Tage kostenlos &middot; einmalig dauerhaft freischalten &middot; kein Abo",
    made="von M&amp;D in Madrid gemacht", privacy="Datenschutz", terms="Bedingungen", support="Support", review="Bewertung schreiben", heroalt="Der Amano-Bereich auf einem iPhone", tagfree="In deiner 7-Tage-Testphase enthalten", tagunl="In deiner 7-Tage-Testphase enthalten", alsoh="Außerdem in Amano", freeh="Alle Funktionen testen", freep="Teste 7 Tage lang Scannen, Importieren, Ordnen und Teilen ohne Limits. Danach schaltest du den vollständigen Zugang mit einer einmaligen Zahlung dauerhaft frei. Kein Abo und keine automatische Abbuchung.", store="App&nbsp;Store",
    videolabel="Amano macht aus drei Fotos ein PDF mit Wasserzeichen und teilt es",
    shotsh2="Ein Blick hinein",
    shotsalt=["Verlängerungs-Ansicht warnt vor einem ablaufenden Reisepass", "Eine Unterschrift wird auf einer Dokumentseite platziert", "Ein geteilter Familienordner mit Reisedokumenten"],
    shotcaps=["Bestätige das erkannte Ablaufdatum. Lass dich ans Verlängern erinnern.", "Zeichne oder tippe deine Unterschrift, platziere sie auf der Seite und teile eine saubere Kopie.", "Teile einen Ordner mit deiner Familie. Deine privaten Dateien bleiben privat."],
    faqh2="Fragen, beantwortet",
    faq=[
        ("Wie funktioniert die kostenlose Testphase?", "Neue Nutzer können sieben Tage lang alle Funktionen ohne Dokument- oder Ordnerlimit testen. Danach schaltet eine einmalige Zahlung den vollständigen Zugang dauerhaft frei. Kein Abo und keine automatische Abbuchung."),
        ("Was passiert nach der Testphase?", "Du kannst deine gespeicherten Dokumente weiterhin ansehen und als einfache Kopien exportieren. Bereits extrahierte Details bleiben kopierbar. Für neue Dokumente und alle Funktionen brauchst du die dauerhafte Freischaltung mit einer einmaligen Zahlung."),
        ("Wo werden meine Dokumente gespeichert?", "Auf deinem iPhone oder iPad, verschlüsselt, mit einer verschlüsselten Kopie in deiner eigenen iCloud, außer du schaltest die Synchronisierung aus."),
        ("Was passiert, wenn ich mein iPhone verliere?", "Mit iCloud-Synchronisierung wartet dein Bereich auf deinem nächsten iPhone. Ohne sie leben die Dokumente nur auf dem Gerät — das ist der Preis rein lokaler Speicherung."),
        ("Was genau enthält der Einmalkauf?", "Dauerhafter Vollzugriff: unbegrenzte Dokumente und private Ordner, Kopien mit Unterschrift oder Wasserzeichen, Ablauferinnerungen, persönliches iCloud-Backup, Kits und Widgets. Intelligente Texterkennung erfordert ein unterstütztes iPhone. Kein Abo."),
        ("Brauche ich ein Konto?", "Nein. Amano funktioniert ab dem ersten Öffnen. Es gibt nichts zu registrieren."),
    ],
),
"it": dict(
    title="Amano: Firma documenti — Copie sicure, senza account",
    desc="Scansiona, firma e condividi i tuoi documenti da un unico posto privato. Ogni copia dice a cosa serve e l’originale non cambia. Nessun account, nessun abbonamento.",
    getapp="Scarica l’app",
    h1="Scansiona, firma, condividi. <em>In privato.</em> Nessun&nbsp;abbonamento.",
    lede="Scansiona la carta in un PDF pulito, firma la copia che invii e condividi solo le pagine che servono, con una dicitura che dice a cosa servono. L’originale non cambia.",
    ctanote="Prova tutte le funzioni gratis per 7 giorni. Poi sblocca tutto per sempre con un unico pagamento di <strong>7,99 €</strong> (il prezzo può variare in base al Paese). Controlla il tuo prezzo nell’app. Nessun abbonamento né addebito automatico.",
    figcap="Trentacinque secondi: tre foto diventano un PDF, con filigrana, condiviso.",
    f1h="Privato fin dall’inizio", f1p="Nessun account Amano. I documenti restano sul dispositivo, con una copia cifrata nel tuo iCloud, a meno che tu non disattivi la sincronizzazione. Puoi bloccare Amano con Face&nbsp;ID.",
    f2h="Rinnovato in tempo", f2p="Quando salvi un documento, controlla la scadenza suggerita da Amano e imposta un promemoria per passaporti, patenti e polizze.",
    f3h="Firma dal telefono", f3p="Disegna o digita la firma, posizionala sulla pagina e invia una copia firmata. L’originale non cambia.",
    f4h="Filigrana su ogni copia", f4p="Indica destinatario e scopo sulla copia. L’originale non cambia.",
    f5h="Tanti file, un solo PDF", f5p="Foto e PDF diventano un unico documento ordinato: contratti, ricevute, moduli della scuola, pronti da condividere.",
    f6h="Condividi in sicurezza dal telefono", f6p="Controlla ogni pagina e ogni file prima che lasci il tuo iPhone. Le cartelle famiglia tengono insieme le pratiche condivise.",
    ph2="I tuoi documenti restano tuoi.",
    price="7 giorni gratis &middot; un pagamento per sbloccare tutto per sempre &middot; nessun abbonamento",
    made="fatto da M&amp;D a Madrid", privacy="Privacy", terms="Termini", support="Assistenza", review="Scrivi una recensione", heroalt="L’archivio Amano su un iPhone", tagfree="Incluso nella prova di 7 giorni", tagunl="Incluso nella prova di 7 giorni", alsoh="E inoltre, in Amano", freeh="Prova tutte le funzioni", freep="Per 7 giorni puoi scansionare, importare, organizzare e condividere i tuoi documenti senza limiti. Poi sblocca l’accesso completo per sempre con un unico pagamento. Nessun abbonamento né addebito automatico.", store="App&nbsp;Store",
    videolabel="Amano trasforma tre foto in un PDF con filigrana e lo condivide",
    shotsh2="Uno sguardo dentro",
    shotsalt=["Schermata dei rinnovi che segnala un passaporto in scadenza", "Una firma viene posizionata sulla pagina di un documento", "Una cartella famiglia condivisa con documenti di viaggio"],
    shotcaps=["Conferma la scadenza trovata da Amano. Imposta un promemoria per rinnovare.", "Disegna o digita la tua firma, posizionala sulla pagina e condividi una copia pulita.", "Condividi una cartella con la tua famiglia. I file privati restano a parte."],
    faqh2="Domande, risposte",
    faq=[
        ("Come funziona la prova gratuita?", "I nuovi utenti possono provare tutte le funzioni per sette giorni, senza limiti di documenti o cartelle. Poi un unico pagamento sblocca l’accesso completo per sempre. Nessun abbonamento né addebito automatico."),
        ("Cosa succede quando finisce la prova?", "Puoi continuare a vedere i documenti salvati ed esportarli come copie semplici. I dettagli già estratti restano copiabili. Per aggiungere documenti e usare tutte le funzioni devi sbloccare Amano con un unico pagamento."),
        ("Dove sono conservati i miei documenti?", "Sul tuo iPhone o iPad, cifrati, con una copia cifrata nel tuo iCloud, a meno che tu non disattivi la sincronizzazione."),
        ("Cosa succede se perdo il telefono?", "Con la sincronizzazione iCloud attiva, il tuo archivio ti aspetta sul prossimo iPhone. Senza, i documenti vivono solo sul dispositivo: è il compromesso dell’archiviazione interamente locale."),
        ("Cosa include esattamente il pagamento unico?", "Accesso completo per sempre: documenti e cartelle private illimitati, copie firmate o con filigrana, promemoria, backup personale iCloud, kit e widget. L’estrazione intelligente richiede un iPhone compatibile. Nessun abbonamento."),
        ("Devo creare un account?", "No. Amano funziona appena lo apri. Non c’è nulla da registrare."),
    ],
),
"pt": dict(
    title="Amano: Digitalizar e assinar — Documentos privados, sem conta",
    desc="Digitalize, assine e partilhe os seus documentos num só lugar privado. Cada cópia diz para que serve e o original não muda. Sem conta nem subscrição: paga uma vez.",
    getapp="Obter a app",
    h1="Digitalize, assine, partilhe. <em>Em privado.</em> Sem&nbsp;subscrição.",
    lede="Digitalize papel para um PDF limpo, assine a cópia que envia e partilhe só as páginas necessárias, com uma marca que diz para que servem. O original não muda.",
    ctanote="Experimente todas as funcionalidades gratuitamente durante 7 dias. Depois, desbloqueie tudo para sempre com um único pagamento de <strong>7,99 €</strong> (o preço pode variar consoante o país). Consulte o seu preço na app. Sem subscrição nem cobrança automática.",
    figcap="Trinta e cinco segundos: três fotos tornam-se um PDF, com marca de água, partilhado.",
    f1h="Privado por conceção", f1p="Sem conta Amano. Os documentos ficam no dispositivo, com uma cópia encriptada no seu próprio iCloud, a menos que desative a sincronização. Pode bloquear o Amano com o Face&nbsp;ID.",
    f2h="Renovado a tempo", f2p="Ao guardar um documento, confirme a validade sugerida pelo Amano e ative um lembrete para passaportes, cartas e apólices.",
    f3h="Assine no telemóvel", f3p="Desenhe ou escreva a assinatura, coloque-a na página e envie uma cópia assinada. O original não muda.",
    f4h="Marca de água em cada cópia", f4p="Marque a cópia com o destinatário e a finalidade. O original não muda.",
    f5h="Vários ficheiros, um só PDF", f5p="Fotos e PDF tornam-se um único documento ordenado: contratos, recibos, papéis da escola, prontos a partilhar.",
    f6h="Partilhe em segurança, do telemóvel", f6p="Reveja cada página e cada ficheiro antes de sair do seu iPhone. As pastas de família juntam a papelada partilhada.",
    ph2="Os seus documentos continuam seus.",
    price="7 dias grátis &middot; um pagamento para desbloquear tudo para sempre &middot; sem subscrição",
    made="feito por M&amp;D em Madrid", privacy="Privacidade", terms="Termos", support="Suporte", review="Escrever uma avaliação", heroalt="O espaço do Amano num iPhone", tagfree="Incluído no seu teste de 7 dias", tagunl="Incluído no seu teste de 7 dias", alsoh="E ainda, no Amano", freeh="Experimente tudo", freep="Durante 7 dias, digitalize, importe, organize e partilhe os seus documentos sem limites. Depois, desbloqueie o acesso completo para sempre com um único pagamento. Sem subscrição nem cobrança automática.", store="App&nbsp;Store",
    videolabel="O Amano transforma três fotos num PDF com marca de água e partilha-o",
    shotsh2="Um olhar por dentro",
    shotsalt=["Ecrã de renovações a avisar de um passaporte prestes a caducar", "Uma assinatura a ser colocada na página de um documento", "Uma pasta de família partilhada com documentos de viagem"],
    shotcaps=["Confirme a data de validade que o Amano encontra. Defina um lembrete para renovar.", "Desenhe ou escreva a sua assinatura, coloque-a na página e partilhe uma cópia limpa.", "Partilhe uma pasta com a família. Mantenha os ficheiros privados à parte."],
    faqh2="Perguntas, respondidas",
    faq=[
        ("Como funciona o teste gratuito?", "Os novos utilizadores podem experimentar todas as funcionalidades durante sete dias, sem limites de documentos ou pastas. Depois, um único pagamento desbloqueia o acesso completo para sempre. Sem subscrição nem cobrança automática."),
        ("O que acontece quando termina o teste?", "Pode continuar a ver os documentos guardados e exportá-los como cópias simples. Os detalhes já extraídos continuam disponíveis para copiar. Para adicionar documentos e usar todas as funcionalidades, precisa de desbloquear o Amano com um único pagamento."),
        ("Onde ficam guardados os meus documentos?", "No seu iPhone ou iPad, cifrados, com uma cópia encriptada no seu próprio iCloud, a menos que desative a sincronização."),
        ("O que acontece se perder o telemóvel?", "Com a sincronização iCloud ativa, o seu espaço espera por si no próximo iPhone. Sem ela, os documentos vivem apenas no dispositivo — é a contrapartida do armazenamento totalmente local."),
        ("O que inclui exatamente o pagamento único?", "Acesso completo para sempre: documentos e pastas privadas ilimitados, cópias assinadas ou com marca de água, lembretes, cópia pessoal no iCloud, kits e widgets. A extração inteligente requer um iPhone compatível. Sem subscrição."),
        ("Preciso de criar uma conta?", "Não. O Amano funciona assim que o abre. Não há nada para registar."),
    ],
),
"tr": dict(
    title="Amano — Belgeleri tarayın, imzalayın, paylaşın",
    desc="Belgelerinizi tek bir özel yerde tarayın, imzalayın ve paylaşın. Her kopya ne için olduğunu söyler, orijinal hiç değişmez. Hesap yok, abonelik yok: tek seferlik ödeme.",
    getapp="Uygulamayı edin",
    h1="Tarayın, imzalayın, paylaşın. <em>Tek bir özel yerde.</em> Abonelik&nbsp;yok.",
    lede="Kâğıdı temiz bir PDF’e tarayın, gönderdiğiniz kopyayı imzalayın ve yalnızca gereken sayfaları, ne için olduğunu yazan bir notla paylaşın. Orijinal hiç değişmez.",
    ctanote="Tüm özellikleri 7 gün ücretsiz deneyin. Ardından tek seferlik <strong>7,99 €</strong> ödeyerek ömür boyu erişimin kilidini açın (fiyat ülkeye göre değişebilir). Size özel fiyatı uygulamada görün. Abonelik veya otomatik ücret yok.",
    figcap="Otuz beş saniye: üç fotoğraf tek bir PDF olur, filigran eklenir, paylaşılır.",
    f1h="Tasarımdan özel", f1p="Amano hesabı gerekmez. Belgeleriniz cihazınızda kalır; eşitlemeyi kapatmadıkça şifreli bir kopyası kendi iCloud’unuzda durur. Amano’yu Face&nbsp;ID ile kilitleyebilirsiniz.",
    f2h="Zamanında yenilenir", f2p="Bir belgeyi kaydederken Amano’nun önerdiği son geçerlilik tarihini kontrol edin; pasaportlar, ehliyetler ve poliçeler için hatırlatma ayarlayın.",
    f3h="Telefonunuzdan imzalayın", f3p="İmzanızı çizin veya yazın, sayfaya yerleştirin ve imzalı bir kopya gönderin. Orijinal değişmez.",
    f4h="Her kopyaya filigran", f4p="Kopyaya alıcısını ve amacını ekleyin. Orijinal değişmez.",
    f5h="Birçok dosya, tek PDF", f5p="Fotoğraflar ve PDF’ler tek ve düzenli bir belgeye dönüşür: sözleşmeler, makbuzlar, okul evrakı — paylaşıma hazır.",
    f6h="Telefondan güvenle paylaşın", f6p="Her sayfayı ve dosyayı iPhone’unuzdan çıkmadan önce gözden geçirin. Aile klasörleri ortak evrakı bir arada tutar.",
    ph2="Belgeleriniz sizin kalır.",
    price="7 gün ücretsiz &middot; her şeyi sonsuza kadar açmak için tek ödeme &middot; abonelik yok",
    made="Madrid'de M&amp;D tarafından yapıldı", privacy="Gizlilik", terms="Koşullar", support="Destek", review="Değerlendirme yaz", heroalt="iPhone’da Amano kasası", tagfree="7 günlük denemeye dahil", tagunl="7 günlük denemeye dahil", alsoh="Ayrıca Amano’da", freeh="Tüm özellikleri deneyin", freep="7 gün boyunca belgelerinizi sınırsız tarayın, içe aktarın, düzenleyin ve paylaşın. Sonra tek seferlik ödeme ile tam erişimi sonsuza kadar açın. Abonelik ve otomatik ücret yok.", store="App&nbsp;Store",
    videolabel="Amano üç fotoğrafı filigranlı tek bir PDF’e dönüştürüp paylaşıyor",
    shotsh2="İçeriden bir bakış",
    shotsalt=["Yenilemeler ekranı süresi dolmak üzere olan bir pasaportu bildiriyor", "Bir belge sayfasına imza yerleştiriliyor", "Seyahat belgeleriyle paylaşılan bir aile klasörü"],
    shotcaps=["Amano'nun bulduğu tarihi onaylayın. Yenilemek için hatırlatıcı ayarlayın.", "İmzanızı çizin veya yazın, sayfaya yerleştirin ve temiz bir kopya paylaşın.", "Bir klasörü ailenizle paylaşın. Özel dosyalarınız ayrı kalsın."],
    faqh2="Sorular ve yanıtları",
    faq=[
        ("Ücretsiz deneme nasıl çalışır?", "Yeni kullanıcılar yedi gün boyunca tüm özellikleri belge veya klasör sınırı olmadan deneyebilir. Sonrasında tek seferlik ödeme tam erişimi sonsuza kadar açar. Abonelik ve otomatik ücret yok."),
        ("Deneme süresi bitince ne olur?", "Kaydettiğiniz belgeleri görmeye ve basit kopyalar olarak dışa aktarmaya devam edebilirsiniz. Daha önce çıkarılmış bilgiler kopyalanabilir. Yeni belge eklemek ve tüm özellikleri kullanmak için Amano’yu tek seferlik ödeme ile açmanız gerekir."),
        ("Belgelerim nerede saklanıyor?", "iPhone veya iPad’inizde, şifrelenmiş olarak; eşitlemeyi kapatmadıkça şifreli bir kopyası kendi iCloud’unuzda."),
        ("Telefonumu kaybedersem ne olur?", "iCloud eşitleme açıksa, kasanız bir sonraki iPhone’unuzda sizi bekler. Kapalıysa belgeler yalnızca cihazda yaşar — tamamen yerel saklamanın bedeli budur."),
        ("Tek ödeme tam olarak neleri içeriyor?", "Ömür boyu tam erişim: sınırsız belge ve özel klasör, imzalı veya filigranlı kopyalar, son geçerlilik hatırlatmaları, kişisel iCloud yedeklemesi, kitler ve araç takımları. Akıllı bilgi çıkarma uyumlu iPhone gerektirir. Abonelik yok."),
        ("Hesap açmam gerekiyor mu?", "Hayır. Amano açtığınız anda çalışır. Kaydolacak bir şey yok."),
    ],
),
}

APPLE_SVG = '<svg width="20" height="24" viewBox="0 0 20 24" fill="currentColor" aria-hidden="true"><path d="M16.6 12.8c0-3 2.4-4.4 2.5-4.5-1.4-2-3.5-2.3-4.3-2.3-1.8-.2-3.5 1.1-4.4 1.1-.9 0-2.3-1-3.8-1-2 0-3.8 1.1-4.8 2.9-2 3.5-.5 8.8 1.5 11.6 1 1.4 2.1 3 3.6 2.9 1.5-.1 2-.9 3.8-.9s2.3.9 3.8.9c1.6 0 2.6-1.4 3.5-2.8 1.1-1.6 1.6-3.2 1.6-3.3-.1-.1-3-1.2-3-4.6zM13.7 3.9c.8-1 1.4-2.4 1.2-3.9-1.2.1-2.7.8-3.5 1.9-.8.9-1.5 2.3-1.3 3.7 1.4.1 2.8-.7 3.6-1.7z"/></svg>'

STORY = {
    # Each persona's order, as in the store's screenshots: the household in
    # Spain, people who sign and send PDFs everywhere else (12 Dec 2026). The
    # sign headings are the store's; the stills are 1.7.1's (amano-aso).
    "en": [
        ("signature", "Sign it on your phone. Send it back.", "Draw or type your signature once, place it on the page and share a signed copy. Your signature stays on your device, and your original never changes."),
        ("scan-review", "Scan paper into a clean PDF.", "Scan a document or import it from Files and Photos. Amano suggests a name and expiry date; you check them before saving."),
        ("share", "Share a copy that says what it’s for.", "Mark the copy with who it’s for, like “For client review only”, and check it before you send it. Your original never changes."),
        ("private", "Encrypted on your iPhone. No account.", "No Amano servers. Your documents stay on your device, with an encrypted copy in your own iCloud (sync is on unless you turn it off). A copy leaves only when you share it. You can lock Amano with Face&nbsp;ID."),
        ("extraction", "Find the detail without digging.", "Copy the information you need without retyping it. Check against the original. Available on supported iPhones with Apple Intelligence ready."),
        ("renewals", "Renew with months to spare.", "Set a reminder months before a passport, ID or policy expires, while there is still time to act."),
    ],
    "es": [
        ("renewals", "Renueva con meses de margen.", "Pon un aviso meses antes de que caduquen el DNI, el carnet o el pasaporte, cuando todavía estás a tiempo."),
        ("share", "Comparte una copia que dice para qué es.", "Márcala con para quién es, como «Solo para el banco», y revísala antes de enviarla. El original no cambia."),
        ("signature", "Fírmalo en tu iPhone. Y envíalo.", "Haz tu firma, colócala en la página y comparte una copia firmada. Tu firma se queda en tu dispositivo y el original no cambia."),
        ("scan-review", "Del papel a un PDF limpio.", "Escanea un documento o impórtalo desde Archivos y Fotos. Amano sugiere un nombre y la fecha de caducidad; tú los confirmas antes de guardar."),
        ("extraction", "Encuentra el dato sin buscar entre papeles.", "Copia la información sin volver a escribirla. Compruébala con el original. Requiere un iPhone compatible con Apple Intelligence listo para usar."),
        ("private", "Cifrado en tu iPhone. Sin cuenta.", "Sin servidores de Amano. Tus documentos se quedan en tu dispositivo, con una copia cifrada en tu propio iCloud (la sincronización está activada a menos que la desactives). Una copia sale solo cuando tú la compartes. Puedes bloquear Amano con Face&nbsp;ID."),
    ],
    "mx": [
        ("signature", "Fírmalo en tu iPhone. Y envíalo.", "Haz tu firma, colócala en la página y comparte una copia firmada. Tu firma se queda en tu dispositivo y el original no cambia."),
        ("scan-review", "Del papel a un PDF limpio.", "Escanea un documento o impórtalo desde Archivos y Fotos. Amano sugiere un nombre y la fecha de vencimiento; tú los confirmas antes de guardar."),
        ("share", "Comparte una copia que dice para qué es.", "Márcala con para quién es, como “Solo para revisión del cliente”, y revísala antes de enviarla. El original no cambia."),
        ("private", "Cifrado en tu iPhone. Sin cuenta.", "Sin servidores de Amano. Tus documentos se quedan en tu dispositivo, con una copia cifrada en tu propio iCloud (la sincronización está activada a menos que la desactives). Una copia sale solo cuando tú la compartes. Puedes bloquear Amano con Face&nbsp;ID."),
        ("extraction", "Encuentra el dato sin buscar entre papeles.", "Copia la información sin volver a escribirla. Compruébala con el original. Requiere un iPhone compatible con Apple Intelligence listo para usar."),
        ("renewals", "Renueva con meses de anticipación.", "Pon un aviso meses antes de que venzan tu INE, tu pasaporte o tu licencia, cuando todavía estás a tiempo."),
    ],
    "fr": [
        ("signature", "Signe sur ton iPhone. Et renvoie-le.", "Dessine ou tape ta signature une fois, place-la sur la page et partage une copie signée. Ta signature reste sur ton appareil et l’original ne change pas."),
        ("scan-review", "Du papier à un PDF net.", "Scanne un document ou importe-le depuis Fichiers et Photos. Amano suggère un nom et une date d’échéance ; tu les vérifies avant d’enregistrer."),
        ("share", "Partage une copie qui dit à quoi elle sert.", "Indique sur la copie à qui elle est destinée, comme « Pour relecture client », et vérifie-la avant de l’envoyer. L’original ne change pas."),
        ("private", "Chiffré sur ton iPhone. Sans compte.", "Aucun serveur Amano. Tes documents restent sur ton appareil, avec une copie chiffrée dans ton propre iCloud (la synchronisation est activée, sauf si tu la désactives). Une copie ne sort que quand tu la partages. Tu peux verrouiller Amano avec Face&nbsp;ID."),
        ("extraction", "Trouve l’information sans fouiller.", "Copie les détails sans les retaper. Vérifie-les sur l’original. Nécessite un iPhone compatible avec Apple Intelligence prêt à l’emploi."),
        ("renewals", "Renouvelle avec des mois d’avance.", "Active un rappel des mois avant l’expiration de ton passeport, de ta CNI ou d’un contrat, quand il est encore temps d’agir."),
    ],
    "de": [
        ("signature", "Am iPhone unterschreiben. Und zurückschicken.", "Zeichne oder tippe deine Unterschrift einmal, platziere sie auf der Seite und teile eine unterschriebene Kopie. Deine Unterschrift bleibt auf deinem Gerät, das Original bleibt unverändert."),
        ("scan-review", "Aus Papier wird ein sauberes PDF.", "Scanne ein Dokument oder importiere es aus Dateien und Fotos. Amano schlägt Name und Ablaufdatum vor; du prüfst beides vor dem Speichern."),
        ("share", "Teile eine Kopie, die sagt, wofür sie ist.", "Vermerke auf der Kopie, für wen sie ist, etwa „Nur zur Kundenprüfung“, und prüfe sie vor dem Senden. Das Original bleibt unverändert."),
        ("private", "Auf dem iPhone verschlüsselt. Kein Konto.", "Keine Amano-Server. Deine Dokumente bleiben auf deinem Gerät, mit einer verschlüsselten Kopie in deiner eigenen iCloud (die Synchronisierung ist an, solange du sie nicht ausschaltest). Eine Kopie verlässt dein Gerät nur, wenn du sie teilst. Du kannst Amano mit Face&nbsp;ID sperren."),
        ("extraction", "Details finden, ohne zu suchen.", "Kopiere wichtige Angaben statt sie abzutippen. Vergleiche sie mit dem Original. Erfordert ein unterstütztes iPhone mit einsatzbereiter Apple Intelligence."),
        ("renewals", "Verlängern mit Monaten Puffer.", "Stelle Monate vorher eine Erinnerung für Reisepass, Ausweis oder Police ein, solange noch Zeit zum Handeln ist."),
    ],
    "it": [
        ("signature", "Firmalo sull’iPhone. E rimandalo.", "Disegna o digita la tua firma una volta, posizionala sulla pagina e condividi una copia firmata. La firma resta sul tuo dispositivo e l’originale non cambia."),
        ("scan-review", "Dalla carta a un PDF pulito.", "Scansiona un documento o importalo da File e Foto. Amano suggerisce nome e scadenza; controllali prima di salvare."),
        ("share", "Condividi una copia che dice a cosa serve.", "Scrivi sulla copia a chi è destinata, come «Solo per revisione cliente», e controllala prima di inviarla. L’originale non cambia."),
        ("private", "Cifrato sul tuo iPhone. Nessun account.", "Nessun server Amano. I tuoi documenti restano sul dispositivo, con una copia cifrata nel tuo iCloud (la sincronizzazione è attiva, a meno che tu non la disattivi). Una copia esce solo quando la condividi. Puoi bloccare Amano con Face&nbsp;ID."),
        ("extraction", "Trova il dato senza cercare.", "Copia le informazioni senza riscriverle. Verificale sull’originale. Richiede un iPhone compatibile con Apple Intelligence pronto all’uso."),
        ("renewals", "Rinnova con mesi di anticipo.", "Imposta un promemoria mesi prima della scadenza di passaporto, patente o polizza, quando sei ancora in tempo."),
    ],
    "pt": [
        ("signature", "Assine no iPhone. E envie de volta.", "Desenhe ou escreva a sua assinatura uma vez, coloque-a na página e partilhe uma cópia assinada. A assinatura fica no seu dispositivo e o original não muda."),
        ("scan-review", "Do papel a um PDF limpo.", "Digitalize um documento ou importe-o de Ficheiros e Fotografias. O Amano sugere nome e validade; confirme-os antes de guardar."),
        ("share", "Partilhe uma cópia que diz para que serve.", "Marque na cópia a quem se destina, como «Só para revisão do cliente», e reveja-a antes de enviar. O original não muda."),
        ("private", "Encriptado no seu iPhone. Sem conta.", "Sem servidores Amano. Os seus documentos ficam no dispositivo, com uma cópia encriptada no seu próprio iCloud (a sincronização está ativa, a menos que a desative). Uma cópia só sai quando a partilha. Pode bloquear o Amano com o Face&nbsp;ID."),
        ("extraction", "Encontre o dado sem procurar.", "Copie as informações sem voltar a escrevê-las. Confirme-as no original. Requer um iPhone compatível com Apple Intelligence pronto a usar."),
        ("renewals", "Renove com meses de antecedência.", "Ative um lembrete meses antes de o passaporte, a carta ou a apólice caducarem, enquanto ainda há tempo."),
    ],
    "tr": [
        ("signature", "iPhone’unuzda imzalayın. Geri gönderin.", "İmzanızı bir kez çizin veya yazın, sayfaya yerleştirin ve imzalı bir kopya paylaşın. İmzanız cihazınızda kalır, orijinal hiç değişmez."),
        ("scan-review", "Kâğıttan temiz bir PDF’e.", "Bir belgeyi tarayın veya içe aktarın. Amano ad ve son geçerlilik tarihi önerir; kaydetmeden önce siz onaylarsınız."),
        ("share", "Ne için olduğunu yazan bir kopya paylaşın.", "Kopyaya kimin için olduğunu yazın ve göndermeden önce kontrol edin. Orijinal hiç değişmez."),
        ("private", "iPhone’unuzda şifreli. Hesap yok.", "Amano sunucusu yok. Belgeleriniz cihazınızda kalır; şifreli bir kopyası kendi iCloud’unuzda durur (siz kapatmadıkça eşitleme açıktır). Bir kopya yalnızca siz paylaştığınızda dışarı çıkar. Amano’yu Face&nbsp;ID ile kilitleyebilirsiniz."),
        ("extraction", "Bilgiyi yeniden yazmadan bulun.", "Bilgileri yeniden yazmadan kopyalayın. Orijinaliyle karşılaştırın. Kullanıma hazır Apple Intelligence bulunan uyumlu bir iPhone gerekir."),
        ("renewals", "Aylar önceden haberiniz olur.", "Pasaport, ehliyet veya poliçeniz için aylar önceden bir hatırlatma ayarlayın."),
    ],
}

STYLE = """
  :root {
    --paper: #F4F6F9; --card: #FFFFFF; --navy: #193B70; --deep: #101722;
    --ink: #1D2939; --muted: #637084; --link: #275CA5; --radius: 16px;
    --display: "Fraunces", "Iowan Old Style", Georgia, serif;
    --body: "Instrument Sans", -apple-system, "Helvetica Neue", sans-serif;
  }
  * { margin: 0; box-sizing: border-box; }
  html { scroll-behavior: smooth; }
  body { background: var(--paper); color: var(--ink); font-family: var(--body);
    font-size: 17px; line-height: 1.6; -webkit-font-smoothing: antialiased; }
  .wrap { max-width: 1020px; margin: 0 auto; padding: 0 24px; }
  header.top { display: flex; align-items: center; justify-content: space-between;
    position: sticky; top: 0; z-index: 50; background: var(--paper);
    padding: 14px 0; border-bottom: 1px solid rgba(16, 23, 34, 0.06); }
  .badge { display: block; height: 40px; width: auto; }
  .badge-hero { height: 58px; }
  .shots figure { margin: 0; }
  .shots figcaption { font-size: 14px; color: var(--muted); padding: 10px 4px 0; text-wrap: pretty; }
  .wordmark { font-family: var(--display); font-weight: 600; font-size: 30px; color: var(--navy);
    font-variation-settings: "opsz" 72, "SOFT" 100; letter-spacing: 0.01em; text-decoration: none; }
  .top a.store-mini { font-weight: 600; font-size: 15px; color: var(--link);
    text-decoration: none; padding: 10px 16px; border-radius: 999px; }
  .top a.store-mini:hover { background: var(--card); }
  .hero { padding: 48px 0 24px; text-align: center; }
  .hero-visual { max-width: 320px; margin: 24px auto 0; }
  .hero-visual, .chapter .art { background: #F4F6F9; }
  .hero-visual img { width: 100%; height: auto; display: block; }
  @media (min-width: 900px) {
    .hero { display: grid; grid-template-columns: 1.05fr 0.95fr; gap: 56px;
      align-items: center; text-align: left; padding: 48px 0 32px; }
    .hero .cta-row { justify-content: flex-start; }
    .hero .cta-note { text-align: left; }
    .hero h1, .hero p.lede { margin-left: 0; }
    .hero-visual { max-width: 460px; margin: 0 0 0 auto; }
  }
  .hero h1 { font-family: var(--display); font-variation-settings: "opsz" 72, "SOFT" 100;
    font-weight: 560; font-size: clamp(42px, 7vw, 74px); line-height: 1.06;
    color: var(--ink); text-wrap: balance; letter-spacing: -0.01em; }
  .hero h1 em { font-style: normal; color: var(--navy); }
  .hero p.lede { max-width: 34em; margin: 26px auto 0;
    font-size: clamp(17px, 2.2vw, 20px); color: var(--muted); text-wrap: pretty; }
  .cta-row { margin-top: 38px; display: flex; gap: 14px; justify-content: center; flex-wrap: wrap; align-items: center; }
  .store-button { display: inline-flex; align-items: center; gap: 10px;
    background: var(--navy); color: #fff; text-decoration: none; font-weight: 600; font-size: 17px;
    padding: 15px 26px; border-radius: 14px; transition: transform 120ms ease, box-shadow 120ms ease;
    box-shadow: 0 10px 28px rgba(25, 59, 112, 0.28); }
  .store-button:hover { transform: translateY(-1px); box-shadow: 0 14px 34px rgba(25, 59, 112, 0.34); }
  .store-button:focus-visible, a:focus-visible { outline: 3px solid var(--link); outline-offset: 3px; }
  .store-button svg { flex: none; }
  .cta-note { width: 100%; max-width: 34em; text-align: center;
    font-size: clamp(17px, 2.2vw, 20px); line-height: 1.6; color: var(--ink); text-wrap: pretty; }
  .cta-note strong { font-weight: 650; color: var(--deep); }
  .demo { padding: 44px 0 20px; }
  .demo figure { max-width: 560px; margin: 0 auto; border-radius: 24px; overflow: hidden; }
  .demo video { display: block; width: 100%; height: auto; }
  .demo figcaption { text-align: center; font-size: 14px; color: var(--muted);
    padding: 14px 16px 16px; background: var(--card); }
  section.chapters { padding: 56px 0 8px; }
  .chapter { display: grid; gap: 40px; align-items: center; margin: 0 0 64px; }
  .chapter .art { max-width: 300px; margin: 0 auto; }
  .chapter .art img { width: 100%; height: auto; display: block; }
  .chapter h2 { font-family: var(--display); font-variation-settings: "opsz" 72, "SOFT" 100;
    font-weight: 560; font-size: clamp(28px, 4.4vw, 40px); line-height: 1.12;
    text-wrap: balance; margin: 12px 0 14px; }
  .chapter p { color: var(--muted); font-size: 17px; max-width: 30em; text-wrap: pretty; }
  .chip { display: inline-block; font-size: 13px; font-weight: 600; letter-spacing: 0.02em;
    padding: 5px 12px; border-radius: 999px; }
  .chip.free { background: rgba(25, 59, 112, 0.10); color: var(--navy); }
  .chip.unl { background: var(--deep); color: #F4F6F9; }
  @media (min-width: 860px) {
    .chapter { grid-template-columns: 1fr 1fr; gap: 64px; margin: 0 0 40px; }
    .chapter .art { max-width: 380px; }
    .chapter:nth-child(even) .art { order: 2; margin-left: auto; }
    .chapter:nth-child(odd) .art { margin-right: auto; }
  }
  section.also { padding: 40px 0 10px; }
  .also h2 { font-family: var(--display); font-variation-settings: "opsz" 40, "SOFT" 100;
    font-weight: 600; font-size: 22px; text-align: center; margin-bottom: 26px; color: var(--muted); }
  .also .grid { display: grid; gap: 18px; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); }
  section.features { padding: 84px 0 30px; }
  .features .grid { display: grid; gap: 18px; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); }
  .feature { background: var(--card); border-radius: var(--radius); padding: 30px 28px 32px; }
  .feature .glyph { width: 44px; height: 44px; border-radius: 12px; background: rgba(25, 59, 112, 0.08);
    display: grid; place-items: center; margin-bottom: 18px; color: var(--navy); }
  .feature h3 { font-family: var(--display); font-variation-settings: "opsz" 40, "SOFT" 100;
    font-weight: 600; font-size: 23px; color: var(--ink); margin-bottom: 8px; }
  .feature p { color: var(--muted); font-size: 16px; text-wrap: pretty; }
  section.promise { margin: 84px 0 0; background: var(--deep); color: #EEF2F8; }
  .promise .inner { padding: 88px 24px; text-align: center; max-width: 760px; margin: 0 auto; }
  .promise h2 { font-family: var(--display); font-variation-settings: "opsz" 72, "SOFT" 100;
    font-weight: 560; font-size: clamp(30px, 4.6vw, 46px); line-height: 1.15; text-wrap: balance; color: #F4F6F9; }
  .promise p { margin-top: 20px; color: #ABB7C8; font-size: 18px; max-width: 36em; margin-left: auto; margin-right: auto; }
  .promise .price { margin-top: 34px; display: inline-block; border: 1px solid rgba(244, 246, 249, 0.25);
    border-radius: 999px; padding: 10px 22px; font-size: 15px; font-weight: 500; color: #F4F6F9; }
  footer { background: var(--deep); color: #ABB7C8; padding: 26px 0 46px; font-size: 14px; }
  footer .wrap { display: flex; justify-content: space-between; gap: 16px; flex-wrap: wrap;
    align-items: baseline; border-top: 1px solid rgba(244,246,249,0.12); padding-top: 26px; }
  footer a { color: #EEF2F8; text-decoration: none; margin-left: 18px; }
  footer a.mail { margin-left: 0; color: #ABB7C8; }
  footer a:hover { text-decoration: underline; }
  footer .langs { width: 100%; margin-top: 14px; }
  footer .langs a { margin: 0 12px 0 0; color: #8FA0B8; font-size: 13px; }
  footer .langs span { color: #F4F6F9; font-size: 13px; margin-right: 12px; }
  footer .also { width: 100%; margin: 14px 0 0; font-size: 13px; color: #8FA0B8; }
  footer .also a { margin: 0; }
  section.shots { padding: 40px 0 30px; }
  .shots h2, .faq h2 { font-family: var(--display); font-variation-settings: "opsz" 72, "SOFT" 100;
    font-weight: 560; font-size: clamp(28px, 4vw, 38px); text-align: center; margin-bottom: 30px;
    color: var(--ink); text-wrap: balance; }
  .shots .strip { display: grid; grid-template-columns: repeat(2, 1fr); gap: 28px; max-width: 760px; margin: 0 auto; }
  .shots img { width: 100%; height: auto; display: block; }
  @media (max-width: 640px) { .shots .strip { grid-template-columns: 1fr; max-width: 320px; } }
  section.faq { padding: 70px 0 84px; }
  .faq .qa { max-width: 680px; margin: 0 auto; }
  .faq details { background: var(--card); border-radius: var(--radius); padding: 4px 24px; margin-bottom: 12px; }
  .faq summary { cursor: pointer; font-weight: 600; font-size: 17px; padding: 16px 0; list-style-position: outside; }
  .faq details p { color: var(--muted); padding: 0 0 18px; text-wrap: pretty; }
  @media (prefers-reduced-motion: reduce) { html { scroll-behavior: auto; } .store-button { transition: none; } }

  /* Pain cards + explicit pricing (PoC: rendered only when a locale defines them) */
  .pains { padding: 26px 0 8px; }
  .pains h2, .pricing h2 { font-family: Fraunces, Georgia, serif; font-weight: 550; font-size: 30px; margin: 0 0 18px; }
  .pains .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 16px; }
  .pain { background: var(--card); border-radius: 16px; padding: 20px 22px; box-shadow: 0 1px 2px rgba(16,23,34,.06); }
  .pain h3 { font-family: Fraunces, Georgia, serif; font-weight: 550; font-size: 20px; margin: 0 0 8px; color: var(--deep); }
  .pain p { margin: 0; color: var(--muted); font-size: 15.5px; }
  .pricing { padding: 34px 0 10px; }
  .pricing .cols { display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 16px; align-items: stretch; }
  .pricing .col { background: var(--card); border-radius: 16px; padding: 22px 24px; }
  .pricing .col.main { border: 2px solid var(--navy); }
  .pricing h3 { margin: 0 0 6px; font-size: 15px; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); }
  .pricing .num { font-family: Fraunces, Georgia, serif; font-weight: 650; font-size: 52px; color: var(--deep); line-height: 1; }
  .pricing .once { color: var(--navy); font-weight: 600; margin: 4px 0 12px; }
  .pricing ul { margin: 10px 0 0; padding-left: 20px; color: var(--muted); }
  .pricing li { margin: 6px 0; }
  .pricing .badge-hero { margin-top: 16px; }
  .pricing .pricenote { color: var(--muted); font-size: 14px; margin-top: 14px; }

  .chapter .art video { display: block; width: 100%; height: auto; border-radius: 22px; }
  .hero-visual img, .chapter .art img { border-radius: 18px; }
  .eyebrow { display: inline-block; color: var(--navy); font-size: 13px; font-weight: 600;
    letter-spacing: .12em; text-transform: uppercase; margin-bottom: 16px; }
  .pricing { padding: 76px 0 14px; }
  .pricing h2 { font-family: var(--display); font-size: clamp(30px, 4.5vw, 46px); }
  .pricing .col { padding: 30px; }
  .pricing .col p { color: var(--muted); max-width: 30em; }
  .pricing .num { margin: 16px 0 8px; }
  @media (max-width: 640px) { .hero { padding-top: 36px; } .chapter { gap: 8px; margin-bottom: 70px; } }
"""

LANG_NAMES = {"en": "English", "es": "Español (España)", "mx": "Español (México)", "fr": "Français", "de": "Deutsch",
              "it": "Italiano", "pt": "Português", "tr": "Türkçe"}

def hreflang_links():
    lines = []
    for key, (folder, _, hreflangs, _, _) in LOCALES.items():
        for hreflang in (hreflangs if isinstance(hreflangs, tuple) else (hreflangs,)):
            lines.append(f'<link rel="alternate" hreflang="{hreflang}" href="{BASE}{folder}">')
    lines.append(f'<link rel="alternate" hreflang="x-default" href="{BASE}">')
    return "\n".join(lines)

# The owner's other app, in every footer (the owner, 13 Dec 2026). The line is
# calpaper.app's own description; Calpaper has English and Spanish pages only,
# so the other languages translate its English line and link to its home.
CALPAPER = {
    "en": ("https://calpaper.app/", "Also by the maker of Amano: {link}, which puts today’s events and reminders on your iPhone wallpaper."),
    "es": ("https://calpaper.app/es/", "También de quien hace Amano: {link}, que pone los eventos de hoy y tus recordatorios en el fondo del iPhone."),
    "mx": ("https://calpaper.app/es/", "También de quien hace Amano: {link}, que pone los eventos de hoy y tus recordatorios en el fondo del iPhone."),
    "fr": ("https://calpaper.app/", "Aussi de la personne derrière Amano : {link}, qui met les événements et les rappels du jour sur le fond d’écran de ton iPhone."),
    "de": ("https://calpaper.app/", "Auch von der Person hinter Amano: {link} bringt die Termine und Erinnerungen von heute auf das Hintergrundbild deines iPhone."),
    "it": ("https://calpaper.app/", "Anche da chi ha creato Amano: {link}, che mette gli eventi e i promemoria di oggi sullo sfondo del tuo iPhone."),
    "pt": ("https://calpaper.app/", "Também de quem faz o Amano: {link}, que põe os eventos e os lembretes de hoje na imagem de fundo do seu iPhone."),
    "tr": ("https://calpaper.app/", "Amano’yu yapan kişiden: {link}, bugünün etkinliklerini ve hatırlatmalarını iPhone duvar kâğıdınıza getirir."),
}

def calpaper_line(key):
    url, text = CALPAPER[key]
    link = f'<a href="{url}">Calpaper</a>'
    return f'<p class="also">{text.format(link=link)}</p>'

def lang_switcher(current):
    parts = []
    for key, (folder, _, _, _, _) in LOCALES.items():
        name = LANG_NAMES[key]
        if key == current:
            parts.append(f"<span>{name}</span>")
        else:
            parts.append(f'<a href="{BASE}{folder}" lang="{LOCALES[key][1]}">{name}</a>')
    return '<span class="langs">' + "".join(parts) + "</span>"

def faq_jsonld(s):
    import json as _json
    return _json.dumps({
        "@context": "https://schema.org", "@type": "FAQPage",
        "mainEntity": [{"@type": "Question", "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in s["faq"]],
    }, ensure_ascii=False)

def page(key):
    folder, lang, _, storefront, badge = LOCALES[key]
    s = S[key]
    root = "../" if folder else "./"
    canon = BASE + folder
    # Apple Search Ads campaign attribution. pt is the provider token; ct is
    # reported per value in App Store Connect, so each locale is countable
    # on its own. The write-review link below stays untagged: it is for
    # people who already installed and would pollute install attribution.
    store = (f"https://apps.apple.com/{storefront}app/id{APP_ID}"
             f"?pt={PROVIDER_TOKEN}&amp;ct=web-{key}&amp;mt=8")
    chapters = "".join(
        f'<div class="chapter"><div class="art"><img src="{root}assets/phones/{key}/{scene}.webp?v=2026-12-12" '
        f'alt="{heading}" loading="lazy" width="900" height="1200"></div>'
        f'<div><span class="eyebrow">0{number}</span><h2>{heading}</h2><p>{body}</p></div></div>'
        for number, (scene, heading, body) in enumerate(STORY[key], 1))
    faqs = "".join(f"<details><summary>{q}</summary><p>{a}</p></details>" for q, a in s["faq"])
    trial = {
        "en": ("Seven days, every feature.", "Try Amano with no document or folder limit. Your saved documents remain viewable after the trial. Nothing is charged automatically.", "Pay once.", "No subscription. One payment for lifetime access; the App Store shows the price in your currency before you buy."),
        "es": ("Siete días, todas las funciones.", "Prueba Amano sin límite de documentos ni carpetas. Al terminar, puedes seguir viendo los documentos guardados. No hay cobro automático.", "7,99 €", "Un solo pago para usar Amano para siempre. El precio puede variar según el país; consúltalo en la app antes de comprar."),
        "mx": ("Siete días, todas las funciones.", "Prueba Amano sin límite de documentos ni carpetas. Al terminar, puedes seguir viendo los documentos que guardaste. No hay cobro automático.", "$149 MXN", "Un solo pago para usar Amano para siempre. Consulta tu precio en la app antes de comprar."),
        "fr": ("Sept jours, toutes les fonctions.", "Essaie Amano sans limite de documents ni de dossiers. Tes documents restent consultables après l’essai. Aucun prélèvement automatique.", "7,99 €", "Un seul paiement pour un accès à vie. Le prix peut varier selon le pays ; vérifie-le dans l’app avant l’achat."),
        "de": ("Sieben Tage, alle Funktionen.", "Teste Amano ohne Dokument- oder Ordnerlimit. Gespeicherte Dokumente bleiben nach der Testphase sichtbar. Keine automatische Abbuchung.", "7,99 €", "Einmalzahlung für dauerhaften Zugang. Der Preis kann je nach Land variieren; prüfe ihn vor dem Kauf in der App."),
        "it": ("Sette giorni, tutte le funzioni.", "Prova Amano senza limiti di documenti o cartelle. I documenti salvati restano consultabili dopo la prova. Nessun addebito automatico.", "7,99 €", "Un solo pagamento per l’accesso a vita. Il prezzo può variare in base al Paese; controllalo nell’app prima dell’acquisto."),
        "pt": ("Sete dias, todas as funcionalidades.", "Experimente o Amano sem limites de documentos ou pastas. Os documentos guardados continuam acessíveis após o teste. Sem cobrança automática.", "7,99 €", "Um único pagamento para acesso vitalício. O preço pode variar consoante o país; consulte-o na app antes da compra."),
        "tr": ("Yedi gün, tüm özellikler.", "Amano’yu belge veya klasör sınırı olmadan deneyin. Kayıtlı belgelerinizi deneme sonrasında da görebilirsiniz. Otomatik ücret yok.", "€7.99", "Ömür boyu erişim için tek ödeme. Fiyat ülkeye göre değişebilir; satın almadan önce uygulamada kontrol edin."),
    }[key]
    device = {
        "en": "iPhone &amp; iPad", "es": "iPhone e iPad", "mx": "iPhone y iPad", "fr": "iPhone et iPad", "de": "iPhone und iPad",
        "it": "iPhone e iPad", "pt": "iPhone e iPad", "tr": "iPhone ve iPad",
    }[key]
    steps = {
        "en": ("7-day trial", "Amano forever"), "es": ("Prueba de 7 días", "Amano para siempre"),
        "mx": ("Prueba de 7 días", "Amano para siempre"),
        "fr": ("Essai de 7 jours", "Amano à vie"), "de": ("7 Tage testen", "Amano für immer"),
        "it": ("Prova di 7 giorni", "Amano per sempre"), "pt": ("Teste de 7 dias", "Amano para sempre"),
        "tr": ("7 günlük deneme", "Ömür boyu Amano"),
    }[key]
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{s['title']}</title>
<meta name="description" content="{s['desc']}">
<meta name="apple-itunes-app" content="app-id={APP_ID}">
<link rel="canonical" href="{canon}">
{hreflang_links()}
<meta property="og:type" content="website">
<meta property="og:site_name" content="Amano">
<meta property="og:title" content="{s['title']}">
<meta property="og:description" content="{s['desc']}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{BASE}assets/og.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{root}assets/mark.png">
<link rel="apple-touch-icon" href="{root}assets/apple-touch-icon.png">
<link rel="stylesheet" href="{root}assets/fonts/fonts.css">
<script type="application/ld+json">{faq_jsonld(s)}</script>
<style>{STYLE}</style>
</head>
<body>
<div class="wrap">
  <header class="top">
    <a class="wordmark" href="{canon}">amano</a>
    <a href="{store}" aria-label="{s['getapp']}"><img class="badge" src="{root}assets/badges/{key}.svg" alt="{badge}" width="120" height="40"></a>
  </header>
  <section class="hero">
    <div>
      <span class="eyebrow">Amano · {device}</span>
      <h1>{s['h1']}</h1>
      <p class="lede">{s['lede']}</p>
      <div class="cta-row">
        <a href="{store}" aria-label="{badge}"><img class="badge badge-hero" src="{root}assets/badges/{key}.svg" alt="{badge}" width="174" height="58"></a>
        <p class="cta-note">{s['ctanote']}</p>
      </div>
    </div>
    <div class="hero-visual">
      <img src="{root}assets/phones/{key}/folders.webp?v=2026-12-12" alt="{s['heroalt']}" width="900" height="1200" fetchpriority="high">
    </div>
  </section>
  <section class="chapters">
    {chapters}
  </section>
</div>
<section class="promise">
  <div class="inner">
    <h2>{s['ph2']}</h2>
    <p>{s['f1p']}</p>
    <span class="price">{s['price']}</span>
  </div>
</section>
<div class="wrap">
  <section class="pricing" id="pricing">
    <h2>{trial[0]}</h2>
    <div class="cols">
      <div class="col"><h3>01 / {steps[0]}</h3><p>{trial[1]}</p></div>
      <div class="col main"><h3>02 / {steps[1]}</h3><div class="num">{trial[2]}</div><p>{trial[3]}</p>
        <a href="{store}" aria-label="{badge}"><img class="badge badge-hero" src="{root}assets/badges/{key}.svg" alt="{badge}" width="174" height="58"></a></div>
    </div>
  </section>
  <section class="faq">
    <h2>{s['faqh2']}</h2>
    <div class="qa">{faqs}</div>
  </section>
</div>
<footer>
  <div class="wrap">
    <span>&copy; 2026 Amano &middot; {s['made']} &middot; <a class="mail" href="mailto:dani@getamano.app">dani@getamano.app</a></span>
    <span>
      <a href="{BASE}privacy/">{s['privacy']}</a>
      <a href="{BASE}terms/">{s['terms']}</a>
      <a href="{BASE}support/">{s['support']}</a>{guides_link(key)}{tools_link(key)}
      <a href="https://apps.apple.com/app/apple-store/id6809212902?action=write-review">{s['review']}</a>
      <a href="{store}">{s['store']}</a>
    </span>
    {lang_switcher(key)}
    {calpaper_line(key)}
  </div>
</footer>
</body>
</html>
"""

# Guides: one Markdown file per guide in src/guides/<lang>/<slug>.md, rendered
# with the standard library. robots.txt keeps crawlers out of src/. A source
# starts with a header between two --- lines: title, description, query (the
# search it answers), published, updated, checked (shown under the title: what
# was really checked) and related (slugs). The body takes ## and ### headings,
# paragraphs, - and 1. lists, > notes, | tables |, **bold**, `code` and [links](/path/). Blocks are
# separated by blank lines; the first paragraph answers the search. Every
# guide lists at least one related guide once its language has two.
GUIDE_TEXT = {
    "es": dict(
        folder="es/guias/", nav="Guías", title="Guías para tus documentos",
        h1="Guías para tus documentos",
        desc="Guías prácticas para tus documentos en el iPhone: copias del DNI con marca de agua y un solo PDF a partir de fotos.",
        updated="Actualizado el", related="Guías relacionadas", home="Amano", crumbs="Ruta de navegación",
        card="Escanea, firma y comparte tus documentos desde un sitio privado. Cada copia dice para qué es y el original no cambia. Sin cuenta ni suscripción: pagas una vez.",
        trial="Los primeros 7 días tienes todas las funciones, sin cobro automático.",
        months=["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
                "octubre", "noviembre", "diciembre"],
        date="{d} de {m} de {y}",
    ),
    "mx": dict(
        folder="mx/guias/", nav="Guías", title="Guías para el iPhone: escanear, firmar y mandar documentos",
        h1="Guías para tus documentos",
        desc="Guías paso a paso para tus documentos en el iPhone: escanear a PDF, firmar sin suscripción, convertir fotos a PDF, tu INE y cómo mandar una copia segura.",
        updated="Actualizado el", related="Guías relacionadas", home="Amano", crumbs="Ruta de navegación",
        card="Escanea, firma y comparte tus documentos desde un lugar privado. Cada copia dice para qué es y el original no cambia. Sin cuenta ni suscripción: pagas una vez.",
        trial="Los primeros 7 días tienes todas las funciones, sin cobro automático.",
        months=["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
                "octubre", "noviembre", "diciembre"],
        date="{d} de {m} de {y}",
    ),
    "en": dict(
        folder="guides/", nav="Guides", title="iPhone guides: scan, sign and send documents safely",
        h1="Guides for your documents",
        desc="Step-by-step guides for your documents on iPhone: scanning to PDF, signing without a subscription, photos to PDF and sending a safe copy of your ID.",
        updated="Updated", related="Related guides", home="Amano", crumbs="Breadcrumb",
        card="Scan, sign and share your documents from one private place. Every copy says what it’s for, and your original never changes. No account. No subscription: pay once.",
        trial="Try every feature for 7 days, with no automatic charge.",
        months=["January", "February", "March", "April", "May", "June", "July", "August", "September",
                "October", "November", "December"],
        date="{d} {m} {y}",
    ),
}

# The same guide written for each language's readers. Every guide in a group
# lists all of them as hreflang alternates, itself included, and the English
# one is x-default.
GUIDE_GROUPS = [
    {"en": "sign-pdf-iphone-without-subscription", "mx": "firmar-pdf-iphone-sin-suscripcion"},
    {"en": "scan-documents-pdf-iphone", "mx": "escanear-documentos-iphone"},
    {"en": "photos-to-pdf-iphone", "mx": "convertir-fotos-pdf-iphone", "es": "unir-fotos-pdf-iphone"},
    {"en": "watermark-id-copy-iphone", "mx": "copia-ine-segura", "es": "copia-dni-alquiler"},
]

def guide_alternates(lang, slug):
    group = next((g for g in GUIDE_GROUPS if g.get(lang) == slug), None)
    if not group:
        return ""
    lines = []
    for key, other in group.items():
        hreflangs = LOCALES[key][2]
        for hreflang in (hreflangs if isinstance(hreflangs, tuple) else (hreflangs,)):
            lines.append(f'<link rel="alternate" hreflang="{hreflang}" href="{BASE}{GUIDE_TEXT[key]["folder"]}{other}/">')
    if "en" in group:
        lines.append(f'<link rel="alternate" hreflang="x-default" href="{BASE}{GUIDE_TEXT["en"]["folder"]}{group["en"]}/">')
    return "\n".join(lines) + "\n"

GUIDE_STYLE =STYLE.split("  header.top")[0] + """
  header.top { display: flex; align-items: center; justify-content: space-between; gap: 16px;
    padding: 14px 0; border-bottom: 1px solid rgba(16, 23, 34, 0.06); }
  .wordmark { font-family: var(--display); font-weight: 600; font-size: 30px; color: var(--navy);
    font-variation-settings: "opsz" 72, "SOFT" 100; letter-spacing: 0.01em; text-decoration: none; }
  .badge { display: block; height: 40px; width: auto; }
  a:focus-visible { outline: 3px solid var(--link); outline-offset: 3px; }
  main { max-width: 700px; margin: 0 auto; padding: 26px 0 56px; }
  .crumbs { font-size: 14px; color: var(--muted); }
  .crumbs a { color: var(--link); text-decoration: none; }
  .crumbs a:hover { text-decoration: underline; }
  h1 { font-family: var(--display); font-variation-settings: "opsz" 72, "SOFT" 100; font-weight: 560;
    font-size: clamp(34px, 6vw, 52px); line-height: 1.1; letter-spacing: -0.01em; text-wrap: balance;
    margin: 14px 0 12px; }
  .checked { font-size: 14px; color: var(--muted); margin-bottom: 28px; }
  .answer { font-size: 20px; line-height: 1.55; background: var(--card); border-radius: var(--radius);
    padding: 22px 24px; margin: 0 0 30px; text-wrap: pretty; }
  article h2 { font-family: var(--display); font-variation-settings: "opsz" 40, "SOFT" 100; font-weight: 600;
    font-size: clamp(24px, 3.6vw, 30px); line-height: 1.2; text-wrap: balance; margin: 44px 0 12px; }
  article h3 { font-size: 18px; font-weight: 600; margin: 28px 0 8px; }
  article p, article ul, article ol { margin: 0 0 16px; text-wrap: pretty; }
  article ul, article ol { padding-left: 24px; }
  article li { margin: 6px 0; }
  article a, .hub a { color: var(--link); text-underline-offset: 3px; }
  article strong { font-weight: 600; color: var(--deep); }
  .note { background: rgba(25, 59, 112, 0.07); border-radius: var(--radius); padding: 18px 22px; margin: 24px 0; }
  .app { display: grid; grid-template-columns: auto 1fr; gap: 6px 18px; align-items: center; background: var(--deep);
    color: #EEF2F8; border-radius: 22px; padding: 26px; margin: 52px 0 0; }
  .app img.icon { width: 64px; height: 64px; border-radius: 15px; grid-row: span 2; }
  .app h2 { font-family: var(--display); font-weight: 600; font-size: 24px; color: #F4F6F9; margin: 0; }
  .app p { color: #ABB7C8; font-size: 16px; margin: 0; }
  .app .store { grid-column: 1 / -1; margin-top: 14px; }
  .app .store img { height: 48px; width: auto; display: block; }
  .related { margin-top: 44px; }
  .related h2, .hub h2 { font-family: var(--display); font-weight: 600; font-size: 22px; margin: 0 0 14px; }
  .related ul, .hub ul { list-style: none; padding: 0; display: grid; gap: 12px; }
  .related a, .hub li a { display: block; background: var(--card); border-radius: var(--radius); padding: 18px 22px;
    font-weight: 600; color: var(--ink); text-decoration: none; }
  .related a:hover, .hub li a:hover { color: var(--navy); box-shadow: 0 6px 20px rgba(16, 23, 34, 0.08); }
  .hub li a span { display: block; font-weight: 400; color: var(--muted); font-size: 16px; margin-top: 4px; }
  .hub .lede { font-size: 19px; color: var(--muted); margin-bottom: 30px; max-width: 34em; }
  .table { overflow-x: auto; margin: 0 0 18px; }
  .prices { display: grid; gap: 14px; margin: 0 0 22px; }
  .price-card, .price-year { background: var(--card); border-radius: var(--radius); padding: 18px 20px; }
  .price-card.amano { box-shadow: inset 0 0 0 2px var(--navy); }
  .prices h3 { font-family: var(--display); font-weight: 600; font-size: 21px; margin: 0 0 6px; }
  .price-claim { color: var(--navy); font-weight: 600; margin: 0 0 4px; }
  .price-claim span { white-space: nowrap; }
  .price.unlisted { font-weight: 400; color: var(--muted); }
  .price-label { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin: 14px 0 4px;
    font-size: 12px; font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase; color: var(--muted); }
  .renews { font-size: 12px; font-weight: 500; letter-spacing: 0; text-transform: none; color: var(--ink);
    border: 1px solid rgba(16, 23, 34, 0.18); border-radius: 999px; padding: 1px 8px; }
  .price-card ul { list-style: none; padding: 0; margin: 0; }
  .price-card li { display: flex; justify-content: space-between; align-items: baseline; gap: 12px;
    padding: 7px 0; border-top: 1px solid rgba(16, 23, 34, 0.07); font-size: 15px; }
  .price-card li:first-child { border-top: 0; }
  .price { margin-left: auto; font-weight: 600; font-variant-numeric: tabular-nums; text-align: right; }
  .price-card li { flex-wrap: wrap; }
  .price-card li > span:first-child { flex: 1 0 8.5em; }
  .price span { white-space: nowrap; }
  .price span:not(:last-child)::after { content: " · "; white-space: pre; }
  .price-note, .price-basis, .price-only { font-size: 14px; line-height: 1.5; color: var(--muted); margin: 8px 0 0; }
  .price-year-row { display: grid; gap: 16px; }
  .price-big { font-family: var(--display); font-size: 30px; line-height: 1.15; margin: 2px 0 0; color: var(--ink); }
  .price-year .amano .price-big { color: var(--navy); }
  .price-year-app { font-weight: 600; margin: 0; }
  @media (min-width: 640px) {
    .prices { grid-template-columns: 1fr 1fr; }
    .price-year { grid-column: 1 / -1; }
    .price-year-row { grid-template-columns: 1fr 1fr; }
  }
  article table { border-collapse: collapse; width: 100%; font-size: 15px; background: var(--card);
    border-radius: var(--radius); }
  article th, article td { text-align: left; vertical-align: top; padding: 10px 12px;
    border-bottom: 1px solid rgba(16, 23, 34, 0.08); }
  article th { font-weight: 600; }
  article tr:last-child td { border-bottom: 0; }
  footer { background: var(--deep); color: #ABB7C8; padding: 26px 0 46px; font-size: 14px; }
  footer .wrap { display: flex; justify-content: space-between; gap: 16px; flex-wrap: wrap; align-items: baseline; }
  footer a { color: #EEF2F8; text-decoration: none; margin-left: 18px; }
  footer a.mail { margin-left: 0; color: #ABB7C8; }
  footer a:hover { text-decoration: underline; }
  footer .also { width: 100%; margin: 14px 0 0; font-size: 13px; color: #8FA0B8; }
  footer .also a { margin: 0; }
  @media (max-width: 480px) { .app { grid-template-columns: 1fr; } .app img.icon { grid-row: auto; }
    footer a { margin: 0 14px 0 0; } }
"""

def guides_link(key):
    return f'\n      <a href="{BASE}{GUIDE_TEXT[key]["folder"]}">{GUIDE_TEXT[key]["nav"]}</a>' if key in GUIDE_TEXT else ""

def slugify(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")

def inline(text):
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', text)

# The price comparison on alternative pages: a block in the Markdown,
#   ::: prices <date the store pages were read>
#   <app name>
#   week|month|year|unknown|once|trial | <plan name as the store shows it> | <prices, comma-separated>
#   note | <a sentence under that app's card>
#   :::
# One card per app (Amano's last), each plan in its renewal group, then a row
# with each app's cheapest yearly cost among the plans whose period the store
# shows (52 × a weekly price, 12 × a monthly one, or a yearly one) beside
# Amano's one payment. Nothing is worked out for plans whose period isn't shown.
PRICE_TEXT = {
    "en": dict(week="Every week", month="Every month", year="Every year", unknown="Renewal period not shown",
               once="Once", trial="Trial", renews="renews", claim="No monthly payment · No subscription",
               currency="The App Store shows its price in your currency before you buy.",
               over="Over a year", one="One payment", norenew="It doesn't renew.",
               basis={"week": "52 × the weekly price", "month": "12 × the monthly price", "year": "the yearly price"},
               listed="{plan}: {basis} as listed on {date}, the cheapest plan on its page whose renewal period is shown.",
               none="Its App Store page doesn't show how often its plans renew, so there's no yearly figure here.",
               only="This compares listed prices only, not what each plan includes.", amano_price="shown in your currency"),
    "mx": dict(week="Cada semana", month="Cada mes", year="Cada año", unknown="No indica cada cuánto se renueva",
               once="Una vez", trial="Prueba", renews="se renueva", claim="Sin pagos mensuales · Sin suscripción",
               currency="El App Store te muestra su precio en tu moneda antes de comprar.",
               over="En un año", one="Un solo pago", norenew="No se renueva.",
               basis={"week": "52 × el precio semanal", "month": "12 × el precio mensual", "year": "el precio anual"},
               listed="{plan}: {basis}, tal como aparecía el {date}; es el plan más barato de su página que indica cada cuánto se renueva.",
               none="Su página del App Store no indica cada cuánto se renuevan sus planes, así que aquí no hay una cifra anual.",
               only="Esto compara solo los precios publicados, no lo que incluye cada plan.", amano_price="en tu moneda"),
}
PRICE_ORDER = ("week", "month", "year", "unknown", "once", "trial")
PRICE_YEAR = {"week": 52, "month": 12, "year": 1}

def money(text):
    return float(text.replace("$", "").replace(",", ""))

def price_block(lines, lang):
    t = PRICE_TEXT[lang]
    date = lines[0].split("prices", 1)[1].strip()
    apps = []
    for line in lines[1:-1]:
        parts = [part.strip() for part in line.split("|")]
        if len(parts) == 1:
            apps.append(dict(name=parts[0], plans=[], note=""))
        elif parts[0] == "note":
            apps[-1]["note"] = parts[1]
        elif parts[0] in PRICE_ORDER and len(parts) == 3:
            # a comma before "$" separates prices; one inside a price ("$1,399.00") doesn't
            prices = sorted((p.strip() for p in re.split(r",\s*(?=\$)", parts[2]) if p.strip()), key=money)
            apps[-1]["plans"].append((parts[0], parts[1], prices))
        else:
            sys.exit(f"a prices line needs kind | plan | prices: {line}")
    if not apps or apps[-1]["name"] != "Amano":
        sys.exit("a prices block lists Amano last")
    cards, year_cells = [], []
    for app in apps:
        amano = app["name"] == "Amano"
        anchor = "price-" + slugify(app["name"])
        claim = " · ".join(f'<span>{half}</span>' for half in t["claim"].split(" · "))
        body = f'<p class="price-claim">{claim}</p>' if amano else ""
        for kind in PRICE_ORDER:
            plans = [plan for plan in app["plans"] if plan[0] == kind]
            if not plans:
                continue
            tag = f' <span class="renews">{t["renews"]}</span>' if kind in PRICE_YEAR else ""
            items = "".join(f'<li><span>{inline(name)}</span>' + (f'<span class="price">{"".join(f"<span>{price}</span>" for price in prices)}</span>' if prices
                            else f'<span class="price unlisted">{t["amano_price"]}</span>') + '</li>' for _, name, prices in plans)
            body += f'<p class="price-label">{t[kind]}{tag}</p><ul>{items}</ul>'
        if amano and any(not prices for _, _, prices in app["plans"]):
            body += f'<p class="price-note">{t["currency"]}</p>'
        if app["note"]:
            body += f'<p class="price-note">{inline(app["note"])}</p>'
        cards.append(f'<section class="price-card{" amano" if amano else ""}" aria-labelledby="{anchor}">'
                     f'<h3 id="{anchor}">{html.escape(app["name"])}</h3>{body}</section>')
        if amano:
            once = next((prices for kind, _, prices in app["plans"] if kind == "once"), [])
            figure, basis = (once[0], f'{t["one"]}. {t["norenew"]}') if once else (t["one"], f'{t["currency"]} {t["norenew"]}')
            year_cells.append(f'<div class="amano"><p class="price-year-app">Amano</p><p class="price-big">{figure}</p>'
                              f'<p class="price-basis">{basis}</p></div>')
        else:
            costs = [(money(price) * PRICE_YEAR[kind], kind, name) for kind, name, prices in app["plans"]
                     if kind in PRICE_YEAR for price in prices]
            if costs:
                cost, kind, name = min(costs)
                basis = t["listed"].format(plan=inline(name), basis=t["basis"][kind], date=date)
                year_cells.append(f'<div><p class="price-year-app">{html.escape(app["name"])}</p>'
                                  f'<p class="price-big">${cost:,.2f}</p><p class="price-basis">{basis}</p></div>')
            else:
                year_cells.append(f'<div><p class="price-year-app">{html.escape(app["name"])}</p>'
                                  f'<p class="price-basis">{t["none"]}</p></div>')
    year = (f'<section class="price-year" aria-labelledby="price-year"><h3 id="price-year">{t["over"]}</h3>'
            f'<div class="price-year-row">{"".join(year_cells)}</div><p class="price-only">{t["only"]}</p></section>')
    return f'<div class="prices">{"".join(cards)}{year}</div>'

def markdown(source, lang="en"):
    blocks = []
    for block in re.split(r"\n\s*\n", source.strip()):
        lines = block.splitlines()
        first = lines[0]
        if first.startswith("::: prices"):
            if lines[-1].strip() != ":::":
                sys.exit(f"a prices block ends with ::: on its own line: {first}")
            blocks.append(price_block(lines, lang))
            continue
        elif first.startswith("#"):
            if len(lines) > 1 or not re.match(r"#{2,3} ", first):
                sys.exit(f"heading needs ## or ### and a blank line after it: {first}")
            level, text = first.split(" ", 1)
            blocks.append(f'<h{len(level)} id="{slugify(text)}">{inline(text)}</h{len(level)}>')
        elif first.startswith("- ") or re.match(r"\d+\. ", first):
            tag, items = ("ul" if first.startswith("- ") else "ol"), []
            for line in lines:
                item = re.match(r"(?:- |\d+\. )(.*)", line)
                if item:
                    items.append(item[1])
                else:
                    items[-1] += " " + line.strip()
            blocks.append(f"<{tag}>" + "".join(f"<li>{inline(i)}</li>" for i in items) + f"</{tag}>")
        elif first.startswith("> "):
            blocks.append('<p class="note">' + inline(" ".join(line[2:] for line in lines)) + "</p>")
        elif first.startswith("|"):
            rows = [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in lines]
            if len(rows) < 3 or not all(re.fullmatch(r":?-+:?", cell) for cell in rows[1]):
                sys.exit(f"a table needs a header row, a --- row and a body: {first}")
            head = "".join(f'<th scope="col">{inline(cell)}</th>' for cell in rows[0])
            body = "".join("<tr>" + "".join(f"<td>{inline(cell)}</td>" for cell in row) + "</tr>" for row in rows[2:])
            blocks.append(f'<div class="table"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')
        else:
            blocks.append("<p>" + inline(" ".join(line.strip() for line in lines)) + "</p>")
    if blocks[0].startswith("<p>"):
        blocks[0] = '<p class="answer">' + blocks[0][3:]
    return "\n".join(blocks)

def read_guide(path):
    _, head, body = path.read_text().split("---\n", 2)
    meta = dict(line.split(": ", 1) for line in head.strip().splitlines())
    meta["slug"] = path.stem
    meta["related"] = meta.get("related", "").split()
    meta["body"] = markdown(body, path.parent.name)
    return meta

def long_date(lang, iso):
    day = datetime.date.fromisoformat(iso)
    t = GUIDE_TEXT[lang]
    return t["date"].format(d=day.day, m=t["months"][day.month - 1], y=day.year)

def guide_head(lang, title, desc, url, kind, jsonld, alternates="", tool=False, banner=""):
    root = "../" * url[len(BASE):].count("/")
    return f"""<!doctype html>
<html lang="{LOCALES[lang][1]}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{TOOL_CSP if tool else ""}<title>{title} · Amano</title>
<meta name="description" content="{desc}">
<meta name="apple-itunes-app" content="app-id={APP_ID}{f", affiliate-data=pt={PROVIDER_TOKEN}&amp;ct={banner}" if banner else ""}">
<link rel="canonical" href="{url}">
{alternates}<meta property="og:type" content="{kind}">
<meta property="og:site_name" content="Amano">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}assets/og.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{root}assets/mark.png">
<link rel="apple-touch-icon" href="{root}assets/apple-touch-icon.png">
<link rel="stylesheet" href="{root}assets/fonts/fonts.css">
{"".join(f'<script type="application/ld+json">{json.dumps(block, ensure_ascii=False)}</script>' for block in jsonld)}
<style>{GUIDE_STYLE + (TOOL_STYLE if tool else "")}</style>
</head>
<body>
<div class="wrap">
  <header class="top">
    <a class="wordmark" href="{BASE}{LOCALES[lang][0]}">amano</a>
    <a href="{guide_store(lang)}" aria-label="{S[lang]['getapp']}"><img class="badge" src="{root}assets/badges/{lang}.svg" alt="{LOCALES[lang][4]}" width="120" height="40"></a>
  </header>
"""

def guide_store(lang):
    # Every guide in a language shares one campaign: one token per page would
    # fall under App Store Connect's reporting floor.
    return f"https://apps.apple.com/{LOCALES[lang][3]}app/id{APP_ID}?pt={PROVIDER_TOKEN}&amp;ct=guide-{lang}&amp;mt=8"

def guide_foot(lang):
    s = S[lang]
    return f"""</div>
<footer>
  <div class="wrap">
    <span>&copy; 2026 Amano &middot; {s['made']} &middot; <a class="mail" href="mailto:dani@getamano.app">dani@getamano.app</a></span>
    <span>
      <a href="{BASE}privacy/">{s['privacy']}</a>
      <a href="{BASE}terms/">{s['terms']}</a>
      <a href="{BASE}support/">{s['support']}</a>{guides_link(lang)}{tools_link(lang)}
      <a href="{guide_store(lang)}">{s['store']}</a>
    </span>
    {calpaper_line(lang)}
  </div>
</footer>
</body>
</html>
"""

def breadcrumbs(lang, trail):
    """trail: [(name, url)], the page itself last."""
    jsonld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": n, "name": name, "item": url} for n, (name, url) in enumerate(trail, 1)]}
    links = " › ".join(f'<a href="{url}">{name}</a>' for name, url in trail[:-1])
    return jsonld, f'<nav class="crumbs" aria-label="{GUIDE_TEXT[lang]["crumbs"]}">{links}</nav>'

def banner_campaign(lang, section=None):
    # Safari's Smart App Banner on guides shares the guides' campaign; on the
    # comparisons, one per language, so neither falls under the reporting floor.
    return f"web-{lang}-alt" if section is ALT_TEXT else f"guide-{lang}"

def guide_page(lang, g, guides, section=None):
    t, sec = GUIDE_TEXT[lang], (section or GUIDE_TEXT)[lang]
    hub = BASE + sec["folder"]
    url = hub + g["slug"] + "/"
    root = "../" * url[len(BASE):].count("/")
    organization = {"@type": "Organization", "name": "Amano", "url": BASE,
                    "logo": {"@type": "ImageObject", "url": BASE + "assets/mark.png"}}
    article = {"@context": "https://schema.org", "@type": "Article", "headline": g["title"],
               "description": g["description"], "inLanguage": LOCALES[lang][1], "url": url,
               "mainEntityOfPage": url, "image": BASE + "assets/og.png",
               "datePublished": g["published"], "dateModified": g["updated"],
               "author": organization, "publisher": organization}
    crumbs_ld, crumbs = breadcrumbs(lang, [(t["home"], BASE + LOCALES[lang][0]), (sec["nav"], hub), (g["title"], url)])
    related = "".join(f'<li><a href="{hub}{slug}/">{guides[slug]["title"]}</a></li>' for slug in g["related"])
    if related:
        related = f'<nav class="related" aria-labelledby="related"><h2 id="related">{sec.get("related", t["related"])}</h2><ul>{related}</ul></nav>'
    alternates = alt_alternates(g["slug"]) if section is ALT_TEXT else guide_alternates(lang, g["slug"])
    return guide_head(lang, g["title"], g["description"], url, "article", [article, crumbs_ld],
                      alternates, banner=banner_campaign(lang, section)) + f"""  <main id="main">
    {crumbs}
    <article>
      <h1>{g['title']}</h1>
      <p class="checked">{g['checked']} · {t['updated']} <time datetime="{g['updated']}">{long_date(lang, g['updated'])}</time></p>
{g['body']}
    </article>
    {app_card(lang, root)}
    {related}
  </main>
""" + guide_foot(lang)

def app_card(lang, root):
    t = GUIDE_TEXT[lang]
    return f"""<aside class="app">
      <img class="icon" src="{root}assets/apple-touch-icon.png" alt="" width="64" height="64">
      <h2>Amano</h2>
      <p>{t['card']} {t['trial']}</p>
      <a class="store" href="{guide_store(lang)}"><img src="{root}assets/badges/{lang}.svg" alt="{LOCALES[lang][4]}" width="144" height="48"></a>
    </aside>"""

def hub_page(lang, guides, section=None):
    t = (section or GUIDE_TEXT)[lang]
    url = BASE + t["folder"]
    crumbs_ld, crumbs = breadcrumbs(lang, [(GUIDE_TEXT[lang]["home"], BASE + LOCALES[lang][0]), (t["nav"], url)])
    items = "".join(f'<li><a href="{url}{g["slug"]}/">{g["title"]}<span>{g["description"]}</span></a></li>'
                    for g in guides)
    return guide_head(lang, t["title"], t["desc"], url, "website", [crumbs_ld],
                      banner=banner_campaign(lang, section)) + f"""  <main id="main" class="hub">
    {crumbs}
    <h1>{t['h1']}</h1>
    <p class="lede">{t['desc']}</p>
    <ul>{items}</ul>
    {app_card(lang, "../" * url[len(BASE):].count("/"))}
  </main>
""" + guide_foot(lang)

# Alternatives: one page per app people search for by name (the owner, 13 Dec
# 2026). Same source format as guides, in src/alternatives/<lang>/<slug>.md, and
# the same slug in every language, which pairs the versions for hreflang. Their
# prices and privacy labels come from the App Store page in that storefront,
# dated, beside Amano's read the same day, and are re-read monthly.
ALT_TEXT = {
    "en": dict(folder="alternatives/", nav="Alternatives", title="Alternatives to scanner and PDF apps",
               h1="Alternatives to scanner and PDF apps",
               desc="How Amano compares with the scanner and PDF apps people search for: their App Store prices and privacy labels beside Amano's.",
               related="Other alternatives"),
    "mx": dict(folder="mx/alternativas/", nav="Alternativas", title="Alternativas a apps de escáner y PDF",
               h1="Alternativas a apps de escáner y PDF",
               desc="Cómo se compara Amano con las apps de escáner y PDF que más se buscan: sus precios y etiquetas de privacidad en el App Store, junto a las de Amano.",
               related="Otras alternativas"),
}

def alt_alternates(slug):
    langs = [lang for lang in ALT_TEXT if (ROOT / "src" / "alternatives" / lang / f"{slug}.md").exists()]
    if len(langs) < 2:
        return ""
    lines = []
    for lang in langs:
        hreflangs = LOCALES[lang][2]
        for hreflang in (hreflangs if isinstance(hreflangs, tuple) else (hreflangs,)):
            lines.append(f'<link rel="alternate" hreflang="{hreflang}" href="{BASE}{ALT_TEXT[lang]["folder"]}{slug}/">')
    if "en" in langs:
        lines.append(f'<link rel="alternate" hreflang="x-default" href="{BASE}{ALT_TEXT["en"]["folder"]}{slug}/">')
    return "\n".join(lines) + "\n"

# Tools: small jobs that run entirely in the browser (the owner, 13 Dec 2026).
# A source is src/tools/<lang>/<slug>.md, a guide's header plus "script" (the
# file in assets/tools/ it runs), with a {{tool}} line where
# src/tools/<lang>/<slug>.ui.html goes. assets/tools/pdf.js, the shared PDF
# writer, loads first. Every tool page carries TOOL_CSP:
# connect-src 'none' blocks every request its script could make, so what
# people pick stays on their device; check-site checks it's there.
TOOL_CSP = ('<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'self\'; '
            'style-src \'self\' \'unsafe-inline\'; img-src \'self\' blob: data:; font-src \'self\'; '
            'connect-src \'none\'; form-action \'none\'; base-uri \'none\'">\n')

TOOL_TEXT = {
    "en": dict(folder="tools/", nav="Tools", title="Tools for your documents",
               desc="Small tools for your documents that work in your browser. Nothing you pick is uploaded."),
    "mx": dict(folder="mx/herramientas/", nav="Herramientas", title="Herramientas para tus documentos",
               desc="Herramientas para tus documentos que funcionan en tu navegador. Nada de lo que eliges se sube."),
}

TOOL_STYLE = """
  .tool { background: var(--card); border-radius: var(--radius); padding: 22px 24px; margin: 0 0 30px; }
  .tool .pick { display: inline-block; background: var(--navy); color: #fff; font-weight: 600; border-radius: 12px;
    padding: 12px 18px; cursor: pointer; }
  .tool .pick input { position: absolute; opacity: 0; width: 1px; height: 1px; }
  .tool .pick:focus-within { outline: 3px solid var(--link); outline-offset: 3px; }
  .tool .hint, .tool .status { font-size: 15px; color: var(--muted); margin: 10px 0 0; }
  .tool .thumbs { list-style: none; padding: 0; margin: 16px 0; display: grid; gap: 8px; }
  .tool .thumbs li { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; font-size: 15px; margin: 0; }
  .tool .thumbs img { width: 56px; height: 56px; object-fit: cover; border-radius: 8px; background: #E6EAF0; }
  .tool .thumbs span { flex: 1 1 160px; overflow-wrap: anywhere; }
  .tool button, .tool .button { font: inherit; font-size: 15px; border: 1px solid rgba(16, 23, 34, 0.18);
    background: #fff; color: var(--ink); border-radius: 10px; padding: 6px 12px; cursor: pointer; text-decoration: none; }
  .tool button:disabled { opacity: 0.4; cursor: default; }
  .tool .opts { border: 0; padding: 0; margin: 18px 0 0; display: flex; flex-wrap: wrap; gap: 6px 18px; }
  .tool .opts legend { font-weight: 600; margin-bottom: 6px; }
  .tool .name { display: block; margin: 16px 0 0; font-weight: 600; }
  .tool .name input { display: block; font: inherit; font-weight: 400; margin-top: 6px; padding: 8px 10px;
    border: 1px solid rgba(16, 23, 34, 0.18); border-radius: 10px; width: 100%; max-width: 320px; }
  .tool .make, .tool .result .button { background: var(--navy); color: #fff; border-color: var(--navy);
    font-weight: 600; padding: 12px 18px; margin-top: 18px; display: inline-block; }
  .tool .result { margin: 6px 0 0; }
  .tool .check { display: block; margin: 12px 0 0; }
  .tool .name input.wide { max-width: 100%; }
  .tool .name select { display: block; font: inherit; font-weight: 400; margin-top: 6px; padding: 8px 10px;
    border: 1px solid rgba(16, 23, 34, 0.18); border-radius: 10px; background: #fff; color: var(--ink);
    width: 100%; max-width: 320px; }
  .tool .plan { margin: 10px 0 0; padding-left: 20px; font-size: 15px; }
  .tool .preview { display: block; max-width: 100%; height: auto; margin: 16px 0 0; border-radius: 10px; }
  .tool [hidden] { display: none !important; }
  .nudge { font-size: 15px; color: var(--muted); margin: 0 0 12px; }
  .nudge a { color: var(--link); }
  .tool .done { display: none; gap: 18px; align-items: center; margin: 20px 0 0; padding: 18px 20px;
    border-radius: 14px; background: var(--paper); box-shadow: inset 0 0 0 2px var(--navy); }
  .tool #tool-result:not([hidden]) ~ .done { display: flex; flex-wrap: wrap; }
  .tool .done-text { flex: 1 1 240px; }
  .tool .done-text p { margin: 0 0 10px; }
  .tool .done-title { font-family: var(--display); font-weight: 600; font-size: 21px; color: var(--navy); }
  .tool .done .store img { display: block; }
  .tool .done-qr { display: none; margin: 0; text-align: center; font-size: 13px; color: var(--muted); max-width: 160px; }
  .tool .done-qr .qr { display: block; margin: 0 auto 6px; border-radius: 6px; }
  @media (hover: hover) and (pointer: fine) { .tool .done-qr { display: block; } }
  article code { font-size: 0.9em; background: rgba(16, 23, 34, 0.06); border-radius: 6px; padding: 1px 6px; }
"""

# What each tool says about doing the same on an iPhone: one quiet line above
# it, and a "Done" card that appears with the result (CSS shows it once
# #tool-result is visible), with the App Store badge and, on a computer, a QR
# code drawn at build time. Every link carries its own campaign,
# web-<lang>-<tool>-<placement>, so App Store Connect counts downloads per tool
# and place without anything on the page reporting back. True of the version
# on the App Store today.
TOOL_NUDGE = {
    "watermark-id": dict(campaign="watermark",
        en=dict(line="Doing this often? {amano} does it on your iPhone and keeps the original safe.",
                done="On your iPhone, Amano keeps your ID encrypted and marks each copy you share with who it’s for. No account, no Amano servers."),
        mx=dict(line="¿Lo haces seguido? {amano} lo hace en tu iPhone y mantiene el original a salvo.",
                done="En tu iPhone, Amano guarda tu INE cifrada y marca cada copia que compartes con para quién es. Sin cuenta ni servidores de Amano.")),
    "photos-to-pdf": dict(campaign="photos",
        en=dict(line="Doing this often? {amano} does it on your iPhone and keeps the PDF encrypted.",
                done="Next time, scan the paper straight into a PDF with Amano and your iPhone’s camera."),
        mx=dict(line="¿Lo haces seguido? {amano} lo hace en tu iPhone y guarda el PDF cifrado.",
                done="La próxima vez, escanea el papel directo a PDF con Amano y la cámara de tu iPhone.")),
    "expiry-reminder": dict(campaign="reminder",
        en=dict(line="Keeping track of several dates? {amano} reminds you on your iPhone and keeps each document with its date.",
                done="On your iPhone, Amano reminds you itself, 6, 3 and 1 months before, without a calendar file."),
        mx=dict(line="¿Llevas varias fechas? {amano} te avisa en tu iPhone y guarda cada documento con su fecha.",
                done="En tu iPhone, Amano te avisa solo, 6, 3 y 1 mes antes, sin archivo de calendario.")),
}
NUDGE_TEXT = {
    "en": dict(done="Done.", qr="Scan with your iPhone to get Amano"),
    "mx": dict(done="Listo.", qr="Escanéalo con tu iPhone para descargar Amano"),
}

def tool_campaign(lang, script, placement):
    return f"web-{lang}-{TOOL_NUDGE[script]['campaign']}-{placement}"

def tool_store(lang, script, placement, attribute=True):
    amp = "&amp;" if attribute else "&"
    return (f"https://apps.apple.com/{LOCALES[lang][3]}app/id{APP_ID}?pt={PROVIDER_TOKEN}{amp}"
            f"ct={tool_campaign(lang, script, placement)}{amp}mt=8")

def tool_nudges(lang, script, root):
    words, t = TOOL_NUDGE[script][lang], NUDGE_TEXT[lang]
    line = words["line"].format(amano=f'<a href="{tool_store(lang, script, "line")}">Amano</a>')
    code = qr.svg(tool_store(lang, script, "qr", attribute=False), t["qr"])
    done = f"""<div class="done">
    <div class="done-text">
      <p class="done-title">{t['done']}</p>
      <p>{words['done']}</p>
      <a class="store" href="{tool_store(lang, script, "done")}"><img src="{root}assets/badges/{lang}.svg" alt="{LOCALES[lang][4]}" width="144" height="48"></a>
    </div>
    <figure class="done-qr">{code}<figcaption>{t['qr']}</figcaption></figure>
  </div>
"""
    return f'<p class="nudge">{line}</p>', done

def read_tool(path):
    meta = read_guide(path)
    ui = path.with_suffix(".ui.html").read_text().strip()
    if meta["body"].count("<p>{{tool}}</p>") != 1:
        sys.exit(f"{path.name}: needs one {{{{tool}}}} line")
    line, done = tool_nudges(path.parent.name, meta["script"], "../../" if path.parent.name == "en" else "../../../")
    if not ui.endswith("</section>"):
        sys.exit(f"{path.name}: the tool's markup ends with </section>")
    ui = line + "\n" + ui[:-len("</section>")] + "  " + done + "</section>"
    meta["body"] = meta["body"].replace("<p>{{tool}}</p>", ui)
    return meta

def tool_alternates(tool):
    group = {lang: tools[slug] for lang, tools in TOOLS.items() for slug in tools
             if tools[slug]["script"] == tool["script"]}
    if len(group) < 2:
        return ""
    lines = []
    for lang, other in group.items():
        hreflangs = LOCALES[lang][2]
        for hreflang in (hreflangs if isinstance(hreflangs, tuple) else (hreflangs,)):
            lines.append(f'<link rel="alternate" hreflang="{hreflang}" href="{BASE}{TOOL_TEXT[lang]["folder"]}{other["slug"]}/">')
    if "en" in group:
        lines.append(f'<link rel="alternate" hreflang="x-default" href="{BASE}{TOOL_TEXT["en"]["folder"]}{group["en"]["slug"]}/">')
    return "\n".join(lines) + "\n"

def tool_page(lang, tool):
    t, g = TOOL_TEXT[lang], GUIDE_TEXT[lang]
    hub = BASE + t["folder"]
    url = hub + tool["slug"] + "/"
    root = "../" * url[len(BASE):].count("/")
    app = {"@context": "https://schema.org", "@type": "WebApplication", "name": tool["title"],
           "description": tool["description"], "url": url, "inLanguage": LOCALES[lang][1],
           "applicationCategory": "UtilitiesApplication", "operatingSystem": "Any",
           "browserRequirements": "Requires JavaScript", "isAccessibleForFree": True,
           "datePublished": tool["published"], "dateModified": tool["updated"]}
    crumbs_ld, crumbs = breadcrumbs(lang, [(g["home"], BASE + LOCALES[lang][0]), (t["nav"], hub), (tool["title"], url)])
    guides = GUIDES[lang]
    related = "".join(f'<li><a href="{BASE}{g["folder"]}{slug}/">{guides[slug]["title"]}</a></li>' for slug in tool["related"])
    if related:
        related = f'<nav class="related" aria-labelledby="related"><h2 id="related">{g["related"]}</h2><ul>{related}</ul></nav>'
    return guide_head(lang, tool["title"], tool["description"], url, "website", [app, crumbs_ld],
                      tool_alternates(tool), tool=True, banner=tool_campaign(lang, tool["script"], "banner")) + f"""  <main id="main">
    {crumbs}
    <article>
      <h1>{tool['title']}</h1>
      <p class="checked">{tool['checked']} · {g['updated']} <time datetime="{tool['updated']}">{long_date(lang, tool['updated'])}</time></p>
{tool['body']}
    </article>
    {app_card(lang, root)}
    {related}
  </main>
  <script src="{root}assets/tools/pdf.js" defer></script>
  <script src="{root}assets/tools/{tool['script']}.js" defer></script>
""" + guide_foot(lang)

def tool_hub(lang, tools):
    t, g = TOOL_TEXT[lang], GUIDE_TEXT[lang]
    url = BASE + t["folder"]
    crumbs_ld, crumbs = breadcrumbs(lang, [(g["home"], BASE + LOCALES[lang][0]), (t["nav"], url)])
    items = "".join(f'<li><a href="{url}{tool["slug"]}/">{tool["title"]}<span>{tool["description"]}</span></a></li>'
                    for tool in tools)
    return guide_head(lang, t["title"], t["desc"], url, "website", [crumbs_ld]) + f"""  <main id="main" class="hub">
    {crumbs}
    <h1>{t['title']}</h1>
    <p class="lede">{t['desc']}</p>
    <ul>{items}</ul>
    {app_card(lang, "../" * url[len(BASE):].count("/"))}
  </main>
""" + guide_foot(lang)

def tools_link(key):
    return f'\n      <a href="{BASE}{TOOL_TEXT[key]["folder"]}">{TOOL_TEXT[key]["nav"]}</a>' if key in TOOL_TEXT else ""

urls = []
for key, (folder, _, _, _, _) in LOCALES.items():
    dest = ROOT / folder / "index.html" if folder else ROOT / "index.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(page(key))
    urls.append(BASE + folder)
    print("wrote", dest.relative_to(ROOT))

for group in GUIDE_GROUPS:
    for lang, slug in group.items():
        if not (ROOT / "src" / "guides" / lang / f"{slug}.md").exists():
            sys.exit(f"GUIDE_GROUPS: no {lang} guide {slug}")

# A guide's lastmod is its own "updated" date, the dateModified in its JSON-LD.
modified = {}
GUIDES = {}
for lang, t in GUIDE_TEXT.items():
    guides = {path.stem: read_guide(path) for path in sorted((ROOT / "src" / "guides" / lang).glob("*.md"))}
    GUIDES[lang] = guides
    ordered = sorted(guides.values(), key=lambda g: (g["published"], g["title"]))
    for g in ordered:
        missing = [slug for slug in g["related"] if slug not in guides]
        # A language's only guide has nothing to relate to yet.
        if missing or (not g["related"] and len(guides) > 1):
            sys.exit(f"{g['slug']}: related guides missing: {missing or 'none listed'}")
        dest = ROOT / t["folder"] / g["slug"] / "index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(guide_page(lang, g, guides))
        urls.append(BASE + t["folder"] + g["slug"] + "/")
        modified[urls[-1]] = g["updated"]
        print("wrote", dest.relative_to(ROOT))
    (ROOT / t["folder"] / "index.html").write_text(hub_page(lang, ordered))
    urls.append(BASE + t["folder"])
    modified[urls[-1]] = max(g["updated"] for g in ordered)
    print("wrote", (ROOT / t["folder"] / "index.html").relative_to(ROOT))

ALTS = {lang: {path.stem: read_guide(path) for path in sorted((ROOT / "src" / "alternatives" / lang).glob("*.md"))}
        for lang in ALT_TEXT}
for lang, t in ALT_TEXT.items():
    alts = sorted(ALTS[lang].values(), key=lambda a: (a["published"], a["title"]))
    for a in alts:
        missing = [slug for slug in a["related"] if slug not in ALTS[lang]]
        if missing or (not a["related"] and len(alts) > 1):
            sys.exit(f"{a['slug']}: related alternatives missing: {missing or 'none listed'}")
        dest = ROOT / t["folder"] / a["slug"] / "index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(guide_page(lang, a, ALTS[lang], ALT_TEXT))
        urls.append(BASE + t["folder"] + a["slug"] + "/")
        modified[urls[-1]] = a["updated"]
        print("wrote", dest.relative_to(ROOT))
    if alts:
        (ROOT / t["folder"] / "index.html").write_text(hub_page(lang, alts, ALT_TEXT))
        urls.append(BASE + t["folder"])
        modified[urls[-1]] = max(a["updated"] for a in alts)
        print("wrote", (ROOT / t["folder"] / "index.html").relative_to(ROOT))

TOOLS = {lang: {path.stem: read_tool(path) for path in sorted((ROOT / "src" / "tools" / lang).glob("*.md"))}
         for lang in TOOL_TEXT}
for lang, t in TOOL_TEXT.items():
    tools = sorted(TOOLS[lang].values(), key=lambda tool: (tool["published"], tool["title"]))
    for tool in tools:
        missing = [slug for slug in tool["related"] if slug not in GUIDES[lang]]
        if missing or not (ROOT / "assets" / "tools" / f"{tool['script']}.js").exists():
            sys.exit(f"{tool['slug']}: missing guides {missing} or script {tool['script']}.js")
        dest = ROOT / t["folder"] / tool["slug"] / "index.html"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(tool_page(lang, tool))
        urls.append(BASE + t["folder"] + tool["slug"] + "/")
        modified[urls[-1]] = tool["updated"]
        print("wrote", dest.relative_to(ROOT))
    if tools:
        (ROOT / t["folder"] / "index.html").write_text(tool_hub(lang, tools))
        urls.append(BASE + t["folder"])
        modified[urls[-1]] = max(tool["updated"] for tool in tools)
        print("wrote", (ROOT / t["folder"] / "index.html").relative_to(ROOT))

# Hand-edited pages: (path, llms.txt title, what it answers).
EXTRAS = [
    ("support/", "Support", "the trial and purchase, Restore Purchases, finding documents, watermarks and signatures"),
    ("support/sync-two-devices/", "Sync between iPhone and iPad",
     "setting up iCloud sync, what happens when both devices have documents, and what to do when documents don't appear"),
    ("privacy/", "Privacy Policy", "what stays on the device and what Apple, PostHog and GitHub process"),
    ("terms/", "Terms of Use", "the trial, the one-time purchase, refunds and your responsibilities"),
]
for extra, _, _ in EXTRAS:
    urls.append(BASE + extra)

def lastmod(url):
    """The day a page last changed: today while it has uncommitted changes,
    otherwise the day of the last commit that touched it. Guides use their own
    "updated" date."""
    if url in modified:
        return modified[url]
    rel = url[len(BASE):] + "index.html"
    git = lambda *args: subprocess.run(["git", *args, "--", rel], cwd=ROOT, capture_output=True,
                                       text=True, check=True).stdout.strip()
    if git("status", "--porcelain"):
        return datetime.date.today().isoformat()
    return git("log", "-1", "--format=%cs") or datetime.date.today().isoformat()

sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
sitemap += "".join(f"  <url><loc>{u}</loc><lastmod>{lastmod(u)}</lastmod></url>\n" for u in urls)
sitemap += "</urlset>\n"
(ROOT / "sitemap.xml").write_text(sitemap)
(ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nDisallow: /src/\nSitemap: {BASE}sitemap.xml\n")

# For assistants (llmstxt.org). The description follows the store's
# positioning (12 Dec 2026); the App Store link is counted as web-llms.
llms = [
    "# Amano",
    "",
    "> Amano is an iPhone and iPad app for scanning, signing and sharing personal documents from one private place.",
    "> Every copy says what it's for, and the original never changes.",
    "",
    "- Documents are encrypted on the device. Sync keeps an encrypted copy in the person's own iCloud; it is on by",
    "  default and can be turned off. There is no Amano account, and no Amano server receives documents.",
    "- New customers get seven days of full access, with no automatic charge. One purchase then unlocks Amano",
    "  permanently; there is no subscription. Without a purchase, saved documents stay viewable and exportable.",
    "- Developer: Daniel Garcia, Madrid. Contact: dani@getamano.app",
    "",
    "## Pages",
    "",
    *(f"- [Amano, {LANG_NAMES[key]}]({BASE}{folder}): what the app does, the trial and the one-time purchase, and "
      f"common questions" for key, (folder, _, _, _, _) in LOCALES.items()),
    *(f"- [{title}]({BASE}{path}): {what}" for path, title, what in EXTRAS),
    *(line for lang, guides in GUIDES.items() for line in [
        "", f"## Guides: {LANG_NAMES[lang]}", "",
        *(f"- [{g['title']}]({BASE}{GUIDE_TEXT[lang]['folder']}{g['slug']}/): {g['description']}"
          for g in sorted(guides.values(), key=lambda g: (g["published"], g["title"])))]),
    *(line for lang, alts in ALTS.items() if alts for line in [
        "", f"## Alternatives: {LANG_NAMES[lang]}", "",
        *(f"- [{a['title']}]({BASE}{ALT_TEXT[lang]['folder']}{a['slug']}/): {a['description']}"
          for a in sorted(alts.values(), key=lambda a: (a["published"], a["title"])))]),
    *(line for lang, tools in TOOLS.items() if tools for line in [
        "", f"## Tools: {LANG_NAMES[lang]} (they run in the browser and upload nothing)", "",
        *(f"- [{tool['title']}]({BASE}{TOOL_TEXT[lang]['folder']}{tool['slug']}/): {tool['description']}"
          for tool in sorted(tools.values(), key=lambda tool: (tool["published"], tool["title"])))]),
    "",
    "## App",
    "",
    f"- [Amano on the App Store](https://apps.apple.com/app/id{APP_ID}?pt={PROVIDER_TOKEN}&ct=web-llms&mt=8)",
]
(ROOT / "llms.txt").write_text("\n".join(llms) + "\n")
print("wrote sitemap.xml, robots.txt, llms.txt")
sys.exit(subprocess.run([sys.executable, str(ROOT / "scripts" / "check-site.py")]).returncode)
