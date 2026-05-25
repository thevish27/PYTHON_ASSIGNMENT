"""Reporting and output file generation."""

from __future__ import annotations

import csv
import html
import json
from pathlib import Path
from typing import Any

from src.models import DeliveryDataset, SimulationResult
from src.utils import coordinate_to_list, ensure_directory, identifier_sort_key, round_metric


def generate_report(
    data: DeliveryDataset,
    simulation: SimulationResult,
    input_path: str | Path | None = None,
) -> dict[str, Any]:
    """Build a JSON-serializable report from a simulation result."""

    total_distance = sum(agent.total_distance for agent in simulation.agent_metrics)
    packages_delivered = len(simulation.delivery_events)
    efficiency = packages_delivered / total_distance if total_distance > 0 else 0.0
    best_agent = _pick_best_agent(simulation)

    return {
        "input_file": str(input_path) if input_path is not None else None,
        "warehouses": len(data.warehouses),
        "agents": len(data.agents),
        "packages": len(data.packages),
        "packages_delivered": packages_delivered,
        "total_distance": round_metric(total_distance),
        "efficiency": round_metric(efficiency),
        "best_performing_agent": best_agent.agent_id if best_agent else None,
        "assignments": {
            assignment.package_id: assignment.agent_id for assignment in simulation.assignments
        },
        "agent_summaries": [
            {
                "agent_id": agent.agent_id,
                "start_location": coordinate_to_list(agent.start_location),
                "final_location": coordinate_to_list(agent.current_location),
                "packages_delivered": agent.completed_deliveries,
                "total_distance": round_metric(agent.total_distance),
                "delivered_package_ids": list(agent.delivered_package_ids),
            }
            for agent in simulation.agent_metrics
        ],
        "delivery_sequence": [
            {
                "package_id": event.package_id,
                "agent_id": event.agent_id,
                "warehouse_id": event.warehouse_id,
                "pickup_location": coordinate_to_list(event.pickup_location),
                "dropoff_location": coordinate_to_list(event.dropoff_location),
                "pickup_distance": round_metric(event.pickup_distance),
                "delivery_distance": round_metric(event.delivery_distance),
                "total_distance": round_metric(event.total_distance),
            }
            for event in simulation.delivery_events
        ],
    }


def save_report(
    report: dict[str, Any],
    output_dir: str | Path,
) -> tuple[Path, Path, Path]:
    """Persist the JSON report and CSV summary to disk."""

    output_path = ensure_directory(Path(output_dir))
    report_path = output_path / "report.json"
    csv_path = output_path / "output.csv"
    html_path = output_path / "report.html"

    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    _write_csv_summary(report, csv_path)
    html_path.write_text(_build_html_report(report), encoding="utf-8")
    return report_path, csv_path, html_path


def generate_run_all_report(case_reports: list[dict[str, Any]]) -> dict[str, Any]:
    """Build a combined report across multiple successful case runs."""

    total_distance = sum(case["total_distance"] for case in case_reports)
    total_packages = sum(case["packages_delivered"] for case in case_reports)
    overall_efficiency = total_packages / total_distance if total_distance > 0 else 0.0

    best_case = min(
        case_reports,
        key=lambda item: (-item["efficiency"], item["total_distance"], item["case_name"]),
    )
    longest_case = max(
        case_reports,
        key=lambda item: (item["total_distance"], item["case_name"]),
    )

    return {
        "mode": "run_all",
        "total_cases": len(case_reports),
        "successful_cases": len(case_reports),
        "failed_cases": 0,
        "total_packages_delivered": total_packages,
        "total_distance": round_metric(total_distance),
        "overall_efficiency": round_metric(overall_efficiency),
        "best_case_by_efficiency": best_case["case_name"],
        "longest_distance_case": longest_case["case_name"],
        "case_summaries": case_reports,
    }


