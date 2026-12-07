import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from dataclasses import replace

from rag import ask_openai
from workflow_demo import OPERATOR


class RagTest(unittest.TestCase):
    def setUp(self):
        self.docs = json.loads(Path(__file__).with_name("demo_fixture.json").read_text())["documents"]
        self.client = Mock()

    def ask(self, actor, citation):
        self.client.responses.create.return_value = SimpleNamespace(output_text=json.dumps(citation))
        return ask_openai("Where should specialist reviews go?", self.docs, actor, "test", self.client)

    def test_context_and_verified_citation_follow_identity(self):
        for actor, source in [(OPERATOR, self.docs[0]), (replace(OPERATOR, tenant="south"), self.docs[1])]:
            result = self.ask(actor, dict(id=source["id"], quote=source["text"], answer=source["route"]))
            payload = json.loads(self.client.responses.create.call_args.kwargs["input"])
            self.assertEqual([item["id"] for item in payload["excerpts"]], [source["id"]])
            self.assertEqual(result["version"], source["version"])

    def test_fabricated_quote_and_foreign_citation_abstain(self):
        for citation in [dict(id="GUIDE-N", quote="invented"), dict(id="GUIDE-S", quote=self.docs[1]["text"])]:
            self.assertIsNone(self.ask(OPERATOR, dict(citation, answer="unsupported")))

    def test_no_provider_call_after_revocation(self):
        self.assertIsNone(self.ask(replace(OPERATOR, grants=frozenset()), None))
        self.client.responses.create.assert_not_called()
