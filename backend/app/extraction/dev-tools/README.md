# Extraction dev-tools (diagnostics only — not part of the app)

The scripts used for the careful live run of 9 Dec 2026
(see `../LIVE_RUN_2026-12-09.md`). They run against the real sites with a real
headless Chromium; keep the pace slow and polite (one product at a time,
5–8 s between requests, one run only) and stop a platform the moment it
blocks (403, CAPTCHA, bot wall) — never route around a block.

## Files

- `local-egress-forwarder.mjs` — **sandbox-VM plumbing only.** This VM's egress
  proxy drops unauthenticated CONNECTs instead of answering 407, so Chromium
  reports `ERR_TUNNEL_CONNECTION_FAILED`; the proxy also MITMs TLS with its own
  CA. The forwarder adds the VM's own egress-proxy credentials to the CONNECT
  and relays the tunnel. All traffic still goes through the single sanctioned
  egress proxy. Start it first: `node local-egress-forwarder.mjs` (listens on
  127.0.0.1:18080). Not needed on a normal machine or in production.
- `probe-platform.mjs` — one-product probe for one platform:
  `node probe-platform.mjs zepto "Amul Milk 500ml"`. Logs HTTP status,
  intercepted JSON responses and page text; saves screenshots + responses to
  `/tmp/probe-<platform>/`.
- `probe-blinkit-challenge.mjs` — waits up to 40 s to see whether Blinkit's
  Cloudflare challenge resolves on its own (it did not on 9 Dec 2026).
- `probe-zepto-waf.mjs` — waits up to 30 s to see whether Zepto's AWS WAF
  challenge resolves on its own (it did not on 9 Dec 2026).

All probes use the cached Chromium from the e2e harness
(`/home/hatch/.cache/ms-playwright/chromium-1255/chrome-linux64/chrome`,
`playwright-core` from `~/workspace/bolsehat/e2e/node_modules`) and the
forwarder on 127.0.0.1:18080 with `--ignore-certificate-errors` (needed because
of the egress proxy's TLS interception on this VM).
