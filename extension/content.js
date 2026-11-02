// Activity Tracker - Content Script
// Tracks keystrokes per second, scroll speed, mouse idle time, tab switches,
// and 12 new behavioral signals for cognitive load v2.

// === URL BLOCKLIST — tracking still runs but flagged for notification filtering ===
const BLOCKED_URLS = [
  'instagram.com', 'facebook.com', 'twitter.com', 'x.com',
  'reddit.com', 'tiktok.com', 'twitch.tv', 'pinterest.com',
  'snapchat.com', 'discord.com',
];

function isBlockedUrl() {
  const host = window.location.hostname;
  return BLOCKED_URLS.some(b => host.includes(b));
}

// === APP CONTEXT DETECTION — maps hostname to a usage category ===
function detectAppContext() {
  const host = window.location.hostname;
  if (
    host.includes('vscode.dev') || host.includes('github.dev') ||
    host.includes('codesandbox.io') || host.includes('replit.com') ||
    host.includes('codepen.io') || host.includes('stackblitz.com')
  ) return 'coding';

  if (
    host.includes('figma.com') || host.includes('miro.com') ||
    host.includes('canva.com') || host.includes('sketch.com') ||
    host.includes('adobe.com')
  ) return 'design';

  if (
    host.includes('youtube.com') || host.includes('netflix.com') ||
    host.includes('twitch.tv') || host.includes('primevideo.com') ||
    host.includes('disneyplus.com') || host.includes('hotstar.com')
  ) return 'entertainment';

  if (
    host.includes('docs.google.com') || host.includes('notion.so') ||
    host.includes('confluence') || host.includes('overleaf.com') ||
    host.includes('medium.com') || host.includes('substack.com')
  ) return 'writing';

  if (
    host.includes('slack.com') || host.includes('teams.microsoft.com') ||
    host.includes('meet.google.com') || host.includes('zoom.us') ||
    host.includes('discord.com') || host.includes('telegram.org')
  ) return 'communication';

  return 'general';
}

