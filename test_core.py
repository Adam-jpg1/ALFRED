import os
import tempfile
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
import core


class TestCore(unittest.TestCase):
    def test_flow(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, DATABASE=folder+"/test.db", TOKEN="a"*40, MODELS=""):
            core.init()
            client = TestClient(core.app)
            self.assertEqual(client.get("/graph").status_code,401)
            client.headers["Authorization"]="Bearer "+"a"*40
            def add(kind, **options):
                return client.post("/nodes",json=dict(kind=kind,title=kind,**options)).json()
            root=add("project")
            memory=add("memory",parent=root)
            self.assertEqual(client.delete(f"/memory/{memory}").status_code,200)
            thread=add("conversation")
            self.assertEqual(client.post(f"/chat/{thread}",content="Hi").status_code,503)
            add("experiment",parent=root,body="1")
            with core.closing(core.db()) as c,c:
                c.execute("UPDATE nodes SET state='running' WHERE state='queued'")
            core.init()
            core.step()
            graph=client.get("/graph").json()
            self.assertFalse(graph["messages"])
            self.assertEqual(graph["nodes"][-1]["state"],"done")
            self.assertEqual(graph["nodes"][-1]["parent"],root)
