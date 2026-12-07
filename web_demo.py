"""Single-presenter synthetic demo. Start with python web_demo.py."""
import argparse
import json
import secrets
from dataclasses import replace
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs

from workflow_demo import MockQueue, OPERATOR, REVIEWER, projection, propose, retrieve

ROOT = Path(__file__).resolve().parent
USERS = {"North operator": OPERATOR, "North reviewer": REVIEWER,
         "South operator": replace(OPERATOR, tenant="south")}


class Demo:
    def __init__(self, fixture):
        self.fixture = fixture
        self.queue = MockQueue(fixture["case"])
        self.user = "North operator"
        self.proposal = None
        self.outcome = ""
        self.token = secrets.token_urlsafe()

    def act(self, form):
        if form.get("token") != self.token:
            raise ValueError("This view has expired. Reload the workspace.")
        action = form.get("action")
        if action == "switch" and form.get("user") in USERS:
            self.user = form["user"]
        elif action == "reset":
            self.__init__(self.fixture)
        else:
            actor = USERS[self.user]
            docs = self.fixture["documents"]
            evidence = retrieve(docs, self.queue.case, actor)
            if not evidence or self.outcome:
                raise ValueError("Action unavailable.")
            if action == "propose" and self.proposal is None:
                self.proposal = propose(self.queue.case, docs, actor)
            elif action in ("approve", "reject") and self.proposal:
                if "approve" not in actor.grants or actor.name == self.proposal.proposer:
                    raise PermissionError("An independent reviewer must decide.")
                self.outcome = self.queue.apply_review(self.proposal, actor, docs, action == "approve")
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
        actor = USERS[self.user]
        case = self.queue.case
        try:
            doc = retrieve(self.fixture["documents"], case, actor)
        except PermissionError:
            body = "<article><h2>Case access denied</h2><p>This case belongs to a different tenant.</p></article>"
        else:
            citation = (f'<details><summary>{escape(doc["id"])} · version {doc["version"]}</summary>'
                        f'<blockquote>{escape(doc["text"])}</blockquote>Access group · {escape(doc["group"])}</details>'
                        if doc else "<p>No authorized evidence matches this request.</p>")
            controls = ""
            if not self.outcome and self.proposal and "approve" in actor.grants:
                controls = form(button("approve", "Approve action") + button("reject", "Reject"))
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
        return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Workflow review desk</title><link rel="stylesheet" href="/style.css"><main><header><div><small>FDE WORKFLOW PLAYBOOK</small>
<h1>Workflow review desk</h1></div>{reset}</header><aside>{switch}<span>Synthetic data · local session</span></aside>
<p role="status">{escape(message)}</p>{body}</main></html>"""


class Handler(BaseHTTPRequestHandler):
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
            self.respond(200, self.server.demo.page(), "text/html")
        elif self.path == "/style.css":
            self.respond(200, (ROOT / "web_demo.css").read_text(), "text/css")
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path != "/":
            return self.send_error(404)
        fields = parse_qs(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode())
        try:
            self.server.demo.act({key: values[0] for key, values in fields.items()})
        except (ValueError, PermissionError) as exc:
            return self.respond(409, self.server.demo.page(str(exc)), "text/html")
        self.send_response(303)
        self.send_header("Location", "/")
        self.end_headers()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    with HTTPServer(("127.0.0.1", parser.parse_args().port), Handler) as server:
        server.demo = Demo(json.loads((ROOT / "demo_fixture.json").read_text(encoding="utf-8")))
        print(f"Open http://127.0.0.1:{server.server_port}/", flush=True)
        server.serve_forever()