// === DOMAIN TYPE DETECTION — v2 signal ===
// Works on ANY site via keyword heuristics, not just a finite list.
// Priority order: specific known domains first, then keyword fallbacks.
function detectDomainType() {
  const host = window.location.hostname.toLowerCase();
  const path = window.location.pathname.toLowerCase();
  const title = document.title.toLowerCase();
  const combined = host + ' ' + path + ' ' + title;

  // ── Tier 1: exact / well-known domain fragments ──────────────────
  const knownWork = [
    'github', 'gitlab', 'bitbucket', 'stackoverflow', 'stackexchange',
    'notion.so', 'docs.google', 'figma', 'linear.app', 'vercel',
    'aws.amazon', 'azure.microsoft', 'console.cloud.google',
    'jira', 'confluence', 'trello', 'asana', 'clickup', 'basecamp',
    'replit', 'codepen', 'codesandbox', 'stackblitz', 'colab.research',
    'vscode.dev', 'github.dev', 'leetcode', 'hackerrank', 'codeforces',
    'overleaf', 'airtable', 'monday.com', 'hubspot', 'salesforce',
    'slack.com', 'teams.microsoft', 'zoom.us', 'meet.google',
    'drive.google', 'sheets.google', 'calendar.google', 'mail.google',
    'outlook', 'office', 'sharepoint', 'dropbox', 'box.com',
    'postman', 'swagger', 'heroku', 'railway.app', 'netlify',
    'datadog', 'grafana', 'kibana', 'sentry.io', 'segment.com',
    'npm', 'pypi', 'dockerhub', 'docker.com',
  ];

  const knownSocial = [
    'instagram', 'facebook', 'twitter', 'x.com', 'reddit',
    'tiktok', 'snapchat', 'whatsapp', 'discord', 'telegram',
    'linkedin', 'pinterest', 'tumblr', 'mastodon', 'threads.net',
    'bereal', 'clubhouse', 'quora', 'weibo', 'vk.com',
  ];

  const knownNews = [
    'bbc', 'cnn', 'reuters', 'apnews', 'nytimes', 'theguardian',
    'washingtonpost', 'forbes', 'bloomberg', 'wsj.com',
    'ndtv', 'timesofindia', 'hindustantimes', 'thehindu',
    'theverge', 'techcrunch', 'wired', 'arstechnica',
    'engadget', 'gizmodo', 'venturebeat', 'zdnet',
    'news.google', 'medium.com', 'substack', 'ycombinator',
    'hackernews', 'hacker news', 'dev.to', 'hashnode',
    'economist', 'time.com', 'newsweek', 'theatlantic',
  ];

  const knownEntertainment = [
    'youtube', 'netflix', 'spotify', 'twitch', 'primevideo',
    'hotstar', 'disneyplus', 'hulu', 'hbomax', 'peacocktv',
    'crunchyroll', 'funimation', 'soundcloud', 'deezer',
    'vimeo', 'dailymotion', 'bilibili', 'niconico',
    'ign', 'gamespot', 'steam', 'epicgames', 'roblox',
    'chess.com', 'lichess', 'miniclip', 'coolmathgames',
  ];

  if (knownWork.some(k => host.includes(k)))          return 'work';
  if (knownSocial.some(k => host.includes(k)))        return 'social';
  if (knownNews.some(k => host.includes(k)))          return 'news';
  if (knownEntertainment.some(k => host.includes(k))) return 'entertainment';

  // ── Tier 2: keyword heuristics for unknown domains ───────────────
  // These catch long-tail sites without needing them in any list.

  const workKeywords = [
    'docs', 'dashboard', 'admin', 'console', 'portal', 'app',
    'workspace', 'project', 'task', 'issue', 'ticket', 'deploy',
    'api', 'dev', 'code', 'git', 'repo', 'ci', 'build', 'test',
    'analytics', 'report', 'monitor', 'log', 'metrics',
    'invoice', 'account', 'billing', 'crm', 'erp',
  ];

  const socialKeywords = [
    'social', 'chat', 'message', 'messenger', 'friend', 'follow',
    'profile', 'community', 'forum', 'group', 'network', 'dating',
    'match', 'meet', 'connect', 'share', 'post', 'feed',
  ];

  const newsKeywords = [
    'news', 'times', 'post', 'daily', 'herald', 'journal',
    'press', 'media', 'tribune', 'gazette', 'report', 'wire',
    'digest', 'brief', 'today', 'breaking', 'blog', 'article',
    'magazine', 'opinion', 'editorial',
  ];

  const entertainmentKeywords = [
    'watch', 'stream', 'video', 'movie', 'film', 'show', 'series',
    'music', 'song', 'play', 'game', 'games', 'radio', 'podcast',
    'tv', 'live', 'episode', 'clip', 'anime', 'manga',
  ];

  // Score each category against host + path + title
  const score = (keywords) =>
    keywords.filter(k => combined.includes(k)).length;

  const scores = {
    work:          score(workKeywords),
    social:        score(socialKeywords),
    news:          score(newsKeywords),
    entertainment: score(entertainmentKeywords),
  };

  const best = Object.entries(scores).sort((a, b) => b[1] - a[1])[0];
  // Only classify if at least 1 keyword matched — else 'general'
  return best[1] > 0 ? best[0] : 'general';
}

// === DND PHRASE DETECTION — checks page title / URL for user-initiated focus cues ===
function detectDNDPhrase() {
  const title = document.title.toLowerCase();
  const url   = window.location.href.toLowerCase();
  const combined = title + ' ' + url;
  return (
    combined.includes('focus mode') ||
    combined.includes('do not disturb') ||
    combined.includes('pomodoro') ||
    combined.includes('deep work')
  );
}

