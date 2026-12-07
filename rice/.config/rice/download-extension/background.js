/* Rice downloads bridge — relays browser download progress to the Waybar bar.
 *
 * The extension talks to the `com.rice.downloads` native messaging host, which
 * writes snapshots under ~/.cache/rice/downloads/.  The host reads them back
 * into the bar; this file only watches the browser's downloads API.
 *
 * Runs as a Chrome MV3 service worker and as a Firefox MV3 event page, so it
 * avoids any API that only exists in one of the two namespaces.
 */
"use strict";

const api = globalThis.browser ?? globalThis.chrome;
const promiseStyle = typeof globalThis.browser !== "undefined";
const HOST_NAME = "com.rice.downloads";
const BROWSER = api.runtime.getURL("").startsWith("moz-extension://")
  ? "firefox"
  : "chrome";
const HEARTBEAT_MS = 1000;
const SEND_DELAY_MS = 250;
const IDLE_DISCONNECT_MS = 1500;

const tracked = new Map();
let port = null;
let reconnectTimer = null;
let reconnectDelay = 1000;
let sendTimer = null;
let heartbeatTimer = null;
let syncTimer = null;
let idleTimer = null;
let syncing = false;
let profileId = "";

const profilePromise = (async () => {
  try {
    const stored = await call("storage.local.get", "profileId");
    if (stored && typeof stored.profileId === "string") {
      return stored.profileId;
    }
    const created = crypto.randomUUID();
    await call("storage.local.set", { profileId: created });
    return created;
  } catch (error) {
    return "";
  }
})();
profilePromise.then((value) => {
  profileId = value;
  scheduleSend();
});

function resolveMethod(path) {
  const parts = path.split(".");
  const name = parts.pop();
  const parent = parts.reduce((object, key) => object[key], api);
  return { parent, fn: parent[name] };
}

function call(path, ...args) {
  const { parent, fn } = resolveMethod(path);
  if (promiseStyle) return fn.apply(parent, args);
  return new Promise((resolve, reject) => {
    fn.apply(parent, [
      ...args,
      (value) => {
        const error = api.runtime.lastError;
        if (error) reject(new Error(error.message));
        else resolve(value);
      },
    ]);
  });
}

function trackedItem(item) {
  if (!item || item.id === undefined || item.id === null) return null;
  const id = String(item.id);
  if (item.state === "complete") return null;
  const previous = tracked.get(id) || {};
  return {
    id,
    filename: item.filename || previous.filename || "",
    url: item.url || item.finalUrl || previous.url || "",
    state: item.state || previous.state || "in_progress",
    received: Number.isFinite(item.bytesReceived)
      ? item.bytesReceived
      : previous.received || 0,
    total: Number.isFinite(item.totalBytes)
      ? item.totalBytes
      : previous.total || 0,
    paused:
      typeof item.paused === "boolean"
        ? item.paused
        : Boolean(previous.paused),
    started: item.startTime || previous.started || null,
  };
}

function remember(item) {
  const next = trackedItem(item);
  if (!next) {
    if (item && item.id !== undefined && item.id !== null) {
      tracked.delete(String(item.id));
    }
    return;
  }
  tracked.set(next.id, next);
}

function applyChange(delta) {
  if (!delta || delta.id === undefined || delta.id === null) return;
  const id = String(delta.id);
  const previous = tracked.get(id);
  const item =
    previous ||
    {
      id,
      filename: "",
      url: "",
      state: "in_progress",
      received: 0,
      total: 0,
      paused: false,
      started: null,
    };
  const take = (source, target) => {
    if (delta[source] && typeof delta[source].current !== "undefined") {
      item[target] = delta[source].current;
    }
  };
  take("state", "state");
  take("bytesReceived", "received");
  take("totalBytes", "total");
  take("paused", "paused");
  take("filename", "filename");
  take("url", "url");
  take("finalUrl", "url");
  if (item.state === "complete") tracked.delete(id);
  else tracked.set(id, item);
}

function snapshot() {
  return [...tracked.values()]
    .filter((item) => item.state !== "complete")
    .map((item) => ({
      id: item.id,
      filename: item.filename || "",
      url: item.url || "",
      state: item.state || "in_progress",
      received: Number.isFinite(item.received) ? item.received : 0,
      total:
        Number.isFinite(item.total) && item.total > 0 ? item.total : null,
      paused: Boolean(item.paused),
      started: item.started || null,
    }));
}

