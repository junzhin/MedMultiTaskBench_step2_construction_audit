# Phase0 Construction Audit GO Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build the Step2 construction-audit MVP for the Phase0 longitudinal checkpoint so Step1 `benchmark_ready` outputs can become reviewer/audit packets and adjudicated manifests for Step3.

**Architecture:** Step2 consumes Step1 manifests from `data/step1/benchmark_ready/phase0_longitudinal_checkpoint/`, samples the `judge_smoke` split first, builds human-readable audit packets, imports reviewer annotations, adjudicates them, and exports `adjudicated_case_manifest.jsonl`, `corrected_gold.jsonl`, and audit reports. Machine pre-screening may add risk fields, but it must not produce final verdicts.

**Tech Stack:** Python standard library, JSONL/JSON, PyYAML where config loading is needed, existing `medmtb-cons-audit` CLI entrypoint from root `pyproject.toml`.

---

## GO / NO-GO Decision

**GO.** Step1 has already produced a valid Phase0 manifest set:

`data/step1/benchmark_ready/phase0_longitudinal_checkpoint/`

Verified input facts:

- `case_manifest.jsonl`: 200 rows
- `gold_manifest.jsonl`: 200 rows
- `control_manifest.jsonl`: 600 rows
- `split_manifest.json`: `judge_smoke=10`, `eval_minimal=100`, `audit_pool=90`
- `data_health_report.json`: `status=pass`, `missing_file_count=0`

Step2 should now implement only the construction-audit path for `judge_smoke=10`. Do not implement model inference, JMC scoring, or leaderboard logic here.

## Scope

In scope:

- Read Step1 `case_manifest.jsonl`, `gold_manifest.jsonl`, `control_manifest.jsonl`, and `split_manifest.json`.
- Select cases by split, starting with `judge_smoke`.
- Build reviewer-facing annotation packets.
- Define the Phase0 construction-audit annotation schema.
- Import reviewer annotations from JSONL.
- Adjudicate case verdicts.
- Export adjudicated manifests and reports.
- Add CLI commands under `medmtb-cons-audit`.

Out of scope:

- Running models.
- Running VLM judge scoring.
- Assigning machine final verdicts.
- Modifying Step1 source manifests.
- Building a web UI.
- Full multi-reviewer UI workflow.

## Required Output Contract

Step2 should write outputs under:

`step2_construction_audit_ver1/outputs/phase0_longitudinal_checkpoint/`

Minimum output files:

- `audit_sample_manifest.jsonl`
- `annotation_packet.jsonl`
- `annotation_schema.json`
- `reviewer_annotations.template.jsonl`
- `pre_screening_log.jsonl`
- `adjudicated_case_manifest.jsonl`
- `corrected_gold.jsonl`
- `reclassification_report.json`
- `reviewer_agreement_report.json`

For MVP, `adjudicated_case_manifest.jsonl` can be produced from a single reviewer annotation file, with agreement marked as `not_applicable_single_reviewer`.

---

### Task 1: Add Phase0 Audit Config

**Files:**

- Create: `step2_construction_audit_ver1/configs/phase0_longitudinal_checkpoint.yaml`
- Modify: none
- Test: manual CLI read in later tasks

**Step 1: Create config**

Add:

```yaml
audit_name: phase0_longitudinal_checkpoint
schema_version: medmtb.step2.phase0_construction_audit.v0.1

input:
  benchmark_ready_dir: ../data/step1/benchmark_ready/phase0_longitudinal_checkpoint
  split: judge_smoke
  max_cases: 10

output:
  output_dir: step2_construction_audit_ver1/outputs/phase0_longitudinal_checkpoint

audit_fields:
  - finding_present_or_transition_plausible
  - source_target_alignment_ok
  - transition_label_correct
  - image_quality_ok
  - report_supports_gold
  - shortcut_or_leakage_risk
  - acceptability

controls:
  include_control_preview: true
  control_types:
    - time_order_swap
    - wrong_image
    - wrong_text
```

**Step 2: No execution yet**

This config is used by later CLI tasks.

---

### Task 2: Implement JSONL I/O Utilities

**Files:**

- Create: `step2_construction_audit_ver1/io_utils.py`
- Test: `python -m compileall -q step2_construction_audit_ver1/io_utils.py`

**Step 1: Write utility module**

Implement:

```python
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable, Mapping


def read_jsonl(path: str | Path) -> list[dict[str, Any]]:
    rows = []
    with Path(path).open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSONL at {path}:{line_no}: {exc}") from exc
    return rows


def write_jsonl(path: str | Path, rows: Iterable[Mapping[str, Any]]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def read_json(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"Expected object JSON: {path}")
    return data


def write_json(path: str | Path, data: Mapping[str, Any]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
```

