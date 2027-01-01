// Remote Site Monitor: dashboard cards and status page.
// Text from remote sites is only ever set as textContent, never as HTML.

const TEXT = {
  en: {
    online: "Online", offline: "Offline", connecting: "Connecting",
    since: "since {t}", control: "Controls", readings: "Status",
    empty: "Nothing is shared yet. Choose what to share on the remote site.",
    missing: "Choose the “online” sensor of a remote site.",
    confirmOn: "Turn on {e} at {s}?", confirmOff: "Turn off {e} at {s}?",
    paused: "Paused", waiting: "Waiting to try again", revoked: "Pairing ended",
    until: "until {t}", next: "next attempt {t}", reconnect: "Reconnect now", again: "Try again in", hours: "{n} h",
    waitRemote: "Only the remote site can make the connection. It keeps trying by itself.",
    uptime: "{p}% online in the last 24 hours", uptimeSince: "{p}% online since {t}", now: "just now",
    status: "Connection", next_attempt: "Next attempt",
    warn: "Don't rely on it for alarms, heating or frost protection.", f_warning: "Show the warning about alarms, heating and frost protection",
    cameras: "Cameras", newPicture: "New picture", taking: "Getting picture…", taken: "Taken {t}", pictureOf: "Picture from {e}", noPicture: "No picture yet",
    c_too_soon: "Wait a little before the next picture.", c_no_picture: "The camera gave no picture.", c_offline: "Offline. This is the last picture.", c_no_answer: "No answer in time.", c_other: "The picture could not be fetched.",
    cameraLocal: "Cameras can only be added at {s} itself.",
    live: "Live", seen: "seen {t}", lastSeen: "last seen {t}", secs: "{n} s ago", stale: "No news", never: "never seen",
    connectionTo: "Connection to {s}",
    l_seen: "Last seen", l_latency: "Response time", test: "Test connection", testing: "Testing…", testFailed: "The test could not be run.",
    allOk: "Everything works", notOk: "Something needs attention", tested: "Tested {t}",
    s_address: "The main site's address answers", s_identity: "It is your main site", s_pairing: "The pairing is valid",
    s_answer: "Answered in {v} ms", s_clock: "The clocks agree", s_live: "The connection is up", s_shared: "Entities received: {v}", s_own_address: "This site's own address answers",
    p_dns: "The address is not found. Check the internet connection and DNS.", p_refused: "Nothing answers at the main site's address.",
    p_closed: "The connection was cut off. The main site may be off, or not connected to Nabu Casa.", p_certificate: "The certificate is not valid for the address.",
    p_timeout: "No answer in time.", p_not_found: "Home Assistant answers, but Remote Site Monitor does not.", p_other: "The connection failed. See the log.", p_no_url: "This Home Assistant has no address that can be reached.",
    p_identity: "Another server answered, or the answer was cut off. This is not accepted as your main site.", p_revoked: "The main site has ended the pairing. Pair again.", p_retry: "The main site is still starting. Try again in a minute.",
    p_no_answer: "No answer. The connection was probably lost.", p_clock: "The clocks differ by {v} s. Codes and commands can be refused. Check the time on both sites.",
    p_offline: "Not connected since {d}.", p_never: "Not connected yet.", p_paused: "Paused until {d}.", p_reconnecting: "It was not connected, but works now. Reconnecting.",
    p_old_version: "The remote site has an older version that can't be tested. Update it.",
    p_own_dns: "This site's own address is not found.", p_own_refused: "Nothing answers at this site's own address.", p_own_closed: "This site's address cut off the connection. Check that remote access is on.",
    edit: "Change what is shared", whatShows: "What {s} shows here", whatSees: "What {s} can see and control",
    remove: "Remove", removeAsk: "Remove {e}? To get it back you need a code.", noneShown: "Nothing is shared yet.",
    addTitle: "Add or change", codeLabel: "Code from your authenticator app", open: "Continue",
    codeHelp: "{s} checks the code. It is valid for one change, within 10 minutes.",
    manageOff: "To make changes from here, turn it on at {s}: Settings > Devices & services > Remote Site Monitor > Configure. Until then, changes are made there.",
    editOffline: "{s} is offline. Changes can be made when it is back.",
    search: "Search by name, room or ID", only: "Only chosen", hidden: "Hidden", show: "Show", controlLevel: "Show and control",
    levelFor: "Access to {e}", more: "{n} more. Search to find them.", noMatch: "Nothing matches.",
    save: "Save ({n})", noChanges: "No changes", close: "Close", saved: "Saved. {s} now shares what you chose.",
    controlWarn: "Check what a switch really controls before you allow it. Nobody may be there to switch it back.",
    e_wrong_code: "That code is not right, or was already used. Wait for the next one.", e_locked: "Too many wrong codes. Try again later.",
    e_manage_off: "Changes from here are not turned on at that site.", e_expired: "More than 10 minutes have passed. Enter a new code.",
    e_offline: "The site is offline. Nothing was changed.", e_no_answer: "No answer. Close this and check what is shared before you try again.",
    e_too_many: "At most 200 can be shared.", e_not_allowed: "The site refused the change. Open the list again.", e_other: "That didn't work. Nothing was changed.",
    cancel: "Cancel", turnOn: "Turn on", turnOff: "Turn off",
    brightness: "Brightness of {e}", details: "Connection details",
    connected_since: "Connected since", disconnects: "Disconnects since start",
    source: "Source address", latency: "Response time", last_contact: "Last contact",
    summary: "{n} of {m} sites online", sites: "Remote sites", main: "This is a remote site",
    mainOf: "Connected to {s}", shared: "{s} may only see", allowed: "{s} may control",
    nothing: "Nothing", add: "Pair a site", manage: "Manage", alerts: "Alerts: {n}",
    noSites: "No sites are paired yet.",
    f_entity: "Remote site", f_name: "Name", f_icon: "Icon (instead of the site's own)", f_confirm: "Ask before turning something on or off",
    f_details: "Show connection details", f_hide: "Hide these entities",
    d_full: "Status, sensors and approved controls of a remote site",
    d_mini: "A remote site on one line",
    d_connection: "Live connection status, last seen and a connection test",
  },
  sv: {
    online: "Online", offline: "Offline", connecting: "Ansluter",
    since: "sedan {t}", control: "Styrning", readings: "Status",
    empty: "Inget delas ännu. Välj vad som ska delas på fjärrplatsen.",
    missing: "Välj online-sensorn för en fjärrplats.",
    confirmOn: "Slå på {e} på {s}?", confirmOff: "Stäng av {e} på {s}?",
    paused: "Pausad", waiting: "Väntar på nästa försök", revoked: "Parkopplingen avslutad",
    until: "till {t}", next: "nästa försök {t}", reconnect: "Återanslut nu", again: "Försök igen om", hours: "{n} h",
    waitRemote: "Bara fjärrplatsen kan upprätta anslutningen. Den fortsätter att försöka själv.",
    uptime: "{p} % online senaste dygnet", uptimeSince: "{p} % online sedan {t}", now: "nyss",
    status: "Anslutning", next_attempt: "Nästa försök",
    warn: "Lita inte på den för larm, värme eller frostskydd.", f_warning: "Visa varningen om larm, värme och frostskydd",
    cameras: "Kameror", newPicture: "Ny bild", taking: "Hämtar bild…", taken: "Tagen {t}", pictureOf: "Bild från {e}", noPicture: "Ingen bild ännu",
    c_too_soon: "Vänta lite innan nästa bild.", c_no_picture: "Kameran gav ingen bild.", c_offline: "Offline. Det här är den senaste bilden.", c_no_answer: "Inget svar i tid.", c_other: "Bilden kunde inte hämtas.",
    cameraLocal: "Kameror kan bara läggas till på {s}.",
    live: "Live", seen: "sedd {t}", lastSeen: "senast sedd {t}", secs: "för {n} s sedan", stale: "Inget nytt", never: "aldrig sedd",
    connectionTo: "Anslutning till {s}",
    l_seen: "Senast sedd", l_latency: "Svarstid", test: "Testa anslutningen", testing: "Testar…", testFailed: "Testet kunde inte köras.",
    allOk: "Allt fungerar", notOk: "Något behöver åtgärdas", tested: "Testad {t}",
    s_address: "Huvudplatsens adress svarar", s_identity: "Det är din huvudplats", s_pairing: "Parkopplingen gäller",
    s_answer: "Svarade på {v} ms", s_clock: "Klockorna stämmer överens", s_live: "Anslutningen är uppe", s_shared: "Mottagna entiteter: {v}", s_own_address: "Den här platsens egen adress svarar",
    p_dns: "Adressen hittas inte. Kontrollera internetanslutningen och DNS.", p_refused: "Inget svarar på huvudplatsens adress.",
    p_closed: "Anslutningen klipptes av. Huvudplatsen kan vara avstängd eller inte ansluten till Nabu Casa.", p_certificate: "Certifikatet gäller inte för adressen.",
    p_timeout: "Inget svar i tid.", p_not_found: "Home Assistant svarar, men inte Remote Site Monitor.", p_other: "Anslutningen misslyckades. Se loggen.", p_no_url: "Den här Home Assistant har ingen adress som går att nå.",
    p_identity: "En annan server svarade, eller så klipptes svaret av. Det godtas inte som din huvudplats.", p_revoked: "Huvudplatsen har avslutat parkopplingen. Parkoppla igen.", p_retry: "Huvudplatsen håller på att starta. Försök igen om en minut.",
    p_no_answer: "Inget svar. Anslutningen har troligen brutits.", p_clock: "Klockorna skiljer {v} s. Koder och kommandon kan avvisas. Kontrollera tiden på båda platserna.",
    p_offline: "Inte ansluten sedan {d}.", p_never: "Inte ansluten än.", p_paused: "Pausad till {d}.", p_reconnecting: "Den var inte ansluten, men fungerar nu. Återansluter.",
    p_old_version: "Fjärrplatsen har en äldre version som inte kan testas. Uppdatera den.",
    p_own_dns: "Den här platsens egen adress hittas inte.", p_own_refused: "Inget svarar på den här platsens egen adress.", p_own_closed: "Den här platsens adress klippte av anslutningen. Kontrollera att fjärråtkomst är på.",
    edit: "Ändra vad som delas", whatShows: "Vad {s} visar här", whatSees: "Vad {s} kan se och styra",
    remove: "Ta bort", removeAsk: "Ta bort {e}? För att få tillbaka den krävs en kod.", noneShown: "Inget delas ännu.",
    addTitle: "Lägg till eller ändra", codeLabel: "Kod från din autentiseringsapp", open: "Fortsätt",
    codeHelp: "{s} kontrollerar koden. Den gäller för en ändring inom 10 minuter.",
    manageOff: "För att göra ändringar härifrån, slå på det på {s}: Inställningar > Enheter och tjänster > Remote Site Monitor > Konfigurera. Tills dess görs ändringar där.",
    editOffline: "{s} är offline. Ändringar kan göras när den är tillbaka.",
    search: "Sök på namn, rum eller ID", only: "Bara valda", hidden: "Dold", show: "Visa", controlLevel: "Visa och styra",
    levelFor: "Åtkomst till {e}", more: "{n} till. Sök för att hitta dem.", noMatch: "Inget matchar.",
    save: "Spara ({n})", noChanges: "Inga ändringar", close: "Stäng", saved: "Sparat. {s} delar nu det du valde.",
    controlWarn: "Kontrollera vad en strömbrytare verkligen styr innan du tillåter den. Det kanske inte finns någon där som kan slå tillbaka den.",
    e_wrong_code: "Koden stämmer inte eller är redan använd. Vänta på nästa.", e_locked: "För många felaktiga koder. Försök igen senare.",
    e_manage_off: "Ändringar härifrån är inte påslagna på den platsen.", e_expired: "Mer än 10 minuter har gått. Ange en ny kod.",
    e_offline: "Platsen är offline. Inget ändrades.", e_no_answer: "Inget svar. Stäng och kontrollera vad som delas innan du försöker igen.",
    e_too_many: "Högst 200 kan delas.", e_not_allowed: "Platsen avvisade ändringen. Öppna listan igen.", e_other: "Det fungerade inte. Inget ändrades.",
    cancel: "Avbryt", turnOn: "Slå på", turnOff: "Stäng av",
    brightness: "Ljusstyrka för {e}", details: "Anslutningsdetaljer",
    connected_since: "Ansluten sedan", disconnects: "Avbrott sedan start",
    source: "Källadress", latency: "Svarstid", last_contact: "Senaste kontakt",
    summary: "{n} av {m} platser online", sites: "Fjärrplatser", main: "Det här är en fjärrplats",
    mainOf: "Ansluten till {s}", shared: "{s} får bara se", allowed: "{s} får styra",
    nothing: "Inget", add: "Parkoppla en plats", manage: "Hantera", alerts: "Larm: {n}",
    noSites: "Inga platser är parkopplade ännu.",
    f_entity: "Fjärrplats", f_name: "Namn", f_icon: "Ikon (i stället för platsens egen)", f_confirm: "Fråga innan något slås på eller av",
    f_details: "Visa anslutningsdetaljer", f_hide: "Dölj de här entiteterna",
    d_full: "Status, sensorer och godkänd styrning för en fjärrplats",
    d_mini: "En fjärrplats på en rad",
    d_connection: "Anslutningens status live, senast sedd och ett anslutningstest",
  },
};

