# Deployment

OpenClaw runs on ghostdock, behind a firewall, with nginx as the reverse proxy.
Two hostnames point at this Gateway:

| URL | Routes to | Access | Purpose |
| --- | --- | --- | --- |
| https://open-claw.gincus.freitag.solutions/dashboard/coordinator | Gateway port `18789` | **Private** (login required) | Control UI: chat, sessions, dashboard. All user data and authenticated traffic. |
| https://open-claw-sandbox.gincus.freitag.solutions | Widget sandbox port `18790` | **Public** (no login) | Isolated renderer shell for dashboard widgets and MCP Apps. |

## Why the sandbox is public, and why it's a separate hostname

- Interactive dashboard widgets (e.g. **Email tasks**) load in an iframe from a
  separate origin, so widget code is isolated from the logged-in Control UI.
  The sandbox origin must differ from the Control UI origin.
- The sandbox serves only a locked-down, empty shell page
  (`/mcp-app-sandbox`, strict Content-Security-Policy). Widget data and
  actions travel through the private Gateway URL, not through the sandbox.
- A login in front of the sandbox would break widget loading (the iframe
  can't follow login redirects). So it stays public.
- Never host anything else (authenticated or sensitive) on the sandbox hostname,
  and never route it to the main Gateway port `18789`.

## OpenClaw config

```bash
openclaw config set mcp.apps.sandboxOrigin https://open-claw-sandbox.gincus.freitag.solutions
```

Related: `gateway.port` = `18789`, `gateway.trustedProxies` includes the nginx
proxy address. The sandbox listener runs on Gateway port + 1 (`18790`).

## Checks

```bash
# local sandbox listener
curl -sI http://127.0.0.1:18790/mcp-app-sandbox            # expect 200
# public route serves the same page
curl -sI https://open-claw-sandbox.gincus.freitag.solutions/mcp-app-sandbox   # expect 200
```

Symptom if the sandbox route is missing: dashboard widgets show
"Disconnected… The widget sandbox didn't respond."

Verified working 2026-12-03 (same page served locally and via the public hostname;
Email tasks widget renders in the dashboard).
