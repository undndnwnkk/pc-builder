import json
from pathlib import Path
from collections import defaultdict
import time

from evals.scoring import score
from pc_builder.request_parser import parse_request, parse_request_local
from pc_builder.request_parser import ParseError, LLMError

CASES = Path(__file__).resolve().parent / "cases.json"
MODELS = {
    "claude": parse_request,
    "ollama": parse_request_local
}
FIELDS = ["budget_from", "budget_to", "goals", "resolution", "refresh_rate_hz", "games", "should_ask"]

def main() -> None:
    cases = json.loads(CASES.read_text(encoding = "utf-8"))

    for name, model in MODELS.items():
        print("=== TESTING MODEL:", name)
        passed: dict[str, int] = defaultdict(int)

        for case in cases:
            start = time.perf_counter()
            response = None
            try:
                response = model(case["text"])
                result = score(case["expected"], response)
            except LLMError as e:
                print(f"{case["id"]}: {e}")
                result = {f: False for f in FIELDS}
            elapsed = time.perf_counter() - start

            for field, ok in result.items():
                passed[field] += ok
            marks = "  ".join(f"{f}={'ok' if result[f] else 'FAIL'}" for f in FIELDS)
            print(f"{case['id']:<14} {marks}   {elapsed:.1f}s")

            if response is not None and not all(result.values()):
                print(f"expected={case["expected"]}, got={response}")

        print()
        for f in FIELDS:
            print(f"{f:<10} {passed[f]}/{len(cases)} ({passed[f] / len(cases):.0%})")
        print("total:", sum(passed.values()), "/", len(cases) * len(FIELDS))
        
if __name__ == "__main__":
    main()