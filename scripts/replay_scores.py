"""Rebuild the gold reference and replay the two scorers without model inference."""
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def require_same(left, right):
    if left.read_bytes() != right.read_bytes():
        raise RuntimeError(f"{left.name} differs from {right.relative_to(ROOT)}")

def run(*args):
    subprocess.run([sys.executable, *map(str,args)], cwd=ROOT, check=True)

def replay():
    with tempfile.TemporaryDirectory(prefix="clinical-score-replay-") as tmp:
        first, review = Path(tmp)/"first", Path(tmp)/"review"
        first.mkdir()
        review.mkdir()
        shutil.copyfile(ROOT/"responses/initial.jsonl", first/"responses.jsonl")
        shutil.copyfile(ROOT/"responses/self_review.jsonl", review/"review_responses.jsonl")
        run(ROOT/"scripts/run_semantic_benchmark.py", first, "--score-only")
        require_same(first/"gold.json", ROOT/"input/gold.json")
        require_same(first/"reference_label_audit.json", ROOT/"input/reference_label_audit.json")
        require_same(first/"summary.csv", ROOT/"results/initial_summary.csv")
        run(ROOT/"scripts/run_self_review_benchmark.py", first, review, "--score-only")
        require_same(review/"review_summary.csv", ROOT/"results/review_summary.csv")
        with (review/"review_summary.csv").open(newline="") as f:
            rows = list(csv.DictReader(f))
        overall = [x for x in rows if x["field"]=="all"]
        assert len(overall)==16 and sum(int(x["requests"]) for x in overall)==1792
        assert sum(int(x["valid_json"]) for x in overall)==1791
        g = json.loads((first/"gold.json").read_text())
        print(f"{len(g)} synthetic cases; 896 initial answers; 1,792 self-reviews.")
        print("Gold, label audit and both score summaries match the archived results byte for byte.")
        print("No model inference performed.")

if __name__=="__main__":
    replay()
