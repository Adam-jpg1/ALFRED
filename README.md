# ALFRED · personal assistant preview

On Ubuntu with Docker Compose v2 and OpenSSL, run `sh setup.sh` from this checkout.
It lists hardware and ALSA devices (install alsa-utils for audio inventory),
generates a private .env on first use and starts one worker with persistent storage.
Enable Docker startup and configure firmware power recovery separately.
Open http://127.0.0.1:8000 and paste the TOKEN value from .env.
Stop with `docker compose down`. Back up the state volume while stopped.
Restore the entire volume before restarting. Recovery has not been validated on hardware.

For native Python 3.12, install requirements.txt in a virtual environment,
export TOKEN generated with openssl rand -hex 32 and run
`python -m uvicorn core:app` with one process. Native state is alfred.db.
Set MODELS to comma-separated installed Ollama model names in fallback order.
OLLAMA defaults to local port 11434. Containers require an explicitly reachable
trusted private Ollama URL. See personal data controls below.
No cloud billing or executable model actions are enabled.

Use ＋ to create a project and + Child to attach text documents, memories,
conversations or small-angle pendulum experiments. Enter length in metres
for an experiment. Select the core to list records. Search dims unmatched
objects. Blue lines show containment. Violet links are manually asserted
via authenticated POST /links?src=1&dst=2&relation=references.
GET /graph exports all data including chat with Authorization Bearer TOKEN.

## Security boundary
Single operator only. Anyone holding the token can read or modify data.
Keep on loopback. No TLS, device isolation, rate limits or encrypted storage.
Protect the database, backups and .env. Never expose this preview publicly.
Jobs are fixed calculations. Restart retries interrupted work from scratch.

## Development log and roadmap
Initial empty repository. FastAPI, SQLite and canvas perspective projection
keep the first build small. Whole graph polling and CPU projection target small
collections only. Search is lexical. No automatic or invented edges.

Cloud Debian 13, three AMD vCPUs, 9.7 GiB RAM, no audio or GPU device.
python -m unittest passed including denied access, deletion, unavailable
provider and seeded interrupted job recovery. smoke.py passed against a
temporary native instance on port 8123 with matching exported TOKEN,
Playwright and Chromium. Use only a disposable database. Project, memory
and simulation created. One metre case error 1.28e-9 rad. simulate(1)
best of three batches of five averaged 9.33 ms per call.
No live model, Docker deployment, physical reboot or NUC tests performed.

## Personal data controls

Chat opens the newest conversation. These commands work locally without an AI model.

- Remember that I prefer diagrams
- Remind me in 20 minutes to check the oven
- Show my reminders

The timer accepts seconds, minutes, hours or days. The worker checks every
half second while running and catches up after restart. The Reminders button
shows a due count during the next successful three-second refresh. Open it
to see local times or mark items done. No push or audio alerts. Use a
separate alarm for critical events.

Vault lists notes and memories. Save revision preserves earlier values.
Load a version and save again to restore it. Forget deletes an unlinked
memory and its revisions. Chat transcripts remain separate and may still
contain that information. Export JSON includes private history and settings.
Store it securely. Search matches current graph node fields.

Settings controls the system prompt and optional retrieval. Ordinary chat
sends the current prompt, settings and up to 20 previous non-command messages
to the configured endpoint. Opting in adds up to three excerpts of 800
characters each plus titles ranked by overlapping words. Answers may retain
those details in subsequent chat history. Only use trusted endpoints.
Commands are parsed from direct input. Model output cannot execute commands.

## Architecture

    Browser → FastAPI bearer authentication → SQLite graph, chat, profile
                                         ↳ local commands → agenda
                                         ↳ ordinary chat → configured Ollama
    Background worker → SQLite deadlines and bounded pendulum jobs

See [progress log](PROGRESS.md) for acceptance coverage and roadmap.
