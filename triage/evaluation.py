"""Evaluación del triage contra un set de casos etiquetados.

Guarda un JSON y un CSV por corrida para que la comparación de modelos
de la Etapa 2 salga de datos reales, no de impresiones.
"""

from __future__ import annotations

import csv
import json
import math
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from .pii import redact
from .triage import run_triage

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RESULTS_DIR = ROOT / "eval" / "results"

ProgressCallback = Callable[[int, int, str], None]


@dataclass(frozen=True)
class EvalCase:
    id: str
    text: str
    expected_category: str
    expected_severity: str
    expected_component: str


def load_cases(path: Path) -> list[EvalCase]:
    cases: list[EvalCase] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
                cases.append(
                    EvalCase(
                        id=str(data["id"]),
                        text=str(data["text"]),
                        expected_category=str(data["expected_category"]),
                        expected_severity=str(data["expected_severity"]),
                        expected_component=str(data["expected_component"]),
                    )
                )
            except (KeyError, json.JSONDecodeError) as exc:
                raise ValueError(
                    f"Error en {path}, línea {line_number}: {exc}"
                ) from exc
    if not cases:
        raise ValueError(f"El archivo {path} no tiene casos.")
    return cases


def _rate(values: list[bool]) -> float:
    return sum(values) / len(values) if values else 0.0


