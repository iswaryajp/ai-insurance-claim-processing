import json
import sys

from app.agents.classifier import classify_document

CATEGORY_TO_TYPE = {
    "claim_forms": "CLAIM_FORM",
    "id_documents": "ID_DOCUMENT",
    "discharge_summaries": "DISCHARGE_SUMMARY",
    "prescriptions": "PRESCRIPTION",
    "policy_amendments": "POLICY_AMENDMENT",
    "unknown": "UNKNOWN",
}


def main() -> None:
    source = "dataset/metadata.json" if "--all" in sys.argv else "dataset/eval_set.json"
    with open(source, encoding="utf-8") as f:
        docs = json.load(f)

    # --limit N: take documents from each category in turn, so even a small
    # run covers every document type.
    if "--limit" in sys.argv:
        limit = int(sys.argv[sys.argv.index("--limit") + 1])
        by_category: dict[str, list[dict]] = {}
        for doc in docs:
            by_category.setdefault(doc["category"], []).append(doc)
        picked: list[dict] = []
        while len(picked) < min(limit, len(docs)):
            for group in by_category.values():
                if group and len(picked) < limit:
                    picked.append(group.pop(0))
        docs = picked

    correct = 0
    for number, doc in enumerate(docs, start=1):
        expected = CATEGORY_TO_TYPE[doc["category"]]
        result = classify_document(doc["file_path"])
        got = result.doc_type.value
        ok = got == expected
        correct += ok
        print(
            f"{number:>3}/{len(docs)} {'OK  ' if ok else 'MISS'} {doc['doc_id']:<30} "
            f"expected={expected:<18} got={got:<18} "
            f"conf={result.confidence:.2f} legible={result.legible}"
        )

    print(f"\nAccuracy: {correct}/{len(docs)} = {correct / len(docs):.0%}")


if __name__ == "__main__":
    main()