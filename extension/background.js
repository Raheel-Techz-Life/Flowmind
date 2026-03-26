// Activity Tracker - Background Service Worker
// Handles extension-level events and tab tracking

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

    // Log to background console
    console.log(`[Activity Tracker] Tab ${tabId} updated:`, activityData[tabId]);
    
    sendResponse({ status: 'received' });
  }
});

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
