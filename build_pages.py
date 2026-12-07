"""Export reachable synthetic demo screens for GitHub Pages."""
import json
import hashlib
import re
import shutil
from copy import deepcopy
from pathlib import Path

from web_demo import Demo, ROOT, USERS
from conformance import walkthrough


def filename(demo):
    stage = "pending" if demo.proposal else "initial"
    if demo.outcome:
        stage = "approved" if demo.queue.receipts else "rejected"
    if demo.updated or demo.revoked:
        stage += "-" + hashlib.sha256(json.dumps(demo.history).encode()).hexdigest()[:10]
    if stage == "initial" and demo.user == "North operator":
        return "index.html"
    return f"{stage}-{demo.user.lower().replace(' ', '-')}.html"


def export(output):
    output.mkdir(exist_ok=True)
    (output / "conformance.html").write_text(walkthrough(), encoding="utf-8")
    shutil.copyfile(ROOT / "rag.js", output / "rag.js")
    shutil.copyfile(ROOT / "docs" / "factory.html", output / "factory.html")
    shutil.copyfile(ROOT / "docs" / "fleet.html", output / "fleet.html")
    shutil.copyfile(ROOT / "web_demo.css", output / "style.css")
    pending = [Demo(json.loads((ROOT / "demo_fixture.json").read_text()))]
    visited = set()
    while pending:
        demo = pending.pop()
        name = filename(demo)
        if name in visited:
            continue
        visited.add(name)
        page = demo.page().replace('href="/style.css"', 'href="style.css"')
        page = page.replace('data-server="true"', 'data-server="false"')
        page = page.replace("Synthetic data · local session", "Synthetic data · simulated identities")
        page = page.replace("</main>", '<p><a href="fleet.html">Explore the 4,096-slot fleet architecture</a></p></main>')
        transitions = {}

        def add(action, user=None):
            target = deepcopy(demo)
            target.act({"token": target.token, "action": action, "user": user})
            transitions[user or action] = filename(target)
            pending.append(target)

        for action in re.findall(r'name="action" value="([^"]+)"', page):
            if action == "switch":
                for user in USERS:
                    add(action, user)
            else:
                add(action)
        # Each form navigates only to states reached by the local demo's action handler.
        script = """<script>
const routes = ROUTES;
document.addEventListener('submit', event => {
  event.preventDefault();
  const action = event.submitter.value;
  const key = action === 'switch' ? event.target.elements.user.value : action;
  window.location.assign(routes[key]);
});
</script>""".replace("ROUTES", json.dumps(transitions))
        page = re.sub(r'<input type="hidden" name="token" value="[^"]+">', "", page)
        (output / name).write_text(page.replace("</html>", script + "</html>"), encoding="utf-8")


if __name__ == "__main__":
    export(Path("_site"))
