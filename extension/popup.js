// Activity Tracker - Popup Script
// Manages profile, Event Mode, DND, consent UI, and live stats display

const API = 'http://127.0.0.1:8001';

// ── Initialization ──────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  loadAllSettings();
  updatePopupStats();
});

// Wire button listeners
document.getElementById('consoleBtn').addEventListener('click', openConsole);
document.getElementById('resetBtn').addEventListener('click', resetStats);
document.getElementById('eventModeToggle').addEventListener('click', toggleEventMode);
document.getElementById('dndToggle').addEventListener('click', toggleDNDPanel);
document.getElementById('dndApplyBtn').addEventListener('click', applyDND);
document.getElementById('profileSelect').addEventListener('change', saveProfile);
document.getElementById('consentBtn').addEventListener('click', showConsentUI);

// Poll live stats every second
setInterval(updatePopupStats, 1000);

// ── Load all settings from chrome.storage ───────────────────────────────────
function loadAllSettings() {
  chrome.storage.local.get(['eventMode', 'participantId', 'profile', 'dndEnabled', 'dndUntil'], (result) => {
    // Profile
    const profile = (result.profile || 'default').toLowerCase();
    document.getElementById('profileSelect').value = profile;
    document.getElementById('profileLabel').textContent = capitalise(profile);

    // Event Mode
    updateEventModeUI(result.eventMode || false, result.participantId);

    // DND
    const dndEnabled = result.dndEnabled || false;
    const dndUntil   = result.dndUntil   || null;
    // Auto-expire DND locally if time has passed
    if (dndEnabled && dndUntil && new Date(dndUntil) < new Date()) {
      chrome.storage.local.set({ dndEnabled: false, dndUntil: null });
      updateDNDUI(false, null);
    } else {
      updateDNDUI(dndEnabled, dndUntil);
    }
  });
}

// ── Profile ──────────────────────────────────────────────────────────────────
function saveProfile() {
  const profile = document.getElementById('profileSelect').value;
  document.getElementById('profileLabel').textContent = capitalise(profile);
  chrome.storage.local.set({ profile }, () => {
    // Notify all tabs
    chrome.tabs.query({}, (tabs) => {
      tabs.forEach(tab => {
        chrome.tabs.sendMessage(tab.id, { type: 'PROFILE_CHANGED', profile }).catch(() => {});
      });
    });
  });
}

// ── Event Mode ───────────────────────────────────────────────────────────────
function toggleEventMode() {
  chrome.storage.local.get(['eventMode', 'participantId'], (result) => {
    const newMode     = !result.eventMode;
    let participantId = result.participantId;
    if (newMode && !participantId) participantId = generateParticipantId();

    chrome.storage.local.set({ eventMode: newMode, participantId }, () => {
      updateEventModeUI(newMode, participantId);
      chrome.tabs.query({}, (tabs) => {
        tabs.forEach(tab => {
          chrome.tabs.sendMessage(tab.id, { type: 'EVENT_MODE_CHANGED', eventMode: newMode, participantId }).catch(() => {});
        });
      });
    });
  });
}

function updateEventModeUI(eventMode, participantId) {
  const toggle  = document.getElementById('eventModeToggle');
  const status  = document.getElementById('eventModeStatus');
  const idDisp  = document.getElementById('participantIdDisplay');

  if (eventMode) {
    toggle.classList.add('active');
    status.textContent = '✅ Event Mode: Active';
    status.classList.remove('inactive');
    idDisp.textContent = `📋 Participant: ${participantId}`;
  } else {
    toggle.classList.remove('active');
    status.textContent = 'Event Mode: Off';
    status.classList.add('inactive');
    idDisp.textContent = '';
  }
}

// ── DND ───────────────────────────────────────────────────────────────────────
function toggleDNDPanel() {
  chrome.storage.local.get(['dndEnabled'], (result) => {
    const current = result.dndEnabled || false;
    if (current) {
      // Turn OFF immediately
      disableDND();
    } else {
      // Show duration selector
      const row = document.getElementById('dndDurationRow');
      row.style.display = row.style.display === 'none' ? 'flex' : 'none';
    }
  });
}

