import personal
import asyncio
import math
import os
import secrets
import sqlite3
import time
from contextlib import asynccontextmanager, closing
from pathlib import Path

import httpx
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import Literal


def db():
    con = sqlite3.connect(os.getenv("DATABASE", "alfred.db"))
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con


def init():
    with closing(db()) as c, c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS nodes(
          id INTEGER PRIMARY KEY, kind TEXT, title TEXT, body TEXT,
          parent INTEGER REFERENCES nodes(id), created REAL, state TEXT, result TEXT);
        CREATE TABLE IF NOT EXISTS links(
          src INTEGER REFERENCES nodes(id), dst INTEGER REFERENCES nodes(id),
          relation TEXT, created REAL, PRIMARY KEY(src,dst,relation));
        CREATE TABLE IF NOT EXISTS messages(
          id INTEGER PRIMARY KEY, thread INTEGER REFERENCES nodes(id),
          role TEXT, content TEXT, created REAL);
        UPDATE nodes SET state='queued' WHERE state='running';
        """)


        personal.install(c)

def simulate(length):
    # Small-angle pendulum, velocity Verlet, 10 seconds in SI units.
    w2 = 9.80665 / length
    x, v, h = .1, 0., .0001
    for _ in range(100000):
        v -= h*w2*x/2
        x += h*v
        v -= h*w2*x/2
    error = abs(x - .1*math.cos(math.sqrt(w2)*10))
    if error > 1e-5:
        raise ArithmeticError("Analytical check failed")
    return f"Small-angle pendulum v1 · L={length} m · g=9.80665 m/s² · initial 0.1 rad at rest · Verlet dt=0.0001 s · angle at 10 s = {x:.10f} rad · absolute error vs analytic = {error:.3g} rad"


def step():
    with closing(db()) as c:
        with c:
            personal.due(c)
            job = c.execute("""UPDATE nodes SET state='running' WHERE id=(
              SELECT id FROM nodes WHERE state='queued' ORDER BY id LIMIT 1)
              RETURNING id,body""").fetchone()
        if job:
            try:
                result = simulate(float(job["body"]))
                state = "done"
            except (ValueError, ArithmeticError) as exc:
                result, state = str(exc), "failed"
            with c:
                c.execute("UPDATE nodes SET state=?,result=? WHERE id=? AND state='running'",
                          (state, result, job["id"]))


async def worker():
    while True:
        await asyncio.to_thread(step)
        await asyncio.sleep(.5)


@asynccontextmanager
async def lifespan(app):
    if len(os.getenv("TOKEN", "")) < 32:
        raise RuntimeError("Set TOKEN to a random 32+ character secret")
    init()
    task = asyncio.create_task(worker())
    try:
        yield
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.get("/")
def home():
    return FileResponse("index.html")


def authorized(request: Request):
    if not secrets.compare_digest(request.headers.get("authorization", "").encode(),
                                  ("Bearer " + os.environ["TOKEN"]).encode()):
        raise HTTPException(401, "Invalid access key")


auth = [Depends(authorized)]


@app.get("/graph", dependencies=auth)
def graph():
    with closing(db()) as c:
        return {table: [dict(row) for row in c.execute("SELECT * FROM "+table)]
                for table in ("nodes", "links", "messages","revisions","agenda")} | {"profile":personal.profile(c)}


class Node(BaseModel):
    kind: Literal["domain","project","memory","document","conversation","experiment"]
    parent: int | None = None
    title: str = Field(min_length=1, max_length=120)
    body: str = Field(default="", max_length=50000)


@app.post("/nodes", dependencies=auth)
def create(n: Node):
    state = None
    if n.kind == "experiment":
        try:
            if not .1 <= float(n.body) <= 100:
                raise ValueError()
        except ValueError:
            raise HTTPException(422, "Provide pendulum length in metres (0.1–100)")
        state = "queued"
    with closing(db()) as c, c:
        if n.parent is not None and not c.execute("SELECT 1 FROM nodes WHERE id=?", (n.parent,)).fetchone():
            raise HTTPException(404)
        return c.execute("INSERT INTO nodes VALUES(NULL,?,?,?,?,?,?,NULL)",
                         (n.kind,n.title,n.body,n.parent,time.time(),state)).lastrowid


@app.post("/links", dependencies=auth)
def link(src:int, dst:int, relation:Literal["references","depends_on","supports"]):
    with closing(db()) as c, c:
        if c.execute("SELECT count(*) FROM nodes WHERE id IN (?,?)",(src,dst)).fetchone()[0]!=2:
            raise HTTPException(422)
        c.execute("INSERT OR IGNORE INTO links VALUES(?,?,?,?)",(src,dst,relation,time.time()))


@app.delete("/memory/{key}", dependencies=auth)
def forget(key:int):
    with closing(db()) as c, c:
        try:
            if not c.execute("DELETE FROM nodes WHERE id=? AND kind='memory'",(key,)).rowcount:
                raise HTTPException(404)
        except sqlite3.IntegrityError:
            raise HTTPException(409,"Linked memory cannot be deleted")


@app.post("/chat/{key}", dependencies=auth)
async def chat(key:int, request:Request):
    prompt = (await request.body()).decode()[:8000].strip()
    if not prompt:
        raise HTTPException(422)
    with closing(db()) as c:
        if not c.execute("SELECT id FROM nodes WHERE id=? AND kind='conversation'",(key,)).fetchone():
            raise HTTPException(404)
        history = [dict(r) for r in c.execute("SELECT role,content FROM messages WHERE thread=? AND id NOT IN (SELECT message FROM local_turns) ORDER BY id DESC LIMIT 20",(key,))][::-1]
        with c:
            c.execute("BEGIN IMMEDIATE")
            reply = personal.dispatch(c,prompt)
            if reply:
                for role, content in (("user",prompt),("assistant",reply)):
                    mid = c.execute("INSERT INTO messages VALUES(NULL,?,?,?,?)",
                                    (key,role,content,time.time())).lastrowid
                    c.execute("INSERT INTO local_turns VALUES(?)",(mid,))
                return "local"
        history = personal.context(c,prompt,history)
    history.append(dict(role="user",content=prompt))
    async with httpx.AsyncClient(timeout=60,trust_env=False) as client:
        for model in filter(None,os.getenv("MODELS","").split(",")):
            try:
                response = await client.post(os.getenv("OLLAMA","http://127.0.0.1:11434")+"/api/chat",
                    json=dict(model=model,messages=history,stream=False,options=dict(num_predict=1024)))
                answer = response.raise_for_status().json()["message"]["content"]
                if isinstance(answer,str) and answer.strip():
                    break
            except (httpx.HTTPError,KeyError,TypeError,ValueError):
                continue
        else:
            raise HTTPException(503,"No configured Ollama model responded")
    with closing(db()) as c, c:
        c.executemany("INSERT INTO messages VALUES(NULL,?,?,?,?)",
                      [(key,role,msg,time.time()) for role,msg in [("user",prompt),("assistant",answer)]])
    return model


@app.put("/notes/{key}", dependencies=auth)
def revise(key:int, note:personal.Note):
    with closing(db()) as c, c:
        personal.edit(c,key,note)


@app.put("/profile", dependencies=auth)
def configure(profile:personal.Profile):
    with closing(db()) as c, c:
        c.execute("INSERT OR REPLACE INTO profile VALUES(1,?)",(profile.model_dump_json(),))


@app.post("/done/{key}", dependencies=auth)
def complete(key:int):
    with closing(db()) as c, c:
        if not c.execute("UPDATE nodes SET state='done' WHERE kind='reminder' AND id=?", (key,)).rowcount:
            raise HTTPException(404)
