(function (global) {
  'use strict';

  const ALLOWED_RETURN_PREFIXES = [
    '/member/',
    '/member/foundup.html',
    '/f/classaction',
    '/classaction/'
  ];

  const FORBIDDEN_QUERY_KEYS = ['token', 'bearer', 'session', 'secret', 'key', 'email', 'ssn', 'auth'];

  function resolveBackToMallUrl(searchString, origin) {
    var fallback = '/member/';
    try {
      var params = new URLSearchParams(searchString || '');
      var candidate = params.get('return_to') || params.get('from');
      if (!candidate || typeof candidate !== 'string') return fallback;
      var trimmed = candidate.trim();
      if (!trimmed.startsWith('/') || trimmed.startsWith('//')) return fallback;
      var parsed = new URL(trimmed, origin || 'https://foundups.com');
      if (parsed.origin !== (origin || 'https://foundups.com')) return fallback;
      if (parsed.username || parsed.password) return fallback;
      for (var pair of parsed.searchParams.entries()) {
        if (FORBIDDEN_QUERY_KEYS.indexOf(pair[0].toLowerCase()) !== -1) {
          return fallback;
        }
      }
      var allowed = ALLOWED_RETURN_PREFIXES.some(function (prefix) {
        return parsed.pathname === prefix || parsed.pathname.indexOf(prefix) === 0;
      });
      return allowed ? (parsed.pathname + parsed.search) : fallback;
    } catch (e) {
      return fallback;
    }
  }

  function evaluateGateViewState(options) {
    var opts = options || {};
    var mode = opts.mode === 'ZERO_TRUST_ENFORCED' ? 'ZERO_TRUST_ENFORCED' : 'POC_TRANSPARENT';
    var hasLiveServerGate = Boolean(opts.hasLiveServerGate);
    var clientTamperRequested = Boolean(opts.clientTamperRequested);

    if (mode === 'POC_TRANSPARENT') {
      return {
        mode: 'POC_TRANSPARENT',
        simulated: true,
        publicApprovedAllowed: true,
        syntheticDemoAllowed: true,
        restrictedCounselAllowed: false,
        liveIntakeAllowed: false,
        tamperIgnored: clientTamperRequested,
        memberPortalSignInPath: '/member/?signin=required',
        statusText: clientTamperRequested
          ? 'Client flags/query overrides are ignored. Restricted counsel documents remain denied in POC_TRANSPARENT.'
          : 'GATE_MODE=POC_TRANSPARENT (Simulated): public-approved documents and synthetic demos run; real restricted assets remain denied.'
      };
    }

    return {
      mode: 'ZERO_TRUST_ENFORCED',
      simulated: false,
      publicApprovedAllowed: true,
      syntheticDemoAllowed: false,
      restrictedCounselAllowed: false,
      liveIntakeAllowed: false,
      gateAvailable: hasLiveServerGate,
      tamperIgnored: clientTamperRequested,
      memberPortalSignInPath: '/member/?signin=required',
      statusText: hasLiveServerGate
        ? 'ZERO_TRUST_ENFORCED: verify RS256 session through foundups.com Member Portal.'
        : 'ZERO_TRUST_ENFORCED: live server gate is unavailable in this static POC; protected counsel routes fail closed.'
    };
  }

  function hasSupplementalSensitivePattern(text) {
    if (!text) return false;
    var patterns = [
      /-----BEGIN [A-Z ]*PRIVATE KEY-----/,
      /\b\d{3}-\d{2}-\d{4}\b/,
      /\b(?:AIza[0-9A-Za-z_-]{10,}|sk-[A-Za-z0-9]{10,}|ghp_[A-Za-z0-9]{10,})\b/,
      /\b(?:ATTORNEY[- ]CLIENT PRIVILEGED|WORK PRODUCT|TOP SECRET|TS\/SCI)\b/i
    ];
    return patterns.some(function (re) { return re.test(text); });
  }

  global.CLASSACTION_GATE = {
    resolveBackToMallUrl: resolveBackToMallUrl,
    evaluateGateViewState: evaluateGateViewState,
    hasSupplementalSensitivePattern: hasSupplementalSensitivePattern
  };
})(typeof window !== 'undefined' ? window : globalThis);

