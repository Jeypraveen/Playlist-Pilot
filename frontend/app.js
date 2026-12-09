"use strict";
const cfg = window.APP_CONFIG || {};
const isLocal = ["localhost", "127.0.0.1"].includes(location.hostname);
const API = isLocal ? (cfg.LOCAL_API_URL || "http://localhost:8000") : (cfg.DEPLOYED_API_URL || "");

const $ = (id) => document.getElementById(id);
let token = localStorage.getItem("pp_session");
let current = null; // selected playlist id
let botName = "";
let newDraft = false; // the preview is for a playlist that is not saved yet

// All text goes in through textContent, so names and messages are never parsed as HTML.
function el(tag, text, attrs = {}) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  Object.assign(node, attrs);
  return node;
}
const button = (label, onClick) =>
  el("button", label, { type: "button", onclick: () => run(onClick) });

async function newSession() {
  token = (await api("POST", "/api/session")).token;
  localStorage.setItem("pp_session", token);
  current = null;
}

async function api(method, path, body, retried = false) {
  if (!API) {
    throw new Error("Backend API URL is not configured in frontend/config.js.");
  }
  const headers = { "Content-Type": "application/json" };
  if (token) headers["X-Session-Token"] = token;
  const res = await fetch(API + path, {
    method, headers, body: body ? JSON.stringify(body) : undefined,
  });
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (res.ok) return data;
  if (data.error?.code === "invalid_session" && !retried) {
    await newSession();
    $("status").textContent = "The demo server was reset, so a new session was started.";
    return api(method, path, body, true);
  }
  throw Object.assign(new Error(data.error?.message || "Request failed."), data.error);
}

async function run(action) {
  try {
    $("status").textContent = "";
    await action();
  } catch (err) {
    $("status").textContent = err.message;
  }
}

// Retry an action after the user confirms a destructive change.
async function confirmed(action) {
  try {
    return await action(false);
  } catch (err) {
    if (err.code !== "confirmation_required") throw err;
    const titles = err.details?.protected_removals?.join(", ");
    if (!confirm(err.message + (titles ? `\nYour songs: ${titles}` : "") + "\nContinue?")) return null;
    return action(true);
  }
}

function say(who, text) {
  $("chat").append(el("p", `${who}: ${text}`));
  $("chat").scrollTop = $("chat").scrollHeight;
}

const duration = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
const songText = (s) => `${s.title} — ${s.artist} (${s.language}, ${duration(s.duration_sec)})`;

function showSteps(log) {
  $("steps").replaceChildren(
    ...log.map((e) => el("li", `${e.agent} → ${e.action}: ${e.result}`)));
}

function showDraft(draft) {
  const box = $("draft");
  newDraft = Boolean(draft) && draft.playlist_id === null;
  if (!draft) {
    box.replaceChildren("No pending changes.");
    return;
  }
  const d = draft.diff;
  const names = (list) => list.map((s) => s.title).join(", ") || "none";
  const list = el("ol");
  list.append(...draft.items.map((s) => {
    const li = el("li", songText(s));
    li.append(el("small", s.reason));
    return li;
  }));
  box.replaceChildren(
    el("strong", `${draft.kind === "undo" ? "Undo: " : ""}${draft.name}`),
    el("p", `Added: ${names(d.added)}`),
    el("p", `Removed: ${names(d.removed)}`),
    el("p", `Songs ${d.count[0]} → ${d.count[1]}, ${Math.round(d.seconds[1] / 60)} min` +
      (d.reordered ? ", reordered" : "") + (d.renamed ? `, renamed from ${d.renamed[0]}` : "")),
    ...(d.protected_removals.length
      ? [el("p", `Removes songs you added: ${names(d.protected_removals)}`, { className: "warn" })]
      : []),
    ...draft.notes.map((n) => el("p", n)),
    list,
    button("Approve", async () => {
      const saved = await confirmed((ok) =>
        api("POST", "/api/draft/approve", { confirm_destructive: ok }));
      if (!saved) return;
      current = saved.id;
      showDraft(null);
      await refresh();
    }),
    button("Discard", async () => {
      await api("DELETE", "/api/draft");
      showDraft(null);
    }),
  );
}

async function sendFeedback(kind, songId) {
  const result = await api("POST", "/api/feedback", { kind, song_id: songId, playlist_id: current });
  showDraft(result.draft);
  await showProfile(result.profile);
}