def _percentile(values: list[float], percentile: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    position = (len(ordered) - 1) * percentile
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[int(position)]
    return ordered[lower] * (upper - position) + ordered[upper] * (position - lower)


def _confusion(
    results: list[dict[str, Any]],
    expected_key: str,
    predicted_key: str,
) -> dict[str, dict[str, int]]:
    labels = sorted(
        {result[expected_key] for result in results}
        | {result[predicted_key] for result in results}
    )
    matrix = {expected: {predicted: 0 for predicted in labels} for expected in labels}
    for result in results:
        matrix[result[expected_key]][result[predicted_key]] += 1
    return matrix


def compute_metrics(results: list[dict[str, Any]]) -> dict[str, Any]:
    latencies = [result["latency_ms"] for result in results if result["schema_valid"]]
    total_cost = sum(result["cost_usd"] for result in results)
    return {
        "category_accuracy": _rate([result["category_ok"] for result in results]),
        "severity_accuracy": _rate([result["severity_ok"] for result in results]),
        "component_accuracy": _rate([result["component_ok"] for result in results]),
        "exact_match": _rate([result["exact_match"] for result in results]),
        "schema_valid_rate": _rate([result["schema_valid"] for result in results]),
        "needs_human_review_rate": _rate(
            [result["needs_human_review"] for result in results]
        ),
        "avg_latency_ms": round(sum(latencies) / len(latencies), 2) if latencies else 0.0,
        "p95_latency_ms": round(_percentile(latencies, 0.95), 2),
        "total_cost_usd": round(total_cost, 6),
        "avg_cost_usd": round(total_cost / len(results), 6) if results else 0.0,
        "errors": sum(1 for result in results if not result["schema_valid"]),
        "category_confusion": _confusion(
            results, "expected_category", "predicted_category"
        ),
        "severity_confusion": _confusion(
            results, "expected_severity", "predicted_severity"
        ),
    }


def evaluate(
    provider: str,
    model: str,
    cases: list[EvalCase],
    progress: ProgressCallback | None = None,
) -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    total = len(cases)

    for index, case in enumerate(cases, start=1):
        if progress:
            progress(index - 1, total, case.id)

        safe_text = redact(case.text).text
        try:
            run = run_triage(case.text, provider, model, redact_pii=True)
            result = run.result
            results.append(
                {
                    "id": case.id,
                    "redacted_text": safe_text,
                    "expected_category": case.expected_category,
                    "predicted_category": result.category,
                    "category_ok": result.category == case.expected_category,
                    "expected_severity": case.expected_severity,
                    "predicted_severity": result.severity,
                    "severity_ok": result.severity == case.expected_severity,
                    "expected_component": case.expected_component,
                    "predicted_component": result.component,
                    "component_ok": result.component == case.expected_component,
                    "exact_match": (
                        result.category == case.expected_category
                        and result.severity == case.expected_severity
                        and result.component == case.expected_component
                    ),
                    "confidence": result.confidence,
                    "needs_human_review": result.needs_human_review,
                    "latency_ms": round(run.latency_ms, 2),
                    "prompt_tokens": run.prompt_tokens,
                    "completion_tokens": run.completion_tokens,
                    "cost_usd": run.cost_usd,
                    "attempts": run.attempts,
                    "schema_valid": True,
                    "error": None,
                }
            )
        except Exception as exc:
            results.append(
                {
                    "id": case.id,
                    "redacted_text": safe_text,
                    "expected_category": case.expected_category,
                    "predicted_category": "ERROR",
                    "category_ok": False,
                    "expected_severity": case.expected_severity,
                    "predicted_severity": "ERROR",
                    "severity_ok": False,
                    "expected_component": case.expected_component,
                    "predicted_component": "ERROR",
                    "component_ok": False,
                    "exact_match": False,
                    "confidence": 0.0,
                    "needs_human_review": True,
                    "latency_ms": 0.0,
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "cost_usd": 0.0,
                    "attempts": 0,
                    "schema_valid": False,
                    "error": str(exc),
                }
            )

        if progress:
            progress(index, total, case.id)

    return {
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "provider": provider,
        "model": model,
        "n_cases": total,
        "metrics": compute_metrics(results),
        "results": results,
    }


def _safe_name(value: str) -> str:
    cleaned = "".join(
        char if char.isalnum() or char in "-_." else "-"
        for char in value
    ).strip("-")
    return cleaned or "model"


def save_report(report: dict[str, Any], out_dir: Path | None = None) -> Path:
    target = out_dir or DEFAULT_RESULTS_DIR
    target.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base = f"{stamp}_{_safe_name(report['provider'])}_{_safe_name(report['model'])}"

    json_path = target / f"{base}.json"
    json_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    fieldnames = [
        "id",
        "expected_category",
        "predicted_category",
        "category_ok",
        "expected_severity",
        "predicted_severity",
        "severity_ok",
        "expected_component",
        "predicted_component",
        "component_ok",
        "exact_match",
        "confidence",
        "needs_human_review",
        "latency_ms",
        "prompt_tokens",
        "completion_tokens",
        "cost_usd",
        "attempts",
        "schema_valid",
        "error",
    ]
    csv_path = target / f"{base}.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=fieldnames,
            extrasaction="ignore",
        )
        writer.writeheader()
        writer.writerows(report["results"])

    return json_path


def load_saved_reports(out_dir: Path | None = None) -> list[dict[str, Any]]:
    target = out_dir or DEFAULT_RESULTS_DIR
    if not target.exists():
        return []

    reports: list[dict[str, Any]] = []
    for path in target.glob("*.json"):
        try:
            report = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        metrics = report.get("metrics", {})
        reports.append(
            {
                "path": path,
                "created_at": report.get("created_at", ""),
                "provider": report.get("provider", ""),
                "model": report.get("model", ""),
                "n_cases": report.get("n_cases", 0),
                "category_accuracy": metrics.get("category_accuracy", 0.0),
                "severity_accuracy": metrics.get("severity_accuracy", 0.0),
                "component_accuracy": metrics.get("component_accuracy", 0.0),
                "exact_match": metrics.get("exact_match", 0.0),
                "avg_latency_ms": metrics.get("avg_latency_ms", 0.0),
                "p95_latency_ms": metrics.get("p95_latency_ms", 0.0),
                "total_cost_usd": metrics.get("total_cost_usd", 0.0),
                "schema_valid_rate": metrics.get("schema_valid_rate", 0.0),
                "errors": metrics.get("errors", 0),
            }
        )

    reports.sort(key=lambda item: item["created_at"], reverse=True)
    return reports