function sendSnapshot() {
  if (!tracked.size) {
    if (port) {
      try {
        port.postMessage({
          type: "snapshot",
          browser: BROWSER,
          profile: profileId,
          downloads: [],
        });
      } catch (error) {
        port = null;
      }
    }
    stopHeartbeat();
    scheduleIdleDisconnect();
    return;
  }

  const connection = port || connect();
  if (!connection) return;
  try {
    connection.postMessage({
      type: "snapshot",
      browser: BROWSER,
      profile: profileId,
      downloads: snapshot(),
    });
  } catch (error) {
    port = null;
    stopHeartbeat();
    scheduleReconnect();
    return;
  }
  startHeartbeat();
}

function scheduleSend() {
  if (sendTimer) return;
  sendTimer = setTimeout(() => {
    sendTimer = null;
    sendSnapshot();
  }, SEND_DELAY_MS);
}

function startHeartbeat() {
  if (heartbeatTimer) return;
  // onChanged never reports bytesReceived, so progress has to be polled.
  heartbeatTimer = setInterval(syncFromBrowser, HEARTBEAT_MS);
}

function stopHeartbeat() {
  if (!heartbeatTimer) return;
  clearInterval(heartbeatTimer);
  heartbeatTimer = null;
}

function scheduleIdleDisconnect() {
  if (idleTimer) return;
  idleTimer = setTimeout(() => {
    idleTimer = null;
    if (tracked.size || !port) return;
    const connection = port;
    port = null;
    try {
      connection.disconnect();
    } catch (error) {
      /* the port is already gone */
    }
  }, IDLE_DISCONNECT_MS);
}

function connect() {
  if (port) return port;
  if (idleTimer) {
    clearTimeout(idleTimer);
    idleTimer = null;
  }
  try {
    port = api.runtime.connectNative(HOST_NAME);
  } catch (error) {
    port = null;
    scheduleReconnect();
    return null;
  }
  port.onMessage.addListener(() => {
    /* The host only acknowledges; snapshots are one-way. */
  });
  port.onDisconnect.addListener(() => {
    void api.runtime.lastError;
    port = null;
    stopHeartbeat();
    scheduleReconnect();
  });
  reconnectDelay = 1000;
  return port;
}

function scheduleReconnect() {
  if (reconnectTimer) return;
  const delay = reconnectDelay;
  reconnectDelay = Math.min(reconnectDelay * 2, 30000);
  reconnectTimer = setTimeout(() => {
    reconnectTimer = null;
    if (tracked.size) connect();
  }, delay);
}

async function syncFromBrowser() {
  if (syncing) return;
  syncing = true;
  try {
    const items = await call("downloads.search", { state: "in_progress" });
    const seen = new Set();
    for (const item of items || []) {
      remember(item);
      seen.add(String(item.id));
    }
    for (const id of [...tracked.keys()]) {
      if (!seen.has(id)) tracked.delete(id);
    }
    scheduleSend();
  } catch (error) {
    /* Downloads permission or search can fail on a locked-down profile. */
    scheduleSend();
  } finally {
    syncing = false;
  }
}

function scheduleSync() {
  if (syncTimer) return;
  syncTimer = setTimeout(() => {
    syncTimer = null;
    syncFromBrowser();
  }, 500);
}

api.downloads.onCreated.addListener((item) => {
  remember(item);
  scheduleSend();
});

api.downloads.onChanged.addListener((delta) => {
  const known =
    delta && delta.id !== undefined && tracked.has(String(delta.id));
  applyChange(delta);
  if (!known && !(delta && delta.state && delta.state.current === "complete")) {
    scheduleSync();
  }
  scheduleSend();
});

api.downloads.onErased.addListener((id) => {
  tracked.delete(String(id));
  scheduleSend();
});

if (api.runtime.onStartup) api.runtime.onStartup.addListener(syncFromBrowser);
if (api.runtime.onInstalled) {
  api.runtime.onInstalled.addListener(syncFromBrowser);
}

syncFromBrowser();