const ALERTS = new Set([
  "battery", "carbon_monoxide", "cold", "gas", "heat", "moisture", "problem", "safety", "smoke", "tamper",
]);
const DETAILS = ["status", "next_attempt", "connected_since", "disconnects", "source", "latency"];

const t = (hass, key, values = {}) => {
  const text = (TEXT[(hass?.language || "en").slice(0, 2)] || TEXT.en)[key] ?? key;
  return text.replace(/\{(\w+)\}/g, (_, k) => values[k] ?? "");
};

const h = (tag, props = {}, ...children) => {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value == null || value === false) continue;
    if (key.startsWith("on")) el.addEventListener(key.slice(2), value);
    else if (key === "class") el.className = value;
    else el.setAttribute(key, value === true ? "" : value);
  }
  el.append(...children.flat().filter((c) => c != null && c !== false));
  return el;
};

const ago = (hass, date) => {
  const s = (new Date(date) - Date.now()) / 1000;
  if (s > -60) return t(hass, "now");
  const [unit, size] = [["day", 86400], ["hour", 3600], ["minute", 60]].find(([, n]) => -s >= n) || ["minute", 60];
  return new Intl.RelativeTimeFormat(hass.language || "en", { numeric: "auto" }).format(Math.round(s / size), unit);
};

const clock = (hass, date) => {
  const d = new Date(date);
  const day = d.toDateString() === new Date().toDateString() ? {} : { weekday: "short" };
  return new Intl.DateTimeFormat(hass.language || "en", { ...day, hour: "2-digit", minute: "2-digit" }).format(d);
};

const exact = (hass, date) => {
  const d = new Date(date);
  const day = d.toDateString() === new Date().toDateString() ? {} : { day: "numeric", month: "short" };
  return new Intl.DateTimeFormat(hass.language || "en", { ...day, hour: "2-digit", minute: "2-digit", second: "2-digit" }).format(d);
};

// Icon, colour and text for a connection, the same everywhere.
const describe = (hass, online) => {
  const { status, next_attempt: next } = online.attributes;
  if (status === "connected") return ["on", "mdi:home-circle-outline", t(hass, "online")];
  if (status === "paused") return ["wait", "mdi:pause-circle-outline", `${t(hass, "paused")} ${next ? t(hass, "until", { t: clock(hass, next) }) : ""}`];
  if (status === "waiting") return ["off", "mdi:lan-disconnect", `${t(hass, "offline")}`];
  if (status === "revoked") return ["off", "mdi:link-off", t(hass, "revoked")];
  if (status === "connecting") return ["wait", "mdi:lan-pending", t(hass, "connecting")];
  return ["off", "mdi:lan-disconnect", t(hass, "offline")];
};

// The connection as a symbol, with a name for screen readers and as a tooltip.
const symbol = (hass, online) => {
  const status = online.attributes.status;
  const icon = { connected: "mdi:lan-connect", connecting: "mdi:lan-pending", paused: "mdi:pause-circle-outline" }[status] || "mdi:lan-disconnect";
  const text = describe(hass, online)[2];
  return h("span", { class: "link", role: "img", "aria-label": text, title: text }, h("ha-icon", { icon }));
};

// One live subscription per site, shared by everything on the page that shows it.
const followed = new Map();
const follow = (hass, entryId, callback) => {
  let source = followed.get(entryId);
  if (!source) {
    source = { callbacks: new Set(), data: null, stop: null };
    followed.set(entryId, source);
    const start = async () => {
      if (!source.callbacks.size) return;
      const again = () => {
        source.stop = null;
        setTimeout(start, 3000);
      };
      try {
        const stop = await hass.connection.subscribeMessage((event) => {
          if (event.closed) {
            source.stop?.().catch(() => {});
            again();
            return;
          }
          source.data = { ...event, seen: event.age == null ? null : Date.now() - event.age * 1000 };
          source.callbacks.forEach((c) => c(source.data));
        }, { type: "site_link/status/subscribe", entry_id: entryId });
        if (source.callbacks.size) source.stop = stop;
        else stop().catch(() => {});
      } catch {
        again();
      }
    };
    source.callbacks.add(callback);
    start();
  }
  source.callbacks.add(callback);
  if (source.data) callback(source.data);
  return () => {
    source.callbacks.delete(callback);
    if (source.callbacks.size) return;
    source.stop?.().catch(() => {});
    if (followed.get(entryId) === source) followed.delete(entryId);
  };
};

const seenText = (hass, seen) => {
  const seconds = Math.max(0, Math.round((Date.now() - seen) / 1000));
  return seconds < 60 ? t(hass, "secs", { n: seconds }) : ago(hass, seen);
};

// Base for elements that follow a connection and redraw every second.
class RsmFollower extends HTMLElement {
  follow(hass, online) {
    this._hass = hass;
    this._online = online;
    if (this._id !== online.attributes.config_entry_id) {
      this._stop();
      this._id = online.attributes.config_entry_id;
      this._start();
    }
    this.draw();
    return this;
  }
  connectedCallback() { this._start(); }
  disconnectedCallback() {
    // Moving an element also disconnects it, for a moment.
    queueMicrotask(() => !this.isConnected && this._stop());
  }
  _start() {
    if (this._off || !this._id || !this.isConnected) return;
    this._off = follow(this._hass, this._id, (data) => { this.data = data; this.draw(); });
    this._tick = setInterval(() => this.draw(), 1000);
  }
  _stop() {
    clearInterval(this._tick);
    this._off?.();
    this._off = null;
  }
  set(el, text) { if (el.textContent !== text) el.textContent = text; }
}

// A still picture. One is fetched when the card opens, and then only on request.
class RsmPicture extends HTMLElement {
  show(hass, item) {
    this._hass = hass;
    this._item = item;
    if (!this._image) {
      this._image = h("img", { hidden: true });
      this._empty = h("div", { class: "empty" });
      this._text = h("span", { role: "status" });
      this._button = h("button", { class: "act", "data-key": `${item.id}#new`, onclick: () => this._fetch(true) });
      this._open = h("button", { class: "shot", onclick: () => moreInfo(this, item.id) }, this._image, this._empty);
      this.append(this._open, h("div", { class: "under" }, h("div", { class: "what" }, h("strong", {}, item.name), this._text), this._button));
      this._fetch(false);
    }
    this._draw();
    return this;
  }
  async _fetch(isNew) {
    if (this._busy) return;
    this._busy = true;
    this._problem = null;
    this._draw();
    try {
      const { taken, problem } = await this._hass.callWS({ type: "site_link/picture", entity_id: this._item.id, new: isNew });
      this._problem = problem;
      if (taken && taken !== this._taken) {
        this._taken = taken;
        const path = this._hass.states[this._item.id]?.attributes.entity_picture;
        if (path) {
          this._image.src = this._hass.hassUrl(`${path}&taken=${encodeURIComponent(taken)}`);
          await this._image.decode();
          this._image.hidden = false;
        }
      }
    } catch {
      this._problem = "other";
    }
    this._busy = false;
    this._draw();
  }
  _draw() {
    const hass = this._hass;
    const key = `c_${this._problem}`;
    const problem = this._problem && (TEXT.en[key] ? t(hass, key) : t(hass, "c_other"));
    const taken = this._taken && t(hass, "taken", { t: `${clock(hass, this._taken)} (${ago(hass, this._taken)})` });
    this._image.alt = t(hass, "pictureOf", { e: this._item.name });
    this._open.setAttribute("aria-label", this._image.alt);
    this._empty.hidden = !this._image.hidden;
    this._empty.textContent = t(hass, this._busy ? "taking" : "noPicture");
    this._text.textContent = this._busy ? t(hass, "taking") : [taken, problem].filter(Boolean).join(" · ");
    this._button.textContent = t(hass, "newPicture");
    this._button.disabled = !!this._busy || this._item.state.state === "unavailable";
  }
}

class RsmLive extends RsmFollower {
  draw() {
    if (!this._dot) {
      this._dot = h("span", { class: "dot", "aria-hidden": "true" });
      this._text = h("span");
      this.append(this._dot, this._text);
    }
    const hass = this._hass;
    const seen = this.data?.seen;
    const online = { ...this._online, attributes: { ...this._online.attributes, ...(this.data && { status: this.data.status, next_attempt: this.data.next_attempt }) } };
    const connected = online.attributes.status === "connected";
    // The other site is heard from every 30 seconds. Later than this, don't call it live.
    const live = connected && seen && Date.now() - seen < 80000;
    this._dot.hidden = !live;
    if (live && !this.full) {
      this.set(this._text, t(hass, "online"));
      return;
    }
    const state = live ? t(hass, "live") : connected && seen ? t(hass, "stale") : describe(hass, online)[2];
    this.set(this._text, seen ? `${state} · ${t(hass, connected ? "seen" : "lastSeen", { t: seenText(hass, seen) })}` : state);
  }
}

// When the other site was last seen, how fast it answers, and a test.
class RsmConnection extends RsmFollower {
  draw() {
    const hass = this._hass;
    if (!this._facts) {
      this._facts = h("dl", { class: "facts plain" });
      this._seenAt = h("dd");
      this._latency = h("dd");
      this._latencyLabel = h("dt");
      this._button = h("button", { class: "act", "data-key": "test", onclick: () => this._test() });
      this._result = h("div", { class: "result", role: "status" });
      this._seenLabel = h("dt");
      this._facts.append(this._seenLabel, this._seenAt, this._latencyLabel, this._latency);
      this.append(this._facts, h("div", { class: "actions" }, this._button), this._result);
    }
    const { seen, latency, next_attempt: next, status } = this.data || {};
    this.set(this._seenLabel, t(hass, "l_seen"));
    this.set(this._seenAt, seen ? `${exact(hass, seen)} (${seenText(hass, seen)})` : t(hass, "never"));
    this.set(this._latencyLabel, t(hass, status === "waiting" ? "next_attempt" : "l_latency"));
    this.set(this._latency, status === "waiting" && next ? clock(hass, next) : latency != null ? `${latency} ms` : "–");
    this._button.hidden = !hass.user?.is_admin;
    this.set(this._button, t(hass, this._busy ? "testing" : "test"));
  }
  async _test() {
    if (this._busy) return;
    const hass = this._hass;
    this._busy = true;
    this._result.replaceChildren();
    this.draw();
    try {
      const { ok, steps, time } = await hass.callWS({ type: "site_link/test", entry_id: this._id });
      const text = ({ key, ok: good, problem, value }) => {
        const values = { v: value, d: typeof value === "string" ? clock(hass, value) : "" };
        if (good) return t(hass, `s_${key}`, values);
        const own = key === "own_address" && TEXT.en[`p_own_${problem}`] ? "own_" : "";
        return t(hass, `p_${own}${problem}`, values);
      };
      this._result.replaceChildren(
        h("p", { class: ok ? "good" : "bad" }, h("strong", {}, t(hass, ok ? "allOk" : "notOk")), ` · ${t(hass, "tested", { t: exact(hass, time) })}`),
        h("ul", {}, steps.map((step) => h("li", { class: step.ok ? "good" : "bad" }, h("ha-icon", { icon: step.ok ? "mdi:check-circle" : "mdi:alert-circle" }), h("span", {}, text(step))))));
    } catch {
      this._result.replaceChildren(h("p", { class: "bad" }, t(hass, "testFailed")));
    }
    this._busy = false;
    this.draw();
  }
}