**Step 2: Verify compile**

Run:

```bash
python -m compileall -q step2_construction_audit_ver1/io_utils.py
```

Expected: no output, exit code 0.

---

### Task 3: Build Audit Sampler

**Files:**

- Modify: `step2_construction_audit_ver1/sampling/sample_for_audit.py`
- Test: later CLI build packet command

**Step 1: Replace skeleton with functional sampler**

Implement `AuditSampler` with:

```python
class AuditSampler:
    def __init__(self, benchmark_ready_dir: str | Path, split: str = "judge_smoke", max_cases: int | None = None) -> None:
        ...

    def sample(self) -> list[dict[str, Any]]:
        ...
```

Expected behavior:

- Read `case_manifest.jsonl`.
- Read `gold_manifest.jsonl`.
- Read `control_manifest.jsonl`.
- Read `split_manifest.json`.
- Select sample ids from requested split.
- Limit to `max_cases` if provided.
- Join each case with:
  - matching gold by `gold_id`
  - all controls where `original_sample_id == sample_id`
- Return audit sample records with keys:
  - `sample_id`
  - `case`
  - `gold`
  - `controls`
  - `audit_priority`
  - `sampling_reason`

**Step 2: Keep machine verdict out**

Do not add any final verdict fields here.

---

### Task 4: Define Annotation Schema

**Files:**

- Create: `step2_construction_audit_ver1/annotation_schemas/phase0_longitudinal_construction_audit_v0_1.json`
- Test: inspect with `python -m json.tool`

**Step 1: Add JSON Schema**

The schema should require:

```json
{
  "sample_id": "string",
  "reviewer_id": "string",
  "finding_present_or_transition_plausible": "yes|no|uncertain",
  "source_target_alignment_ok": "yes|no|uncertain",
  "transition_label_correct": "yes|no|uncertain",
  "image_quality_ok": "yes|no|uncertain",
  "report_supports_gold": "yes|no|uncertain",
  "shortcut_or_leakage_risk": "none|low|medium|high",
  "acceptability": "accept|revise|reject",
  "notes": "string"
}
```

**Step 2: Validate JSON formatting**

Run:

```bash
python -m json.tool step2_construction_audit_ver1/annotation_schemas/phase0_longitudinal_construction_audit_v0_1.json >/tmp/phase0_schema.json
```

Expected: exit code 0.

---

### Task 5: Build Annotation Packet

**Files:**

- Modify: `step2_construction_audit_ver1/scripts/build_annotation_packet.py`
- Test: CLI command in Task 8

**Step 1: Implement `AnnotationPacketBuilder`**

Constructor:

```python
class AnnotationPacketBuilder:
    def __init__(
        self,
        benchmark_ready_dir: str | Path,
        output_dir: str | Path,
        *,
        split: str = "judge_smoke",
        max_cases: int | None = 10,
    ) -> None:
        ...
```

Method:

```python
def build(self) -> dict[str, Any]:
    ...
```

Outputs:

- `audit_sample_manifest.jsonl`
- `annotation_packet.jsonl`
- `reviewer_annotations.template.jsonl`
- `annotation_schema.json`
- `pre_screening_log.jsonl`

Packet record fields:

- `sample_id`
- `task_name`
- `split`
- `source_image_path`
- `target_image_path`
- `compare_image_path`
- `disease_label`
- `transition_type`
- `instruction`
- `query`
- `source_report_excerpt`
- `target_report_excerpt`
- `controls`
- `review_questions`

**Step 2: Text excerpt rule**

Use a simple helper to cap report excerpts to 1200 characters to keep packets readable.

---

### Task 6: Implement Reviewer Annotation Import

**Files:**

- Modify: `step2_construction_audit_ver1/scripts/import_audit_result.py`
- Test: use template copied as fake single-reviewer input

**Step 1: Implement `AuditResultImporter`**

Constructor:

```python
class AuditResultImporter:
    def __init__(
        self,
        benchmark_ready_dir: str | Path,
        annotation_path: str | Path,
        output_dir: str | Path,
    ) -> None:
        ...
```

Method:

```python
def import_results(self) -> dict[str, Any]:
    ...
```

Behavior:

- Read reviewer annotation JSONL.
- Read Step1 case/gold manifests.
- For each annotation:
  - `accept` -> include case/gold unchanged.
  - `revise` -> include unchanged for MVP, but flag in `reclassification_report.json`.
  - `reject` -> exclude from `adjudicated_case_manifest.jsonl`, flag in report.
- Write:
  - `adjudicated_case_manifest.jsonl`
  - `corrected_gold.jsonl`
  - `reclassification_report.json`
  - `reviewer_agreement_report.json`

