"""CLI entrypoint for the delivery system assignment."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path
from typing import Any

from src.assignment import assign_packages
from src.parser import load_data
from src.reporting import generate_report, generate_run_all_report, save_report
from src.simulator import simulate_deliveries
from src.utils import DataValidationError, ensure_directory, identifier_sort_key


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI parser."""

    project_root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(
        description="Assign packages to agents and simulate deliveries.",
    )
    parser.add_argument(
        "input",
        nargs="?",
        type=Path,
        default=None,
        help="Optional positional path to the input JSON file.",
    )
    parser.add_argument(
        "--input",
        dest="input_override",
        type=Path,
        default=None,
        help="Path to the input JSON file.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=project_root / "outputs",
        help="Directory where report.json and output.csv will be written.",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=("DEBUG", "INFO", "WARNING", "ERROR"),
        help="Logging verbosity.",
    )
    parser.add_argument(
        "--run-all",
        action="store_true",
        help="Run every JSON file under the data directory and create a combined report.",
    )
    return parser


def main() -> int:
    """Run the delivery planning pipeline."""

    args = build_parser().parse_args()
    output_dir = ensure_directory(args.output_dir)
    _configure_logging(output_dir / "run.log", args.log_level)
    input_path = args.input_override or args.input
    if input_path is None:
        input_path = Path(__file__).resolve().parent / "data" / "base_case.json"

    try:
        if args.run_all:
            report_path, csv_path, html_path, aggregate_report = _run_all_cases(output_dir)
            _print_run_all_summary(aggregate_report)
            logging.info("Combined JSON report written to %s", report_path)
            logging.info("Combined CSV summary written to %s", csv_path)
            logging.info("Combined HTML report written to %s", html_path)
            return 0

        report_path, csv_path, html_path, report = _run_single_case(input_path, output_dir)
        _print_single_case_summary(report)
    except DataValidationError as exc:
        logging.error("%s", exc)
        return 1
    except OSError as exc:
        logging.error("File operation failed: %s", exc)
        return 1
    except Exception as exc:  # pragma: no cover - defensive top-level safeguard
        logging.exception("Unexpected failure: %s", exc)
        return 1

    logging.info("Packages delivered: %s", report["packages_delivered"])
    logging.info("Total distance: %s", report["total_distance"])
    logging.info("Best performing agent: %s", report["best_performing_agent"])
    logging.info("JSON report written to %s", report_path)
    logging.info("CSV summary written to %s", csv_path)
    logging.info("HTML report written to %s", html_path)
    return 0


def _run_single_case(
    input_path: Path,
    output_dir: Path,
) -> tuple[Path, Path, Path, dict]:
    dataset = load_data(input_path)
    assignments = assign_packages(dataset)
    simulation = simulate_deliveries(dataset, assignments)
    report = generate_report(dataset, simulation, input_path=input_path)
    report_path, csv_path, html_path = save_report(report, output_dir)
    return report_path, csv_path, html_path, report


def _run_all_cases(output_dir: Path) -> tuple[Path, Path, Path, dict]:
    project_root = Path(__file__).resolve().parent
    data_dir = project_root / "data"
    case_files = sorted(data_dir.glob("*.json"), key=lambda path: identifier_sort_key(path.stem))
    if not case_files:
        raise DataValidationError(f"No JSON files found in {data_dir}.")

    case_reports: list[dict] = []
    cases_root = ensure_directory(output_dir / "cases")
    for case_path in case_files:
        case_output_dir = ensure_directory(cases_root / case_path.stem)
        _, _, _, report = _run_single_case(case_path, case_output_dir)
        case_reports.append(
            {
                "case_name": case_path.name,
                "input_file": str(case_path),
                "packages_delivered": report["packages_delivered"],
                "total_distance": report["total_distance"],
                "efficiency": report["efficiency"],
                "best_performing_agent": report["best_performing_agent"],
                "case_output_dir": str(case_output_dir),
            }
        )
        logging.info(
            "Completed %s: delivered=%s distance=%s best_agent=%s",
            case_path.name,
            report["packages_delivered"],
            report["total_distance"],
            report["best_performing_agent"],
        )

    aggregate_report = generate_run_all_report(case_reports)
    report_path, csv_path, html_path = save_report(aggregate_report, output_dir)
    return report_path, csv_path, html_path, aggregate_report