// The last 24 hours as a strip, filled in when the history has arrived.
const timeline = (hass, entityId) => {
  const box = h("div", { class: "history" });
  const end = Date.now();
  const start = end - 86400000;
  hass.callWS({ type: "history/history_during_period", start_time: new Date(start).toISOString(), entity_ids: [entityId], minimal_response: true, no_attributes: true, significant_changes_only: false })
    .then((result) => {
      const points = (result[entityId] || []).map((p) => [Math.max(start, (p.lc ?? p.lu) * 1000), p.s]);
      if (!points.length) return;
      let up = 0;
      let known = 0;
      const parts = [["none", points[0][0] - start]];
      points.forEach(([from, state], i) => {
        const length = (points[i + 1]?.[0] ?? end) - from;
        if (state === "on") up += length;
        if (state === "on" || state === "off") known += length;
        parts.push([{ on: "up", off: "down" }[state] || "none", length]);
      });
      if (!known) return;
      const share = (100 * up) / known;
      const label = t(hass, known > 82800000 ? "uptime" : "uptimeSince", { t: clock(hass, points[0][0]), p: share > 99.9 && share < 100 ? "99.9" : Math.round(share * 10) / 10 });
      box.append(h("div", { class: "strip", role: "img", "aria-label": label }, parts.map(([kind, length]) => h("i", { class: kind, style: `flex-grow:${Math.max(0, length)}` }))), h("div", { class: "sub" }, label));
    })
    .catch(() => {});
  return box;
};

// Choose what a remote site shares. On the main site this starts with what is
// shared now, and a code from the authenticator app opens the complete list.
class ShareEditor {
  constructor(hass, parent, { entryId, site, main }) {
    Object.assign(this, { hass, entryId, site, main });
    this.error = h("p", { class: "error", role: "alert" });
    this.body = h("div", { class: "body" });
    this.dialog = h("dialog", { "aria-label": this.title(), onclose: () => this.dialog.remove() },
      h("div", { class: "top" }, h("h2", {}, this.title()), h("button", { class: "act", onclick: () => this.dialog.close() }, this.t("close"))),
      this.error, this.body);
    parent.append(this.dialog);
    this.dialog.showModal();
    if (main) this.overview();
    else this.call("open").then((r) => r && this.list(r.items));
  }
  t(key, values) { return t(this.hass, key, { s: this.site, ...values }); }
  title() { return this.t(this.main ? "whatShows" : "whatSees"); }
  async call(command, data = {}) {
    this.error.textContent = "";
    this.body.inert = true;
    try {
      return (await this.hass.callWS({ type: `site_link/sharing/${command}`, entry_id: this.entryId, ...data })) ?? true;
    } catch (err) {
      const text = this.t(`e_${err.code}`);
      this.error.textContent = text.startsWith("e_") ? this.t("e_other") : text;
      return null;
    } finally {
      this.body.inert = false;
    }
  }
  async overview() {
    const now = await this.call("list");
    if (!now) return;
    const editable = now.manage && now.online;
    const rows = now.items.sort((a, b) => a.name.localeCompare(b.name)).map((item) => {
      const row = h("li");
      const normal = () => row.replaceChildren(
        h("span", { class: "what" }, item.name, h("small", {}, this.t(item.level === "control" ? "controlLevel" : "show"))),
        editable ? h("button", { class: "act", "aria-label": `${this.t("remove")} ${item.name}`, onclick: ask }, this.t("remove")) : "");
      const ask = () => {
        const yes = h("button", { class: "act first", onclick: async () => {
          if (await this.call("remove", { entities: [item.id] })) row.remove();
        } }, this.t("remove"));
        row.replaceChildren(h("span", { class: "what" }, this.t("removeAsk", { e: item.name })), h("button", { class: "act", onclick: normal }, this.t("cancel")), yes);
        yes.focus();
      };
      normal();
      return row;
    });
    const code = h("input", { id: "rsm-code", inputmode: "numeric", autocomplete: "one-time-code", maxlength: 7, required: true, pattern: "[0-9]{3} ?[0-9]{3}" });
    const form = h("form", { onsubmit: async (event) => {
      event.preventDefault();
      const result = await this.call("open", { code: code.value });
      if (result) this.list(result.items);
      else { code.value = ""; code.focus(); }
    } }, h("h3", {}, this.t("addTitle")), h("label", { for: "rsm-code" }, this.t("codeLabel")),
      h("div", { class: "line" }, code, h("button", { class: "act first", type: "submit" }, this.t("open"))), h("p", { class: "help" }, this.t("codeHelp")));
    this.body.replaceChildren(
      rows.length ? h("ul", {}, rows) : h("p", { class: "help" }, this.t("noneShown")),
      editable ? form : h("p", { class: "help" }, this.t(now.online ? "manageOff" : "editOffline")));
  }
  list(items) {
    const before = new Map(items.map((i) => [i.id, i.level]));
    const search = h("input", { type: "search", "aria-label": this.t("search"), placeholder: this.t("search"), oninput: () => draw() });
    const only = h("input", { type: "checkbox", onchange: () => draw() });
    const rows = h("ul", { class: "choices" });
    const changes = () => items.filter((i) => i.level !== before.get(i.id));
    const save = h("button", { class: "act first", onclick: async () => {
      const pick = (levels) => items.filter((i) => levels.includes(i.level)).map((i) => i.id);
      if (!(await this.call("save", { share: pick(["show", "control"]), control: pick(["control"]) }))) return;
      const done = h("button", { class: "act first", onclick: () => this.dialog.close() }, this.t("close"));
      this.body.replaceChildren(h("p", { role: "status" }, this.t("saved")), done);
      done.focus();
    } });
    const count = () => {
      const n = changes().length;
      save.disabled = !n;
      save.textContent = this.t(n ? "save" : "noChanges", { n });
    };
    const draw = () => {
      const words = search.value.toLowerCase().split(/\s+/).filter(Boolean);
      const found = items.filter((i) => (!only.checked || i.level) && words.every((w) => `${i.name} ${i.area} ${i.id}`.toLowerCase().includes(w)));
      rows.replaceChildren(...found.slice(0, 100).map((item) => {
        const levels = [["", "hidden"], ["show", "show"], ...(/^(light|switch)\./.test(item.id) ? [["control", "controlLevel"]] : [])];
        const select = h("select", { "aria-label": this.t("levelFor", { e: item.name }), onchange: () => { item.level = select.value; count(); } },
          levels.map(([value, key]) => h("option", { value, selected: value === item.level }, this.t(key))));
        return h("li", {}, h("span", { class: "what" }, item.name, h("small", {}, [item.area, item.id].filter(Boolean).join(" · "))), select);
      }), ...(found.length > 100 ? [h("li", { class: "help" }, this.t("more", { n: found.length - 100 }))] : []),
      ...(found.length ? [] : [h("li", { class: "help" }, this.t("noMatch"))]));
    };
    draw();
    count();
    this.body.replaceChildren(h("div", { class: "line" }, search, h("label", { class: "check" }, only, this.t("only"))), rows,
      h("p", { class: "help" }, this.t("controlWarn"), this.main ? ` ${this.t("cameraLocal")}` : ""), h("div", { class: "line end" }, save));
    search.focus();
  }
}

const EDITOR_STYLE = `
  dialog { width: min(640px, calc(100vw - 24px)); max-height: calc(100dvh - 24px); box-sizing: border-box; padding: 0; border: 0; border-radius: 16px; overflow: auto;
    background: var(--card-background-color, #fff); color: var(--primary-text-color, #222); font-size: 15px; }
  dialog::backdrop { background: rgba(0, 0, 0, .5); } dialog .top { display: flex; align-items: center; gap: 12px; padding: 16px 20px 8px; } dialog h2 { flex: 1; margin: 0; font-size: 20px; font-weight: 500; }
  dialog .body { padding: 0 20px 20px; } dialog .error { margin: 0 20px; color: var(--error-color, #c62828); } dialog .error:not(:empty) { margin-bottom: 12px; }
  dialog ul { padding: 0; margin: 0 0 12px; } dialog li { min-height: 52px; border-bottom: 1px solid var(--divider-color, #e0e0e0); } dialog li.help { border: 0; }
  dialog .what { flex: 1; min-width: 0; overflow-wrap: anywhere; } dialog small { display: block; font-size: 12px; color: var(--secondary-text-color, #666); }
  dialog h3 { margin: 16px 0 8px; font-size: 16px; color: inherit; } dialog label { font-size: 14px; } dialog .help { font-size: 14px; color: var(--secondary-text-color, #666); }
  dialog .line { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; margin: 8px 0; } dialog .end { justify-content: flex-end; position: sticky; bottom: 0; margin: 0 -20px -20px; padding: 12px 20px; background: var(--card-background-color, #fff); border-top: 1px solid var(--divider-color, #e0e0e0); }
  dialog .line input:not([type="checkbox"]) { flex: 1 1 180px; min-width: 0; min-height: 44px; box-sizing: border-box; padding: 0 14px; border: 1px solid var(--secondary-text-color, #777); border-radius: 10px; background: transparent; color: inherit; font: inherit; }
  #rsm-code { font-size: 20px !important; letter-spacing: .12em; } dialog .check { display: inline-flex; align-items: center; gap: 8px; min-height: 44px; } dialog .check input { width: 20px; height: 20px; accent-color: var(--primary-color); }
  dialog select { min-height: 44px; max-width: 45%; padding: 0 10px; border: 1px solid var(--divider-color, #ccc); border-radius: 10px; background: transparent; color: inherit; font: inherit; } dialog button:disabled { opacity: .5; cursor: default; }
`;

const moreInfo = (el, entityId) =>
  el.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId }, bubbles: true, composed: true }));

const PANEL_PATH = "remote-sites";
const go = (path) => {
  history.pushState(null, "", path);
  window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
};

const links = (hass, role) =>
  Object.values(hass.entities)
    .filter((e) => e.platform === "site_link" && hass.states[e.entity_id]?.attributes.role === role)
    .map((e) => e.entity_id)
    .sort();

// Everything the cards show about one site, from its "online" entity.
const readSite = (hass, entityId) => {
  const online = hass.states[entityId];
  const device = hass.entities[entityId]?.device_id;
  if (!online?.attributes.role || !device) return null;
  const site = { online, name: hass.devices[device]?.name_by_user || hass.devices[device]?.name || "", controls: [], readings: [], cameras: [], details: [] };
  for (const entry of Object.values(hass.entities)) {
    if (entry.device_id !== device || entry.platform !== "site_link" || entry.entity_id === entityId || entry.hidden) continue;
    const state = hass.states[entry.entity_id];
    if (!state) continue;
    const domain = entry.entity_id.split(".")[0];
    const item = { id: entry.entity_id, state, domain, name: entry.name || state.attributes.friendly_name || entry.entity_id };
    item.alert = domain === "binary_sensor" && state.state === "on" && ALERTS.has(state.attributes.device_class);
    if (domain === "button") continue;
    if (entry.entity_category && entry.entity_id.endsWith("_last_contact")) continue;
    if (entry.entity_category) site.details.push(item);
    else if (domain === "camera") site.cameras.push(item);
    else (domain === "light" || domain === "switch" ? site.controls : site.readings).push(item);
  }
  site.readings.sort((a, b) => b.alert - a.alert || a.name.localeCompare(b.name));
  site.cameras.sort((a, b) => a.name.localeCompare(b.name));
  site.controls.sort((a, b) => a.name.localeCompare(b.name));
  site.details.sort((a, b) => detailKey(a) - detailKey(b));
  return site;
};
const detailKey = (item) => DETAILS.findIndex((key) => item.state.entity_id.endsWith(key));