function applyDND() {
  const mins  = parseInt(document.getElementById('dndDuration').value, 10);
  const until = new Date(Date.now() + mins * 60 * 1000).toISOString();

  chrome.storage.local.set({ dndEnabled: true, dndUntil: until }, () => {
    updateDNDUI(true, until);
    document.getElementById('dndDurationRow').style.display = 'none';
  });

  // Sync with backend
  fetch(`${API}/dnd`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ enabled: true, until })
  }).catch(() => {});
}

function disableDND() {
  chrome.storage.local.set({ dndEnabled: false, dndUntil: null }, () => {
    updateDNDUI(false, null);
    document.getElementById('dndDurationRow').style.display = 'none';
  });

  fetch(`${API}/dnd`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ enabled: false, until: null })
  }).catch(() => {});
}

function updateDNDUI(enabled, until) {
  const toggle = document.getElementById('dndToggle');
  const status = document.getElementById('dndStatus');

  if (enabled) {
    toggle.classList.add('dnd-on');
    toggle.classList.remove('active');
    const expiry = until ? new Date(until).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : 'indefinitely';
    status.textContent = `🔕 DND On — until ${expiry}`;
    status.classList.add('on');
  } else {
    toggle.classList.remove('dnd-on');
    status.textContent = 'DND: Off';
    status.classList.remove('on');
  }
}

// ── Consent UI ────────────────────────────────────────────────────────────────
function showConsentUI() {
  const eventName = prompt('Enter event name for consent logging (e.g. "Hackathon 2026"):');
  if (!eventName) return;

  chrome.storage.local.get(['participantId'], async (result) => {
    let pid = result.participantId;
    if (!pid) {
      pid = generateParticipantId();
      chrome.storage.local.set({ participantId: pid });
    }

    try {
      const res = await fetch(`${API}/log-consent`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          participant_id: pid,
          timestamp: new Date().toISOString(),
          event_name: eventName
        })
      });
      if (res.ok) {
        alert(`✅ Consent logged!\nParticipant ID: ${pid}\nEvent: ${eventName}`);
        // Enable event mode automatically after consent
        chrome.storage.local.set({ eventMode: true, participantId: pid }, () => {
          updateEventModeUI(true, pid);
        });
      } else {
        alert('⚠️ Failed to log consent. Is the backend running on port 8001?');
      }
    } catch (e) {
      alert('⚠️ Backend unreachable. Start backend first.');
    }
  });
}

// ── Live Stats ────────────────────────────────────────────────────────────────
function updatePopupStats() {
  chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
    if (tabs.length === 0) return;
    chrome.tabs.sendMessage(tabs[0].id, { type: 'GET_STATS' }, (response) => {
      const NA = 'N/A';
      if (chrome.runtime.lastError || !response || !response.data) {
        document.getElementById('keystroke').textContent  = NA;
        document.getElementById('scroll').textContent     = NA;
        document.getElementById('idle').textContent       = NA;
        document.getElementById('tabswitches').textContent = NA;
        return;
      }
      const d = response.data;
      document.getElementById('keystroke').textContent   = d.keystrokes ?? '0';
      document.getElementById('scroll').textContent      = (parseFloat(d.scroll) || 0).toFixed(1);
      document.getElementById('idle').textContent        = d.idle ?? '0';
      document.getElementById('tabswitches').textContent = d.tabSwitches ?? '0';
    });
  });
}

// ── Utilities ─────────────────────────────────────────────────────────────────
function openConsole() {
  alert('📋 Press F12 → Console tab to view live FlowMind activity logs');
}

function resetStats() {
  chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
    if (tabs.length === 0) return;
    chrome.tabs.sendMessage(tabs[0].id, { type: 'RESET_STATS' }, () => {
      ['keystroke', 'scroll', 'idle', 'tabswitches'].forEach(id => {
        document.getElementById(id).textContent = '0';
      });
    });
  });
}

function generateParticipantId() {
  const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
  let id = 'anon_';
  for (let i = 0; i < 4; i++) id += chars.charAt(Math.floor(Math.random() * chars.length));
  return id;
}

function capitalise(str) {
  return str.charAt(0).toUpperCase() + str.slice(1);
}
