const DEFAULT_FRONTEND = "http://127.0.0.1:5173";

async function getFrontendUrl() {
  const stored = await chrome.storage.sync.get({ frontendUrl: DEFAULT_FRONTEND });
  return (stored.frontendUrl || DEFAULT_FRONTEND).replace(/\/+$/, "");
}

function buildAnalysisUrl(frontendUrl, pageUrl) {
  return `${frontendUrl}/?url=${encodeURIComponent(pageUrl)}&autostart=1`;
}

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.removeAll(() => {
    chrome.contextMenus.create({
      id: "clauseclear-analyze",
      title: "Analyze this page with ClauseClear",
      contexts: ["page", "link"],
    });
  });
});

chrome.contextMenus.onClicked.addListener(async (info) => {
  if (info.menuItemId !== "clauseclear-analyze") return;
  const targetUrl = info.linkUrl || info.pageUrl;
  if (!targetUrl) return;
  const frontendUrl = await getFrontendUrl();
  await chrome.tabs.create({ url: buildAnalysisUrl(frontendUrl, targetUrl) });
});
