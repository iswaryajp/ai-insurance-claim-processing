"""
Builds the reference data the KYC and Fraud agents query:
  dataset/members.json        one record per policyholder
  dataset/claim_history.json  previously paid claims per member

Run AFTER generate_docs.py (reads dataset/clusters.json).
"""

import json, os, random
from datetime import date, timedelta

OUT = os.environ.get("DOC_OUT_DIR", "dataset")
rng = random.Random(7)

# Routine services used for unremarkable past claims: (CPT, description, charge)
ROUTINE = [
    ("99213", "Office/outpatient visit, estab. patient, low complexity", 120.00),
    ("99214", "Office/outpatient visit, estab. patient, mod. complexity", 185.00),
    ("85025", "Blood count, complete (CBC) with auto differential WBC", 55.00),
    ("80053", "Comprehensive metabolic panel", 75.00),
    ("36415", "Collection of venous blood by venipuncture", 35.00),
    ("93000", "Electrocardiogram, routine ECG with at least 12 leads", 95.00),
    ("71046", "Radiologic examination, chest, 2 views", 110.00),
]


def main():
    with open(os.path.join(OUT, "clusters.json"), encoding="utf-8") as f:
        clusters = json.load(f)

    members, history = [], []
    seq = 0

    for c in clusters:
        treatment = date.fromisoformat(c["treatment_date"])

        members.append({
            "member_id":       c["patient_id"],
            "name":            c["name"],
            "dob":             c["dob"],
            "gender":          c["gender"],
            "address":         c["address"],
            "ssn_last4":       c["ssn"][-4:],
            "policy_number":   c["policy_number"],
            "plan":            c["plan"],
            "group_number":    c["group_number"],
            "policy_status":   "ACTIVE",
            # every policy started well before the 2025 treatment dates
            "policy_effective_date": date(rng.randint(2019, 2023), rng.randint(1, 12), 1).isoformat(),
            "riders":          [],
        })

        # 1-4 ordinary past claims, all at least 90 days before the current episode
        # so they never look like a duplicate, a readmission or a frequency spike.
        for _ in range(rng.randint(1, 4)):
            seq += 1
            svc = treatment - timedelta(days=rng.randint(90, 700))
            lines = rng.sample(ROUTINE, k=rng.randint(1, 3))
            history.append({
                "claim_number":  f"CLM-HIST-{seq:05d}",
                "member_id":     c["patient_id"],
                "policy_number": c["policy_number"],
                "claim_type":    "CMS1500",
                "service_from":  svc.isoformat(),
                "service_thru":  svc.isoformat(),
                "provider_npi":  c["npi"],
                "facility":      c["hospital"],
                "icd_primary":   c["icd_secondary"]["code"],
                "cpt_codes":     [l[0] for l in lines],
                "total_charge":  round(sum(l[2] for l in lines), 2),
                "status":        "PAID",
            })

        # Readmission case: the earlier inpatient stay (the dates printed on the
        # UB-04) is already on file, ending <30 days before the new procedure date.
        if c["fraud_reason"] == "readmission_30d":
            seq += 1
            history.append({
                "claim_number":  f"CLM-HIST-{seq:05d}",
                "member_id":     c["patient_id"],
                "policy_number": c["policy_number"],
                "claim_type":    "UB04",
                "service_from":  c["claim_from"],
                "service_thru":  c["claim_thru"],
                "provider_npi":  c["npi"],
                "facility":      c["hospital"],
                "icd_primary":   c["icd_primary"]["code"],
                "cpt_codes":     [],
                "total_charge":  3750.00,
                "status":        "PAID",
                "note":          "prior inpatient admission",
            })

    history.sort(key=lambda h: (h["member_id"], h["service_from"]))

    with open(os.path.join(OUT, "members.json"), "w", encoding="utf-8") as f:
        json.dump(members, f, indent=2)
    with open(os.path.join(OUT, "claim_history.json"), "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)

    print(f"members.json        {len(members)} members")
    print(f"claim_history.json  {len(history)} past claims")


if __name__ == "__main__":
    main()
