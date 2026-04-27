// Activity Tracker - Content Script
// Tracks keystrokes per second, scroll speed, mouse idle time, and tab switches

class ActivityTracker {
  constructor() {
    this.keystrokeCount = 0;
    this.scrollPixels = 0;
    this.lastMouseMoveTime = Date.now();
    this.tabSwitchCount = 0;
    this.lastScrollTime = 0;
    this.scrollVelocity = 0;
    this.isTabActive = true;

    this.init();
  }

  init() {
    // Track keystrokes
    document.addEventListener('keydown', (e) => this.handleKeydown(e), true);

    // Track scroll
    window.addEventListener('scroll', (e) => this.handleScroll(e), true);
    
    // Reset scroll velocity if idle for 5 seconds
    setInterval(() => this.resetScrollIfIdle(), 5000);

    // Track mouse movement
    document.addEventListener('mousemove', (e) => this.handleMouseMove(e), true);
    
    // Periodic mouse position check (fallback for when mousemove events don't fire)
    setInterval(() => this.checkMouseActivity(), 1000);

    // Track tab visibility
    document.addEventListener('visibilitychange', (e) => this.handleVisibilityChange(e), true);
    window.addEventListener('focus', (e) => this.handleFocus(e), true);
    window.addEventListener('blur', (e) => this.handleBlur(e), true);

    // Log stats every 5 seconds
    setInterval(() => this.logStats(), 5000);

    console.log('%c[Activity Tracker] Extension initialized', 'color: #4CAF50; font-weight: bold;');
  }
  
  resetScrollIfIdle() {
    // Reset scroll velocity if no scroll events in the last 5 seconds
    const timeSinceLastScroll = Date.now() - this.lastScrollTime;
    if (timeSinceLastScroll > 5000) {
      this.scrollVelocity = 0; // Reset to 0 when idle
      this.scrollPixels = 0;   // Also reset pixels
    }
  }
  
  checkMouseActivity() {
    // Update idle time periodically even if mousemove events aren't firing
    // This ensures idle time is calculated fresh each period
    const now = Date.now();
    const idleSeconds = Math.floor((now - this.lastMouseMoveTime) / 1000);
    // If idle for more than 5 minutes, reset to prevent unrealistic values
    if (idleSeconds > 300) {
      this.lastMouseMoveTime = now - 300000; // Cap at 5 minutes (300000 ms)
    }
  }

  handleKeydown(event) {
    this.keystrokeCount++;
  }

  handleScroll(event) {
    const currentTime = Date.now();
    const scrollTop = window.scrollY || document.documentElement.scrollTop;
    const scrollLeft = window.scrollX || document.documentElement.scrollLeft;
    
    if (this.lastScrollTime > 0) {
      const timeDelta = (currentTime - this.lastScrollTime) / 1000; // Convert to seconds
      const pixelDelta = Math.abs(scrollTop - this.lastScrollPosition) || 0;
      this.scrollVelocity = pixelDelta / timeDelta;
      this.scrollPixels += pixelDelta;
    }

    this.lastScrollTime = currentTime;
    this.lastScrollPosition = scrollTop;
  }

  handleMouseMove(event) {
    this.lastMouseMoveTime = Date.now();
  }

  handleVisibilityChange(event) {
    if (document.hidden) {
      this.isTabActive = false;
    } else {
      this.isTabActive = true;
      // Only count tab switch when tab becomes visible (was hidden)
      this.tabSwitchCount++;
    }
  }

  handleFocus(event) {
    this.isTabActive = true;
  }

  handleBlur(event) {
    this.isTabActive = false;
  }

  calculateIdleTime() {
    const idleSeconds = Math.floor((Date.now() - this.lastMouseMoveTime) / 1000); // In seconds
    // Cap idle time at 5 minutes to prevent unrealistic values when browser is unfocused
    return Math.min(idleSeconds, 300);
  }

  logStats() {
    const keystrokesPerSecond = this.keystrokeCount;
    const scrollSpeed = this.scrollVelocity.toFixed(2);
    const mouseIdleTime = this.calculateIdleTime();
    const tabSwitches = this.tabSwitchCount;

    console.group('%c[Activity Tracker] Stats Report', 'color: #2196F3; font-weight: bold;');
    console.log(`%cKeystrokes (per 5s): %c${keystrokesPerSecond}`, 'color: #FF9800; font-weight: bold;', 'color: #FFC107;');
    console.log(`%cScroll Speed: %c${scrollSpeed} px/s`, 'color: #FF9800; font-weight: bold;', 'color: #FFC107;');
    console.log(`%cMouse Idle Time: %c${mouseIdleTime}s`, 'color: #FF9800; font-weight: bold;', 'color: #FFC107;');
    console.log(`%cTab Switches (total): %c${tabSwitches}`, 'color: #FF9800; font-weight: bold;', 'color: #FFC107;');
    console.log(`%cTimestamp: %c${new Date().toLocaleTimeString()}`, 'color: #FF9800; font-weight: bold;', 'color: #FFC107;');
    console.log(`%cTab Active: %c${this.isTabActive ? 'YES' : 'NO'}`, 'color: #FF9800; font-weight: bold;', this.isTabActive ? 'color: #4CAF50;' : 'color: #F44336;');
    console.groupEnd();

    // Reset counters for next period
    this.keystrokeCount = 0;
    this.scrollPixels = 0;
    this.scrollVelocity = 0;
    // NOTE: tabSwitchCount is cumulative (total count) and should NOT be reset

    // Send data to background script with error handling
    try {
  if (chrome.runtime && chrome.runtime.id) {
    chrome.runtime.sendMessage({
      type: 'ACTIVITY_UPDATE',
      data: {
        keystrokesPerSecond: keystrokesPerSecond,
        scrollSpeed: scrollSpeed,
        mouseIdleTime: mouseIdleTime,
        tabSwitches: tabSwitches,
        timestamp: new Date().toISOString(),
        isTabActive: this.isTabActive
      }
    }, (response) => {
      if (chrome.runtime.lastError) {
        console.warn('[Tracker] Message error:', chrome.runtime.lastError.message);
      }
    });
  }
} catch(e) {
  console.warn('[Tracker] Send failed:', e);
}
  }
}

// Initialize tracker when DOM is ready
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', () => {
    new ActivityTracker();
  });
} else {
  new ActivityTracker();
}
