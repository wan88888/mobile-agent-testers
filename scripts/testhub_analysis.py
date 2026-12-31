"""Read-only TestHub metrics from bounded local report fields."""
from collections import Counter
from statistics import mean, median

LEVELS = ("blocker", "major", "minor", "cosmetic")
GOALS = ("yes", "partly", "no")
SUCCESS = ("", "finished", "verified", "ok", "receipt_verified", "site_checked")


def count(value):
    return value if type(value) is int and 0 <= value < 2**53 else None


def fields(data, section, names):
    source = data.get(section)
    return {key: count(source.get(key)) if isinstance(source, dict) else None for key in names}


def quality(row, facts, findings, trace):
    """Screens are observations, not a count of actions or a percentage of the app."""
    result = fields(facts, "screens", ("taken", "distinct", "unread", "actionsWithNoEffect",
                                      "longestWithNothingNew"))
    if row["platform"] in ("android", "ios"):
        result.update(fields(facts, "app", ("crashes", "notResponding")))
    result.update(fields(facts, "keptTraces", ("replayed", "broken")))
    result["saved"] = len(row["shots"])
    goal = findings.get("goal_reached")
    result["goal"] = goal.strip().lower() if isinstance(goal, str) and goal.strip().lower() in GOALS else None
    actions = count(findings.get("actions"))
    source = "report" if actions is not None else None
    smoke = row.get("smoke", {})
    if smoke.get("fixture"):
        result["verified"] = smoke["verified"]
    if smoke.get("steps"):
        actions = len(smoke["steps"])
        source = "inferred" if smoke["inferred"] else "log"
    elif actions is None and trace.get("schema") == "ecr.trace/0":
        steps = trace.get("steps")
        if isinstance(steps, list) and steps and all(
            isinstance(s, dict) and isinstance(s.get("action"), dict)
            and isinstance(s["action"].get("kind"), str) and s["action"]["kind"] for s in steps
        ):
            actions = len(steps)
            source = "trace"
    result.update(actions=actions, source=source)
    return result


def metrics(rows):
    # A partial sum could make a missing report look like an improvement.
    def combine(values, operation=sum):
        values = list(values)
        return operation(values) if values and None not in values else None

    def values(key):
        return (r.get("quality", {}).get(key) for r in rows)

    result = {key: combine(values(key)) for key in (
        "taken", "distinct", "unread", "actionsWithNoEffect", "crashes", "notResponding",
        "replayed", "broken", "saved")}
    result["longestWithNothingNew"] = combine(values("longestWithNothingNew"), max)
    result["score"] = combine((r["score"] for r in rows), mean)
    result["count"] = combine(r["count"] for r in rows)
    result["actions"] = combine(values("actions"), median)
    goals = list(values("goal"))
    result["goals"] = [goals.count(g) for g in GOALS] if goals and None not in goals else None
    severity = Counter(i["severity"].lower() for r in rows for i in r.get("issues", []))
    result["levels"] = ([severity[level] for level in LEVELS]
                        if result["count"] is not None and not severity.keys() - set(LEVELS) else None)
    return result


def issue_index(rows):
    index = {}
    for row in rows:
        for issue in row.get("issues", []):
            title = " ".join(issue["title"].split())
            if not title:
                return None
            entry = index.setdefault(title.casefold(), dict(title=title, evidence=[]))
            entry["evidence"].append(dict(name=row["name"], platform=row["platform"], index=row["index"],
                                          severity=issue["severity"].lower(),
                                          screens=[s for s in issue["screens"] if s in row["shots"]]))
    return index


def compare(a, b):
    """Pair unique testers on the same platform. Keep unmatched rows visible."""
    def key(row):
        return row["platform"], row["name"]

    sides = [run["rows"] for run in (a, b)]
    counts = [Counter(map(key, rows)) for rows in sides]
    shared = {k for k in counts[0] if all(k) and counts[0][k] == counts[1][k] == 1}
    selected = []
    output = []
    for run, rows in zip((a, b), sides):
        subset, people = [], []
        for i, row in enumerate(rows):
            matched = key(row) in shared
            if matched or not shared:
                subset.append(dict(row, index=i))
            person = {k: row.get(k) for k in ("name", "platform", "status", "score", "count", "quality")}
            person["matched"] = matched
            people.append(person)
        selected.append(subset)
        output.append(dict(id=run["id"], people=people, metrics=metrics(subset)))

    complete = bool(shared) and all(row["count"] is not None and row["status"] in SUCCESS
                                    and row["quality"].get("verified") is not False
                                    for rows in selected for row in rows)
    differences = None
    if complete:
        left, right = map(issue_index, selected)
        if left is not None and right is not None:
            def rank(title):
                levels = [e["severity"] for side in (left, right) if title in side
                          for e in side[title]["evidence"]]
                return min((LEVELS.index(s) for s in levels if s in LEVELS), default=4), title

            differences = {group: [dict(title=(right.get(t) or left[t])["title"],
                                        a=left[t]["evidence"] if t in left else [],
                                        b=right[t]["evidence"] if t in right else [])
                                   for t in sorted(keys, key=rank)]
                           for group, keys in (("onlyB", right.keys() - left.keys()),
                                               ("onlyA", left.keys() - right.keys()),
                                               ("both", left.keys() & right.keys()))}
    return dict(a=output[0], b=output[1], shared=len(shared), complete=complete, issues=differences)