const STYLE = `
  :host { display: block; }
  ha-card { display: block; height: 100%; box-sizing: border-box; overflow: hidden; color: var(--primary-text-color);
    background: var(--ha-card-background, var(--card-background-color, #fff));
    border: 1px solid var(--ha-card-border-color, var(--divider-color, #e0e0e0)); border-radius: var(--ha-card-border-radius, 12px); }
  button { font: inherit; color: inherit; background: none; border: 0; padding: 0; text-align: start; cursor: pointer; }
  button:focus-visible, input:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; border-radius: 8px; }
  .head { display: flex; align-items: center; gap: 12px; width: 100%; padding: 16px; box-sizing: border-box; min-height: 44px; }
  .badge { flex: none; display: grid; place-items: center; width: 40px; height: 40px; border-radius: 50%; color: var(--tone);
    background: color-mix(in srgb, var(--tone) 16%, transparent); }
  .on { --tone: var(--success-color, #2e7d32); } .off { --tone: var(--error-color, #c62828); } .wait { --tone: var(--secondary-text-color, #666); }
  .who { flex: 1; min-width: 0; } .name { font-size: 16px; font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .sub { font-size: 13px; color: var(--secondary-text-color); }
  h3 { margin: 4px 16px 8px; font-size: 13px; font-weight: 500; color: var(--secondary-text-color); }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); gap: 8px; padding: 0 16px 16px; }
  .tile { display: flex; align-items: center; gap: 10px; min-height: 52px; min-width: 0; padding: 8px 10px; border-radius: 10px;
    background: var(--secondary-background-color, #f5f5f5); box-sizing: border-box; }
  .tile ha-state-icon { flex: none; color: var(--secondary-text-color); }
  .tile .label { font-size: 12px; color: var(--secondary-text-color); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .tile .value { font-size: 15px; font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .tile > div { min-width: 0; }
  .tile.alert { background: color-mix(in srgb, var(--error-color, #c62828) 14%, transparent); } .tile.alert ha-state-icon { color: var(--error-color, #c62828); }
  .rows { padding: 0 16px 12px; } .row { display: flex; align-items: center; gap: 12px; min-height: 48px; }
  .row .open { flex: 1; min-width: 0; display: flex; align-items: center; gap: 12px; min-height: 44px; }
  .row .open span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .row ha-state-icon { flex: none; color: var(--secondary-text-color); } .row.lit ha-state-icon { color: var(--state-light-active-color, #ff9800); }
  .row input { width: 35%; max-width: 140px; accent-color: var(--primary-color); }
  .switch { flex: none; position: relative; width: 44px; height: 44px; }
  .switch::before { content: ""; position: absolute; inset: 10px 0; border-radius: 12px; background: var(--disabled-color, #9e9e9e); transition: background .15s; }
  .switch::after { content: ""; position: absolute; top: 13px; left: 3px; width: 18px; height: 18px; border-radius: 50%; background: #fff; transition: left .15s; }
  .switch[aria-checked="true"]::before { background: var(--primary-color, #03a9f4); } .switch[aria-checked="true"]::after { left: 23px; }
  .switch:disabled { opacity: .45; cursor: default; }
  .ask { flex-wrap: wrap; padding: 6px 0; } .ask span { flex: 1 1 140px; font-size: 14px; }
  .act { display: inline-flex; align-items: center; min-height: 44px; padding: 0 18px; border-radius: 22px; border: 1px solid var(--divider-color, #e0e0e0); box-sizing: border-box; }
  .act.first { background: var(--primary-color, #03a9f4); border-color: transparent; color: var(--text-primary-color, #fff); }
  .stale .tile, .stale .row { opacity: .6; }
  .note { padding: 0 16px 16px; color: var(--secondary-text-color); font-size: 14px; }
  .facts { display: grid; grid-template-columns: 1fr auto; gap: 6px 16px; padding: 12px 16px 16px; border-top: 1px solid var(--divider-color, #e0e0e0); font-size: 13px; }
  .facts dt { color: var(--secondary-text-color); } .facts dd { margin: 0; text-align: end; } dl { margin: 0; }
  .history { padding: 0 16px 14px; } .strip { display: flex; height: 12px; border-radius: 6px; overflow: hidden; margin-bottom: 6px; background: var(--secondary-background-color, #eee); }
  .strip i { flex: 0 0 0; } .strip .up, .strip .down { min-width: 3px; } .up { background: var(--success-color, #2e7d32); } .down { background: var(--error-color, #c62828); }
  .actions { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; padding: 0 16px 16px; } .actions select { min-height: 44px; padding: 0 12px; border-radius: 22px; border: 1px solid var(--divider-color, #e0e0e0); background: transparent; color: inherit; font: inherit; } option { color: #111; background: #fff; }
  .cameras { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 260px), 1fr)); gap: 16px; padding: 0 16px 16px; } rsm-picture { display: block; min-width: 0; }
  .shot { display: block; width: 100%; aspect-ratio: 16 / 9; border-radius: 10px; overflow: hidden; background: var(--secondary-background-color, #eee); } .shot img { display: block; width: 100%; height: 100%; object-fit: contain; } .shot [hidden] { display: none; }
  .shot .empty { display: grid; place-items: center; height: 100%; color: var(--secondary-text-color); font-size: 14px; } .shot .empty[hidden] { display: none; }
  .under { display: flex; align-items: center; gap: 12px; margin-top: 8px; font-size: 14px; } .under .what { flex: 1; min-width: 0; } .under strong { display: block; font-weight: 500; } .under span { font-size: 12px; color: var(--secondary-text-color); } .act:disabled { opacity: .5; cursor: default; }
  .warn { display: flex; align-items: flex-start; gap: 8px; margin: 0; padding: 0 16px 14px; font-size: 13px; color: var(--secondary-text-color); } .warn ha-icon { flex: none; --mdc-icon-size: 18px; color: var(--warning-color, #b26a00); }
  .warn.page { padding: 0 0 16px; font-size: 14px; }
  .link { flex: none; display: grid; place-items: center; width: 32px; height: 32px; color: var(--tone); }
  rsm-live { display: inline; } .dot { display: inline-block; width: 8px; height: 8px; margin-inline-end: 6px; border-radius: 50%; background: var(--success-color, #2e7d32); animation: rsm-pulse 2s infinite; } .dot[hidden] { display: none; }
  @keyframes rsm-pulse { 50% { opacity: .35; } } rsm-connection { display: block; } .facts.plain { border-top: 0; padding-bottom: 12px; } .act[hidden] { display: none; } .actions:not(:has(:not([hidden]))) { display: none; }
  .result { padding: 0 16px 12px; font-size: 14px; } .result:empty { display: none; } .result p { margin: 0 0 4px; } .result ul { list-style: none; margin: 0; padding: 0; } .result li { display: flex; align-items: flex-start; gap: 10px; min-height: 0; padding: 5px 0; }
  .result ha-icon { flex: none; --mdc-icon-size: 20px; } .result .good ha-icon { color: var(--success-color, #2e7d32); } .result .bad ha-icon { color: var(--error-color, #c62828); }
  .mini { display: flex; align-items: center; padding-inline-end: 16px; gap: 12px; } .mini .head { flex: 1; min-width: 0; padding: 10px 0 10px 16px; }
  .chips { display: flex; gap: 14px; font-size: 14px; font-weight: 500; white-space: nowrap; } .chips .alert { color: var(--error-color, #c62828); }
  .targets { border: 0; margin: 0 0 8px; padding: 0; display: flex; flex-wrap: wrap; gap: 0 20px; } .targets legend { padding: 0; margin-bottom: 4px; font-size: 14px; }
  .upd { padding: 4px 16px 12px; border-top: 1px solid var(--divider-color, #e0e0e0); } .upd h3 { margin: 8px 0 0; flex: 1; }
  .upd-list { list-style: none; margin: 4px 0 0; padding: 0; } .upd-item { display: flex; align-items: center; gap: 12px; min-height: 56px; padding: 4px 0; }
  .upd-item ha-icon { flex: none; color: var(--primary-color, #03a9f4); } .upd-item .what { flex: 1; min-width: 0; } .upd-item a { color: var(--primary-color, #03a9f4); }
  .summary { white-space: pre-wrap; max-height: 160px; overflow: auto; font-size: 13px; color: var(--secondary-text-color); background: var(--secondary-background-color, #f5f5f5); padding: 8px 10px; border-radius: 8px; }
  rsm-history { display: block; } .hist { padding: 4px 16px 12px; } .hist h3 { margin: 0; flex: 1; }
  .hist-top { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin-bottom: 8px; }
  .tabs { display: inline-flex; border: 1px solid var(--divider-color, #e0e0e0); border-radius: 18px; overflow: hidden; }
  .tab { min-height: 36px; min-width: 44px; padding: 0 12px; font-size: 13px; } .tab[aria-pressed="true"] { background: var(--primary-color, #03a9f4); color: var(--text-primary-color, #fff); }
  .chart svg { display: block; width: 100%; height: 72px; } .ticks { display: flex; gap: 2px; font-size: 11px; color: var(--secondary-text-color); margin-top: 2px; }
  .ticks span { flex: 1 1 0; min-width: 0; overflow: visible; white-space: nowrap; }
  .h-on { fill: var(--success-color, #2e7d32); background: var(--success-color, #2e7d32); } .h-paused { fill: var(--warning-color, #b26a00); background: var(--warning-color, #b26a00); }
  .h-off { fill: var(--error-color, #c62828); background: var(--error-color, #c62828); } .h-track { fill: var(--secondary-background-color, #eee); background: var(--secondary-background-color, #eee); }
  .legend { display: flex; flex-wrap: wrap; gap: 4px 14px; margin: 8px 0 4px; font-size: 12px; color: var(--secondary-text-color); }
  .key { display: inline-flex; align-items: center; gap: 6px; } .key i { width: 10px; height: 10px; border-radius: 3px; }
  .hist .sub { margin: 4px 0 0; }
  .saver { border-top: 1px solid var(--divider-color, #e0e0e0); padding-top: 4px; } .saver .what { flex: 1; min-width: 0; } .saver ha-icon { flex: none; color: var(--secondary-text-color); }
  .saver .value { font-weight: 500; }
  @media (prefers-reduced-motion: reduce) { .dot { animation: none; } .switch::before, .switch::after { transition: none; } }
`;

class RsmCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._root = h("div");
    this.shadowRoot.append(h("style", {}, STYLE), this._root);
  }
  static getConfigForm() {
    const hass = document.querySelector("home-assistant")?.hass;
    return {
      schema: [
        { name: "entity", required: true, selector: { entity: { include_entities: hass ? links(hass, "main") : undefined } } },
        { name: "name", selector: { text: {} } },
        { name: "icon", selector: { icon: {} } },
        ...this.extraFields,
      ],
      computeLabel: (field) => t(hass, `f_${field.name}`),
    };
  }
  static getStubConfig(hass) {
    return { entity: links(hass, "main")[0] || "" };
  }
  setConfig(config) {
    this._config = { confirm: true, ...config };
    this._seen = null;
    this._update();
  }
  set hass(hass) {
    this._hass = hass;
    this._update();
  }
  connectedCallback() {
    this._timer = setInterval(() => { this._seen = null; this._update(); }, 60000);
  }
  disconnectedCallback() {
    clearInterval(this._timer);
  }
  _update() {
    if (!this._hass || !this._config || this._dragging) return;
    const site = readSite(this._hass, this._config.entity);
    const hide = this._config.hide || [];
    if (site) for (const key of ["controls", "readings", "cameras"]) site[key] = site[key].filter((i) => !hide.includes(i.id));
    const seen = site
      ? [this._hass.language, site.name, site.online.state, site.online.attributes.status, site.online.attributes.next_attempt, site.online.attributes.saving, site.online.attributes.restart, site.online.attributes.restarting, site.online.attributes.restart_code, site.online.attributes.updates, site.online.attributes.updates_code, JSON.stringify(site.online.attributes.updates_list ?? null), JSON.stringify(site.online.attributes.save_data_auto ?? null), ...[...site.controls, ...site.readings, ...site.cameras, ...site.details].flatMap((i) => [i.id, i.name, i.state.last_updated, i.state.state])].join("|")
      : "none";
    if (seen === this._seen) return;
    this._seen = seen;
    const focus = this.shadowRoot.activeElement?.dataset.key;
    this._root.replaceChildren(site ? this.build(site) : h("ha-card", {}, h("p", { class: "note", style: "padding-top:16px" }, t(this._hass, "missing"))));
    if (focus) this._root.querySelector(`[data-key="${CSS.escape(focus)}"]`)?.focus();
  }
  header(site) {
    const hass = this._hass;
    const [tone] = describe(hass, site.online);
    this._live ||= document.createElement("rsm-live");
    this._live.full = this.fullStatus;
    this._live.follow(hass, site.online);
    const icon = this._config.icon || site.online.attributes.icon || (site.online.attributes.role === "main" ? "mdi:cabin-a-frame" : "mdi:home-circle-outline");
    const name = this._config.name || site.name;
    return h("button", { class: `head ${tone}`, "data-key": "head", onclick: () => moreInfo(this, site.online.entity_id) },
      h("span", { class: "badge" }, h("ha-icon", { icon })),
      h("span", { class: "who" },
        h("div", { class: "name" }, name),
        h("div", { class: "sub" }, this._live)),
      symbol(hass, site.online));
  }
  warning() {
    if (this._config.warning === false) return null;
    return h("p", { class: "warn" }, h("ha-icon", { icon: "mdi:alert-outline" }), h("span", {}, t(this._hass, "warn")));
  }
  connection(site) {
    this._connection ||= document.createElement("rsm-connection");
    return this._connection.follow(this._hass, site.online);
  }
  icon(item) {
    const el = h("ha-state-icon");
    el.hass = this._hass;
    el.stateObj = item.state;
    return el;
  }
  text(item) {
    return item.state.state === "unavailable" ? "–" : this._hass.formatEntityState(item.state);
  }
}

