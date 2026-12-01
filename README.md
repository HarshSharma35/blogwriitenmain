# AI Content Generation Platform

A Python prototype for LLM-assisted research, writing and interactive content generation.

## Architecture

- Research agent: web search and article extraction.
- Writer agent: configurable article generation using Groq-hosted language models.
- Image and video agents: supporting media discovery and generation.
- Flask application: HTTP endpoints for outlines, generation, chat and question answering.

## Repository layout

| File | Purpose |
|---|---|
| `blog.py` | Research, writing and media agents |
| `app.py` | Flask application and API routes |
| `new.py` | Experimental LLM script |
| `index.html`, `result.html` | Prototype frontend |

## Status and limitations

This is a development prototype, not a verified production deployment. The Flask application references a newsletter module not currently included in this repository. Template layout, dependency installation and end-to-end execution require validation.

## Security

Do not deploy this prototype until credential management has been reviewed. Configure provider credentials through environment variables, never commit API keys, and revoke any previously exposed credentials. Historical commits may retain sensitive values.

## Roadmap

- Complete missing modules and document reproducible setup.
- Add dependency management and automated tests.
- Evaluate generation quality, latency and failure handling.
- Add a reproducible demonstration using non-sensitive sample data.