def _write_csv_summary(report: dict[str, Any], csv_path: Path) -> None:
    if report.get("mode") == "run_all":
        _write_run_all_csv_summary(report["case_summaries"], csv_path)
        return

    fieldnames = [
        "agent_id",
        "packages_delivered",
        "total_distance",
        "start_x",
        "start_y",
        "final_x",
        "final_y",
        "delivered_package_ids",
    ]

    ordered_summaries = sorted(
        report["agent_summaries"],
        key=lambda item: identifier_sort_key(item["agent_id"]),
    )
    with csv_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        for agent in ordered_summaries:
            writer.writerow(
                {
                    "agent_id": agent["agent_id"],
                    "packages_delivered": agent["packages_delivered"],
                    "total_distance": agent["total_distance"],
                    "start_x": agent["start_location"][0],
                    "start_y": agent["start_location"][1],
                    "final_x": agent["final_location"][0],
                    "final_y": agent["final_location"][1],
                    "delivered_package_ids": ",".join(agent["delivered_package_ids"]),
                }
            )


def _write_run_all_csv_summary(case_summaries: list[dict[str, Any]], csv_path: Path) -> None:
    fieldnames = [
        "case_name",
        "packages_delivered",
        "total_distance",
        "efficiency",
        "best_performing_agent",
        "case_output_dir",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        for case in case_summaries:
            writer.writerow(
                {
                    "case_name": case["case_name"],
                    "packages_delivered": case["packages_delivered"],
                    "total_distance": case["total_distance"],
                    "efficiency": case["efficiency"],
                    "best_performing_agent": case["best_performing_agent"],
                    "case_output_dir": case["case_output_dir"],
                }
            )


def _pick_best_agent(simulation: SimulationResult):
    if not simulation.agent_metrics:
        return None
    return min(
        simulation.agent_metrics,
        key=lambda agent: (
            -agent.completed_deliveries,
            agent.total_distance,
            identifier_sort_key(agent.agent_id),
        ),
    )


def _build_html_report(report: dict[str, Any]) -> str:
    if report.get("mode") == "run_all":
        return _build_run_all_html_report(report)
    return _build_single_case_html_report(report)


def _build_single_case_html_report(report: dict[str, Any]) -> str:
    summary_items = [
        ("Input File", report["input_file"]),
        ("Packages Delivered", report["packages_delivered"]),
        ("Total Distance", report["total_distance"]),
        ("Efficiency", report["efficiency"]),
        ("Best Performing Agent", report["best_performing_agent"]),
    ]
    summary_cards = "".join(_html_metric_card(label, value) for label, value in summary_items)

    agent_rows = "".join(
        _html_table_row(
            [
                agent["agent_id"],
                agent["packages_delivered"],
                agent["total_distance"],
                f'{agent["start_location"][0]}, {agent["start_location"][1]}',
                f'{agent["final_location"][0]}, {agent["final_location"][1]}',
                ", ".join(agent["delivered_package_ids"]) or "-",
            ]
        )
        for agent in report["agent_summaries"]
    )

    delivery_rows = "".join(
        _html_table_row(
            [
                event["package_id"],
                event["agent_id"],
                event["warehouse_id"],
                event["pickup_distance"],
                event["delivery_distance"],
                event["total_distance"],
            ]
        )
        for event in report["delivery_sequence"]
    )

    return _wrap_html_page(
        title="Delivery Report",
        intro="Single-case delivery execution summary.",
        summary_cards=summary_cards,
        sections="""
        <section>
          <h2>Agent Performance</h2>
          <table>
            <thead>
              <tr><th>Agent</th><th>Packages</th><th>Total Distance</th><th>Start</th><th>Final</th><th>Packages Delivered</th></tr>
            </thead>
            <tbody>
              {agent_rows}
            </tbody>
          </table>
        </section>
        <section>
          <h2>Delivery Sequence</h2>
          <table>
            <thead>
              <tr><th>Package</th><th>Agent</th><th>Warehouse</th><th>Pickup Distance</th><th>Delivery Distance</th><th>Total Distance</th></tr>
            </thead>
            <tbody>
              {delivery_rows}
            </tbody>
          </table>
        </section>
        """.format(agent_rows=agent_rows, delivery_rows=delivery_rows),
    )


def _build_run_all_html_report(report: dict[str, Any]) -> str:
    summary_items = [
        ("Total Cases", report["total_cases"]),
        ("Packages Delivered", report["total_packages_delivered"]),
        ("Total Distance", report["total_distance"]),
        ("Overall Efficiency", report["overall_efficiency"]),
        ("Best Case", report["best_case_by_efficiency"]),
    ]
    summary_cards = "".join(_html_metric_card(label, value) for label, value in summary_items)
    case_rows = "".join(
        _html_table_row(
            [
                case["case_name"],
                case["packages_delivered"],
                case["total_distance"],
                case["efficiency"],
                case["best_performing_agent"],
                case["case_output_dir"],
            ]
        )
        for case in report["case_summaries"]
    )

    return _wrap_html_page(
        title="Delivery Batch Report",
        intro="Combined results across every detected delivery input file.",
        summary_cards=summary_cards,
        sections="""
        <section>
          <h2>Case Summaries</h2>
          <table>
            <thead>
              <tr><th>Case</th><th>Packages Delivered</th><th>Total Distance</th><th>Efficiency</th><th>Best Agent</th><th>Output Folder</th></tr>
            </thead>
            <tbody>
              {case_rows}
            </tbody>
          </table>
        </section>
        """.format(case_rows=case_rows),
    )


def _wrap_html_page(title: str, intro: str, summary_cards: str, sections: str) -> str:
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <style>
    :root {{
      color-scheme: light;
      --bg: #f4efe7;
      --panel: #fffdf8;
      --ink: #1d2a33;
      --accent: #b85c38;
      --accent-soft: #f2d6c8;
      --line: #dccfc0;
    }}
    body {{
      margin: 0;
      font-family: Georgia, "Times New Roman", serif;
      background:
        radial-gradient(circle at top left, #fff7eb 0, transparent 26rem),
        linear-gradient(180deg, #f8f3ec 0%, var(--bg) 100%);
      color: var(--ink);
    }}
    .page {{
      max-width: 1100px;
      margin: 0 auto;
      padding: 32px 20px 48px;
    }}
    h1, h2 {{
      margin: 0 0 12px;
      letter-spacing: 0.02em;
    }}
    p {{
      margin: 0 0 24px;
      font-size: 1rem;
      line-height: 1.6;
    }}
    .cards {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 14px;
      margin-bottom: 28px;
    }}
    .card, section {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 16px;
      box-shadow: 0 10px 30px rgba(29, 42, 51, 0.07);
    }}
    .card {{
      padding: 18px;
    }}
    .card .label {{
      font-size: 0.8rem;
      text-transform: uppercase;
      color: #6b6259;
      margin-bottom: 8px;
    }}
    .card .value {{
      font-size: 1.45rem;
      color: var(--accent);
      font-weight: bold;
      word-break: break-word;
    }}
    section {{
      padding: 18px;
      margin-bottom: 18px;
      overflow-x: auto;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-family: "Segoe UI", sans-serif;
      font-size: 0.94rem;
    }}
    th, td {{
      padding: 10px 12px;
      border-bottom: 1px solid var(--line);
      text-align: left;
      vertical-align: top;
    }}
    th {{
      color: #5f4737;
      background: var(--accent-soft);
    }}
    tr:last-child td {{
      border-bottom: none;
    }}
  </style>
</head>
<body>
  <main class="page">
    <h1>{title}</h1>
    <p>{intro}</p>
    <div class="cards">{summary_cards}</div>
    {sections}
  </main>
</body>
</html>
""".format(
        title=html.escape(title),
        intro=html.escape(intro),
        summary_cards=summary_cards,
        sections=sections,
    )


def _html_metric_card(label: str, value: Any) -> str:
    return (
        '<article class="card">'
        f'<div class="label">{html.escape(str(label))}</div>'
        f'<div class="value">{html.escape(str(value))}</div>'
        "</article>"
    )


def _html_table_row(values: list[Any]) -> str:
    cells = "".join(f"<td>{html.escape(str(value))}</td>" for value in values)
    return f"<tr>{cells}</tr>"