**Step 2: Single reviewer policy**

For MVP, write:

```json
{
  "mode": "single_reviewer_mvp",
  "agreement": "not_applicable_single_reviewer"
}
```

---

### Task 7: Add CLI Commands

**Files:**

- Modify: `step2_construction_audit_ver1/scripts/cli.py`
- Test: run help and build commands

**Step 1: Replace placeholder CLI**

Add subcommands:

```bash
medmtb-cons-audit build-packet --config ...
medmtb-cons-audit import-results --benchmark-ready-dir ... --annotations ... --output-dir ...
```

Support direct module execution:

```bash
python -m step2_construction_audit_ver1.scripts.cli build-packet --config ...
```

**Step 2: Help check**

Run:

```bash
python -m step2_construction_audit_ver1.scripts.cli --help
```

Expected: lists `build-packet` and `import-results`.

---

### Task 8: Run Phase0 Judge-Smoke Packet Build

**Files:**

- Uses: `step2_construction_audit_ver1/configs/phase0_longitudinal_checkpoint.yaml`
- Creates output under: `step2_construction_audit_ver1/outputs/phase0_longitudinal_checkpoint/`

**Step 1: Build packet**

Run from `MedMultiTaskBench/`:

```bash
python -m step2_construction_audit_ver1.scripts.cli \
  build-packet \
  --config step2_construction_audit_ver1/configs/phase0_longitudinal_checkpoint.yaml
```

Expected:

- 10 packet records
- 10 reviewer annotation template records
- 10 pre-screening records

**Step 2: Inspect counts**

Run:

```bash
wc -l step2_construction_audit_ver1/outputs/phase0_longitudinal_checkpoint/*.jsonl
```

Expected key counts:

- `audit_sample_manifest.jsonl`: 10
- `annotation_packet.jsonl`: 10
- `reviewer_annotations.template.jsonl`: 10
- `pre_screening_log.jsonl`: 10

---

### Task 9: Smoke Import With Template Annotations

**Files:**

- Uses: `reviewer_annotations.template.jsonl`
- Creates adjudication exports

**Step 1: Create a smoke annotation file**

For MVP testing only, copy template to:

`step2_construction_audit_ver1/outputs/phase0_longitudinal_checkpoint/reviewer_annotations.smoke.jsonl`

Set each `acceptability` to `accept`, `reviewer_id` to `smoke_reviewer`, and uncertainty fields to `uncertain` if not reviewed. This is a software smoke test, not a real audit.

**Step 2: Import smoke results**

Run:

```bash
python -m step2_construction_audit_ver1.scripts.cli \
  import-results \
  --benchmark-ready-dir data/step1/benchmark_ready/phase0_longitudinal_checkpoint \
  --annotations step2_construction_audit_ver1/outputs/phase0_longitudinal_checkpoint/reviewer_annotations.smoke.jsonl \
  --output-dir step2_construction_audit_ver1/outputs/phase0_longitudinal_checkpoint
```

Expected:

- `adjudicated_case_manifest.jsonl`: 10
- `corrected_gold.jsonl`: 10
- `reclassification_report.json`: reports 10 accepted, 0 rejected
- `reviewer_agreement_report.json`: single reviewer MVP

---

### Task 10: Documentation And Handoff

**Files:**

- Modify: `step2_construction_audit_ver1/README.md`
- Create: `step2_construction_audit_ver1/docs/phase0_construction_audit_mvp.md`

**Step 1: Update README**

Add Phase0 usage:

```bash
python -m step2_construction_audit_ver1.scripts.cli build-packet \
  --config step2_construction_audit_ver1/configs/phase0_longitudinal_checkpoint.yaml
```

**Step 2: Add handoff doc**

Document:

- What Step2 does.
- What Step2 does not do.
- Which fields reviewers inspect.
- Where outputs go.
- How Step3 should consume adjudicated manifests.

---

## Final Verification Checklist

Run:

```bash
python -m compileall -q step2_construction_audit_ver1
python -m step2_construction_audit_ver1.scripts.cli --help
python -m step2_construction_audit_ver1.scripts.cli build-packet \
  --config step2_construction_audit_ver1/configs/phase0_longitudinal_checkpoint.yaml
wc -l step2_construction_audit_ver1/outputs/phase0_longitudinal_checkpoint/*.jsonl
```

Expected:

- Compile succeeds.
- CLI help succeeds.
- Packet build succeeds.
- `annotation_packet.jsonl` has 10 lines.

## Next Step After This Plan

After this plan is implemented, proceed to Step3 only with `adjudicated_case_manifest.jsonl` from the `judge_smoke` split. Step3 should then build the first `case -> model input -> prediction -> JMC judge` smoke path.
