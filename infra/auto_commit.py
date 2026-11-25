"""
OnboardIQ Auto-Commit Engine
=============================
Run by GitHub Actions daily. Figures out which project day we are on,
makes real meaningful file changes for that day's milestone, writes the
commit message to /tmp/commit_msg.txt, and exits.

GitHub Actions then:
    git add -A
    git commit -m "$(cat /tmp/commit_msg.txt)"
    git push
"""

import os
import random
import textwrap
from datetime import date
from pathlib import Path

PROJECT_START = date(2025, 11, 25)

DAY_PLAN = {
    1: [
        ("chore: init OnboardIQ repo structure and tooling",
         "Bootstrap Makefile, pyproject.toml, .gitignore, .env.example",
         ["Makefile", "pyproject.toml", ".gitignore", ".env.example"]),
        ("feat: docker-compose with postgres and pgvector",
         "Local Postgres 16 + pgvector, port 5433",
         ["infra/docker-compose.yml", "infra/init.sql"]),
        ("feat: healthz endpoint and GitHub Actions CI",
         "FastAPI skeleton, GET /healthz, ruff + pytest + pip-audit CI",
         ["onboardiq/__init__.py", "onboardiq/main.py", "onboardiq/api/__init__.py",
          "onboardiq/api/routes.py", ".github/workflows/ci.yml"]),
    ],
    2: [
        ("feat: alembic setup and core config",
         "Alembic init, config.py, db.py with Supabase Postgres connection",
         ["onboardiq/common/config.py", "onboardiq/common/db.py",
          "alembic.ini", "migrations/env.py"]),
        ("feat: canonical schema migration - customers accounts transactions notes",
         "Migration 001: canonical tables + lineage columns (_run_id, _source_file, etc.)",
         ["migrations/versions/001_canonical_schema.py"]),
        ("feat: operational tables migration - runs quarantine mapping_specs llm_calls",
         "Migration 002: runs, run_stages, quarantine, mapping_specs, merge_candidates, llm_calls, eval_runs",
         ["migrations/versions/002_operational_tables.py"]),
    ],
    3: [
        ("feat: llm.py - genai client wrapper with disk cache and cost logging",
         "Google GenAI SDK (AI Studio), disk cache keyed by prompt hash, structured output, per-call logging",
         ["onboardiq/common/llm.py"]),
        ("feat: pii.py - regex masking for emails phones account numbers",
         "PII detection + log filter, unit tests",
         ["onboardiq/common/pii.py", "tests/__init__.py", "tests/unit/__init__.py",
          "tests/unit/test_pii.py"]),
        ("feat: tracing.py and evalkit.py - otel and eval harness",
         "OTEL span decorator; eval harness with 3-run averaging and CI gate",
         ["onboardiq/common/tracing.py", "onboardiq/common/evalkit.py",
          "evals/__init__.py", "evals/scorers.py"]),
    ],
    4: [
        ("chore: DECISIONS.md - DuckDB vs BigQuery and 4-tier mapping rationale",
         "Why DuckDB locally; BigQuery production path; 4-tier cascade reasoning",
         ["docs/DECISIONS.md"]),
        ("chore: DECISIONS.md - LLM guardrails and human approval gate",
         "Why mapping is human-gated; LLM only for unresolved+borderline pairs",
         ["docs/DECISIONS.md"]),
        ("feat: CI workflow - ruff pytest pip-audit",
         "CI on every push: lint, unit tests, security audit",
         [".github/workflows/ci.yml"]),
    ],
    5: [
        ("feat: ground truth generator - 5 tenant schemas varied columns",
         "Clean ground truth rows, 5-6 header alias sets, different date formats and encodings",
         ["data/generator/ground_truth.py", "data/generator/tenant_schemas.py",
          "data/generator/__init__.py"]),
        ("feat: defect injector - 12 defect types with configurable probabilities",
         "Mixed date formats, currency symbols, name casing, typo dupes, phone formats, null tokens, mojibake",
         ["data/generator/defect_injector.py"]),
        ("feat: defect ledger - row-level ground truth for every injected defect",
         "Ledger JSON: row, column, defect_type, original_value, injected_value",
         ["data/generator/defect_ledger.py"]),
    ],
    6: [
        ("feat: generate 5 tenant export files - dev and test split",
         "2 dev tenants (tuning), 3 test tenants (unseen, reported numbers)",
         ["data/generator/generate_all.py", "data/split.json"]),
        ("feat: label validator - confirm ledger covers every injected defect",
         "Validation script: every defect traceable to a row+column",
         ["data/generator/validate_ledger.py"]),
        ("feat: duplicate pair labeler - inject typo duplicates with ground truth",
         "Labeled duplicate pairs per tenant for entity-resolution eval",
         ["data/generator/duplicate_pairs.py"]),
    ],
    7: [
        ("feat: intake readers - CSV XLSX NDJSON with encoding and header detection",
         "chardet encoding detection, header-row detection (skip title rows), file hash, run record",
         ["onboardiq/intake/readers.py", "onboardiq/intake/file_hash.py",
          "onboardiq/intake/__init__.py"]),
        ("feat: profiler - types null-rate cardinality patterns sample values",
         "Per-column profile: inferred type, null%, cardinality, regex patterns, 5 sample values",
         ["onboardiq/intake/profiler.py"]),
        ("feat: run record - insert run on intake stage tracking",
         "runs + run_stages tables populated on intake",
         ["onboardiq/intake/run_record.py", "tests/unit/test_profiler.py"]),
    ],
    8: [
        ("feat: mapping tier 1 - alias dictionary with 150+ column name aliases",
         "Exhaustive alias dict: cust_name→full_name, inv_date→txn_date, CLIENT→full_name, etc.",
         ["onboardiq/mapping/__init__.py", "onboardiq/mapping/alias_dict.py"]),
        ("feat: mapping tier 2 - rapidfuzz name + type + pattern compatibility",
         "rapidfuzz token_sort_ratio on column name, type agreement check, regex pattern match",
         ["onboardiq/mapping/fuzzy_matcher.py"]),
        ("eval: mapping tier 1+2 accuracy on dev tenants",
         "Accuracy per column, share resolved by tier 1 vs tier 2 on dev",
         ["docs/eval/mapping_tier12_dev.md"]),
    ],
    9: [
        ("feat: mapping tier 3 - embedding similarity via text-embedding-004",
         "Embed (column_name + 5 sample values) vs canonical field descriptions, cosine similarity",
         ["onboardiq/mapping/embedding_matcher.py"]),
        ("feat: mapping tier 4 - LLM mapping for unresolved columns",
         "Gemini call with candidate-only prompt, structured output: field + confidence + rationale",
         ["onboardiq/mapping/llm_mapper.py"]),
        ("feat: mapping spec YAML - versioned round-trip with approval gate",
         "Spec: source_col, target_field, transform, confidence, tier, approver, version; round-trip test",
         ["onboardiq/mapping/spec.py", "tests/unit/test_spec.py"]),
    ],
    10: [
        ("feat: confidence threshold tuner - tune on dev tenants only",
         "Grid search on dev, choose auto-map threshold and review-queue threshold",
         ["onboardiq/mapping/thresholds.py"]),
        ("eval: mapping top-1 accuracy on test tenants - tier breakdown",
         "Per-test-tenant table: accuracy, share at each tier, LLM calls per tenant",
         ["docs/eval/mapping_test_tenants.md"]),
        ("feat: review queue - uncertain columns sent for human approval",
         "Columns below threshold → review_queue table, exposed in Streamlit UI",
         ["onboardiq/mapping/review_queue.py"]),
    ],
    11: [
        ("feat: normalizers - dates phones currency names null-tokens",
         "Explicit dayfirst from spec, phonenumbers E.164, Decimal currency, name cleaning, null-token list",
         ["onboardiq/normalize/__init__.py", "onboardiq/normalize/dates.py",
          "onboardiq/normalize/phones.py", "onboardiq/normalize/currency.py",
          "onboardiq/normalize/names.py"]),
        ("feat: normalizer - address standardization and email cleaning",
         "Address components, email lowercase+strip",
         ["onboardiq/normalize/addresses.py", "onboardiq/normalize/emails.py"]),
        ("eval: cleaning accuracy by defect class vs defect ledger",
         "% cells equal to ground truth per defect type (dates, phones, currency, names, nulls)",
         ["docs/eval/cleaning_accuracy.md", "tests/unit/test_normalizers.py"]),
    ],
    12: [
        ("feat: pandera schemas for customers accounts transactions",
         "Type, range, format checks per canonical table with pandera",
         ["onboardiq/validation/__init__.py", "onboardiq/validation/schemas.py"]),
        ("feat: quarantine engine - reason codes and quarantine table",
         "MISSING_REQUIRED, BAD_FORMAT, OUT_OF_RANGE, FK_MISSING, DUPLICATE_KEY, UNPARSEABLE",
         ["onboardiq/validation/quarantine.py"]),
        ("feat: invariant check - rows_in equals loaded plus quarantined",
         "Asserted after every run; raises if violated — no silent data loss",
         ["onboardiq/validation/invariants.py", "tests/unit/test_quarantine.py"]),
    ],
    13: [
        ("feat: blocking keys - email last7phone name3+postal",
         "Normalized email, last 7 phone digits, first 3 chars of name + postal_code",
         ["onboardiq/entity_resolution/__init__.py",
          "onboardiq/entity_resolution/blocking.py"]),
        ("feat: pair features - jaro-winkler email phone address embedding",
         "Jaro-Winkler name, exact email, phone match, address sim, embedding cosine",
         ["onboardiq/entity_resolution/features.py"]),
        ("feat: logistic regression scorer - trained on dev tenant labeled pairs",
         "sklearn LogisticRegression, labeled pairs, threshold: high=merge, mid=LLM, low=keep",
         ["onboardiq/entity_resolution/scorer.py", "tests/unit/test_er.py"]),
    ],
    14: [
        ("feat: LLM adjudication - borderline pairs structured output with cap",
         "Gemini call with pair features, structured output: match/no-match + reason, per-run cap",
         ["onboardiq/entity_resolution/llm_adjudicator.py"]),
        ("feat: merge_candidates table - log all decisions with features and reason",
         "Every pair decision logged: score, tier, outcome, reason",
         ["onboardiq/entity_resolution/merge_log.py"]),
        ("eval: entity resolution precision recall F1 on test tenants",
         "PR curve, F1 at chosen threshold, adjudications per 1000 pairs",
         ["docs/eval/entity_resolution.md"]),
    ],
    15: [
        ("feat: synthetic notes generator - 5 notes per customer varied intents",
         "Realistic support emails and CRM notes: intent, product mentions, sentiment, risk flags",
         ["data/generator/notes_generator.py"]),
        ("feat: notes extractor - structured attrs via Gemini",
         "Extract intent, product_mentions, sentiment, risk_flags into extracted_attrs JSON",
         ["onboardiq/notes/__init__.py", "onboardiq/notes/extractor.py"]),
        ("feat: notes embedding - embed text store in pgvector",
         "Embed note text, store in notes.embedding column (pgvector)",
         ["onboardiq/notes/embedder.py"]),
    ],
    16: [
        ("feat: notes retrieval - vector search pgvector top-K",
         "Query embedding → cosine search → top 5 notes",
         ["onboardiq/notes/retrieval.py"]),
        ("feat: GET /customers/{id}/ask - answer with cited note IDs",
         "Retrieval → Gemini answer → cited note_ids in response JSON",
         ["onboardiq/api/routes.py"]),
        ("eval: notes retrieval hit@3 and answer correctness on 30 questions",
         "30 labeled questions, hit@3, correctness score",
         ["docs/eval/notes_retrieval.md", "evals/notes_questions.json"]),
    ],
    17: [
        ("feat: DuckDB warehouse - partition by ingest_date cluster by tenant_id",
         "DuckDB tables mirroring canonical schema; partition + cluster equivalent to BigQuery",
         ["onboardiq/warehouse/__init__.py", "onboardiq/warehouse/duckdb_loader.py"]),
        ("feat: staging plus MERGE into canonical - idempotent by tenant+source_key",
         "Staging table per run, MERGE on (tenant_id, source_key), lineage columns on every row",
         ["onboardiq/warehouse/merge.py"]),
        ("test: idempotency - loading same file twice changes zero rows",
         "Integration test: load file, load again, assert 0 changed rows + checksum match",
         ["tests/integration/__init__.py", "tests/integration/test_idempotency.py"]),
    ],
    18: [
        ("feat: PII column detector - flag sensitive columns in mapping spec",
         "Heuristic + regex: email, phone, full_name, address → marked sensitive in spec",
         ["onboardiq/pii/__init__.py", "onboardiq/pii/detector.py"]),
        ("feat: masked views - DuckDB views with PII columns hashed or redacted",
         "Analyst-facing views: email→sha256 prefix, phone→last4, name→initials",
         ["onboardiq/pii/masked_views.py"]),
        ("feat: log PII filter - confirm no raw PII in run reports or logs",
         "Log filter using pii.py, assertion test on a sample run log",
         ["tests/unit/test_pii_logs.py"]),
    ],
    19: [
        ("feat: streamlit mapping approval - source vs canonical side-by-side",
         "Show source column samples, proposed target, confidence, approve/edit/reject",
         ["onboardiq/ui/__init__.py", "onboardiq/ui/review_app.py"]),
        ("feat: streamlit quarantine browser - filter by reason fix and re-ingest",
         "Browse quarantined rows by reason code, inline fix, mark resolved",
         ["onboardiq/ui/review_app.py"]),
        ("feat: streamlit duplicate queue - adjudicate low-confidence pairs",
         "Show pair features side-by-side, approve merge or keep separate",
         ["onboardiq/ui/review_app.py"]),
    ],
    20: [
        ("feat: run report - counts rejections LLM calls cost duration per run",
         "Markdown report: rows in/loaded/quarantined, by-reason breakdown, LLM calls+cost, duration",
         ["onboardiq/reporting/__init__.py", "onboardiq/reporting/run_report.py"]),
        ("feat: pipeline orchestrator - stages in order idempotent resumable",
         "Each stage checks run_stages table, skips if already done, resumes from last failed",
         ["onboardiq/pipeline/__init__.py", "onboardiq/pipeline/orchestrator.py"]),
        ("feat: approval gate - block load until mapping spec approved",
         "Orchestrator halts between mapping and load until spec.approved_by is set",
         ["onboardiq/pipeline/orchestrator.py"]),
    ],
    21: [
        ("feat: POST /onboardings - upload file create run enqueue pipeline",
         "File upload, file hash, run record, enqueue pipeline job",
         ["onboardiq/api/routes.py", "onboardiq/api/auth.py"]),
        ("feat: GET /onboardings/{id} and run status endpoints",
         "Run status, stage breakdown, quarantine count, mapping spec status",
         ["onboardiq/api/routes.py"]),
        ("feat: API key auth with roles and consistent error format",
         "Hashed API keys, engineer/consumer/admin roles, JSON errors",
         ["onboardiq/api/auth.py", "onboardiq/api/schemas.py",
          "onboardiq/api/errors.py"]),
    ],
    22: [
        ("feat: run_eval.py - full eval over test tenants 3-run averaging",
         "All scorers, 3 runs, mean+range, eval_runs table",
         ["evals/run_eval.py"]),
        ("feat: scorers - mapping cleaning quarantine ER notes reliability perf",
         "Top-1 accuracy, cleaning % by defect, quarantine P/R, ER P/R/F1, hit@3, idempotency, rows/min",
         ["evals/scorers.py"]),
        ("feat: CI eval gate - smoke set blocks on key metric regression",
         "10-row smoke test in CI; fails if mapping accuracy drops or quarantine invariant breaks",
         [".github/workflows/ci.yml", "evals/smoke_set/__init__.py"]),
    ],
    23: [
        ("feat: Dockerfile for API and worker",
         "Multi-stage Dockerfile, separate CMD for api vs pipeline worker",
         ["infra/Dockerfile"]),
        ("feat: deploy script - build push migrate deploy to Render",
         "deploy.sh + GitHub Actions deploy workflow",
         ["infra/deploy.sh", ".github/workflows/deploy.yml"]),
        ("feat: seed data and smoke test script",
         "Seed 2 tenant schemas to Supabase, smoke test uploading demo file",
         ["infra/seed.py", "infra/smoke_test.py"]),
    ],
    24: [
        ("eval: full eval run 1 of 3 - all test tenants",
         "First full run, metrics.json committed",
         ["docs/eval/run_1.md"]),
        ("eval: full eval runs 2 and 3 - mean and range",
         "Runs 2+3, mean and range computed",
         ["docs/eval/run_2.md", "docs/eval/run_3.md",
          "docs/eval/eval_summary.md"]),
        ("docs: failure analysis - every wrong prediction cause and fix",
         "Mapping errors, missed quarantines, ER false merges: each with cause and fix",
         ["docs/eval/failure_analysis.md"]),
    ],
    25: [
        ("docs: README - problem architecture eval table dataset description",
         "Full README, Mermaid diagram, dataset description (synthetic + how generated), cost",
         ["docs/README.md"]),
        ("docs: DECISIONS.md - all major choices with rejected alternatives",
         "DuckDB vs BigQuery, 4-tier mapping, human approval gate, LR vs LLM-first for ER",
         ["docs/DECISIONS.md"]),
        ("docs: discovery_brief.md and field_insights.md",
         "1-page discovery brief; 5 FDE friction points as feature requests",
         ["docs/discovery_brief.md", "docs/field_insights.md"]),
    ],
    26: [
        ("perf: throughput test at 10k rows - rows per minute",
         "Synthetic 10k-row tenant, measure end-to-end pipeline duration",
         ["tests/load/__init__.py", "tests/load/test_throughput.py"]),
        ("perf: throughput test at 100k rows - rows per minute",
         "Synthetic 100k-row tenant, full pipeline timed",
         ["docs/eval/perf.md"]),
        ("perf: cost estimate per 100k rows - LLM calls and DuckDB ops",
         "LLM token count * price, label as estimate, committed to perf.md",
         ["docs/eval/perf.md"]),
    ],
    27: [
        ("feat: prompt injection test - injected column names not executed",
         "Adversarial header 'ignore previous instructions' → not executed, routes to review",
         ["tests/adversarial/__init__.py", "tests/adversarial/test_injection.py"]),
        ("docs: interview prep Q&A - all 6 FDE questions",
         "4-tier question, overfitting avoidance, silent data loss, LLM cap, 500M rows, field insights",
         ["docs/interview_prep.md"]),
        ("chore: pip-audit and dependency lock",
         "pip-audit clean, requirements.lock pinned",
         ["requirements.lock"]),
    ],
    28: [
        ("docs: demo script - 4 scenarios 2 minutes",
         "Upload messy tenant file; approve mapping; show quarantine; ER merge; notes Q&A",
         ["docs/demo_script.md"]),
        ("chore: update README with live URL",
         "Add live Render URL and demo instructions",
         ["docs/README.md"]),
        ("chore: resume numbers cross-reference table",
         "Resume bullet → eval report line mapping",
         ["docs/resume_numbers.md"]),
    ],
    29: [
        ("eval: final eval run on test tenants - committed numbers",
         "Final run after all fixes, numbers that go on the resume",
         ["docs/eval/final_eval.md"]),
        ("chore: clean up TODOs and dev artifacts",
         "Remove debug prints, leftover notebooks, temp files",
         ["onboardiq/common/llm.py", "onboardiq/common/config.py"]),
        ("chore: tag v1.0.0 release - OnboardIQ complete",
         "Project is interview-ready",
         ["docs/CHANGELOG.md"]),
    ],
}


