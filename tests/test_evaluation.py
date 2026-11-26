from pathlib import Path

from triage.evaluation import evaluate, load_cases

ROOT = Path(__file__).resolve().parents[1]


def test_seed_set_has_30_cases():
    cases = load_cases(ROOT / "data" / "seed_tickets.jsonl")
    assert len(cases) == 30
    assert all(case.expected_category for case in cases)
    assert all(case.expected_severity in {"P0", "P1", "P2", "P3"} for case in cases)


def test_mock_evaluation_runs():
    cases = load_cases(ROOT / "data" / "seed_tickets.jsonl")[:5]
    report = evaluate("mock", "mock", cases)
    assert report["n_cases"] == 5
    assert 0.0 <= report["metrics"]["category_accuracy"] <= 1.0
    assert report["metrics"]["schema_valid_rate"] == 1.0
