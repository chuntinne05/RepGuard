"""Run a local release-evidence demo on two bundled shipping-fee functions."""

from hashlib import sha256
from inspect import getsource
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


def proposed_fee(subtotal):
    return 0 if subtotal > 500_000 else 30_000


def corrected_fee(subtotal):
    return 0 if subtotal >= 500_000 else 30_000


def digest(content):
    return sha256(content).hexdigest()


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def openssl(*args):
    return subprocess.run(("openssl", *map(str, args)), capture_output=True, check=False)


def checked_openssl(*args):
    result = openssl(*args)
    result.check_returncode()


def run_checks(implementation, cases):
    return [{"subtotal": amount, "expected": expected, "actual": implementation(amount)}
            for amount, expected in cases]


def issue_record(implementation, checks, policy):
    return encode({
        "artifact_sha256": digest(getsource(implementation).encode()),
        "policy_sha256": policy,
        "checks": checks,
    })


def verdict(receipt, signature, public_key, artifact, policy, cases):
    if receipt is None or signature is None:
        return "needs_evidence"
    verified = openssl("pkeyutl", "-verify", "-pubin", "-rawin", "-inkey", public_key,
                       "-in", receipt, "-sigfile", signature)
    if verified.returncode:
        return "invalid_signature"
    record = json.loads(receipt.read_bytes())
    if record["artifact_sha256"] != artifact or record["policy_sha256"] != policy:
        return "evidence_scope_mismatch"
    checks = record["checks"]
    if [(row["subtotal"], row["expected"]) for row in checks] != list(cases):
        return "needs_evidence"
    if any(row["actual"] != row["expected"] for row in checks):
        return "confirmed_failure"
    return "eligible_for_review"


def example():
    baseline = ((200_000, 30_000), (600_000, 0))
    cases = (*baseline, (500_000, 0))
    policy = digest(encode(cases))
    invalid_policy = digest(encode(baseline))
    original_checks = run_checks(proposed_fee, cases)
    fixed_checks = run_checks(corrected_fee, cases)
    assert all(row["actual"] == row["expected"] for row in original_checks[:len(baseline)])
    witness = original_checks[-1]
    assert witness["actual"] != witness["expected"]

    with TemporaryDirectory() as folder:
        root = Path(folder)
        verifier_key, other_key = (root / name for name in ("verifier.pem", "other.pem"))
        public_key = root / "verifier-public.pem"
        for key in (verifier_key, other_key):
            checked_openssl("genpkey", "-algorithm", "ED25519", "-out", key)
        checked_openssl("pkey", "-in", verifier_key, "-pubout", "-out", public_key)

        def signed(name, implementation, checks, key=verifier_key):
            receipt, signature = root / f"{name}.json", root / f"{name}.sig"
            receipt.write_bytes(issue_record(implementation, checks, policy))
            checked_openssl("pkeyutl", "-sign", "-rawin", "-inkey", key, "-in", receipt, "-out", signature)
            return receipt, signature

        original = signed("original", proposed_fee, original_checks)
        fixed = signed("corrected", corrected_fee, fixed_checks)
        alternate_signer = signed("alternate", corrected_fee, fixed_checks, key=other_key)
        partial = signed("partial", corrected_fee, fixed_checks[:len(baseline)])
        proposed_digest = digest(getsource(proposed_fee).encode())
        corrected_digest = digest(getsource(corrected_fee).encode())
        scenarios = (
            ("missing_runner_evidence", (None, None), proposed_digest, policy, "needs_evidence"),
            ("receipt_from_other_signer", alternate_signer, corrected_digest, policy, "invalid_signature"),
            ("stale_receipt_for_other_code", fixed, proposed_digest, policy, "evidence_scope_mismatch"),
            ("stale_receipt_for_other_policy", fixed, corrected_digest, invalid_policy, "evidence_scope_mismatch"),
            ("incomplete_suite", partial, corrected_digest, policy, "needs_evidence"),
            ("verified_boundary_failure", original, proposed_digest, policy, "confirmed_failure"),
            ("corrected_code_with_verified_evidence", fixed, corrected_digest, policy, "eligible_for_review"),
        )
        results = {}
        for name, (receipt, signature), artifact, expected_policy, expected in scenarios:
            actual = verdict(receipt, signature, public_key, artifact, expected_policy, cases)
            if actual != expected:
                raise AssertionError((name, actual, expected))
            results[name] = actual
    return {"base_tests_passed": len(baseline), "witness": witness, "scenarios": results}


if __name__ == "__main__":
    print(json.dumps(example(), indent=2))