async function showPlaylist() {
  const box = $("playlist");
  if (!current) {
    box.replaceChildren();
    return;
  }
  const id = current;
  const p = await api("GET", `/api/playlists/${id}`);
  const versions = await api("GET", `/api/playlists/${id}/versions`);
  const list = el("ol");
  list.append(...p.items.map((s, index) => {
    const li = el("li", songText(s));
    li.append(el("small", `${s.reason} [added by ${s.added_by}]${s.verified ? "" : " [unverified data]"}`));
    const move = (position) => async () => {
      await api("PATCH", `/api/playlists/${id}/items/${s.item_id}`, { position });
      await refresh();
    };
    li.append(
      button("Like", () => sendFeedback("like", s.song_id)),
      button("Skip", () => sendFeedback("skip", s.song_id)),
      button("Wrong one", () => sendFeedback("wrong_song", s.song_id)),
      button("Never this artist", () => sendFeedback("block_artist", s.song_id)),
      ...(index ? [button("Up", move(index))] : []),
      button("Remove", async () => {
        await confirmed((ok) =>
          api("DELETE", `/api/playlists/${id}/items/${s.item_id}?confirm=${ok}`));
        await refresh();
      }),
    );
    return li;
  }));

  const find = el("input", undefined, { placeholder: "Add a song by title or artist" });
  const found = el("div");
  const history = el("ul");
  history.append(...versions.map((v) =>
    el("li", `v${v.version_no}: ${v.summary}${v.current ? " (current)" : ""}`)));

  box.replaceChildren(
    el("h3", `${p.name} (${p.items.length} songs, ${Math.round(p.total_seconds / 60)} min)`),
    button("Rename", async () => {
      const name = prompt("New name", p.name);
      if (name) await api("PATCH", `/api/playlists/${id}`, { name });
      await refresh();
    }),
    button("Undo", async () => {
      await confirmed((ok) => api("POST", `/api/playlists/${id}/undo`, { confirm_destructive: ok }));
      showDraft(null);
      await refresh();
    }),
    button("Delete playlist", async () => {
      if (!confirm("Delete this playlist?")) return;
      await api("DELETE", `/api/playlists/${id}?confirm=true`);
      current = null;
      await refresh();
    }),
    list,
    find,
    button("Search", async () => {
      const songs = await api("GET", `/api/songs?q=${encodeURIComponent(find.value)}`);
      found.replaceChildren(...songs.map((s) =>
        button(`+ ${s.title} — ${s.artist}`, async () => {
          await api("POST", `/api/playlists/${id}/items`, { song_id: s.id });
          await refresh();
        })));
      if (!songs.length) found.replaceChildren("Not in the catalog.");
    }),
    found,
    el("h4", "Version history"),
    history,
  );
}

async function showProfile(profile) {
  const p = profile || (await api("GET", "/api/profile"));
  const boxes = ["english", "spanish", "tamil"].map((lang) => {
    const label = el("label", lang);
    const check = el("input", undefined, {
      type: "checkbox", value: lang, checked: p.preferred_languages.includes(lang),
    });
    check.onchange = () => run(async () => {
      const chosen = [...$("profile").querySelectorAll("input:checked")].map((i) => i.value);
      await showProfile(await api("PUT", "/api/profile", { preferred_languages: chosen }));
    });
    label.prepend(check);
    return label;
  });
  const history = el("ul");
  history.append(...p.feedback.map((f) => {
    const li = el("li", `${f.kind}: ${f.kind === "block_artist" ? f.artist : f.title} `);
    li.append(button("Remove", async () =>
      showProfile(await api("DELETE", `/api/feedback/${f.id}`))));
    return li;
  }));
  $("profile").replaceChildren(
    el("p", "Preferred languages"), ...boxes, history,
    el("p", "How this changes later picks:"),
    ...(p.effects.length ? p.effects : ["Nothing yet."]).map((t) => el("small", t)),
    button("Reset profile", async () => {
      if (confirm("Clear all feedback?")) {
        await showProfile(await api("DELETE", "/api/profile?confirm=true"));
      }
    }),
  );
}

async function refresh() {
  const playlists = await api("GET", "/api/playlists");
  if (!playlists.some((p) => p.id === current)) current = null;
  $("playlists").replaceChildren(...playlists.map((p) => {
    const li = el("li");
    li.append(button(`${p.id === current ? "▶ " : ""}${p.name} (${p.song_count})`, async () => {
      current = p.id;
      newDraft = false;
      await refresh();
    }));
    return li;
  }), el("li"));
  $("playlists").lastChild.append(button("Start a new one in chat", async () => {
    current = null;
    await refresh();
  }));
  await showPlaylist();
  await showProfile();
}

$("chat-form").onsubmit = (event) => {
  event.preventDefault();
  const message = $("message").value.trim();
  if (!message) return;
  run(async () => {
    say("You", message);
    $("message").value = "";
    $("status").textContent = `${botName} is working…`;
    const result = await api("POST", "/api/chat", {
      message, playlist_id: newDraft ? null : current,
    });
    $("status").textContent = "";
    say(botName, result.reply);
    showSteps(result.log);
    showDraft(result.draft);
    if (result.playlist_id) current = result.playlist_id;
    await refresh();
  });
};

$("new-form").onsubmit = (event) => {
  event.preventDefault();
  run(async () => {
    current = (await api("POST", "/api/playlists", { name: $("new-name").value })).id;
    $("new-name").value = "";
    await refresh();
  });
};

run(async () => {
  const config = await api("GET", "/api/config");
  botName = config.bot_name;
  $("bot-title").textContent = `Chat with ${botName}`;
  $("message").maxLength = config.max_message_chars;
  $("notices").textContent = config.notices.join(" ");
  say(botName, config.greeting);
  if (!token) await newSession();
  showDraft((await api("GET", "/api/draft")).draft);
  await refresh();
  $("status").textContent = config.ai_available ? "" : "AI keys are not configured on the server.";
});
