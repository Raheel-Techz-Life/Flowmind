// HITL (Human-In-The-Loop) Handler - FIXED VERSION
// Polls backend every 3 seconds for PENDING state, shows notification once

let notificationShown = false;
let lastNotificationId = null;



// Handle button clicks on ALL flowmind notifications
chrome.notifications.onButtonClicked.addListener((notificationId, buttonIndex) => {
  if (!notificationId.startsWith('flowmind')) return;

  const responseType = buttonIndex === 0 ? 'HITL_APPROVED' : 'HITL_DISMISSED';
  console.log(`[HITL] Button ${buttonIndex} clicked → ${responseType}`);

  chrome.notifications.clear(notificationId);
  notificationShown = false;
  lastNotificationId = null;

  sendHITLResponse(responseType);
});

// Handle notification closed by user (X button)
chrome.notifications.onClosed.addListener((notificationId, byUser) => {
  if (!notificationId.startsWith('flowmind')) return;
  if (byUser) {
    console.log('[HITL] Notification closed by user → DISMISSED');
    notificationShown = false;
    lastNotificationId = null;
    sendHITLResponse('HITL_DISMISSED');
  }
});

function showNotification() {
  if (notificationShown) return;

  const notificationId = 'flowmind_' + Date.now();
  lastNotificationId = notificationId;

  chrome.notifications.create(notificationId, {
    type: 'basic',
    iconUrl: 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg==',
    title: '🧠 FlowMind: Cognitive Overload',
    message: 'High load detected. Allow agents to triage your emails and Slack?',
    buttons: [{ title: '✓ Allow' }, { title: '✕ Dismiss' }],
    priority: 2,
    requireInteraction: true
  }, (id) => {
    if (chrome.runtime.lastError) {
      console.error('[HITL] Notification failed:', chrome.runtime.lastError.message);
      notificationShown = false;
    } else {
      notificationShown = true;
      console.log('[HITL] Notification shown:', id);
    }
  });
}

function sendHITLResponse(responseType) {
  const payload = {
    type: responseType,
    timestamp: new Date().toISOString(),
    userResponse: responseType === 'HITL_APPROVED' ? 'approved' : 'dismissed'
  };

  console.log('[HITL] Sending to backend:', responseType);

  fetch('http://127.0.0.1:8001/hitl-response', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  })
  .then(r => {
    console.log(`[HITL] Backend responded: ${r.status}`);
    return r.json();
  })
  .then(data => console.log('[HITL] Backend response:', data))
  .catch(err => console.warn('[HITL] Send failed:', err.message));
}

async function pollHITLStatus() {
  try {
    const response = await fetch('http://127.0.0.1:8001/get-hitl-status');
    if (!response.ok) return;

    const data = await response.json();
    const state = data.state;

    if (state === 'PENDING' && !notificationShown) {
      console.log('[HITL] State PENDING → checking DND before notification');
      checkDNDAndNotify();
    } else if (state !== 'PENDING' && notificationShown) {
      // State resolved — clear any lingering notification
      if (lastNotificationId) {
        chrome.notifications.clear(lastNotificationId);
      }
      notificationShown = false;
      lastNotificationId = null;
    }
  } catch (err) {
    // Backend offline — silent fail
  }
}

async function checkDNDAndNotify() {
  try {
    const r = await fetch('http://127.0.0.1:8001/dnd');
    if (r.ok) {
      const dnd = await r.json();
      if (dnd.enabled) {
        console.log('[HITL] DND mode active — suppressing notification until', dnd.until || 'manually disabled');
        return;
      }
    }
  } catch (err) {
    // Backend DND check failed — show notification anyway (fail-open)
    console.warn('[HITL] DND check failed, proceeding with notification:', err.message);
  }
  showNotification();
}

// Poll every 3 seconds for responsive HITL
setInterval(pollHITLStatus, 3000);

console.log('[HITL] Handler initialized — polling every 3s');