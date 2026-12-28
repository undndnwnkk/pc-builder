import json
from pathlib import Path

from pc_builder.db import search_by_meaning
from pc_builder.validator import load_catalog

CASES = Path(__file__).resolve().parent / "search_cases.json"
LANGUAGES = ["ru", "en"]

def check_expected_ids(cases: list[dict]) -> None:
    catalog = load_catalog()
    known = {component.id for components in catalog.components.values() for component in components}
    for case in cases:
        unknown = [id for id in case["expected"] if id not in known]
        if unknown:
            raise ValueError(f"case {case["id"]}: ids not in catalog: {" ".join(unknown)}")

def main() -> None:
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    check_expected_ids(cases)

    hits1 = {language: 0 for language in LANGUAGES}
    hits3 = {language: 0 for language in LANGUAGES}

    for case in cases:
        for language in LANGUAGES:
            query = case[f"query_{language}"]
            rows = search_by_meaning(query, case["category"], case["max_price"])
            found = [row["id"] for row in rows]

            hit1 = found[0] in case["expected"] if found else False
            hit3 = any(id in case["expected"] for id in found)
            hits1[language] += hit1
            hits3[language] += hit3

            if not hit3:
                print(f"FAIL {case["id"]} [{language}]: {query}")
                print(f"  expected: {" ".join(case["expected"])}")
                print("  found:")
                for row in rows:
                    print(f"    {row["distance"]:.3f}  {row["id"]}")
                print()

    print(f"{"":<6}{"hit@1":<8}hit@3")
    for language in LANGUAGES:
        score1 = f"{hits1[language]}/{len(cases)}"
        score3 = f"{hits3[language]}/{len(cases)}"
        print(f"{language:<6}{score1:<8}{score3}")

if __name__ == "__main__":
    main()
