# ALFRED · local engineering preview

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
trusted private Ollama URL. Only conversation turns go to that endpoint.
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

Next milestones in order
1. Device sessions, audit, budgets, cloud routing and durable workflow controls.
2. PostgreSQL/vector retrieval, graph editing, scalable GPU view and workspaces.
3. Local wake word, Jabra audio and speech.
4. Paired companion and approved application adapters.
5. Private mobile PWA and notifications.
6. CAD, Fusion and isolated repository editor and tests.
7. Reproducible research pipelines, reports and specialist agents.
8. Council verification and measured routing.
9. Security review, backup drills, load and physical acceptance testing.
