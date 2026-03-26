// Activity Tracker - Popup Script
// Handles popup UI interactions and displays activity stats

let lastActivityData = {};

// Update popup periodically with latest data
setInterval(updatePopupStats, 1000);

// Button event listeners
document.getElementById('consoleBtn').addEventListener('click', openConsole);
document.getElementById('resetBtn').addEventListener('click', resetStats);

function updatePopupStats() {
  chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
    if (tabs.length === 0) return;

    chrome.tabs.sendMessage(tabs[0].id, { type: 'GET_STATS' }, (response) => {
      if (chrome.runtime.lastError) {
        // Content script not available on this page
        document.getElementById('keystroke').textContent = 'N/A';
        document.getElementById('scroll').textContent = 'N/A';
        document.getElementById('idle').textContent = 'N/A';
        document.getElementById('tabswitches').textContent = 'N/A';
        return;
      }

      if (response && response.data) {
        lastActivityData = response.data;
        document.getElementById('keystroke').textContent = response.data.keystrokes || '0';
        document.getElementById('scroll').textContent = (parseFloat(response.data.scroll) || 0).toFixed(1) + '';
        document.getElementById('idle').textContent = (response.data.idle || 0) + '';
        document.getElementById('tabswitches').textContent = response.data.tabSwitches || '0';
      }
    });
  });
}

function openConsole() {
  chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
    if (tabs.length === 0) return;
    
    // Open DevTools for the active tab
    chrome.tabs.query({}, (allTabs) => {
      let found = false;
      for (let tab of allTabs) {
        if (tab.url.startsWith('devtools://')) {
          found = true;
          break;
        }
      }

      if (!found) {
        chrome.tabs.executeScript(tabs[0].id, {
          code: 'if (!window.devtoolsOpened) { window.devtoolsOpened = true; console.log("%c[Activity Tracker] Open DevTools with F12 to see logs", "color: #4CAF50; font-weight: bold;"); }'
        });
      }
    });
  });

  alert('📋 Press F12 or Right-click → Inspect → Console to view logs');
}

function resetStats() {
  chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
    if (tabs.length === 0) return;

    chrome.tabs.sendMessage(tabs[0].id, { type: 'RESET_STATS' }, () => {
      document.getElementById('keystroke').textContent = '0';
      document.getElementById('scroll').textContent = '0';
      document.getElementById('idle').textContent = '0';
      document.getElementById('tabswitches').textContent = '0';
    });
  });
}

// Initial update
updatePopupStats();