class ActivityTracker {
  constructor() {
    // ── Original 5 signals ──────────────────────────────────────
    this.keystrokeCount = 0;
    this.scrollPixels = 0;
    this.lastMouseMoveTime = Date.now();
    this.tabSwitchCount = 0;
    this.lastScrollTime = 0;
    this.scrollVelocity = 0;
    this.lastScrollPosition = 0;
    this.isTabActive = true;

    // ── New signal state ─────────────────────────────────────────
    // tab_switch_rate: timestamps of each tab switch in last 60s
    this.tabSwitchTimestamps = [];

    // scroll_entropy: direction changes in scroll events
    this.scrollDirectionChanges = 0;
    this.lastScrollDirection = 0;         // +1 down, -1 up
    this.scrollEntropyWindowStart = Date.now();

    // idle_ratio: idle seconds in a 5-second window
    this.windowIdleSeconds = 0;
    this.windowStart = Date.now();
    this.isCurrentlyIdle = false;

    // dwell_time_mean / dwell_variance: last 5 domain dwell times
    this.currentDomainArrival = Date.now();
    this.currentDomain = window.location.hostname;
    this.dwellTimes = [];                 // last 5 dwell times (seconds)

    // back_nav_rate: popstate timestamps in last 60s
    this.backNavTimestamps = [];

    // click_burst_count: rapid clicks
    this.recentClickTimestamps = [];      // all click times in last 500ms window
    this.clickBurstCount = 0;
    this.clickBurstWindowStart = Date.now();

    // copy_paste_rate: copy/cut/paste timestamps in last 60s
    this.copyPasteTimestamps = [];

    // domain_diversity: unique domains + timestamps in last 5 min
    this.domainVisits = [];               // [{domain, time}]

    // session_length_min
    this.sessionStart = Date.now();

    // misc
    this.eventMode = false;
    this.participantId = null;
    this.profile = 'default';
    this.appContext = detectAppContext();
    this.domainType = detectDomainType();
    this.isBlockedSite = isBlockedUrl();

    this.init();
  }

