"""
Picks a small, balanced subset of the dataset for quick evaluation runs.
Output: dataset/eval_set.json (ordered: process documents in this order,
so the original claim is seen before its duplicate).

Run LAST (reads dataset/metadata.json).
"""

import json, os

OUT = os.environ.get("DOC_OUT_DIR", "dataset")


def main():
    with open(os.path.join(OUT, "metadata.json"), encoding="utf-8") as f:
        meta = json.load(f)
    by_id = {m["doc_id"]: m for m in meta}

    picked = []

    def take(pred, n):
        got = 0
        for m in meta:
            if got == n:
                break
            if m["doc_id"] not in picked and pred(m):
                picked.append(m["doc_id"])
                got += 1

    clean = lambda m: m["expected_decision"] == "APPROVE" and not m["edge_flags"]

    # the original of the duplicated claim must come before its copy
    for m in meta:
        if m["fraud_reason"] == "duplicate_claim":
            picked.append(m["doc_id"].replace("_dup", ""))

    take(lambda m: m["fraud_label"], 6)                                   # every fraud type
    take(lambda m: "tampered_id" in m["edge_flags"], 2)
    take(lambda m: "expired_id" in m["edge_flags"], 2)
    take(lambda m: "expiring_soon_id" in m["edge_flags"], 1)              # approve-with-flag
    take(lambda m: m["category"] == "claim_forms" and "missing_fields" in m["edge_flags"], 2)
    take(lambda m: "uncovered_procedure" in m["edge_flags"], 2)
    take(lambda m: m["category"] == "prescriptions" and m["expected_decision"] == "REJECT", 1)
    take(lambda m: m["blur_simulated"] and m["category"] != "unknown", 2)
    take(lambda m: m["category"] == "unknown", 2)
    for cat in ("claim_forms", "id_documents", "discharge_summaries",
                "prescriptions", "policy_amendments"):
        take(lambda m, cat=cat: m["category"] == cat and clean(m), 2)

    keep = ("doc_id", "category", "case_cluster_id", "file_path",
            "expected_decision", "decision_reason", "fraud_reason", "edge_flags")
    out = [{k: by_id[d].get(k) for k in keep} for d in picked]

    with open(os.path.join(OUT, "eval_set.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    counts = {}
    for e in out:
        counts[e["expected_decision"]] = counts.get(e["expected_decision"], 0) + 1
    print(f"eval_set.json  {len(out)} documents  {counts}")


if __name__ == "__main__":
    main()
