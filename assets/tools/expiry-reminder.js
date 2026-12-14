// Expiry reminders as a calendar file, entirely in the browser: one all-day
// event per reminder, each with an alert at 9:00 that day. The page's
// Content-Security-Policy blocks every connection, so the document's name and
// date never leave the device.
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const strings = JSON.parse($("tool-strings").textContent);
  const lang = document.documentElement.lang;
  const kind = $("tool-kind"), name = $("tool-docname"), date = $("tool-expiry"), year = $("tool-year");
  const dateRow = $("tool-date-row"), yearRow = $("tool-year-row"), make = $("tool-make");
  const status = $("tool-status"), plan = $("tool-plan"), result = $("tool-result"), save = $("tool-save");
  const share = $("tool-share");
  let output = null;

  const say = (text) => { status.textContent = text; };
  const fill = (text, values) => text.replace(/\{(\w+)\}/g, (_, key) => values[key]);
  const long = (day) => new Intl.DateTimeFormat(lang, { dateStyle: "long", timeZone: "UTC" }).format(day);

  // A preset either takes the printed date or, like the INE, only its year:
  // the card is valid through 31 December of that year.
  function preset() {
    const option = kind.selectedOptions[0];
    return { yearOnly: option.dataset.yearOnly === "true", label: option.dataset.name || "" };
  }

  function sync() {
    const { yearOnly, label } = preset();
    dateRow.hidden = yearOnly;
    yearRow.hidden = !yearOnly;
    if (!name.dataset.edited) name.value = label;
    changed();
  }

  function changed() {
    output = null;
    result.hidden = true;
    plan.textContent = "";
    say("");
  }

  function expiry() {
    if (preset().yearOnly) {
      const y = Number(year.value);
      return Number.isInteger(y) && y >= 2000 && y <= 2100 ? new Date(Date.UTC(y, 11, 31)) : null;
    }
    if (!date.value) return null;
    const [y, m, d] = date.value.split("-").map(Number);
    return new Date(Date.UTC(y, m - 1, d));
  }

  // The same day `months` earlier, or that month's last day when it's shorter.
  function before(day, months) {
    const y = day.getUTCFullYear(), m = day.getUTCMonth() - months;
    const last = new Date(Date.UTC(y, m + 1, 0)).getUTCDate();
    return new Date(Date.UTC(y, m, Math.min(day.getUTCDate(), last)));
  }

  const ymd = (day) => day.toISOString().slice(0, 10).replace(/-/g, "");
  const escape = (text) => text.replace(/\\/g, "\\\\").replace(/;/g, "\\;").replace(/,/g, "\\,").replace(/\n/g, "\\n");
  // RFC 5545 folds lines longer than 75 octets.
  function fold(line) {
    const bytes = new TextEncoder().encode(line);
    if (bytes.length <= 75) return line;
    const parts = [];
    let current = "", size = 0;
    for (const char of line) {
      const length = new TextEncoder().encode(char).length;
      if (size + length > (parts.length ? 74 : 75)) { parts.push(current); current = ""; size = 0; }
      current += char;
      size += length;
    }
    parts.push(current);
    return parts.join("\r\n ");
  }

  function calendar(events) {
    const stamp = new Date().toISOString().replace(/[-:]/g, "").replace(/\.\d+/, "");
    const lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Amano//Expiry reminder//EN", "CALSCALE:GREGORIAN"];
    for (const event of events) {
      const next = new Date(event.day.getTime() + 86400000);
      const uid = (crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`) + "@getamano.app";
      lines.push("BEGIN:VEVENT", `UID:${uid}`, `DTSTAMP:${stamp}`, `DTSTART;VALUE=DATE:${ymd(event.day)}`,
        `DTEND;VALUE=DATE:${ymd(next)}`, `SUMMARY:${escape(event.title)}`, `DESCRIPTION:${escape(event.detail)}`,
        "TRANSP:TRANSPARENT", "BEGIN:VALARM", "ACTION:DISPLAY", `DESCRIPTION:${escape(event.title)}`,
        "TRIGGER;RELATED=START:PT9H", "END:VALARM", "END:VEVENT");
    }
    lines.push("END:VCALENDAR");
    return lines.map(fold).join("\r\n") + "\r\n";
  }

  kind.addEventListener("change", sync);
  name.addEventListener("input", () => { name.dataset.edited = "true"; changed(); });
  for (const input of [date, year, ...document.querySelectorAll('input[name="tool-when"]')]) {
    input.addEventListener("input", changed);
    input.addEventListener("change", changed);
  }

  make.addEventListener("click", () => {
    const day = expiry();
    if (!day) return say(preset().yearOnly ? strings.noYear : strings.noDate);
    const leads = [...document.querySelectorAll('input[name="tool-when"]:checked')].map((box) => Number(box.value));
    if (!leads.length) return say(strings.noWhen);
    const docName = name.value.trim() || strings.fallbackName;
    const expires = long(day);
    const now = new Date();
    const today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate());
    plan.textContent = "";
    result.hidden = true;
    if (day.getTime() < today) return say(fill(strings.expired, { doc: docName, date: expires }));
    const all = leads.sort((a, b) => b - a).map((months) => ({
      day: months ? before(day, months) : day,
      title: fill(months ? strings.renewTitle : strings.dayTitle, { doc: docName, date: expires }),
      detail: fill(strings.detail, { doc: docName, date: expires }),
    }));
    // Reminder dates already behind us would only clutter the calendar.
    const events = all.filter((event) => event.day.getTime() >= today);
    if (!events.length) return say(fill(strings.allPast, { doc: docName, date: expires }));
    const skipped = all.length - events.length;
    for (const event of events) {
      const item = document.createElement("li");
      item.textContent = `${long(event.day)}: ${event.title}`;
      plan.append(item);
    }
    const file = new File([calendar(events)], `${strings.fileName}.ics`, { type: "text/calendar" });
    output = file;
    if (save.href) URL.revokeObjectURL(save.href);
    save.href = URL.createObjectURL(file);
    save.download = file.name;
    share.hidden = !(navigator.canShare && navigator.canShare({ files: [file] }));
    result.hidden = false;
    say(fill(events.length === 1 ? strings.made1 : strings.made, { count: events.length }) +
      (skipped ? fill(skipped === 1 ? strings.skipped1 : strings.skipped, { count: skipped }) : ""));
  });

  share.addEventListener("click", async () => {
    if (!output) return;
    try { await navigator.share({ files: [output] }); } catch { /* the person closed the sheet */ }
  });

  sync();
})();