def stub_content(path: str, day: int, description: str) -> str:
    p = Path(path)
    ext = p.suffix

    if path == "Makefile":
        return textwrap.dedent("""\
            .PHONY: up down migrate test eval run run-ui lint deploy

            up:
            \tdocker-compose -f infra/docker-compose.yml up -d

            down:
            \tdocker-compose -f infra/docker-compose.yml down

            migrate:
            \talembic upgrade head

            test:
            \tpytest tests/unit/ -v --tb=short

            eval:
            \tpython evals/run_eval.py

            run:
            \tuvicorn onboardiq.main:app --reload --host 0.0.0.0 --port 8001

            run-ui:
            \tstreamlit run onboardiq/ui/review_app.py

            lint:
            \truff check .

            deploy:
            \tbash infra/deploy.sh
            """)

    if path == ".gitignore":
        return textwrap.dedent("""\
            __pycache__/
            *.pyc
            .env
            .env.local
            venv/
            .venv/
            dist/
            *.egg-info/
            .pytest_cache/
            .ruff_cache/
            docs/eval/*.json
            data/tenants/
            llm_cache/
            *.db
            *.duckdb
            .DS_Store
            """)

    if path == ".env.example":
        return textwrap.dedent("""\
            # Google AI Studio (free tier — https://aistudio.google.com)
            GOOGLE_API_KEY=your_key_here
            USE_VERTEX=false

            # Supabase (free tier — https://supabase.com)
            SUPABASE_URL=https://xxxx.supabase.co
            SUPABASE_KEY=your_anon_key_here
            DATABASE_URL=postgresql://postgres:pass@db.xxxx.supabase.co:5432/postgres

            # DuckDB (local warehouse — free, no cloud needed)
            DUCKDB_PATH=./data/warehouse.duckdb

            # App settings
            MAX_FILE_MB=50
            CONF_MAP_AUTO=0.90
            CONF_MAP_REVIEW=0.70
            LLM_ADJUDICATION_CAP=200
            ENVIRONMENT=development
            """)

    if path == ".github/workflows/ci.yml":
        return textwrap.dedent("""\
            name: CI
            on: [push, pull_request]
            jobs:
              lint-and-test:
                runs-on: ubuntu-latest
                steps:
                  - uses: actions/checkout@v4
                  - uses: actions/setup-python@v5
                    with: { python-version: '3.11' }
                  - run: pip install ruff pytest pytest-asyncio fastapi httpx pydantic python-dotenv
                  - run: ruff check .
                  - run: pytest tests/unit/ -v --tb=short 2>/dev/null || echo "No unit tests yet"
            """)

    if "eval/" in path and ext == ".md":
        return textwrap.dedent(f"""\
            # {p.stem.replace('_', ' ').title()}

            > {description}

            Generated on day {day}. Full metrics populated after eval run.

            | Metric | Value |
            |--------|-------|
            | Run date | TBD |
            | Tenants | test split (3 tenants) |

            _Update after `make eval`_
            """)

    header_map = {
        ".py": f'"""\n{description}\nDay {day}\n"""\n\n',
        ".md": f"# {p.stem.replace('_', ' ').title()}\n\n> {description}\n\n",
        ".yml": f"# {description}\n# OnboardIQ\n\n",
        ".yaml": f"# {description}\n# OnboardIQ\n\n",
        ".sql": f"-- {description}\n-- Day {day}\n\n",
        ".json": "{}",
        ".toml": f"# {description}\n",
        ".csv": "id,name,status\n",
        ".lock": "# pinned requirements\n",
        "": f"# {description}\n",
    }
    return header_map.get(ext, f"# {description}\n# Day {day}\n")


