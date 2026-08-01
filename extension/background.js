// Activity Tracker - Background Service Worker
// Handles extension-level events and tab tracking

// Import HITL handler for cognitive overload notifications
import './hitl.js';

const API_URL = 'http://127.0.0.1:8001/track'; // Backend API endpoint (port 8001)

let activityData = {};
let lastActiveTabId = null;
let sendQueue = [];
const MAX_QUEUE = 200;
let tabSwitchCount = 0;
let tabSwitchTimestamps = [];

// Try to flush queued payloads every 5 seconds when online
setInterval(() => {
  if (!navigator.onLine || sendQueue.length === 0) return;
  const batch = sendQueue.splice(0, 5);
  batch.forEach(item => {
    fetch(API_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(item)
    }).catch(err => {
      console.warn('%c⚠️ Retry failed, re-queueing payload', 'color: #FF9800;', err.message);
      sendQueue.unshift(item);
    });
  });
}, 5000);

// Listen for activity updates from content scripts
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.type === 'ACTIVITY_UPDATE') {
    const tabId = sender.tab.id;

    // Skip dashboard tab
    if (sender.tab.url && (
      sender.tab.url.includes('127.0.0.1:8001') ||
      sender.tab.url.includes('localhost:8001')
    )) {
      sendResponse({ status: 'skipped' });
      return true;
    }

    // Only track the tab you're actively using
    if (!request.data.isTabActive) {
      sendResponse({ status: 'skipped_inactive' });
      return true;
    }

    if (!activityData[tabId]) {
      activityData[tabId] = {};
    }

    activityData[tabId] = {
      ...request.data,
      tabTitle: sender.tab.title,
      tabUrl: sender.tab.url,
      lastUpdate: new Date().toISOString()
    };

    console.log(`[FlowMind] Tab ${tabId} updated:`, activityData[tabId]);
    lastActiveTabId = tabId;

    // ── Build payload with original 5 + all 12 new signals ──────
    const d = request.data;
    const payload = {
      // Original 5
      keystrokes:      d.keystrokesPerSecond || 0,
      scroll_speed:    parseFloat(d.scrollSpeed) || 0.0,
      mouse_idle_time: d.mouseIdleTime || 0,
      tab_switches:    tabSwitchCount,
      tab_active:      d.isTabActive || false,
      // New 12 — camelCase → snake_case
      tab_switch_rate:    tabSwitchTimestamps.filter(t => t > Date.now() - 60000).length,
      scroll_entropy:     d.scrollEntropy    ?? 0.0,
      idle_ratio:         d.idleRatio        ?? 0.0,
      dwell_time_mean:    d.dwellTimeMean    ?? 0.0,
      dwell_variance:     d.dwellVariance    ?? 0.0,
      back_nav_rate:      d.backNavRate      ?? 0.0,
      click_burst_count:  d.clickBurstCount  ?? 0,
      copy_paste_rate:    d.copyPasteRate    ?? 0.0,
      domain_type:        d.domainType       ?? 'general',
      hour_of_day:        d.hourOfDay        ?? 0,
      session_length_min: d.sessionLengthMin ?? 0.0,
      domain_diversity:   d.domainDiversity  ?? 0,
      // Metadata
      timestamp:   d.timestamp,
      profile:     d.profile     || 'default',
      app_context: d.appContext  || 'general',
    };

    // Event mode — always present (spec requirement, defaults to 'normal'/null)
    payload.session_type   = d.sessionType   || 'normal';
    payload.participant_id = d.participantId || null;

    sendToBackend(payload);
    tabSwitchCount = 0;
    sendResponse({ status: 'received' });
  }
  else if (request.type === 'GET_ALL_ACTIVITY') {
    sendResponse({ activityData });
  }
});

// Function to send data to FastAPI backend
function sendToBackend(data) {
  fetch(API_URL, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  })
  .then(response => {
    if (!response.ok) throw new Error(`Backend error: ${response.status}`);
    return response.json().catch(() => ({ status: 'ok' }));
  })
  .then(() => {
    console.log('%c✅ Data sent to backend', 'color: #4CAF50; font-weight: bold;');
  })
  .catch(error => {
    try {
      console.warn(`%c⚠️ Send failed, queuing payload (queue size before): ${sendQueue.length}`, 'color: #FF9800;', error.message);
      if (sendQueue.length < MAX_QUEUE) {
        sendQueue.push(data);
      } else {
        console.error('%c❌ Send queue full, dropping payload', 'color: #FF3333;');
      }
    } catch (e) {
      console.error('Failed to queue payload:', e);
    }
  });
}

// Track tab changes
chrome.tabs.onActivated.addListener((activeInfo) => {
  console.log(`%c[FlowMind] Tab switched to: ${activeInfo.tabId}`, 'color: #4CAF50; font-weight: bold;');
  tabSwitchCount++;
  tabSwitchTimestamps.push(Date.now());
  tabSwitchTimestamps = tabSwitchTimestamps.filter(t => t > Date.now() - 60000);
});

chrome.tabs.onRemoved.addListener((tabId) => {
  if (activityData[tabId]) {
    delete activityData[tabId];
  }
});

console.log('%c[FlowMind] Background Service Worker initialized', 'color: #4CAF50; font-weight: bold;');
console.log(`%c📡 Backend URL: ${API_URL}`, 'color: #2196F3;');
