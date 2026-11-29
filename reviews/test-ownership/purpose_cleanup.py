"""Remove reviewed snapshots through native edits, preserving a review receipt.

This one-time review operation does not interpret SysML. OpenSysML discovers case
identities, locates declarations and checks references after each deletion batch.
The receipt distinguishes deletion from migration; no replacement is invented.
"""

import argparse
import hashlib
import json
from pathlib import Path

from inventory import ROOT, scan
from tests.native_regressions import discover_cases
from tools.boat_analysis.model.runtime import load_model, source_files, parse_model

HERE = ROOT / "reviews/test-ownership"
POLICY = "engineering-purpose-2026-11-28"
PLAN = {
    "BlueDogRegressionRequirementPresentation": None,
    "BlueDogRegressionRequirementPresentationScenarios": (
        "normalOrder",
        "trafficOrder",
        "recoveryOrder",
        "trafficParticipant",
        "missionParticipants",
    ),
    "BlueDogRegressionDecisionRecords": (
        "reviewedScope",
        "actualEvidenceOpen",
        "allocationReviewsOpen",
    ),
    "BlueDogRegressionRequirementQueries": (
        "navigationRuleApplicability",
        "navigationRuleBaseline",
        "navigationEntryEvidence",
        "operatorSafetyIntervention",
        "navigationAdjudication",
        "capsizeResilience",
        "vegetationResilience",
        "serviceability",
        "wetElectricalIntegrity",
        "closureInventory",
    ),
}
REASON = (
    "Freezes existing counts, text, names, relationship endpoints, descriptive "
    "scenario topology or current evidence status. It neither executes the "
    "engineering behavior nor establishes an independent acceptance criterion. "
    "The authoritative declarations remain; this duplicate expectation is deleted."
)


def main():
    """Validate all deletions in memory before writing any maintained model file."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--receipt", default="purpose-cleanup")
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text()) if args.plan else PLAN
    receipt = ROOT / "build/analysis" / (args.receipt + ".json")
    assert not receipt.exists(), "Review operation already applied"
    model = load_model()
    before = {row.element.id: row for row in discover_cases(model)}
    sources = tuple((str(p), p.read_text("utf-8")) for p in source_files())
    original = dict(sources)
    deleted = {
        identity
        for identity in before
        if any(
            identity.startswith(owner + "::")
            if members is None
            else identity in {owner + "::" + name for name in members}
            for owner, members in plan.items()
        )
    }
    ledger_path = HERE / "native-dispositions.json"
    native_ledger = json.loads(ledger_path.read_text()) if ledger_path.exists() else {}
    documents = {
        package.id: name
        for name, root in zip(model.documents, model.roots, strict=True)
        for package in root.children()
        if package.kind == "package"
    }
    for identity, row in before.items():
        if identity in native_ledger and identity not in deleted:
            continue
        source = documents[identity.split("::", 1)[0]]
        native_ledger[identity] = dict(
            source=Path(source).relative_to(ROOT).as_posix(),
            sha256=hashlib.sha256(original[source].encode()).hexdigest(),
            purpose=row.cells[3][0],
            disposition="deleted" if identity in deleted else "pending",
            reason=REASON
            if identity in deleted
            else "Requires engineering-purpose review; prior migration is not evidence of justification.",
        )
        if identity in deleted:
            native_ledger[identity]["purposeReview"] = POLICY
    for owner, members in plan.items():
        targets = (
            (owner,) if members is None else tuple(owner + "::" + x for x in members)
        )

        # The pinned editor targets the first document. Native root identities
        # already locate it; avoid a redundant full parse just to find it again.
        document = documents[owner]
        ordered = tuple(s for s in sources if s[0] == document) + tuple(
            s for s in sources if s[0] != document
        )
        editor = parse_model(ordered, strict=True).edit()
        for target in targets:
            editor.delete(target)
        result = editor.apply()
        rewritten = {d.name: d.content for d in result.documents}
        assert rewritten and set(rewritten) <= original.keys()
        sources = tuple((p, rewritten.get(p, text)) for p, text in sources)
        print("Native deletion validated:", owner, flush=True)
    candidate = parse_model(sources, strict=True)
    assert not candidate.diagnostics, candidate.diagnostics
    after = {row.element.id for row in discover_cases(candidate)}
    assert after == before.keys() - deleted
    changed = {path: text for path, text in sources if original[path] != text}
    # Preserve reviewed original sources in a generated receipt, not another
    # maintained copy of engineering expectations.
    payload = dict(
        policy=POLICY,
        beforeModelHash=model.hash,
        afterModelHash=candidate.hash,
        deletedCases=sorted(deleted),
        beforePython=scan(),
        originalDocuments={p: original[p] for p in changed},
        remainingNativeCases=len(after),
    )
    for path, text in changed.items():
        target = Path(path)
        assert target.read_text("utf-8") == original[path]
        if text.strip():
            target.write_text(text, encoding="utf-8")
        else:
            assert target.resolve().is_relative_to((ROOT / "models").resolve())
            target.unlink()
    (HERE / "native-dispositions.json").write_text(
        json.dumps(native_ledger, indent=2) + "\n", encoding="utf-8"
    )
    receipt.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(
        f"Deleted {len(deleted)} native snapshot cases; {len(after)} native cases still require review.",
        flush=True,
    )


if __name__ == "__main__":
    main()