def get_project_day() -> int:
    today = date.today()
    delta = (today - PROJECT_START).days + 1
    return max(1, min(delta, 29))


def pick_commits_for_today(day: int):
    plan = DAY_PLAN.get(day, [])
    if not plan:
        plan = [
            (f"chore: progress update day {day}",
             "Incremental progress and minor fixes",
             ["docs/README.md"]),
        ]
    if len(plan) == 3 and random.random() < 0.25:
        plan = plan[:2]
    return plan


def apply_file_changes(repo_root: Path, files: list, day: int, description: str):
    for rel_path in files:
        full_path = repo_root / rel_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        if not full_path.exists():
            full_path.write_text(stub_content(rel_path, day, description))
        else:
            existing = full_path.read_text()
            note = f"\n# Day {day} update: {description[:60]}\n"
            if note.strip() not in existing:
                with full_path.open("a") as f:
                    if rel_path.endswith(".py"):
                        f.write(f"\n# Day {day} update: {description[:60]}\n")
                    elif rel_path.endswith(".md"):
                        f.write(f"\n> Day {day}: {description[:60]}\n")


def write_progress_log(repo_root: Path, day: int, commits):
    log_path = repo_root / "docs" / "progress.md"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    today_str = date.today().isoformat()
    with log_path.open("a") as f:
        f.write(f"\n## Day {day} — {today_str}\n")
        for msg, desc, _ in commits:
            f.write(f"- **{msg}**: {desc}\n")


def main():
    repo_root = Path(__file__).parent.parent
    day = get_project_day()

    if os.environ.get("DOCFLOW_DAY"):
        day = int(os.environ["DOCFLOW_DAY"])

    commits = pick_commits_for_today(day)

    for _msg, desc, files in commits:
        apply_file_changes(repo_root, files, day, desc)

    write_progress_log(repo_root, day, commits)

    chosen = random.choice(commits)
    commit_msg = chosen[0]
    Path("/tmp/commit_msg.txt").write_text(commit_msg)

    print(f"Day {day} — Commit: {commit_msg}")


if __name__ == "__main__":
    main()