class RsmSiteCard extends RsmCard {
  static extraFields = [
    { name: "confirm", default: true, selector: { boolean: {} } },
    { name: "details", selector: { boolean: {} } },
    { name: "hide", selector: { entity: { multiple: true, filter: { integration: "site_link" } } } },
    { name: "warning", default: true, selector: { boolean: {} } },
  ];
  getCardSize() {
    return 5;
  }
  build(site) {
    const hass = this._hass;
    const empty = !site.controls.length && !site.readings.length && !site.cameras.length;
    return h("ha-card", { class: site.online.state === "on" ? "" : "stale" },
      this.header(site),
      empty && site.online.state === "on" && h("div", { class: "note" }, t(hass, "empty")),
      site.readings.length > 0 && h("div", { class: "grid" }, site.readings.map((item) => this.tile(item))),
      site.controls.length > 0 && [h("h3", {}, t(hass, "control")), h("div", { class: "rows" }, site.controls.map((item) => this.control(item, site)))],
      site.cameras.length > 0 && [h("h3", {}, t(hass, "cameras")), h("div", { class: "cameras" }, site.cameras.map((item) => this.camera(item)))],
      this._config.details && site.online.attributes.status === "offline" && h("div", { class: "note" }, t(hass, "waitRemote")),
      this.edit && h("div", { class: "actions" }, h("button", { class: "act", "data-key": "edit", onclick: () => this.edit() }, t(hass, "edit"))),
      this.warning(),
      this._config.details && timeline(hass, site.online.entity_id),
      this._config.details && h("dl", { class: "facts" }, site.details.filter((item) => item.state.state !== "unknown").flatMap((item) => [
        h("dt", {}, t(hass, DETAILS[detailKey(item)] || item.name)), h("dd", {}, this.text(item))])));
  }
  _setAsk(id, back) {
    this._ask = id;
    this._seen = null;
    this._update();
    this._root.querySelector(`[data-key="${CSS.escape(id ? `${id}#yes` : back)}"]`)?.focus();
  }
  tile(item) {
    return h("button", { class: `tile${item.alert ? " alert" : ""}`, "data-key": item.id, onclick: () => moreInfo(this, item.id) },
      this.icon(item),
      h("div", {}, h("div", { class: "label" }, item.name), h("div", { class: "value" }, this.text(item))));
  }
  camera(item) {
    this._cameras ||= new Map();
    if (!this._cameras.has(item.id)) this._cameras.set(item.id, document.createElement("rsm-picture"));
    return this._cameras.get(item.id).show(this._hass, item);
  }
  control(item, site) {
    const hass = this._hass;
    const on = item.state.state === "on";
    const off = !["on", "off"].includes(item.state.state);
    const dims = item.domain === "light" && on && (item.state.attributes.supported_color_modes || []).some((m) => m !== "onoff");
    const toggle = async (event) => {
      const button = event.currentTarget;
      if (this._config.confirm && this._ask !== item.id) return this._setAsk(item.id);
      this._ask = null;
      button.disabled = true;
      try {
        await hass.callService(item.domain, on ? "turn_off" : "turn_on", { entity_id: item.id });
      } catch {
        // Home Assistant has already shown the reason.
      } finally {
        button.disabled = false;
        this._seen = null;
        this._update();
      }
    };
    if (this._ask === item.id && !off) {
      const values = { e: item.name, s: this._config.name || site.name };
      return h("div", { class: "row ask", role: "group" },
        h("span", {}, t(hass, on ? "confirmOff" : "confirmOn", values)),
        h("button", { class: "act", onclick: () => this._setAsk(null, item.id) }, t(hass, "cancel")),
        h("button", { class: "act first", "data-key": `${item.id}#yes`, onclick: toggle }, t(hass, on ? "turnOff" : "turnOn")));
    }
    const dim = h("input", { type: "range", min: 1, max: 100, "data-key": `${item.id}#dim`,
      "aria-label": t(hass, "brightness", { e: item.name }), value: Math.round((item.state.attributes.brightness || 255) / 2.55),
      oninput: () => { this._dragging = true; },
      onchange: async (event) => {
        this._dragging = false;
        try {
          await hass.callService("light", "turn_on", { entity_id: item.id, brightness_pct: Number(event.target.value) });
        } catch {
          this._seen = null;
          this._update();
        }
      } });
    return h("div", { class: `row${on ? " lit" : ""}` },
      h("button", { class: "open", "data-key": `${item.id}#open`, onclick: () => moreInfo(this, item.id) }, this.icon(item), h("span", {}, item.name)),
      dims && dim,
      h("button", { class: "switch", role: "switch", "aria-checked": String(on), "aria-label": item.name, "data-key": item.id, disabled: off, onclick: toggle }));
  }
}

class RsmSiteMiniCard extends RsmCard {
  static extraFields = [{ name: "show", selector: { entity: { multiple: true, filter: { integration: "site_link" } } } }];
  getCardSize() {
    return 1;
  }
  build(site) {
    const alerts = site.readings.filter((i) => i.alert).length;
    const picked = this._config.show
      ? this._config.show.map((id) => [...site.readings, ...site.controls].find((i) => i.id === id)).filter(Boolean)
      : site.readings.filter((i) => i.state.attributes.device_class === "temperature").slice(0, 1);
    return h("ha-card", {}, h("div", { class: "mini" }, this.header(site),
      h("div", { class: "chips" },
        alerts > 0 && h("span", { class: "alert" }, t(this._hass, "alerts", { n: alerts })),
        picked.map((i) => h("span", { title: i.name }, this.text(i))))));
  }
}

class RsmConnectionCard extends RsmCard {
  fullStatus = true;
  static extraFields = [
    { name: "history", selector: { boolean: {} } },
    { name: "save_data", selector: { boolean: {} } },
    { name: "restart", selector: { boolean: {} } },
    { name: "updates", selector: { boolean: {} } },
    { name: "warning", default: true, selector: { boolean: {} } },
  ];
  getCardSize() {
    return this._config.history ? 6 : 3;
  }
  build(site) {
    const history = this._config.history;
    return h("ha-card", {}, this.header(site), this.connection(site),
      !history && this._config.timeline !== false && timeline(this._hass, site.online.entity_id),
      this._config.restart && this.restart(site),
      this._config.updates && this.updates(site),
      history && this.history(site),
      this._config.save_data && this.saveData(site),
      this.warning());
  }
  history(site) {
    this._history ||= document.createElement("rsm-history");
    this._history.follow(this._hass, site.online.attributes.config_entry_id);
    return this._history;
  }
  // What the remote site says it can update. Installing only if it allows it.
  updates(site) {
    const hass = this._hass;
    const { role, updates = "off", updates_list: items = [] } = site.online.attributes;
    if (role !== "main" || updates === "off") return null;
    const admin = hass.user?.is_admin;
    const online = site.online.state === "on";
    const check = async (button) => {
      this._checked = { at: null, busy: true };
      button.disabled = true;
      button.textContent = t(hass, "updatesChecking");
      try {
        await hass.callWS({ type: "site_link/check_updates", entry_id: site.online.attributes.config_entry_id });
        // The sources answer in their own time. The list comes when something changes.
        this._checked = { at: new Date() };
      } catch (err) {
        this._checked = { error: t(hass, `e_${err.code}`, { s: site.name }) };
      }
      this._seen = null;
      this._update?.();
    };
    const note = this._checked?.error || (this._checked?.at && t(hass, "updatesChecked", { t: this._checked.at.toLocaleTimeString(hass.locale?.language, { hour: "2-digit", minute: "2-digit" }) }));
    const row = (item) => h("li", { class: "upd-item" },
      h("ha-icon", { icon: item.progress ? "mdi:progress-download" : "mdi:package-up" }),
      h("div", { class: "what" },
        h("div", {}, item.title),
        h("div", { class: "sub" }, item.progress
          ? t(hass, item.percent == null ? "updatesInstalling" : "updatesInstallingPct", { p: Math.round(item.percent) })
          : `${item.installed || "?"} → ${item.latest || "?"}${updates === "install" && !item.install ? ` · ${t(hass, "updatesThere", { s: site.name })}` : ""}`),
        item.url && h("a", { href: item.url, target: "_blank", rel: "noopener noreferrer", class: "sub" }, t(hass, "updatesNotes"))),
      updates === "install" && admin && !item.progress && item.install && h("button", { class: "act", disabled: !online,
        "aria-label": t(hass, "updatesInstallOne", { n: item.title }), onclick: () => new UpdateDialog(hass, this.shadowRoot, site, item) }, t(hass, "updatesInstall")));
    return h("div", { class: "upd" },
      h("div", { class: "hist-top" }, h("h3", {}, t(hass, "updates")),
        admin && h("button", { class: "act", "data-key": "check-updates", disabled: !online || this._checked?.busy, onclick: (e) => check(e.currentTarget) }, t(hass, this._checked?.busy ? "updatesChecking" : "updatesCheck"))),
      note && h("p", { class: "sub", role: "status" }, note),
      items.length ? h("ul", { class: "upd-list" }, items.map(row)) : h("p", { class: "sub" }, t(hass, "updatesNone")),
      updates === "show" && h("p", { class: "sub" }, t(hass, "updatesShowOnly", { s: site.name })));
  }
  // Only on the main site, for administrators, when the remote site allows it.
  restart(site) {
    const hass = this._hass;
    const { role, restart = "off", restarting } = site.online.attributes;
    if (role !== "main" || restart === "off" || !hass.user?.is_admin) return null;
    if (restarting) return h("p", { class: "note", role: "status" }, t(hass, "restarting", { s: site.name }));
    return h("div", { class: "actions" }, h("button", { class: "act", "data-key": "restart",
      disabled: site.online.state !== "on", onclick: () => new RestartDialog(hass, this.shadowRoot, site) }, t(hass, "restartAsk")));
  }
  // On the remote site this is the setting. The main site can only show it.
  saveData(site) {
    const hass = this._hass;
    const item = site.details.find((i) => hass.entities[i.id]?.translation_key === "save_data" || i.id.endsWith("_save_data"));
    const main = site.online.attributes.role === "main";
    const on = main ? site.online.attributes.saving === true : item?.state.state === "on";
    if (!main && !item) return null;
    const label = t(hass, "saveData");
    const auto = !main && site.online.attributes.save_data_auto;
    const follows = auto && hass.states[auto[0]];
    const note = main ? t(hass, "saveDataMain", { s: site.name })
      : follows ? t(hass, "saveDataAuto", { e: follows.attributes.friendly_name || auto[0], v: hass.formatEntityState(follows, auto[1]).toLocaleLowerCase(hass.language) })
      : t(hass, "saveDataNote");
    const end = main
      ? h("span", { class: "value" }, t(hass, on ? "isOn" : "isOff"))
      : h("button", { class: "switch", role: "switch", "aria-checked": String(on), "aria-label": label, "data-key": "save-data",
          onclick: () => hass.callService("switch", on ? "turn_off" : "turn_on", { entity_id: item.id }).catch(() => {}) });
    return h("div", { class: "rows saver" }, h("div", { class: "row" },
      h("ha-icon", { icon: on ? "mdi:signal-4g" : "mdi:signal-cellular-outline" }),
      h("div", { class: "what" }, h("div", {}, label), h("div", { class: "sub" }, note)),
      end));
  }
}

// Ask a remote site to restart. The remote site decides if it may, and checks the code.
class RestartDialog {
  constructor(hass, parent, site) {
    const { restart, restart_code: needsCode, config_entry_id: entryId } = site.online.attributes;
    const tx = (key, values) => t(hass, key, { s: site.name, ...values });
    const error = h("p", { class: "error", role: "alert" });
    const choice = (value, label, checked) => h("label", { class: "check" },
      h("input", { type: "radio", name: "rsm-target", value, checked }), label);
    const targets = restart === "host"
      ? h("fieldset", { class: "targets" }, h("legend", {}, tx("restartWhat")), choice("core", "Home Assistant", true), choice("host", tx("restartHost"), false))
      : null;
    const code = needsCode ? h("input", { id: "rsm-code", inputmode: "numeric", autocomplete: "one-time-code", maxlength: 7, required: true, pattern: "[0-9]{3} ?[0-9]{3}" }) : null;
    const submit = h("button", { class: "act first", type: "submit" }, tx("restartGo"));
    const form = h("form", { class: "body", onsubmit: async (event) => {
      event.preventDefault();
      error.textContent = "";
      form.inert = true;
      const target = form.querySelector('input[name="rsm-target"]:checked')?.value || "core";
      try {
        await hass.callWS({ type: "site_link/restart", entry_id: entryId, target, ...(code ? { code: code.value.replace(/\s/g, "") } : {}) });
        this.dialog.close();
      } catch (err) {
        const key = { no_answer: "e_restart_no_answer", manage_off: "e_restart_manage_off" }[err.code] || `e_${err.code}`;
        const text = tx(key);
        error.textContent = text.startsWith("e_") ? tx("e_restart_other") : text;
        if (code) { code.value = ""; code.focus(); }
      } finally {
        form.inert = false;
      }
    } },
      h("p", {}, tx("restartText")),
      targets,
      code && h("label", { for: "rsm-code" }, tx("codeLabel")),
      code && h("div", { class: "line" }, code),
      h("p", { class: "help" }, tx(needsCode ? "restartCodeHelp" : "restartNoCode")),
      h("div", { class: "line end" }, h("button", { class: "act", type: "button", onclick: () => this.dialog.close() }, tx("cancel")), submit));
    this.dialog = h("dialog", { "aria-label": tx("restartTitle"), onclose: () => this.dialog.remove() },
      h("style", {}, EDITOR_STYLE),
      h("div", { class: "top" }, h("h2", {}, tx("restartTitle"))), error, form);
    parent.append(this.dialog);
    this.dialog.showModal();
    (code || submit).focus();
  }
}

// Install one update at a remote site. The remote site checks the setting and the code.
class UpdateDialog {
  constructor(hass, parent, site, item) {
    const { updates_code: needsCode, config_entry_id: entryId } = site.online.attributes;
    const tx = (key, values) => t(hass, key, { s: site.name, n: item.title, a: item.installed || "?", b: item.latest || "?", ...values });
    const error = h("p", { class: "error", role: "alert" });
    const backup = item.backup ? h("input", { type: "checkbox", id: "rsm-backup", checked: true }) : null;
    const code = needsCode ? h("input", { id: "rsm-code", inputmode: "numeric", autocomplete: "one-time-code", maxlength: 7, required: true, pattern: "[0-9]{3} ?[0-9]{3}" }) : null;
    const submit = h("button", { class: "act first", type: "submit" }, tx("updatesInstallGo"));
    const form = h("form", { class: "body", onsubmit: async (event) => {
      event.preventDefault();
      error.textContent = "";
      form.inert = true;
      try {
        await hass.callWS({ type: "site_link/install_update", entry_id: entryId, key: item.key, backup: backup ? backup.checked : false,
          ...(code ? { code: code.value.replace(/\s/g, "") } : {}) });
        this.dialog.close();
      } catch (err) {
        const key = { no_answer: "e_update_no_answer", manage_off: "e_restart_manage_off" }[err.code] || `e_${err.code}`;
        const text = tx(key);
        error.textContent = text.startsWith("e_") ? tx("e_update_other") : text;
        if (code) { code.value = ""; code.focus(); }
      } finally {
        form.inert = false;
      }
    } },
      h("p", {}, tx("updatesText")),
      item.summary && h("p", { class: "summary" }, item.summary),
      item.url && h("p", {}, h("a", { href: item.url, target: "_blank", rel: "noopener noreferrer" }, tx("updatesNotes"))),
      backup && h("div", { class: "line" }, h("label", { class: "check" }, backup, tx("updatesBackup"))),
      code && h("label", { for: "rsm-code" }, tx("codeLabel")),
      code && h("div", { class: "line" }, code),
      h("p", { class: "help" }, tx(needsCode ? "updatesCodeHelp" : "updatesNoCode")),
      h("div", { class: "line end" }, h("button", { class: "act", type: "button", onclick: () => this.dialog.close() }, tx("cancel")), submit));
    this.dialog = h("dialog", { "aria-label": tx("updatesTitle"), onclose: () => this.dialog.remove() },
      h("style", {}, `${EDITOR_STYLE} a { color: var(--primary-color, #03a9f4); }`),
      h("div", { class: "top" }, h("h2", {}, tx("updatesTitle"))), error, form);
    parent.append(this.dialog);
    this.dialog.showModal();
    (code || submit).focus();
  }
}

// How long the connection was up: per hour, per day or per month, kept by the integration.
const RANGES = { day: 24, month: 30, year: 12 };
class RsmHistory extends HTMLElement {
  constructor() {
    super();
    this._range = "day";
    this._data = null;
  }
  follow(hass, entryId) {
    this._hass = hass;
    if (entryId !== this._entry) {
      this._entry = entryId;
      this._data = null;
      this._load();
    } else if (!this._drawn) this._draw();
  }
  connectedCallback() {
    this._timer = setInterval(() => this._load(), 300000);
    if (this._entry && this._data && Date.now() - this._loaded > 60000) this._load();
  }
  disconnectedCallback() {
    clearInterval(this._timer);
  }
  async _load() {
    if (!this._hass || !this._entry) return;
    try {
      this._data = await this._hass.callWS({ type: "site_link/history", entry_id: this._entry });
      this._loaded = Date.now();
    } catch {
      this._data = { hours: [], days: [], now: Date.now() / 1000 };
    }
    this._draw();
  }
  // Each bar: [label, connected, paused, offline, drops, seconds in the period so far].
  _bars() {
    const { hours, days, now } = this._data;
    const zone = this._hass.config.time_zone;
    if (this._range === "day") {
      const map = new Map(hours.map((r) => [r[0], r]));
      const top = Math.floor(now / 3600) * 3600;
      return Array.from({ length: 24 }, (_, i) => {
        const at = top - (23 - i) * 3600;
        const r = map.get(at) || [at, 0, 0, 0, 0];
        return [at * 1000, r[1], r[2], r[3], r[4], Math.min(3600, now - at)];
      });
    }
    const dayOf = new Intl.DateTimeFormat("en-CA", { timeZone: zone, year: "numeric", month: "2-digit", day: "2-digit" });
    const map = new Map(days.map((r) => [r[0], r]));
    const today = dayOf.format(new Date(now * 1000));
    const midnightAgo = (() => {
      const p = Object.fromEntries(new Intl.DateTimeFormat("en-GB", { timeZone: zone, hour: "numeric", minute: "numeric", second: "numeric", hourCycle: "h23" }).formatToParts(new Date(now * 1000)).map((x) => [x.type, x.value]));
      return +p.hour * 3600 + +p.minute * 60 + +p.second;
    })();
    if (this._range === "month") {
      return Array.from({ length: 30 }, (_, i) => {
        const date = dayOf.format(new Date((now - (29 - i) * 86400) * 1000));
        const r = map.get(date) || [date, 0, 0, 0, 0];
        return [date, r[1], r[2], r[3], r[4], date === today ? midnightAgo : 86400];
      });
    }
    const [y, m] = today.split("-").map(Number);
    return Array.from({ length: 12 }, (_, i) => {
      const d = new Date(Date.UTC(y, m - 1 - (11 - i), 1));
      const key = d.toISOString().slice(0, 7);
      const bar = [key, 0, 0, 0, 0, 0];
      for (const [date, a, b, c, n] of days) if (date.startsWith(key)) { bar[1] += a; bar[2] += b; bar[3] += c; bar[4] += n; }
      const length = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 0)).getUTCDate();
      bar[5] = key === today.slice(0, 7) ? (Number(today.slice(8)) - 1) * 86400 + midnightAgo : length * 86400;
      return bar;
    });
  }
  _name(label) {
    const hass = this._hass;
    const lang = hass.locale?.language || hass.language;
    const zone = hass.config.time_zone;
    if (this._range === "day") {
      const f = new Intl.DateTimeFormat(lang, { timeZone: zone, hour: "2-digit", minute: "2-digit" });
      return `${f.format(label)}–${f.format(label + 3600000)}`;
    }
    if (this._range === "month") return new Intl.DateTimeFormat(lang, { timeZone: "UTC", weekday: "short", day: "numeric", month: "short" }).format(new Date(`${label}T12:00:00Z`));
    return new Intl.DateTimeFormat(lang, { timeZone: "UTC", month: "long", year: "numeric" }).format(new Date(`${label}-15T12:00:00Z`));
  }
  _tick(label) {
    const hass = this._hass;
    const lang = hass.locale?.language || hass.language;
    if (this._range === "day") return new Intl.DateTimeFormat(lang, { timeZone: hass.config.time_zone, hour: "2-digit" }).format(label);
    if (this._range === "month") return String(Number(label.slice(8)));
    return new Intl.DateTimeFormat(lang, { timeZone: "UTC", month: "narrow" }).format(new Date(`${label}-15T12:00:00Z`));
  }
  _draw() {
    const hass = this._hass;
    if (!hass) return;
    this._drawn = true;
    const tabs = h("div", { class: "tabs", role: "group", "aria-label": t(hass, "history") }, Object.keys(RANGES).map((key) =>
      h("button", { class: "tab", "aria-pressed": String(key === this._range), onclick: () => { this._range = key; this._draw(); this.querySelector(`[data-range="${key}"]`)?.focus(); }, "data-range": key }, t(hass, `r_${key}`))));
    if (!this._data) {
      this.replaceChildren(h("div", { class: "hist" }, h("div", { class: "hist-top" }, h("h3", {}, t(hass, "history")), tabs), h("p", { class: "sub" }, "…")));
      return;
    }
    const bars = this._bars();
    const sum = bars.reduce((acc, b) => acc.map((v, i) => v + b[i + 1]), [0, 0, 0, 0, 0]);
    const known = sum[0] + sum[1] + sum[2];
    const lang = hass.locale?.language || hass.language;
    const pct = (v) => new Intl.NumberFormat(lang, { style: "percent", maximumFractionDigits: v > 0.999 && v < 1 ? 2 : 1 }).format(v);
    const summary = known ? t(hass, "h_summary", { p: pct(sum[0] / known), n: sum[3] }) : t(hass, "h_none");
    const unknown = Math.max(0, sum[4] - known);
    const W = 300, H = 64, gap = this._range === "day" ? 2 : 3;
    const bw = (W - gap * (bars.length - 1)) / bars.length;
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.setAttribute("preserveAspectRatio", "none");
    svg.setAttribute("aria-hidden", "true");
    const rect = (x, y, w, hh, cls, title) => {
      const r = document.createElementNS("http://www.w3.org/2000/svg", "rect");
      Object.entries({ x, y, width: w, height: Math.max(0, hh), class: cls, rx: 1.5 }).forEach(([k, v]) => r.setAttribute(k, v));
      if (title) { const tt = document.createElementNS("http://www.w3.org/2000/svg", "title"); tt.textContent = title; r.append(tt); }
      svg.append(r);
    };
    bars.forEach((b, i) => {
      const x = i * (bw + gap);
      const full = this._range === "day" ? 3600 : this._range === "month" ? 86400 : b[5] || 1;
      const parts = [[b[1], "h-on", "h_on"], [b[2], "h-paused", "h_paused"], [b[3], "h-off", "h_off"]];
      const lines = parts.filter(([v]) => v > 0).map(([v, , key]) => `${t(hass, key)} ${dur(hass, v)}`);
      const gone = Math.max(0, b[5] - b[1] - b[2] - b[3]);
      if (gone > 60) lines.push(`${t(hass, "h_unknown")} ${dur(hass, gone)}`);
      if (b[4]) lines.push(t(hass, "h_drops", { n: b[4] }));
      const title = `${this._name(b[0])}\n${lines.join("\n") || t(hass, "h_unknown")}`;
      rect(x, 0, bw, H, "h-track", title);
      let y = H;
      for (const [v, cls] of [...parts].reverse()) {
        const hh = (v / full) * H;
        if (hh <= 0) continue;
        y -= hh;
        rect(x, y, bw, Math.max(hh, 1), cls, title);
      }
    });
    const ticks = h("div", { class: "ticks", "aria-hidden": "true" }, bars.map((b, i) => {
      const every = this._range === "day" ? 6 : this._range === "month" ? 7 : 3;
      return h("span", {}, (bars.length - 1 - i) % every === 0 ? this._tick(b[0]) : "");
    }));
    const keyOf = (cls, key) => h("span", { class: "key" }, h("i", { class: cls }), t(hass, key));
    this.replaceChildren(h("div", { class: "hist" },
      h("div", { class: "hist-top" }, h("h3", {}, t(hass, "history")), tabs),
      h("div", { class: "chart", role: "img", "aria-label": `${t(hass, `r_${this._range}`)}: ${summary}` }, svg),
      ticks,
      h("div", { class: "legend" }, keyOf("h-on", "h_on"), keyOf("h-paused", "h_paused"), keyOf("h-off", "h_off"), keyOf("h-track", "h_unknown")),
      h("p", { class: "sub" }, summary, unknown > 3600 && known ? ` · ${t(hass, "h_unknown").toLowerCase()} ${dur(hass, unknown)}` : "")));
  }
}
const dur = (hass, seconds) => {
  const s = Math.round(seconds);
  if (s < 60) return t(hass, "d_s", { n: s });
  if (s < 3600) return t(hass, "d_m", { n: Math.round(s / 60) });
  if (s < 172800) return t(hass, "d_hm", { h: Math.floor(s / 3600), m: Math.round((s % 3600) / 60) });
  return t(hass, "d_d", { n: Math.round(s / 86400) });
};
// Symbols only: is every site connected, and is anything alarming? Can hide while all is well.
const ALERT_ICONS = {
  moisture: "mdi:water-alert", smoke: "mdi:smoke-detector-alert", gas: "mdi:gas-cylinder", carbon_monoxide: "mdi:molecule-co",
  heat: "mdi:fire", cold: "mdi:snowflake-alert", battery: "mdi:battery-alert", problem: "mdi:alert-circle",
  safety: "mdi:shield-alert", tamper: "mdi:shield-alert-outline",
};
const STATUS_ICONS = {
  connected: ["ok", "mdi:check-circle"], paused: ["warn", "mdi:pause-circle"], waiting: ["bad", "mdi:lan-disconnect"],
  offline: ["bad", "mdi:lan-disconnect"], revoked: ["bad", "mdi:link-off"], connecting: ["warn", "mdi:lan-pending"],
};

