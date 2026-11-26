"""Ejecuta la evaluación desde la terminal.

Uso:
    python -m eval.run_eval --provider mock --model mock
    python -m eval.run_eval --provider gemini --model <modelo> --limit 10
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(override=True)

from triage.evaluation import evaluate, load_cases, save_report


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Evalúa el triage contra un set de casos etiquetados."
    )
    parser.add_argument("--provider", default="mock")
    parser.add_argument("--model", default="mock")
    parser.add_argument(
        "--data",
        default=str(ROOT / "data" / "seed_tickets.jsonl"),
    )
    parser.add_argument(
        "--out",
        default=str(ROOT / "eval" / "results"),
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Cantidad de casos a evaluar. 0 = todos.",
    )
    args = parser.parse_args()

    cases = load_cases(Path(args.data))
    if args.limit > 0:
        cases = cases[: args.limit]

    report = evaluate(args.provider, args.model, cases)
    metrics = report["metrics"]

    print(f"Proveedor: {args.provider}")
    print(f"Modelo: {args.model}")
    print(f"Casos: {report['n_cases']}")
    print(f"Categoría: {metrics['category_accuracy']:.1%}")
    print(f"Severidad: {metrics['severity_accuracy']:.1%}")
    print(f"Componente: {metrics['component_accuracy']:.1%}")
    print(f"Exacto: {metrics['exact_match']:.1%}")
    print(f"Latencia media: {metrics['avg_latency_ms']:.0f} ms")
    print(f"P95: {metrics['p95_latency_ms']:.0f} ms")
    print(f"Costo total: USD {metrics['total_cost_usd']:.6f}")
    print(f"Errores: {metrics['errors']}")

    path = save_report(report, Path(args.out))
    print(f"Reporte: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
