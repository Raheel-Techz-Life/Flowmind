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

    // Track mouse movement
    document.addEventListener('mousemove', (e) => this.handleMouseMove(e), true);

    // Track tab visibility
    document.addEventListener('visibilitychange', (e) => this.handleVisibilityChange(e), true);
    window.addEventListener('focus', (e) => this.handleFocus(e), true);
    window.addEventListener('blur', (e) => this.handleBlur(e), true);

    // Log stats every 5 seconds
    setInterval(() => this.logStats(), 5000);

    console.log('%c[Activity Tracker] Extension initialized', 'color: #4CAF50; font-weight: bold;');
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
      this.tabSwitchCount++;
    } else {
      this.isTabActive = true;
      this.tabSwitchCount++;
    }
  }

  handleFocus(event) {
    this.isTabActive = true;
    this.tabSwitchCount++;
  }

  handleBlur(event) {
    this.isTabActive = false;
    this.tabSwitchCount++;
  }

  calculateIdleTime() {
    return Math.floor((Date.now() - this.lastMouseMoveTime) / 1000); // In seconds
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

    // Reset keystroke count for next period
    this.keystrokeCount = 0;

    // Send data to background script with error handling
    try {
      if (chrome.runtime && chrome.runtime.id) {
        chrome.runtime.sendMessage({
          type: 'ACTIVITY_UPDATE',
          data: {
            keystrokesPerSecond,
            scrollSpeed,
            mouseIdleTime,
            tabSwitches,
            timestamp: new Date().toISOString(),
            isTabActive: this.isTabActive
          }
        }).catch(error => {
          // Extension context invalidated, silently fail
          if (error.message && error.message.includes('Extension context invalidated')) {
            console.warn('Extension was reloaded. Please refresh the page.');
          }
        });
      }
    } catch (error) {
      // Extension context no longer available
      console.warn('Extension context unavailable:', error.message);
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