class RsmStatusCard extends HTMLElement {
  constructor() {
    super();
    // Home Assistant takes a hidden card out of the page unless it asks to stay. This one must stay to see a warning come.
    this.connectedWhileHidden = true;
    this.attachShadow({ mode: "open" });
    this._root = h("div");
    this.shadowRoot.append(h("style", {}, `${STYLE}
      :host([hidden]) { display: none; }
      .sites { display: flex; flex-wrap: wrap; gap: 6px 18px; padding: 10px 14px; }
      .site { display: flex; align-items: center; gap: 6px; min-height: 44px; min-width: 0; }
      .site > button, .marks button { display: inline-flex; align-items: center; gap: 6px; min-height: 44px; min-width: 32px; }
      .label { font-size: 14px; font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 12em; }
      .marks { display: inline-flex; align-items: center; gap: 2px; }
      .ok { color: var(--success-color, #2e7d32); } .warn { color: var(--warning-color, #b26a00); } .bad { color: var(--error-color, #c62828); } .info { color: var(--primary-color, #03a9f4); }
      .home { color: var(--state-icon-color, var(--secondary-text-color)); }
      .count { font-size: 12px; font-weight: 600; } .note { padding: 12px 16px; }
    `), this._root);
  }
  static getConfigForm() {
    const hass = document.querySelector("home-assistant")?.hass;
    return {
      schema: [
        { name: "entities", selector: { entity: { multiple: true, include_entities: hass ? links(hass, "main") : undefined } } },
        { name: "hide_when_ok", selector: { boolean: {} } },
        { name: "names", default: true, selector: { boolean: {} } },
      ],
      computeLabel: (field) => t(hass, `f_${field.name}`),
    };
  }
  static getStubConfig() {
    return {};
  }
  setConfig(config) {
    this._config = { names: true, ...config };
    this._seen = null;
    this._update();
  }
  set hass(hass) {
    this._hass = hass;
    this._update();
  }
  // The dashboard sets this when edit mode starts or ends.
  set preview(value) {
    this._preview = Boolean(value);
    this._seen = null;
    this._update();
  }
  get preview() {
    return this._preview || false;
  }
  getCardSize() {
    return this.hidden ? 0 : 1;
  }
  _update() {
    const hass = this._hass;
    if (!hass || !this._config) return;
    const ids = this._config.entities?.length ? this._config.entities : links(hass, "main");
    const sites = ids.map((id) => readSite(hass, id)).filter(Boolean);
    for (const site of sites) {
      const { status } = site.online.attributes;
      site.alerts = site.readings.filter((i) => i.alert);
      // Right after a start the status is "connecting" while nobody knows yet. That is no warning.
      site.kind = STATUS_ICONS[status] ? status : site.online.state === "off" ? "offline" : "connecting";
      site.warn = site.alerts.length > 0 || (site.kind !== "connected" && !(site.kind === "connecting" && site.online.state !== "off"));
    }
    const warning = sites.some((s) => s.warn);
    const seen = [hass.language, warning, ...sites.flatMap((s) => [s.name, s.kind, s.online.attributes.icon, s.online.attributes.update_count, ...s.alerts.map((a) => a.id + a.state.state)])].join("|");
    if (seen === this._seen) return;
    this._seen = seen;
    // In the dashboard editor the card stays visible, or it could not be found again.
    const hide = Boolean(this._config.hide_when_ok && !warning && sites.length > 0 && !this.preview);
    if (hide !== this.hidden) {
      this.toggleAttribute("hidden", hide);
      this.style.display = hide ? "none" : "";
      this.dispatchEvent(new CustomEvent("card-visibility-changed", { detail: { value: !hide }, bubbles: true, composed: true }));
    }
    if (!sites.length) {
      this._root.replaceChildren(h("ha-card", {}, h("p", { class: "note" }, t(hass, "noSites"))));
      return;
    }
    this._root.replaceChildren(h("ha-card", {}, h("div", { class: "sites", role: "list" }, sites.map((site) => this._site(site)))));
  }
  _site(site) {
    const hass = this._hass;
    const [tone, icon] = STATUS_ICONS[site.kind];
    const state = describe(hass, site.online)[2];
    const seen = site.kind !== "connected" && site.online.attributes.status !== "connecting" && site.online.last_changed;
    const label = `${site.name}: ${state}${seen ? ` · ${t(hass, "lastSeen", { t: ago(hass, site.online.last_changed) })}` : ""}`;
    const own = site.online.attributes.icon || "mdi:cabin-a-frame";
    const updates = site.online.attributes.update_count || 0;
    const mark = (cls, mdi, text, onclick, count) =>
      h("button", { class: cls, title: text, "aria-label": text, onclick }, h("ha-icon", { icon: mdi }), count > 1 && h("span", { class: "count" }, String(count)));
    const groups = new Map();
    for (const alert of site.alerts) {
      const dc = alert.state.attributes.device_class;
      if (!groups.has(dc)) groups.set(dc, []);
      groups.get(dc).push(alert);
    }
    // The page is for administrators. Others get the details instead.
    const admin = hass.user?.is_admin;
    const open = admin ? () => go(`/${PANEL_PATH}`) : () => moreInfo(this, site.online.entity_id);
    const title = admin ? `${label} · ${t(hass, "openPage")}` : label;
    return h("div", { class: "site", role: "listitem" },
      h("button", { title, "aria-label": title, onclick: open },
        h("ha-icon", { class: "home", icon: own }),
        this._config.names && h("span", { class: "label" }, site.name),
        h("ha-icon", { class: tone, icon })),
      (groups.size > 0 || updates > 0) && h("span", { class: "marks" }, [...groups.values()].map((alerts) =>
        mark("bad", ALERT_ICONS[alerts[0].state.attributes.device_class] || "mdi:alert-circle",
          `${site.name}: ${alerts.map((a) => a.name).join(", ")}`, () => moreInfo(this, alerts[0].id), alerts.length)),
        // Updates are news, not a warning: they never make a hidden card show.
        updates > 0 && mark("info", "mdi:package-up", `${site.name}: ${t(hass, "updatesWaiting", { n: updates })}`, open, updates)));
  }
}
TEXT.en.openPage = "open Remote Site Monitor";
TEXT.sv.openPage = "öppna Remote Site Monitor";
TEXT.en.f_entities = "Sites (empty: all)";
TEXT.sv.f_entities = "Platser (tomt: alla)";
TEXT.en.f_hide_when_ok = "Hide when all is OK";
TEXT.sv.f_hide_when_ok = "Dölj när allt är OK";
TEXT.en.f_names = "Show names";
TEXT.sv.f_names = "Visa namn";
TEXT.en.d_status = "Symbols for every remote site. Can hide when all is OK.";
TEXT.sv.d_status = "Symboler för alla fjärrplatser. Kan döljas när allt är OK.";
TEXT.en.showStatus = "Show status";
TEXT.sv.showStatus = "Visa status";
TEXT.en.history = "Connection history";
TEXT.sv.history = "Anslutningshistorik";
TEXT.en.r_day = "24 h";
TEXT.sv.r_day = "24 h";
TEXT.en.r_month = "30 days";
TEXT.sv.r_month = "30 dagar";
TEXT.en.r_year = "12 months";
TEXT.sv.r_year = "12 månader";
TEXT.en.h_on = "Connected";
TEXT.sv.h_on = "Ansluten";
TEXT.en.h_paused = "Paused";
TEXT.sv.h_paused = "Pausad";
TEXT.en.h_off = "Offline";
TEXT.sv.h_off = "Offline";
TEXT.en.h_unknown = "Unknown";
TEXT.sv.h_unknown = "Okänt";
TEXT.en.h_drops = "Interruptions: {n}";
TEXT.sv.h_drops = "Avbrott: {n}";
TEXT.en.h_summary = "{p} connected · interruptions: {n}";
TEXT.sv.h_summary = "{p} ansluten · avbrott: {n}";
TEXT.en.h_none = "No history yet. It is kept from now on.";
TEXT.sv.h_none = "Ingen historik än. Den sparas från och med nu.";
TEXT.en.d_s = "{n} s";
TEXT.sv.d_s = "{n} s";
TEXT.en.d_m = "{n} min";
TEXT.sv.d_m = "{n} min";
TEXT.en.d_hm = "{h} h {m} min";
TEXT.sv.d_hm = "{h} h {m} min";
TEXT.en.d_d = "{n} days";
TEXT.sv.d_d = "{n} dagar";
TEXT.en.saveData = "Save data (4G)";
TEXT.sv.saveData = "Spara data (4G)";
TEXT.en.saveDataNote = "Smaller pictures, less often";
TEXT.sv.saveDataNote = "Mindre bilder, mer sällan";
TEXT.en.saveDataMain = "Set on {s}";
TEXT.sv.saveDataMain = "Ställs in på {s}";
TEXT.en.saveDataAuto = "Automatic: on while {e} is {v}";
TEXT.sv.saveDataAuto = "Automatiskt: på medan {e} är {v}";
TEXT.en.restartAsk = "Restart…";
TEXT.sv.restartAsk = "Starta om…";
TEXT.en.restartTitle = "Restart {s}?";
TEXT.sv.restartTitle = "Starta om {s}?";
TEXT.en.restartText = "{s} will be gone for a while, usually a few minutes. After a restart of the computer it can take longer. It connects again by itself.";
TEXT.sv.restartText = "{s} är borta en stund, oftast några minuter. Efter en omstart av datorn kan det ta längre. Den ansluter igen av sig själv.";
TEXT.en.restartWhat = "What to restart";
TEXT.sv.restartWhat = "Vad ska startas om";
TEXT.en.restartHost = "The computer";
TEXT.sv.restartHost = "Datorn";
TEXT.en.restartGo = "Restart";
TEXT.sv.restartGo = "Starta om";
TEXT.en.restartCodeHelp = "{s} checks the code. Home Assistant is only restarted if its configuration has no errors.";
TEXT.sv.restartCodeHelp = "{s} kontrollerar koden. Home Assistant startas bara om ifall konfigurationen är utan fel.";
TEXT.en.restartNoCode = "{s} asks for no code, because nobody there is chosen to approve changes. Home Assistant is only restarted if its configuration has no errors.";
TEXT.sv.restartNoCode = "{s} kräver ingen kod, eftersom ingen där är vald att godkänna ändringar. Home Assistant startas bara om ifall konfigurationen är utan fel.";
TEXT.en.restarting = "Restarting. {s} connects again when it is up.";
TEXT.sv.restarting = "Startar om. {s} ansluter igen när den är igång.";
TEXT.en.e_restart_off = "{s} doesn't allow this restart. It is turned on at {s}.";
TEXT.sv.e_restart_off = "{s} tillåter inte den här omstarten. Det slås på hos {s}.";
TEXT.en.e_config_invalid = "{s} has errors in its configuration, so Home Assistant was not restarted.";
TEXT.sv.e_config_invalid = "{s} har fel i konfigurationen, så Home Assistant startades inte om.";
TEXT.en.e_restart_no_answer = "No answer. {s} may be restarting anyway. Wait a few minutes before you try again.";
TEXT.sv.e_restart_no_answer = "Inget svar. {s} kanske startar om ändå. Vänta några minuter innan du försöker igen.";
TEXT.en.e_restart_manage_off = "The approver at {s} no longer has an authenticator app. Nothing was restarted.";
TEXT.sv.e_restart_manage_off = "Godkännaren hos {s} har inte längre någon autentiseringsapp. Inget startades om.";
TEXT.en.e_restart_other = "That didn't work. {s} was not restarted.";
TEXT.sv.e_restart_other = "Det gick inte. {s} startades inte om.";
TEXT.en.f_restart = "Allow restarting the remote site";
TEXT.sv.f_restart = "Tillåt omstart av fjärrplatsen";
TEXT.en.updates = "Updates";
TEXT.sv.updates = "Uppdateringar";
TEXT.en.updatesCheck = "Check for updates";
TEXT.sv.updatesCheck = "Sök efter uppdateringar";
TEXT.en.updatesChecking = "Checking…";
TEXT.sv.updatesChecking = "Söker…";
TEXT.en.updatesChecked = "Asked at {t}. New updates show here when they are found.";
TEXT.sv.updatesChecked = "Frågade {t}. Nya uppdateringar visas här när de hittas.";
TEXT.en.updatesNone = "Everything is up to date.";
TEXT.sv.updatesNone = "Allt är uppdaterat.";
TEXT.en.updatesWaiting = "updates waiting: {n}";
TEXT.sv.updatesWaiting = "väntande uppdateringar: {n}";
TEXT.en.updatesShowOnly = "{s} shows its updates, but they are installed there.";
TEXT.sv.updatesShowOnly = "{s} visar sina uppdateringar, men de installeras där.";
TEXT.en.updatesThere = "installed at {s}";
TEXT.sv.updatesThere = "installeras på {s}";
TEXT.en.updatesNotes = "Release notes";
TEXT.sv.updatesNotes = "Versionsinformation";
TEXT.en.updatesInstall = "Update…";
TEXT.sv.updatesInstall = "Uppdatera…";
TEXT.en.updatesInstallOne = "Update {n}";
TEXT.sv.updatesInstallOne = "Uppdatera {n}";
TEXT.en.updatesInstalling = "Installing…";
TEXT.sv.updatesInstalling = "Installerar…";
TEXT.en.updatesInstallingPct = "Installing, {p} %";
TEXT.sv.updatesInstallingPct = "Installerar, {p} %";
TEXT.en.updatesTitle = "Update {n} at {s}?";
TEXT.sv.updatesTitle = "Uppdatera {n} på {s}?";
TEXT.en.updatesText = "From {a} to {b}. Some updates restart {s}, which is then gone for a while.";
TEXT.sv.updatesText = "Från {a} till {b}. Vissa uppdateringar startar om {s}, som då är borta en stund.";
TEXT.en.updatesBackup = "Make a backup first";
TEXT.sv.updatesBackup = "Gör en säkerhetskopia först";
TEXT.en.updatesInstallGo = "Update";
TEXT.sv.updatesInstallGo = "Uppdatera";
TEXT.en.updatesCodeHelp = "{s} checks the code, and that the update is still waiting.";
TEXT.sv.updatesCodeHelp = "{s} kontrollerar koden och att uppdateringen fortfarande väntar.";
TEXT.en.updatesNoCode = "{s} asks for no code for updates.";
TEXT.sv.updatesNoCode = "{s} kräver ingen kod för uppdateringar.";
TEXT.en.e_updates_off = "{s} doesn't allow this. It is turned on at {s}.";
TEXT.sv.e_updates_off = "{s} tillåter inte det här. Det slås på hos {s}.";
TEXT.en.e_no_update = "That update is no longer waiting, or is already being installed.";
TEXT.sv.e_no_update = "Den uppdateringen väntar inte längre, eller installeras redan.";
TEXT.en.e_update_no_answer = "No answer. The update may have started anyway. Check the list before you try again.";
TEXT.sv.e_update_no_answer = "Inget svar. Uppdateringen kanske startade ändå. Titta i listan innan du försöker igen.";
TEXT.en.e_update_other = "That didn't work. Nothing was installed.";
TEXT.sv.e_update_other = "Det gick inte. Inget installerades.";
TEXT.en.f_updates = "Show updates at the remote site";
TEXT.sv.f_updates = "Visa uppdateringar på fjärrplatsen";
TEXT.en.isOn = "On";
TEXT.sv.isOn = "På";
TEXT.en.isOff = "Off";
TEXT.sv.isOff = "Av";
TEXT.en.f_history = "Show the connection history";
TEXT.sv.f_history = "Visa anslutningshistoriken";
TEXT.en.f_save_data = "Show Save data (4G)";
TEXT.sv.f_save_data = "Visa Spara data (4G)";
TEXT.en.f_show = "Values to show";
TEXT.sv.f_show = "Värden som visas";

class RsmPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._main = h("main");
    this._menu = h("ha-menu-button");
    this._title = h("h1", {}, "Remote Site Monitor");
    this._cards = new Map();
    this._parts = new Map();
    this._tests = new Map();
    try {
      const saved = localStorage.getItem("rsm-show-status");
      // Before 1.2 the page remembered the opposite: whether the test was hidden.
      this._showTests = saved !== null ? saved === "1" : localStorage.getItem("rsm-hide-tests") !== "1";
    } catch {
      this._showTests = true;
    }
    this.shadowRoot.append(h("style", {}, `${STYLE}${EDITOR_STYLE}
      :host { min-height: 100vh; background: var(--primary-background-color); color: var(--primary-text-color); }
      header { display: flex; align-items: center; gap: 8px; min-height: 56px; padding: 0 16px; background: var(--app-header-background-color, var(--primary-color)); color: var(--app-header-text-color, #fff); }
      h1 { margin: 0; font-size: 20px; font-weight: 400; } main { max-width: 1200px; margin: 0 auto; padding: 24px 16px 48px; }
      .bar { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 12px; margin-bottom: 16px; } .bar h2 { flex: 1 1 200px; margin: 0; font-size: 22px; font-weight: 500; }
      .sites { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 340px), 1fr)); gap: 16px; align-items: start; margin-bottom: 32px; }
      ul { list-style: none; margin: 0; padding: 0 16px 16px; } li { display: flex; gap: 12px; align-items: center; min-height: 40px; }
      .act.show { gap: 10px; padding-inline-end: 8px; } .act.show .switch { width: 44px; height: 44px; pointer-events: none; }
    `), h("header", {}, this._menu, this._title), this._main);
  }
  set narrow(value) { this._menu.narrow = value; }
  set panel(_) {}
  set route(_) {}
  set hass(hass) {
    this._hass = hass;
    this._menu.hass = hass;
    const main = links(hass, "main");
    const remote = links(hass, "remote");
    const seen = [hass.language, ...main.map((id) => id + hass.states[id].state), ...remote.map((id) => id + hass.states[id].last_updated)].join("|");
    if (seen !== this._seen) {
      this._seen = seen;
      this._build(main, remote);
    }
    for (const card of [...this._cards.values(), ...this._tests.values()]) card.hass = hass;
  }
  _test(id) {
    if (!this._tests.has(id)) {
      const card = document.createElement("rsm-connection-card");
      card.setConfig({ entity: id, history: true, save_data: true, restart: true, updates: true, warning: false, name: t(this._hass, "connectionTo", { s: readSite(this._hass, id)?.name }) });
      this._tests.set(id, card);
    }
    const card = this._tests.get(id);
    card.hass = this._hass;
    return card;
  }
  _toggleTests() {
    this._showTests = !this._showTests;
    try {
      localStorage.setItem("rsm-show-status", this._showTests ? "1" : "0");
    } catch {
      // Without storage, the choice lasts until the page is closed.
    }
    this._seen = null;
    this.hass = this._hass;
    this._main.querySelector("#tests")?.focus();
  }
  _build(main, remote) {
    const hass = this._hass;
    for (const id of this._tests.keys()) if (![...main, ...remote].includes(id)) this._tests.delete(id);
    const withTest = (id, card) => (this._showTests ? [card, this._test(id)] : [card]);
    for (const id of this._cards.keys()) if (![...main].includes(id)) this._cards.delete(id);
    for (const id of main) {
      if (this._cards.has(id)) continue;
      const card = document.createElement("rsm-site-card");
      card.setConfig({ entity: id, details: true, warning: false });
      card.edit = () => this._edit(id, true);
      this._cards.set(id, card);
    }
    const online = main.filter((id) => hass.states[id].state === "on").length;
    this._main.replaceChildren(
      h("p", { class: "warn page" }, h("ha-icon", { icon: "mdi:alert-outline" }), h("span", {}, t(hass, "warn"))),
      h("div", { class: "bar" },
        h("h2", {}, main.length ? t(hass, "summary", { n: online, m: main.length }) : remote.length ? t(hass, "main") : t(hass, "noSites")),
        main.length + remote.length > 0 && h("button", { class: "act show", id: "tests", role: "switch", "aria-checked": String(this._showTests), onclick: () => this._toggleTests() },
          h("span", {}, t(hass, "showStatus")), h("span", { class: "switch", "aria-hidden": "true", "aria-checked": String(this._showTests) })),
        h("button", { class: "act", onclick: () => go("/config/integrations/integration/site_link") }, t(hass, "manage")),
        h("button", { class: "act first", onclick: () => go("/config/integrations/dashboard/add?domain=site_link") }, t(hass, "add"))),
      ...(main.length ? [h("div", { class: "sites" }, main.flatMap((id) => withTest(id, this._cards.get(id))))] : []),
      ...(remote.length ? [h("div", { class: "sites" }, remote.flatMap((id) => withTest(id, this._remote(id))))] : []));
  }
  _edit(id, main) {
    const { online, name } = readSite(this._hass, id);
    new ShareEditor(this._hass, this.shadowRoot, { entryId: online.attributes.config_entry_id, site: name, main });
  }
  _remote(id) {
    const hass = this._hass;
    const site = readSite(hass, id);
    if (!site) return h("span");
    const { share = [], control = [] } = site.online.attributes;
    const [tone, icon] = describe(hass, site.online);
    if (!this._parts.has(id)) this._parts.set(id, document.createElement("rsm-live"));
    const live = this._parts.get(id);
    live.follow(hass, site.online);
    const entry = { config_entry_id: site.online.attributes.config_entry_id };
    const act = (service, data) => hass.callService("site_link", service, { ...entry, ...data }).catch(() => {});
    const hours = h("select", { "aria-label": t(hass, "again"), onchange: (e) => act("pause", { hours: Number(e.target.value) }) },
      h("option", { value: "", disabled: true, selected: true }, `${t(hass, "again")}…`),
      [1, 2, 4, 8, 12, 24, 48].map((n) => h("option", { value: n }, t(hass, "hours", { n }))));
    const list = (title, ids) => [h("h3", {}, title), h("ul", {}, ids.length
      ? ids.map((e) => h("li", {}, hass.states[e]?.attributes.friendly_name || e))
      : h("li", {}, t(hass, "nothing")))];
    return h("ha-card", {},
      h("div", { class: `head ${tone}` },
        h("span", { class: "badge" }, h("ha-icon", { icon })),
        h("span", { class: "who" }, h("div", { class: "name" }, site.online.state === "on" ? t(hass, "mainOf", { s: site.name }) : site.name),
          h("div", { class: "sub" }, live)),
        symbol(hass, site.online)),
      timeline(hass, id),
      // Reconnect only when there is something to reconnect: offline, waiting or paused.
      h("div", { class: "actions" }, site.online.state !== "on" && h("button", { class: "act first", onclick: () => act("reconnect") }, t(hass, "reconnect")), hours,
        h("button", { class: "act", onclick: () => this._edit(id, false) }, t(hass, "edit"))),
      list(t(hass, "allowed", { s: site.name }), control),
      list(t(hass, "shared", { s: site.name }), share.filter((e) => !control.includes(e))));
  }
}

for (const [name, type] of [["rsm-site-card", RsmSiteCard], ["rsm-site-mini-card", RsmSiteMiniCard], ["rsm-connection-card", RsmConnectionCard], ["rsm-status-card", RsmStatusCard], ["rsm-history", RsmHistory], ["rsm-live", RsmLive], ["rsm-picture", RsmPicture], ["rsm-connection", RsmConnection], ["rsm-panel", RsmPanel]])
  if (!customElements.get(name)) customElements.define(name, type);

window.customCards = window.customCards || [];
const lang = (document.documentElement.lang || navigator.language || "en").slice(0, 2);
for (const [type, name, key] of [["rsm-site-card", "Remote Site", "d_full"], ["rsm-site-mini-card", "Remote Site Mini", "d_mini"], ["rsm-connection-card", "Remote Site Connection", "d_connection"], ["rsm-status-card", "Remote Site Status", "d_status"]])
  if (!window.customCards.some((c) => c.type === type))
    window.customCards.push({ type, name, description: (TEXT[lang] || TEXT.en)[key], preview: true });
