"""Single-presenter synthetic demo. Start with python web_demo.py."""
import argparse
import json
import os
from rag import sources, ask_openai
import secrets
import sqlite3
from copy import deepcopy
from dataclasses import asdict, replace
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock
from contextlib import closing
from receipt_writer import ReceiptWriter
from pathlib import Path
from urllib.parse import parse_qs

from workflow_demo import MockQueue, OPERATOR, REVIEWER, Proposal, projection, propose, retrieve

ROOT = Path(__file__).resolve().parent
USERS = {"North operator": OPERATOR, "North reviewer": REVIEWER,
         "South operator": replace(OPERATOR, tenant="south", subject="south/op-1")}


class Demo:
    def __init__(self, fixture):
        self.fixture = fixture
        self.docs = deepcopy(fixture["documents"])
        self.history = []
        self.updated = False
        self.revoked = False
        self.queue = MockQueue(fixture["case"])
        self.user = "North operator"
        self.proposal = None
        self.outcome = ""
        self.token = secrets.token_urlsafe()

    def actor(self):
        actor = USERS[self.user]
        if self.revoked and actor.subject == REVIEWER.subject:
            return replace(actor, grants=frozenset())
        return actor

    def act(self, form):
        if form.get("token") != self.token:
            raise ValueError("This view has expired. Reload the workspace.")
        action = form.get("action")
        if action == "switch" and form.get("user") in USERS:
            self.user = form["user"]
        elif action == "reset":
            self.__init__(self.fixture)
        else:
            actor = self.actor()
            docs = self.docs
            evidence = retrieve(docs, self.queue.case, actor)
            if not evidence or self.outcome:
                raise ValueError("Action unavailable.")
            if action == "propose" and self.proposal is None:
                self.proposal = propose(self.queue.case, docs, actor)
                self.history.append(f"{actor.name} proposed {self.proposal.destination} using {evidence['id']} v{evidence['version']} under {actor.tenant}/{evidence['group']} access.")
            elif action == "revoke" and self.proposal and actor.subject == REVIEWER.subject:
                self.revoked = True
                self.history.append("Simulated grant revocation: North reviewer lost case access.")
            elif action == "update" and self.proposal and not self.updated and self.user == "North reviewer":
                evidence["version"] += 1
                self.updated = True
                self.history.append(f"Simulated source update: {evidence['id']} now at v{evidence['version']}.")
            elif action in ("approve", "reject") and self.proposal:
                try:
                    self.outcome = self.queue.apply_review(self.proposal, actor, docs, action == "approve")
                except ValueError as exc:
                    self.history.append(f"Review blocked: {exc}. Return to North operator for a fresh proposal.")
                    self.proposal = None
                else:
                    self.history.append(f"{actor.name}: {self.outcome}. Mock writes: {len(self.queue.receipts)}.")
            else:
                raise ValueError("Action unavailable.")
        self.token = secrets.token_urlsafe()

    def page(self, message=""):
        def form(body):
            return f'<form method="post"><input type="hidden" name="token" value="{self.token}">{body}</form>'

        def button(action, label):
            return f'<button name="action" value="{action}">{label}</button>'

        options = "".join(f'<option{" selected" if name == self.user else ""}>{name}</option>' for name in USERS)
        switch = form(f'<label>Demo identity <select name="user">{options}</select></label> ' + button("switch", "Switch user"))
        reset = form(button("reset", "Restart demo"))
        actor = self.actor()
        case = self.queue.case
        try:
            doc = retrieve(self.docs, case, actor)
        except PermissionError:
            body = "<article><h2>Case access denied</h2><p>Your current identity has no access to this case.</p></article>"
        else:
            citation = (f'<details><summary>{escape(doc["id"])} · version {doc["version"]}</summary>'
                        f'<blockquote>{escape(doc["text"])}</blockquote>Access group · {escape(doc["group"])}</details>'
                        if doc else "<p>No authorized evidence matches this request.</p>")
            controls = ""
            if not self.outcome and self.proposal and "approve" in actor.grants:
                controls = form(button("approve", "Approve action") + button("reject", "Reject"))
                controls += form(button("revoke", "Simulate reviewer access revocation"))
                if not self.updated:
                    controls += form(button("update", "Simulate source update"))
            elif not self.proposal and doc and "propose" in actor.grants:
                controls = form(button("propose", "Propose routing"))
            state = self.outcome or ("Awaiting North reviewer" if self.proposal else "Awaiting North operator")
            route = f'<p>Proposed destination · <strong>{escape(self.proposal.destination)}</strong></p>' if self.proposal else ""
            roi = "<p>Approve a routing action to see the synthetic pilot projection.</p>"
            if self.outcome and not self.queue.receipts:
                roi = "<p>Action rejected. No write or ROI projection for this run.</p>"
            if self.queue.receipts:
                hours, cost, benefit = projection(self.fixture["pilot"])
                roi = (f'<p class="metric">{(benefit-cost)/cost:.0%}</p><p>Projected 12-month cash ROI</p>'
                       f'<p>{hours:g} capacity hours/month · {benefit:,.0f} annual assumed avoided spend · {cost:,.0f} first-year cost</p>')
            body = f"""<article><small>CASE WORKSPACE</small><h2>{escape(case['id'])} · {escape(case['query'].title())}</h2>
<p>Current queue · <strong>{escape(case['queue'])}</strong> &nbsp; | &nbsp; Version {case['version']}</p>
<h3>Cited evidence</h3>{citation}</article><section><article><small>HUMAN REVIEW</small><h2>{escape(state)}</h2>
{route}{controls}<p>Mock system writes · {len(self.queue.receipts)}</p></article>
<article><small>PILOT ECONOMICS</small><h2>ROI projection</h2>{roi}</article></section>"""
            entries = "".join(f"<li>{escape(event)}</li>" for event in self.history)
            body += "<article><h2>Decision history</h2>" + (f"<ol>{entries}</ol>" if entries else "<p>Awaiting the first proposal.</p>") + "</article>"
        excerpts = json.dumps(sources(self.docs, actor)).replace("<", "\\u003c")
        server_disabled = "" if os.getenv("OPENAI_API_KEY") and os.getenv("OPENAI_MODEL") else " disabled"
        panel = f"""<article id="rag" data-server="true"><h2>Ask the knowledge base</h2>
<p>Search passages available to {escape(self.user)} across this tenant's knowledge base.</p>
<label>Question <input maxlength="500" value="Where do specialist review requests go?"></label>
<label>Answer mode <select><option value="offline">Offline passage search</option>
<option value="browser">Browser LLM · FLAN-T5 Small (first-use download)</option>
<option value="server"{server_disabled}>Server LLM (OpenAI)</option></select></label>
<button type="button">Ask question</button><p><output aria-live="polite"></output></p>
<script type="application/json">{excerpts}</script></article><script src="rag.js" defer></script>"""
        return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Workflow review desk</title><link rel="stylesheet" href="/style.css"><main><header><div><small>SOFTWARE FACTORY AI PLAYBOOK</small>
