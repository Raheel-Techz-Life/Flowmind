// Activity Tracker - Background Service Worker
// Handles extension-level events and tab tracking

// Import HITL handler for cognitive overload notifications
import './hitl.js';

const API_URL = 'http://127.0.0.1:8000/track'; // Backend API endpoint

let activityData = {};
let lastActiveTabId = null;

// Listen for activity updates from content scripts
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.type === 'ACTIVITY_UPDATE') {
    const tabId = sender.tab.id;
    
    if (!activityData[tabId]) {
      activityData[tabId] = {};
    }
    
    activityData[tabId] = {
      ...request.data,
      tabTitle: sender.tab.title,
      tabUrl: sender.tab.url,
      lastUpdate: new Date().toISOString()
    };

    // Log to background console
    console.log(`[Activity Tracker] Tab ${tabId} updated:`, activityData[tabId]);
    
    // Track the active tab
    lastActiveTabId = tabId;
    
    // Send ONLY the currently active tab's data to backend
    // This prevents duplicate/aggregated data from multiple tabs
    if (request.data.isTabActive) {
      sendToBackend({
        keystrokes: request.data.keystrokesPerSecond || 0,
        scroll_speed: parseFloat(request.data.scrollSpeed) || 0.0,
        mouse_idle_time: request.data.mouseIdleTime || 0,
        tab_switches: request.data.tabSwitches || 0,
        tab_active: request.data.isTabActive || true,
        timestamp: request.data.timestamp
      });
    }
    
    sendResponse({ status: 'received' });
  }
});

// Function to send data to FastAPI backend
function sendToBackend(data) {
  fetch(API_URL, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data)
  })
  .then(response => {
    if (response.ok) {
      return response.json();
    }
    throw new Error(`Backend error: ${response.status}`);
  })
  .then(result => {
    console.log(`%c✅ Data sent to backend (ID: ${result.id})`, 'color: #4CAF50; font-weight: bold;');
  })
  .catch(error => {
    console.warn(`%c⚠️ Could not reach backend:`, 'color: #FF9800;', error.message);
  });
}

// Track tab changes
chrome.tabs.onActivated.addListener((activeInfo) => {
  console.log(`%c[Activity Tracker] Tab switched to: ${activeInfo.tabId}`, 'color: #4CAF50; font-weight: bold;');
});

chrome.tabs.onRemoved.addListener((tabId) => {
  if (activityData[tabId]) {
    delete activityData[tabId];
  }
});

// Expose activity data through extension API
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.type === 'GET_ALL_ACTIVITY') {
    sendResponse({ activityData });
  }
});

console.log('%c[Activity Tracker] Background Service Worker initialized', 'color: #4CAF50; font-weight: bold;');
console.log(`%c📡 Backend URL: ${API_URL}`, 'color: #2196F3;');
