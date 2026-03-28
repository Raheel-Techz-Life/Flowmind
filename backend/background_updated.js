// Activity Tracker - Background Service Worker (Updated with Backend Integration)
// Handles extension-level events and sends data to FastAPI backend

const API_URL = 'http://localhost:8000/track'; // Update this to your backend URL

let activityData = {};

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

    // Send data to FastAPI backend
    sendToBackend(request.data);

    // Log to background console
    console.log(`[Activity Tracker] Tab ${tabId} updated:`, activityData[tabId]);
    
    sendResponse({ status: 'received' });
  }
});

// Function to send data to FastAPI backend
async function sendToBackend(data) {
  try {
    const payload = {
      keystrokes: data.keystrokesPerSecond || 0,
      scroll_speed: parseFloat(data.scrollSpeed) || 0.0,
      mouse_idle_time: data.mouseIdleTime || 0,
      tab_switches: data.tabSwitches || 0,
      tab_active: data.isTabActive || true,
      timestamp: data.timestamp
    };

    const response = await fetch(API_URL, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(payload)
    });

    if (response.ok) {
      const result = await response.json();
      console.log(`%c✅ Data sent to backend (ID: ${result.id})`, 'color: #4CAF50; font-weight: bold;');
    } else {
      console.warn(`❌ Backend returned status ${response.status}`);
    }
  } catch (error) {
    console.warn(`⚠️ Could not reach backend: ${error.message}`);
    console.log('📝 Make sure FastAPI server is running at', API_URL);
  }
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