def _configure_logging(log_path: Path, log_level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, log_level),
        format="%(levelname)s: %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(log_path, mode="w", encoding="utf-8"),
        ],
        force=True,
    )


def _print_single_case_summary(report: dict[str, Any]) -> None:
    rows = [
        ("Input", report["input_file"]),
        ("Packages Delivered", report["packages_delivered"]),
        ("Total Distance", report["total_distance"]),
        ("Efficiency", report["efficiency"]),
        ("Best Agent", report["best_performing_agent"]),
    ]
    _print_boxed_table("Delivery Summary", ["Metric", "Value"], rows)

    agent_rows = [
        (
            agent["agent_id"],
            agent["packages_delivered"],
            agent["total_distance"],
            ", ".join(agent["delivered_package_ids"]) or "-",
        )
        for agent in report["agent_summaries"]
    ]
    _print_boxed_table(
        "Agent Scorecard",
        ["Agent", "Packages", "Distance", "Delivered IDs"],
        agent_rows,
    )


def _print_run_all_summary(report: dict[str, Any]) -> None:
    rows = [
        ("Total Cases", report["total_cases"]),
        ("Packages Delivered", report["total_packages_delivered"]),
        ("Total Distance", report["total_distance"]),
        ("Overall Efficiency", report["overall_efficiency"]),
        ("Best Case", report["best_case_by_efficiency"]),
        ("Longest Case", report["longest_distance_case"]),
    ]
    _print_boxed_table("Batch Summary", ["Metric", "Value"], rows)

    case_rows = [
        (
            case["case_name"],
            case["packages_delivered"],
            case["total_distance"],
            case["efficiency"],
            case["best_performing_agent"],
        )
        for case in report["case_summaries"]
    ]
    _print_boxed_table(
        "Case Scorecard",
        ["Case", "Packages", "Distance", "Efficiency", "Best Agent"],
        case_rows,
    )


def _print_boxed_table(title: str, headers: list[str], rows: list[tuple[Any, ...]]) -> None:
    str_rows = [[str(value) for value in row] for row in rows]
    widths = [len(header) for header in headers]
    for row in str_rows:
        for index, value in enumerate(row):
            widths[index] = max(widths[index], len(value))

    top = "+" + "+".join("-" * (width + 2) for width in widths) + "+"
    divider = "+" + "+".join("-" * (width + 2) for width in widths) + "+"
    bottom = "+" + "+".join("-" * (width + 2) for width in widths) + "+"

    print(_colorize(f"\n{title}", "accent"))
    print(_colorize(top, "line"))
    print(_format_table_row(headers, widths, header=True))
    print(_colorize(divider, "line"))
    for row in str_rows:
        print(_format_table_row(row, widths))
    print(_colorize(bottom, "line"))


def _format_table_row(values: list[str], widths: list[int], header: bool = False) -> str:
    pieces = []
    for value, width in zip(values, widths, strict=True):
        rendered = value.ljust(width)
        pieces.append(f" {rendered} ")
    row = "|" + "|".join(pieces) + "|"
    return _colorize(row, "header" if header else "body")


def _colorize(text: str, role: str) -> str:
    if not sys.stdout.isatty():
        return text

    palette = {
        "accent": "\033[38;5;173m",
        "line": "\033[38;5;145m",
        "header": "\033[1;38;5;94m",
        "body": "\033[38;5;240m",
    }
    reset = "\033[0m"
    return f"{palette.get(role, '')}{text}{reset}"


if __name__ == "__main__":
    sys.exit(main())
