"""Run versions A and B on a question set. Safe to stop and restart: finished answers are kept.

python -m plausibly_wrong.run dev A 1            one run of version A on the development questions
python -m plausibly_wrong.run hidden AB 3        the final test
"""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from . import ROOT
from .analyst import MODEL, draft, system_prompt

WORKERS = 6


def load(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


def questions(split):
    return json.loads((ROOT / "questions" / f"{split}.json").read_text(encoding="utf-8"))


def pool(jobs, fn, path, budget_s=None):
    """Run fn on each job, appending each result as it lands. Stops at the first few failures (such as a usage limit)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    t0, bad, n = time.time(), 0, 0
    with ThreadPoolExecutor(WORKERS) as ex, open(path, "a", encoding="utf-8", newline="\n") as f:
        futs = {ex.submit(fn, j): j for j in jobs}
        for fu in as_completed(futs):
            if fu.cancelled():
                continue
            try:
                f.write(json.dumps(fu.result(), ensure_ascii=False) + "\n")
                f.flush()
                n += 1
            except Exception as e:  # noqa: BLE001
                bad += 1
                print("FAILED", futs[fu], str(e)[:300], flush=True)
            if bad >= 5 or (budget_s and time.time() - t0 > budget_s):
                for x in futs:
                    x.cancel()
    print(f"{path.name}: {n} new, {bad} failed, {len(jobs) - n} left, {time.time() - t0:.0f} s", flush=True)


def main(split, versions="AB", runs=3, model=MODEL, budget_s=None, only=None):
    qs = [q for q in questions(split) if not only or q["id"] in only]
    tag = "" if model == MODEL else "_" + model.split("-")[1]
    path = ROOT / "results" / f"{split}{tag}_drafts.jsonl"
    done = {(r["id"], r["version"], r["run"]) for r in load(path)}
    for v in versions:
        system_prompt(v)        # build once, before the threads start
    jobs = [(q["id"], v, r) for r in range(1, int(runs) + 1) for v in versions for q in qs if (q["id"], v, r) not in done]
    text = {q["id"]: q["question"] for q in qs}

    def one(job):
        i, v, r = job
        return {"id": i, "version": v, "run": r, **draft(text[i], v, model)}
    pool(jobs, one, path, budget_s)


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1] if len(a) > 1 else "AB", a[2] if len(a) > 2 else 3, a[3] if len(a) > 3 else MODEL)