  init() {
    if (window.location.href.includes('127.0.0.1:8001')) {
      console.log('[FlowMind] Dashboard tab — tracking disabled');
      return;
    }

    this.loadStorageSettings();

    if (detectDNDPhrase()) this.reportDND();
    setInterval(() => { if (detectDNDPhrase()) this.reportDND(); }, 30000);

    // Record arrival on current domain
    this.recordDomainVisit(this.currentDomain);

    chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
      if (message.type === 'EVENT_MODE_CHANGED') {
        this.eventMode = message.eventMode;
        this.participantId = message.participantId;
        console.log(`%c[Event Mode] Changed: ${this.eventMode}, Participant: ${this.participantId}`, 'color: #FFC107; font-weight: bold;');
      } else if (message.type === 'PROFILE_CHANGED') {
        this.profile = message.profile;
        console.log(`%c[Profile] Changed: ${this.profile}`, 'color: #03A9F4; font-weight: bold;');
      } else if (message.type === 'GET_STATS') {
        sendResponse({
          data: {
            keystrokes: this.keystrokeCount,
            scroll: this.scrollVelocity.toFixed(1),
            idle: this.calculateIdleTime(),
            tabSwitches: this.tabSwitchCount,
            appContext: this.appContext,
            profile: this.profile,
            isBlockedSite: this.isBlockedSite,
          }
        });
      } else if (message.type === 'RESET_STATS') {
        this.keystrokeCount = 0;
        this.scrollPixels = 0;
        this.scrollVelocity = 0;
        this.lastMouseMoveTime = Date.now();
        this.tabSwitchCount = 0;
        console.log('%c[FlowMind] Stats reset', 'color: #4CAF50; font-weight: bold;');
        sendResponse({ status: 'reset' });
      }
    });

    // ── Original event listeners ─────────────────────────────────
    document.addEventListener('keydown', (e) => this.handleKeydown(e), true);
    window.addEventListener('scroll', (e) => this.handleScroll(e), true);
    setInterval(() => this.resetScrollIfIdle(), 5000);
    document.addEventListener('mousemove', (e) => this.handleMouseMove(e), true);
    setInterval(() => this.checkMouseActivity(), 1000);
    document.addEventListener('visibilitychange', (e) => this.handleVisibilityChange(e), true);
    window.addEventListener('focus', (e) => this.handleFocus(e), true);
    window.addEventListener('blur', (e) => this.handleBlur(e), true);

    // ── New event listeners ──────────────────────────────────────
    // back_nav_rate
    window.addEventListener('popstate', () => this.handlePopState(), true);

    // click_burst_count
    document.addEventListener('click', () => this.handleClick(), true);

    // copy_paste_rate
    document.addEventListener('copy',  () => this.handleCopyPaste(), true);
    document.addEventListener('cut',   () => this.handleCopyPaste(), true);
    document.addEventListener('paste', () => this.handleCopyPaste(), true);

    // 1-second idle tracking tick
    setInterval(() => this.tickIdleWindow(), 1000);

    // Send stats every 5 seconds
    setInterval(() => this.logStats(), 5000);

    console.log(`%c[FlowMind v2] Initialized — context: ${this.appContext}, domain: ${this.domainType}, profile: ${this.profile}`, 'color: #4CAF50; font-weight: bold;');
  }

  loadStorageSettings() {
    chrome.storage.local.get(['eventMode', 'participantId', 'profile'], (result) => {
      this.eventMode    = result.eventMode    || false;
      this.participantId = result.participantId || null;
      this.profile      = (result.profile     || 'default').toLowerCase();
      if (this.eventMode) {
        console.log(`%c[Event Mode] Active: Participant ${this.participantId}`, 'color: #FFC107; font-weight: bold;');
      }
    });
  }

  reportDND() {
    const until = new Date(Date.now() + 60 * 60 * 1000).toISOString();
    fetch('http://127.0.0.1:8001/dnd', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ enabled: true, until })
    }).catch(() => {});
    console.log('%c[DND] Focus phrase detected — DND enabled for 1 hour', 'color: #FF9800; font-weight: bold;');
  }

  // ── Original handlers ──────────────────────────────────────────
  resetScrollIfIdle() {
    const timeSinceLastScroll = Date.now() - this.lastScrollTime;
    if (timeSinceLastScroll > 5000) {
      this.scrollVelocity = 0;
      this.scrollPixels   = 0;
      // Also reset entropy window
      this.scrollDirectionChanges = 0;
      this.scrollEntropyWindowStart = Date.now();
    }
  }

  checkMouseActivity() { /* Heartbeat — calculateIdleTime() handles idle logic */ }

  handleKeydown(event) {
    this.keystrokeCount++;
  }

  handleScroll(event) {
    const currentTime = Date.now();
    const scrollTop = window.scrollY || document.documentElement.scrollTop;

    if (this.lastScrollTime > 0) {
      const timeDelta = (currentTime - this.lastScrollTime) / 1000;
      const pixelDelta = Math.abs(scrollTop - this.lastScrollPosition) || 0;
      this.scrollVelocity = pixelDelta / timeDelta;
      this.scrollPixels  += pixelDelta;

      // scroll_entropy: count direction changes
      const direction = scrollTop > this.lastScrollPosition ? 1 : -1;
      if (this.lastScrollDirection !== 0 && direction !== this.lastScrollDirection) {
        this.scrollDirectionChanges++;
      }
      this.lastScrollDirection = direction;
    }

    this.lastScrollTime     = currentTime;
    this.lastScrollPosition = scrollTop;
  }

  handleMouseMove(event) {
    this.lastMouseMoveTime = Date.now();
    this.isCurrentlyIdle = false;
  }

  handleVisibilityChange(event) {
    if (document.hidden) {
      this.isTabActive = false;
      // dwell_time_mean: record time spent on this domain before leaving
      const dwellSec = (Date.now() - this.currentDomainArrival) / 1000;
      if (dwellSec > 0) {
        this.dwellTimes.push(dwellSec);
        if (this.dwellTimes.length > 5) this.dwellTimes.shift();
      }
    } else {
      this.isTabActive = true;
      this.tabSwitchCount++;
      // tab_switch_rate: ring buffer capped at 20 timestamps
      this.tabSwitchTimestamps.push(Date.now());
      if (this.tabSwitchTimestamps.length > 20) this.tabSwitchTimestamps.shift();
      // dwell_time_mean: reset arrival clock on return to tab
      this.currentDomainArrival = Date.now();
      // domain_diversity: record visit on becoming visible
      this.recordDomainVisit(window.location.hostname);
    }
  }

  handleFocus(event) { this.isTabActive = true; }
  handleBlur(event)  { this.isTabActive = false; }

  calculateIdleTime() {
    return Math.floor((Date.now() - this.lastMouseMoveTime) / 1000);
  }

  // ── New signal handlers ────────────────────────────────────────
  handlePopState() {
    // back_nav_rate: fires on browser back/forward navigation
    this.backNavTimestamps.push(Date.now());
  }

  handleClick() {
    // click_burst_count: 3+ clicks within 500ms = 1 burst
    const now = Date.now();
    this.recentClickTimestamps.push(now);
    // Prune to last 500ms
    this.recentClickTimestamps = this.recentClickTimestamps.filter(t => now - t <= 500);
    if (this.recentClickTimestamps.length >= 3) {
      this.clickBurstCount++;
      // Clear to avoid counting same burst multiple times
      this.recentClickTimestamps = [];
    }
  }

  handleCopyPaste() {
    this.copyPasteTimestamps.push(Date.now());
  }

  tickIdleWindow() {
    // idle_ratio: count idle seconds within the 5-second window
    const idleTime = this.calculateIdleTime();
    if (idleTime >= 1) {
      this.windowIdleSeconds++;
      this.isCurrentlyIdle = true;
    }
  }

  recordDomainVisit(domain) {
    this.domainVisits.push({ domain, time: Date.now() });
  }

  // ── Computed signal methods ────────────────────────────────────
  computeTabSwitchRate() {
    const now = Date.now();
    const cutoff = now - 60000; // last 60 seconds
    // Filter expired + enforce ring buffer cap of 20
    this.tabSwitchTimestamps = this.tabSwitchTimestamps.filter(t => t > cutoff).slice(-20);
    return this.tabSwitchTimestamps.length; // switches per last 60s = per minute
  }

  computeScrollEntropy() {
    const elapsedSec = (Date.now() - this.scrollEntropyWindowStart) / 1000;
    if (elapsedSec <= 0) return 0;
    // Normalise to 0-10 scale: assume max 10 direction changes in 5s is entropy 10
    const raw = this.scrollDirectionChanges;
    return Math.min(10, raw);
  }

  computeIdleRatio() {
    // (idle_seconds / 5) * 100
    const ratio = (this.windowIdleSeconds / 5) * 100;
    return Math.min(100, ratio);
  }

  computeDwellStats() {
    if (this.dwellTimes.length === 0) return { mean: 0, variance: 0 };
    const mean = this.dwellTimes.reduce((a, b) => a + b, 0) / this.dwellTimes.length;
    const variance = this.dwellTimes.reduce((acc, v) => acc + Math.pow(v - mean, 2), 0) / this.dwellTimes.length;
    return { mean, variance };
  }

  computeBackNavRate() {
    const now = Date.now();
    const cutoff = now - 60000;
    // Filter expired + enforce ring buffer cap of 20
    this.backNavTimestamps = this.backNavTimestamps.filter(t => t > cutoff).slice(-20);
    return this.backNavTimestamps.length; // per minute
  }

  computeCopyPasteRate() {
    const now = Date.now();
    const cutoff = now - 60000;
    this.copyPasteTimestamps = this.copyPasteTimestamps.filter(t => t > cutoff);
    return this.copyPasteTimestamps.length; // per minute
  }

  computeDomainDiversity() {
    const now = Date.now();
    const cutoff = now - 300000; // last 5 minutes
    this.domainVisits = this.domainVisits.filter(v => v.time > cutoff);
    const unique = new Set(this.domainVisits.map(v => v.domain));
    return unique.size;
  }

  computeSessionLengthMin() {
    return (Date.now() - this.sessionStart) / 60000;
  }

  // ── Track dwell time on domain change ─────────────────────────
  checkDomainChange() {
    const newDomain = window.location.hostname;
    if (newDomain !== this.currentDomain) {
      const dwellSec = (Date.now() - this.currentDomainArrival) / 1000;
      this.dwellTimes.push(dwellSec);
      if (this.dwellTimes.length > 5) this.dwellTimes.shift(); // keep last 5
      this.currentDomain = newDomain;
      this.currentDomainArrival = Date.now();
      this.recordDomainVisit(newDomain);
      this.domainType = detectDomainType();
    }
  }

  logStats() {
    this.checkDomainChange();

    // ── Original 5 signals ──
    const keystrokesPerSecond = this.keystrokeCount;
    const scrollSpeed  = this.scrollVelocity.toFixed(2);
    const mouseIdleTime = this.calculateIdleTime();
    const tabSwitches  = this.tabSwitchCount;

    // ── 12 new signals ──
    const tabSwitchRate   = this.computeTabSwitchRate();
    const scrollEntropy   = parseFloat(this.computeScrollEntropy().toFixed(2));
    const idleRatio       = parseFloat(this.computeIdleRatio().toFixed(2));
    const { mean: dwellTimeMean, variance: dwellVariance } = this.computeDwellStats();
    const backNavRate     = this.computeBackNavRate();
    const clickBurstCount = this.clickBurstCount;
    const copyPasteRate   = this.computeCopyPasteRate();
    const domainType      = this.domainType;
    const hourOfDay       = new Date().getHours();
    const sessionLengthMin = parseFloat(this.computeSessionLengthMin().toFixed(2));
    const domainDiversity = this.computeDomainDiversity();

    console.group('%c[FlowMind v2] Stats Report', 'color: #2196F3; font-weight: bold;');
    console.log(`%cKeystrokes (per 5s): %c${keystrokesPerSecond}`, 'color: #FF9800; font-weight: bold;', 'color: #FFC107;');
    console.log(`%cScroll Speed: %c${scrollSpeed} px/s`, 'color: #FF9800; font-weight: bold;', 'color: #FFC107;');
    console.log(`%cMouse Idle Time: %c${mouseIdleTime}s`, 'color: #FF9800; font-weight: bold;', 'color: #FFC107;');
    console.log(`%cTab Switches: %c${tabSwitches}`, 'color: #FF9800; font-weight: bold;', 'color: #FFC107;');
    console.log(`%cTab Switch Rate: %c${tabSwitchRate}/min`, 'color: #FF9800; font-weight: bold;', 'color: #FFC107;');
    console.log(`%cScroll Entropy: %c${scrollEntropy}/10`, 'color: #FF9800; font-weight: bold;', 'color: #FFC107;');
    console.log(`%cIdle Ratio: %c${idleRatio}%`, 'color: #FF9800; font-weight: bold;', 'color: #FFC107;');
    console.log(`%cDwell Time Mean: %c${dwellTimeMean.toFixed(1)}s`, 'color: #FF9800; font-weight: bold;', 'color: #FFC107;');
    console.log(`%cDwell Variance: %c${dwellVariance.toFixed(1)}`, 'color: #FF9800; font-weight: bold;', 'color: #FFC107;');
    console.log(`%cBack Nav Rate: %c${backNavRate}/min`, 'color: #FF9800; font-weight: bold;', 'color: #FFC107;');
    console.log(`%cClick Burst Count: %c${clickBurstCount}`, 'color: #FF9800; font-weight: bold;', 'color: #FFC107;');
    console.log(`%cCopy/Paste Rate: %c${copyPasteRate}/min`, 'color: #FF9800; font-weight: bold;', 'color: #FFC107;');
    console.log(`%cDomain Type: %c${domainType}`, 'color: #FF9800; font-weight: bold;', 'color: #03A9F4;');
    console.log(`%cHour of Day: %c${hourOfDay}`, 'color: #FF9800; font-weight: bold;', 'color: #FFC107;');
    console.log(`%cSession Length: %c${sessionLengthMin.toFixed(1)} min`, 'color: #FF9800; font-weight: bold;', 'color: #FFC107;');
    console.log(`%cDomain Diversity: %c${domainDiversity}`, 'color: #FF9800; font-weight: bold;', 'color: #FFC107;');
    console.log(`%cApp Context: %c${this.appContext}`, 'color: #FF9800; font-weight: bold;', 'color: #03A9F4;');
    console.log(`%cProfile: %c${this.profile}`, 'color: #FF9800; font-weight: bold;', 'color: #03A9F4;');
    console.log(`%cBlocked Site: %c${this.isBlockedSite}`, 'color: #FF9800; font-weight: bold;', this.isBlockedSite ? 'color: #F44336;' : 'color: #4CAF50;');
    if (this.eventMode) {
      console.log(`%c📊 Event Mode: %c${this.participantId}`, 'color: #FF9800; font-weight: bold;', 'color: #FFC107;');
    }
    console.groupEnd();

    // Reset per-interval counters
    this.keystrokeCount = 0;
    this.scrollPixels   = 0;
    this.scrollVelocity = 0;
    this.tabSwitchCount = 0;
    this.scrollDirectionChanges = 0;
    this.scrollEntropyWindowStart = Date.now();
    this.windowIdleSeconds = 0;
    this.windowStart = Date.now();
    this.clickBurstCount = 0;
    this.clickBurstWindowStart = Date.now();

    if (!this.isTabActive) {
      console.log('[FlowMind] Tab inactive — skipping send');
      return;
    }

    try {
      if (chrome.runtime && chrome.runtime.id) {
        const payload = {
          // Original 5
          keystrokesPerSecond,
          scrollSpeed,
          mouseIdleTime,
          tabSwitches,
          isTabActive: this.isTabActive,
          timestamp: new Date().toISOString(),
          // New 12
          tabSwitchRate,
          scrollEntropy,
          idleRatio,
          dwellTimeMean: parseFloat(dwellTimeMean.toFixed(2)),
          dwellVariance: parseFloat(dwellVariance.toFixed(2)),
          backNavRate,
          clickBurstCount,
          copyPasteRate,
          domainType,
          hourOfDay,
          sessionLengthMin,
          domainDiversity,
          // Event mode — always present (spec requirement)
          sessionType:   this.eventMode ? 'event' : 'normal',
          participantId: this.participantId || null,
          // Metadata
          appContext: this.appContext,
          profile: this.profile,
          isBlockedSite: this.isBlockedSite,
        };

        chrome.runtime.sendMessage({ type: 'ACTIVITY_UPDATE', data: payload }, (response) => {
          if (chrome.runtime.lastError) {
            console.warn('[FlowMind] Message error:', chrome.runtime.lastError.message);
          }
        });
      }
    } catch (e) {
      console.warn('[Tracker] Send failed:', e);
    }
  }
}

// Initialize tracker when DOM is ready
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', () => { new ActivityTracker(); });
} else {
  new ActivityTracker();
}
