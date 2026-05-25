from __future__ import annotations

import csv
import json

from src.assignment import assign_packages
from src.models import Agent, DeliveryDataset, Package, Warehouse
from src.reporting import generate_report, generate_run_all_report, save_report
from src.simulator import simulate_deliveries


def test_report_generation_and_persistence(tmp_path) -> None:
    data = DeliveryDataset(
        warehouses={"W1": Warehouse(id="W1", location=(0.0, 0.0))},
        agents={"A1": Agent(id="A1", location=(0.0, 0.0))},
        packages=(Package(id="P1", warehouse_id="W1", destination=(3.0, 4.0)),),
    )

    assignments = assign_packages(data)
    simulation = simulate_deliveries(data, assignments)
    report = generate_report(data, simulation, input_path="sample.json")
    report_path, csv_path, html_path = save_report(report, tmp_path)

    persisted_report = json.loads(report_path.read_text(encoding="utf-8"))
    with csv_path.open(newline="", encoding="utf-8") as csv_file:
        rows = list(csv.DictReader(csv_file))
    html_output = html_path.read_text(encoding="utf-8")

    assert persisted_report["packages_delivered"] == 1
    assert persisted_report["best_performing_agent"] == "A1"
    assert rows[0]["agent_id"] == "A1"
    assert rows[0]["packages_delivered"] == "1"
    assert "<html" in html_output.lower()
    assert "Delivery Report" in html_output


def test_run_all_report_generation_and_persistence(tmp_path) -> None:
    combined_report = generate_run_all_report(
        [
            {
                "case_name": "base_case.json",
                "input_file": "data/base_case.json",
                "packages_delivered": 5,
                "total_distance": 100.0,
                "efficiency": 0.05,
                "best_performing_agent": "A1",
                "case_output_dir": "outputs/cases/base_case",
            },
            {
                "case_name": "test_case_1.json",
                "input_file": "data/test_case_1.json",
                "packages_delivered": 7,
                "total_distance": 140.0,
                "efficiency": 0.05,
                "best_performing_agent": "A2",
                "case_output_dir": "outputs/cases/test_case_1",
            },
        ]
    )

    report_path, csv_path, html_path = save_report(combined_report, tmp_path)

    persisted_report = json.loads(report_path.read_text(encoding="utf-8"))
    with csv_path.open(newline="", encoding="utf-8") as csv_file:
        rows = list(csv.DictReader(csv_file))
    html_output = html_path.read_text(encoding="utf-8")

    assert persisted_report["mode"] == "run_all"
    assert persisted_report["total_cases"] == 2
    assert rows[0]["case_name"] == "base_case.json"
    assert "Delivery Batch Report" in html_output