<h1>Workflow review desk</h1></div>{reset}</header><aside>{switch}<span>Synthetic data · local session</span></aside>
<p><a href="factory.html">Walk through a software release</a> · <a href="conformance.html">Trace a lost acknowledgement</a></p><p role="status">{escape(message)}</p>{body}{panel}</main></html>"""


def snapshot(demo):
    state = dict(fixture=demo.fixture, docs=demo.docs, case=demo.queue.case, user=demo.user,
                 outcome=demo.outcome, history=demo.history, updated=demo.updated, revoked=demo.revoked,
                 proposal=asdict(demo.proposal) if demo.proposal else None,
                 receipts=[[asdict(key), value] for key, value in demo.queue.receipts.items()])
    state["retry_token"] = getattr(demo, "retry_token", None)
    state["token"] = demo.token
    return json.dumps(state)


def restore(db, fixture, desk=1):
    row = db.execute("SELECT payload FROM session WHERE id=?", (desk,)).fetchone()
    if row is None:
        return Demo(fixture)
    state = json.loads(row[0])
    demo = Demo(state["fixture"])
    demo.retry_token = state.get("retry_token")
    demo.token = state.get("token", demo.token)
    demo.docs, demo.user, demo.history = state["docs"], state["user"], state["history"]
    demo.updated, demo.outcome = state["updated"], state["outcome"]
    demo.revoked = state.get("revoked", False)
    demo.queue.case = state["case"]
    demo.queue.receipts = {Proposal(**key): value for key, value in state["receipts"]}
    demo.proposal = Proposal(**state["proposal"]) if state["proposal"] else None
    return demo


class WorkflowServer(ThreadingHTTPServer):
    request_queue_size = 128
    daemon_threads = False

    def __init__(self, address, path, checkpoint=lambda phase: None):
        super().__init__(address, Handler)
        self.writer = ReceiptWriter(path, checkpoint)
        self.fixture = json.loads((ROOT / "demo_fixture.json").read_text(encoding="utf-8"))
        self.desks = {}
        self.registry_lock = Lock()

    def desk(self, key):
        with self.registry_lock:
            if key not in self.desks:
                with closing(sqlite3.connect(self.writer.path)) as db:
                    self.desks[key] = [Lock(), restore(db, self.fixture, key)]
            return self.desks[key]

    def server_close(self):
        super().server_close()
        self.writer.close()


class Handler(BaseHTTPRequestHandler):
    def select_desk(self):
        key = self.headers.get("X-Demo-Desk", "1")
        if not key.isascii() or not key.isdecimal() or len(key) > 9:
            raise ValueError("Invalid desk ID")
        return int(key)

    def respond(self, status, content, mime):
        payload = content.encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        if self.path == "/":
            try:
                demo = self.server.desk(self.select_desk())[1]
            except ValueError:
                return self.send_error(400)
            self.respond(200, demo.page(), "text/html")
        elif self.path == "/style.css":
            self.respond(200, (ROOT / "web_demo.css").read_text(), "text/css")
        elif self.path == "/factory.html":
            self.respond(200, (ROOT / "docs/factory.html").read_text(encoding="utf-8"), "text/html")
        elif self.path == "/conformance.html":
            from conformance import walkthrough
            self.respond(200, walkthrough(), "text/html")
        elif self.path == "/rag.js":
            self.respond(200, (ROOT / "rag.js").read_text(encoding="utf-8"), "text/javascript")
        else:
            self.send_error(404)

    def do_POST(self):
        try:
            key = self.select_desk()
        except ValueError:
            return self.send_error(400)
        desk = self.server.desk(key)
        if self.path == "/ask":
            demo = desk[1]
            try:
                size = int(self.headers.get("Content-Length", 0))
                if not 0 < size <= 4096:
                    return self.send_error(400)
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict) or data.get("token") != demo.token:
                    return self.send_error(409)
                question = data.get("question")
                if not isinstance(question, str) or not 0 < len(question.strip()) <= 500:
                    return self.send_error(400)
            except (ValueError, UnicodeError):
                return self.send_error(400)
            if not (os.getenv("OPENAI_API_KEY") and os.getenv("OPENAI_MODEL")):
                return self.send_error(503)
            try:
                from openai import OpenAI
                doc = ask_openai(question, demo.docs, demo.actor(), os.environ["OPENAI_MODEL"],
                                 OpenAI(timeout=30, max_retries=0))
            except Exception:
                return self.send_error(502, "Model response unavailable")
            if desk[1] is not demo:
                return self.send_error(409)
            return self.respond(200, json.dumps({"source": doc}), "application/json")
        if self.path != "/":
            return self.send_error(404)
        fields = parse_qs(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode())
        ack = None
        batch_size = None
        try:
            form = {name: values[0] for name, values in fields.items()}
            with desk[0]:
                current = desk[1]
                token = form.get("token")
                replay = token and token == getattr(current, "retry_token", None) and form.get("action") == "approve"
                if not replay:
                    candidate = deepcopy(current)
                    candidate.act(form)
                    approved = form.get("action") == "approve" and bool(candidate.queue.receipts)
                    candidate.retry_token = token if approved else None
                    receipt = (token, candidate.outcome) if approved else None
                    batch_size = self.server.writer.save(key, snapshot(candidate), receipt)
                    desk[1] = candidate
                if replay or approved:
                    ack = desk[1].outcome
        except (ValueError, PermissionError) as exc:
            return self.respond(409, desk[1].page(str(exc)), "text/html")
        self.send_response(303)
        self.send_header("Content-Length", "0")
        if ack:
            self.send_header("X-Demo-Receipt", ack)
        if batch_size:
            self.send_header("X-Commit-Size", str(batch_size))
        self.send_header("Location", "/")
        self.end_headers()
        if ack:
            self.server.writer.checkpoint("after_http_ack")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--db", default="review-desk.sqlite", help="SQLite session file")
    args = parser.parse_args()
    with WorkflowServer(("127.0.0.1", args.port), args.db) as server:
        print(f"Open http://127.0.0.1:{server.server_port}/", flush=True)
        server.serve_forever()
