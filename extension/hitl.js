// HITL (Human-In-The-Loop) Handler
// Handles cognitive overload notifications and user approval workflow

// Use a simple variable in the service worker scope
let notificationShown = false;

// Listen for OVERLOAD_DETECTED messages from the orchestrator
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.type === 'OVERLOAD_DETECTED') {
    console.log('[HITL] Cognitive overload detected, showing notification...');
    showOverloadNotification();
    sendResponse({ status: 'notification_queued' });
  }
});

/**
 * Show a Chrome notification with Allow/Dismiss buttons
 */
function showOverloadNotification() {
  const notificationId = 'flowmind_overload_' + Date.now();
  
  chrome.notifications.create(notificationId, {
    type: 'list',
    iconUrl: 'data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128"><circle cx="64" cy="64" r="60" fill="%23FF6B6B"/><text x="64" y="80" font-size="48" font-weight="bold" text-anchor="middle" fill="white">⚠</text></svg>',
    title: 'FlowMind - Cognitive Overload Detected',
    message: 'Your activity indicates cognitive overload. Allow agents to triage your emails and Slack?',
    items: [
      { title: 'Status', message: 'Your assistance is requested.' }
    ],
    buttons: [
      { title: 'Allow' },
      { title: 'Dismiss' }
    ],
    requireInteraction: true,
    priority: 2
  }, (id) => {
    if (chrome.runtime.lastError) {
      console.error('[HITL] Failed to create notification:', chrome.runtime.lastError);
    } else {
      console.log('[HITL] Notification created with ID:', id);
      // Store notification ID for tracking
      chrome.storage.local.set({ lastNotificationId: notificationId });
    }
  });
}

/**
 * Handle notification button clicks
 */
chrome.notifications.onButtonClicked.addListener((notificationId, buttonIndex) => {
  // Only handle original overload notifications
  if (notificationId.startsWith('flowmind_overload_')) {
    console.log('[HITL] Button clicked - Notification:', notificationId, 'Button:', buttonIndex);
    
    let messageType = '';
    if (buttonIndex === 0) {
      // Allow button
      messageType = 'HITL_APPROVED';
      console.log('[HITL] User approved intervention - sending HITL_APPROVED');
    } else if (buttonIndex === 1) {
      // Dismiss button
      messageType = 'HITL_DISMISSED';
      console.log('[HITL] User dismissed intervention - sending HITL_DISMISSED');
    }
    
    if (messageType) {
      // Send response back to the orchestrator/backend
      sendHITLResponse(messageType);
    }
    
    // Close notification
    chrome.notifications.clear(notificationId);
  }
});

/**
 * Handle notification closed
 */
chrome.notifications.onClosed.addListener((notificationId, byUser) => {
  if (byUser) {
    console.log('[HITL] Notification dismissed by user:', notificationId);
    sendHITLResponse('HITL_DISMISSED');
  }
});


/**
 * Send HITL response back to the backend
 * @param {string} responseType - HITL_APPROVED or HITL_DISMISSED
 */
function sendHITLResponse(responseType) {
  const backendUrl = 'http://127.0.0.1:8001/hitl-response';
  const payload = {
    type: responseType,
    timestamp: new Date().toISOString(),
    userResponse: responseType === 'HITL_APPROVED' ? 'approved' : 'dismissed'
  };
  
  fetch(backendUrl, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload)
  })
  .then(response => {
    if (response.ok) {
      console.log(`[HITL] ${responseType} sent to backend successfully`);
      return response.json();
    }
    throw new Error(`Backend error: ${response.status}`);
  })
  .then(result => {
    console.log(`[HITL] Backend response:`, result);
  })
  .catch(error => {
    console.warn(`[HITL] Failed to send response to backend:`, error.message);
  });
}

/**
 * Poll the backend every 2 seconds to check for HITL requests
 */
async function checkHitlStatus() {
  try {
    const response = await fetch('http://127.0.0.1:8001/get-hitl-status');
    const data = await response.json();

    // Check if backend state is PENDING
    if (data.state === "PENDING" && !notificationShown) {
      showHitlNotification();
      notificationShown = true;
    } else if (data.state !== "PENDING") {
      notificationShown = false;
    }
  } catch (err) {
    // This error will trigger if the backend is down
    console.error("[HITL] Poll Error:", err.message);
  }
}

/**
 * Show a proactive HITL notification (called by polling)
 */
function showHitlNotification() {
  chrome.notifications.create('flowmind-hitl', {
    type: 'basic',
    // Using a clear data URI placeholder so it doesn't try to "download" anything
    iconUrl: 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg==',
    title: '🧠 FlowMind: Overload Detected',
    message: 'High cognitive load detected. Allow agents to triage your inbox?',
    buttons: [{ title: 'Allow' }, { title: 'Dismiss' }],
    priority: 2,
    requireInteraction: true
  });
}

// Reset on load — clear any stale PENDING state
fetch('http://127.0.0.1:8001/hitl-response', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ type: 'HITL_DISMISSED', timestamp: new Date().toISOString(), userResponse: 'reset' })
}).catch(() => {});

// Start polling for HITL status from backend
setInterval(checkHitlStatus, 10000);

console.log('[HITL] Human-In-The-Loop handler initialized (polling enabled)');
