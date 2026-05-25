# Delivery System Assignment

This project reads delivery scenarios from JSON, validates and normalizes the input, assigns packages to agents using a deterministic greedy strategy, simulates the resulting deliveries, and writes a final JSON report plus a CSV summary.

It also includes a batch execution mode, an HTML report, and file-based execution logs for a more polished submission.

## Problem Statement

Given warehouses, agents, and packages:

- validate the input data
- assign each package to an agent logically and predictably
- simulate pickup and drop-off flow
- calculate delivery metrics
- generate final output artifacts

## Architecture

- `src/parser.py`: Loads JSON, supports both provided schema variants, and validates structure and references.
- `src/distance.py`: Reusable Euclidean distance utility.
- `src/assignment.py`: Deterministic greedy assignment engine.
- `src/simulator.py`: Executes assignments and tracks agent state changes.
- `src/reporting.py`: Produces JSON and CSV outputs.
- `src/utils.py`: Shared validation, sorting, and serialization helpers.
- `src/models.py`: Domain dataclasses used across the project.
- `main.py`: CLI entrypoint.
- `outputs/report.html`: Human-friendly visual report for the latest run.
- `outputs/run.log`: Execution log for debugging and traceability.

## Supported Input Schemas

The parser supports both formats found in the provided files.

Schema variant 1:

```json
{
  "warehouses": [
    {"id": "W1", "location": [0, 0]}
  ],
  "agents": [
    {"id": "A1", "location": [5, 5]}
  ],
  "packages": [
    {"id": "P1", "warehouse_id": "W1", "destination": [10, 10]}
  ]
}
```

Schema variant 2:

```json
{
  "warehouses": {
    "W1": [0, 0]
  },
  "agents": {
    "A1": [5, 5]
  },
  "packages": [
    {"id": "P1", "warehouse": "W1", "destination": [10, 10]}
  ]
}
```

## Assumptions

- Every package must reference a valid warehouse.
- Coordinates must be finite numeric 2D points.
- `warehouses`, `agents`, and `packages` are required and must not be empty.
- Package assignment is greedy and sequential in natural package ID order.
- For each package, the chosen agent is the one with the lowest current travel cost from current agent position to warehouse to destination.
- Tie-breaking is deterministic: lower pickup distance, then fewer completed deliveries, then natural agent ID order.
- Best-performing agent is defined as the agent with the most completed deliveries, then the lower total distance, then natural agent ID order.
- Efficiency is defined as `packages_delivered / total_distance`. If total distance is zero, efficiency is reported as `0.0`.

## Error Handling

The parser raises friendly validation errors for:

- malformed JSON
- missing required keys
- empty collections
- invalid coordinates
- duplicate IDs
- duplicate JSON object keys
- unknown warehouse references
- conflicting package warehouse fields

The CLI catches these errors and exits cleanly with an informative message.

## Execution

Install dependencies:

```bash
pip install -r requirements.txt
```

Run the default sample:

```bash
python main.py
```

Run a specific input:

```bash
python main.py data/test_case_1.json
```

Alternative flag-based form:

```bash
python main.py --input data/test_case_1.json
```

Run every JSON file in `data/`:

```bash
python main.py --run-all
```

Run tests:

```bash
pytest
```

## Output Files

- `outputs/report.json`: Detailed JSON report for the latest run.
- `outputs/output.csv`: CSV summary for the latest run.
- `outputs/report.html`: Visual HTML summary report.
- `outputs/run.log`: Execution log file.
- `outputs/cases/<case_name>/...`: Per-case artifacts created by `--run-all`.

## Sample Output

```json
{
  "packages_delivered": 5,
  "total_distance": 214.5634,
  "efficiency": 0.0233,
  "best_performing_agent": "A2"
}
```

## Design Decisions

- A normalized internal data model keeps the rest of the code independent from input schema differences.
- Assignment and simulation are separated so the planning logic is testable and easy to evolve.
- Natural ID sorting prevents unstable ordering such as `P10` appearing before `P2`.
- Reports are rounded for stable, readable output while calculations keep full precision internally.
- The batch mode generates one top-level summary plus separate artifacts for each input case, making validation and demos easier.
