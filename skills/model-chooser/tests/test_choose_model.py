import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from choose_model import choose_model_from_available, infer_complexity

for task, want in {
    "Review the authentication and cryptography code": "critical",
    "Fix the authorization bypass vulnerabilities": "critical",
    "Refactoring the storage layer": "complex",
    "Add the author field to the page": "standard",
    "fix lint": "trivial",
}.items():
    assert infer_complexity(task) == want, (task, infer_complexity(task), want)
# no Tier 3 here: go up to opus, not down to haiku
got = choose_model_from_available("Refactoring the storage layer", ["haiku", "sonnet", "opus"])
assert "opus" in got.values(), got
print("ok")
