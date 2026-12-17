const DEFAULT_FRONTEND = "http://127.0.0.1:5173";

let frontendUrl = DEFAULT_FRONTEND;
let activeTab = null;

function $(id) {
  return document.getElementById(id);
}

function isAnalyzable(url) {
  return /^https?:\/\//i.test(url || "");
}

function analysisUrl(targetUrl) {
  return `${frontendUrl}/?url=${encodeURIComponent(targetUrl)}&autostart=1`;
}

function openAnalysis(targetUrl) {
  if (!isAnalyzable(targetUrl)) return;
  chrome.tabs.create({ url: analysisUrl(targetUrl) });
  window.close();
}

/**
 * Runs inside the active page. Must be self-contained: Chrome serializes this
 * function and injects it, so it cannot reference popup scope.
 */
function collectLegalLinks() {
  const legalPattern =
    /(terms|conditions|privacy|legal|tos\b|eula|data[-_ ]?processing|cookie[-_ ]?policy|gdpr|ccpa)/i;
  const socialPattern =
    /(twitter\.com|facebook\.com|x\.com|linkedin\.com|pinterest\.com|reddit\.com|t\.me)/i;
  const seen = new Set();
  const results = [];

  for (const anchor of document.querySelectorAll("a[href]")) {
    const href = anchor.href;
    if (!/^https?:\/\//i.test(href)) continue;
    if (socialPattern.test(href)) continue;
    const text = (anchor.textContent || "").replace(/\s+/g, " ").trim();
    if (!legalPattern.test(`${text} ${href}`)) continue;
    const cleanUrl = href.split("#")[0];
    if (seen.has(cleanUrl)) continue;
    seen.add(cleanUrl);
    results.push({ url: cleanUrl, text: text || cleanUrl });
    if (results.length >= 8) break;
  }
  return results;
}

function renderLinks(links) {
  const list = $("links-list");
  list.textContent = "";
  $("links-count").textContent = links.length ? String(links.length) : "";

  if (links.length === 0) {
    const empty = document.createElement("p");
    empty.className = "muted";
    empty.textContent =
      "No terms or privacy links found on this page. You can still analyze the page itself.";
    list.appendChild(empty);
    return;
  }

  for (const link of links) {
    let host = "";
    try {
      host = new URL(link.url).hostname.replace(/^www\./, "");
    } catch {
      host = link.url;
    }
    const button = document.createElement("button");
    button.type = "button";
    button.className = "link-item";
    button.title = link.url;

    const title = document.createElement("span");
    title.className = "link-title";
    title.textContent = link.text;
    const hostLine = document.createElement("span");
    hostLine.className = "link-host";
    hostLine.textContent = host;

    button.appendChild(title);
    button.appendChild(hostLine);
    button.addEventListener("click", () => openAnalysis(link.url));
    list.appendChild(button);
  }
}

async function saveSettings() {
  const input = $("frontend-url");
  const hint = $("settings-hint");
  let value = input.value.trim().replace(/\/+$/, "");
  if (!/^https?:\/\//i.test(value)) {
    hint.textContent = "Enter a full URL starting with http:// or https://";
    return;
  }
  try {
    new URL(value);
  } catch {
    hint.textContent = "That does not look like a valid URL.";
    return;
  }
  frontendUrl = value;
  await chrome.storage.sync.set({ frontendUrl });
  input.value = value;
  hint.textContent = "Saved. New analyses will open at this address.";
}

async function init() {
  const stored = await chrome.storage.sync.get({ frontendUrl: DEFAULT_FRONTEND });
  frontendUrl = (stored.frontendUrl || DEFAULT_FRONTEND).replace(/\/+$/, "");
  $("frontend-url").value = frontendUrl;
  $("save-settings").addEventListener("click", saveSettings);

  const tabs = await chrome.tabs.query({ active: true, currentWindow: true });
  activeTab = tabs[0] || null;
  const title = $("page-title");
  const urlLine = $("page-url");
  const analyzeButton = $("analyze-page");
  const hint = $("page-hint");

  if (!activeTab) {
    title.textContent = "No active tab";
    return;
  }

  title.textContent = activeTab.title || "Untitled page";
  urlLine.textContent = activeTab.url || "";
  analyzeButton.addEventListener("click", () => openAnalysis(activeTab.url));

  if (!isAnalyzable(activeTab.url)) {
    analyzeButton.disabled = true;
    hint.hidden = false;
    hint.textContent = "ClauseClear can analyze regular web pages (http or https).";
    renderLinks([]);
    return;
  }

  analyzeButton.disabled = false;
  try {
    const injection = await chrome.scripting.executeScript({
      target: { tabId: activeTab.id },
      func: collectLegalLinks,
    });
    renderLinks((injection && injection[0] && injection[0].result) || []);
  } catch {
    const list = $("links-list");
    list.textContent = "";
    const message = document.createElement("p");
    message.className = "muted";
    message.textContent =
      "This browser blocked link scanning on this page. You can still analyze the page itself.";
    list.appendChild(message);
  }
}

document.addEventListener("DOMContentLoaded", init);
