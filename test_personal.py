import os
import tempfile
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
import core
import personal


class Personal(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = patch.dict(os.environ,DATABASE=tmp.name+"/db",TOKEN="a"*40,MODELS="")
        env.start()
        self.addCleanup(env.stop)
        core.init()
        self.api = TestClient(core.app,headers={"Authorization":"Bearer "+"a"*40})
        self.api.post("/nodes",json={"kind":"conversation","title":"Daily"})

    def say(self,text):
        self.assertEqual(self.api.post("/chat/1",content=text).json(),"local")

    def graph(self):
        return self.api.get("/graph").json()

    def test_agenda(self):
        self.say("Remind me in 0 seconds to check battery")
        core.init()
        core.step()
        self.assertEqual(self.graph()["nodes"][1]["state"],"due")
        self.say("Show my reminders")
        self.assertIn("battery",self.graph()["messages"][-1]["content"])
        self.api.post("/done/2")
        self.say("agenda")
        self.assertEqual(self.graph()["messages"][-1]["content"],"No outstanding reminders.")

    def test_vault(self):
        self.say("Remember that I prefer examples")
        self.say("Remember I prefer examples")
        self.assertEqual(len(self.graph()["nodes"]),2)
        with core.closing(core.db()) as c:
            self.assertEqual(c.execute("SELECT count(*) FROM local_turns").fetchone()[0],4)
            self.assertEqual(len(personal.context(c,"examples",[])),1)
            self.api.put("/profile",json={"recall":True})
            self.assertEqual(len(personal.context(c,"examples",[])),2)
        note=dict(title="Style",body="Step by step",revision=0)
        self.assertEqual(self.api.put("/notes/2",json=note).status_code,200)
        self.assertEqual(self.api.put("/notes/2",json=note).status_code,409)
        self.assertEqual(len(self.graph()["revisions"]),1)
        self.api.delete("/memory/2")
        self.assertFalse(self.graph()["revisions"])

    def test_ollama_contract(self):
        import httpx
        from unittest.mock import AsyncMock
        self.say("Remember that I prefer diagrams")
        request = httpx.Request("POST","http://localhost/api/chat")
        response = httpx.Response(200,request=request,json={"message":{"content":"Test fixture"}})
        with patch.dict(os.environ,MODELS="first,second"), patch.object(
            httpx.AsyncClient,"post",new_callable=AsyncMock,
            side_effect=[httpx.TimeoutException("timeout"),response,response]
        ) as post:
            self.assertEqual(self.api.post("/chat/1",content="Explain diagrams").json(),"second")
            self.assertNotIn("prefer diagrams",str(post.await_args))
            self.api.post("/chat/1",content="Continue")
            messages=post.await_args.kwargs["json"]["messages"]
            self.assertEqual([m["role"] for m in messages],["system","user","assistant","user"])
