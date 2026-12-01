# Security policy

## Supported versions

| Version | Supported |
| --- | --- |
| 1.0.3 | Yes |

## Reporting a vulnerability

- Please use GitHub's **private security advisory** for this repository (or
  contact the owner directly) instead of opening a public issue for anything
  exploitable.
- In scope: the Flask app (REST + SSE routes, chat endpoint), the AI assistant
  proxying, the Pi installer and the bundled systemd unit.
- Out of scope: upstream services the dashboard consumes (RSS feeds, Cloudflare
  speed endpoints, configured LLM providers).

## Data handling notes

- The attack feed is a **documented simulation** - no private telemetry is
  ingested by default; README's "How the data works" explains the honesty model.
- News uses public RSS feeds; speed monitoring uses Cloudflare's public speed
  endpoints. External news links carry `rel="noopener"`.
- The LLM assistant only talks to the endpoint you configure
  (`CYBERMAP_AI_BASE_URL`); without a key it stays fully local.

## Handling secrets

- Keep API keys in `.env` (gitignored) or environment variables - never in the
  repository. `.env.example` documents the expected variables without values.
