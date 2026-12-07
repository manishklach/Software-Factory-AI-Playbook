"""Replay synthetic workflow cases against a configurable evidence policy."""
import argparse
import json
from pathlib import Path


def recommend(policy, case):
    routes = policy["routes"]
    missing = [name for name in policy["required"] if not case["evidence"].get(name)]
    if missing:
        return routes["missing"], "Missing evidence: " + ", ".join(missing)
    if case["conflict"]:
        return routes["conflict"], "Reviewer must reconcile conflicting evidence."
    return routes["ready"], "Evidence supplied: " + ", ".join(case["evidence"].values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", nargs="?", type=Path,
                        default=Path(__file__).with_name("example.json"))
    data = json.loads(parser.parse_args().fixture.read_text(encoding="utf-8-sig"))
    cases = data["cases"]
    if not cases:
        parser.error("Supply at least one labeled case.")
    passed = 0
    for case in cases:
        route, reason = recommend(data["policy"], case)
        matches = route == case["expected"]
        passed += matches
        print(case["id"], route, reason, "PASS" if matches else f"FAIL expected {case['expected']}", sep=" | ")
    print(f"{passed}/{len(cases)} matched expected routes")
    return int(passed != len(cases))


if __name__ == "__main__":
    raise SystemExit(main())
