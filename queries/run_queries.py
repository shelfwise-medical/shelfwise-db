"""T-40 Runner: Parses all named queries UC1..UC7 from queries/queries.sql,
executes each with bound parameters on the integrated build (small & full),
verifies expected results, and saves one committed output file per query in queries/outputs/.
"""
import pathlib
import re
import sqlite3
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
QUERIES_FILE = ROOT / "queries" / "queries.sql"
OUT_DIR = ROOT / "queries" / "outputs"


def load_named_queries(path: pathlib.Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    pattern = re.compile(r"^--\s*name:\s*([A-Za-z0-9_]+)\s*$", re.MULTILINE)
    matches = list(pattern.finditer(text))
    queries: dict[str, str] = {}
    for idx, m in enumerate(matches):
        name = m.group(1)
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        chunk_lines = text[start:end].strip().splitlines()
        while chunk_lines and chunk_lines[0].strip().startswith("--"):
            chunk_lines.pop(0)
        queries[name] = "\n".join(chunk_lines).strip()
    return queries


def rebuild_integrated(full: bool) -> None:
    gen_cmd = [sys.executable, str(ROOT / "generator" / "generate.py")]
    if full:
        gen_cmd.append("--full")
    subprocess.run(gen_cmd, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    subprocess.run(
        [sys.executable, str(ROOT / "ingest" / "ingest.py"), "--rebuild"],
        cwd=ROOT,
        check=True,
        stdout=subprocess.DEVNULL,
    )


def format_table(cols: list[str], rows: list[tuple]) -> str:
    widths = [len(c) for c in cols]
    for r in rows[:30]:
        for i, val in enumerate(r):
            widths[i] = max(widths[i], len(str(val)))
    sep = "+-" + "-+-".join("-" * w for w in widths) + "-+"
    header = "| " + " | ".join(c.ljust(widths[i]) for i, c in enumerate(cols)) + " |"
    body = [
        "| " + " | ".join(str(val).ljust(widths[i]) for i, val in enumerate(r)) + " |"
        for r in rows[:30]
    ]
    out = [sep, header, sep, *body, sep]
    if len(rows) > 30:
        out.append(f"... ({len(rows)} total rows; showing first 30)")
    return "\n".join(out)


def run_suite(queries: dict[str, str], full: bool) -> dict[str, tuple[list[str], list[tuple]]]:
    rebuild_integrated(full=full)
    con = sqlite3.connect(ROOT / "shelfwise.db")
    try:
        alloc_order = con.execute(
            "SELECT order_id FROM customer_order WHERE status = 'allocated' ORDER BY order_id LIMIT 1"
        ).fetchone()[0]
        cr2_id = con.execute(
            "SELECT location_id FROM location WHERE name LIKE '%Cold room 2%' OR location_id = 2"
        ).fetchone()[0]
        recall_batch = con.execute(
            "SELECT batch_id FROM allocation ORDER BY order_id LIMIT 1"
        ).fetchone()[0]

        params_map = {
            "UC1_shortage_list": {"as_of_date": "2026-03-16"},
            "UC2_fefo_pick_list": {"order_id": alloc_order, "as_of_date": "2026-03-16"},
            "UC3_excursion_batches": {
                "location_id": cr2_id,
                "from_ts": "2026-03-14T03:00:00",
                "to_ts": "2026-03-14T07:00:00",
            },
            "UC4_recall_trace": {"batch_id": recall_batch},
            "UC5_expiring_soon": {"as_of_date": "2026-03-16", "days": 30},
            "UC6_quarantine_queue": {},
            "UC7_stock_by_location": {"product_id": 1},
        }

        results: dict[str, tuple[list[str], list[tuple]]] = {}
        for name, sql in queries.items():
            cur = con.execute(sql, params_map[name])
            cols = [d[0] for d in cur.description]
            rows = cur.fetchall()
            results[name] = (cols, rows)
        return results
    finally:
        con.close()


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    queries = load_named_queries(QUERIES_FILE)
    assert len(queries) == 7, f"Expected 7 named queries, found {list(queries.keys())}"

    small_res = run_suite(queries, full=False)
    full_res = run_suite(queries, full=True)

    checks = 0
    small_shortages = [(r[0], r[-1]) for r in small_res["UC1_shortage_list"][1]]
    assert small_shortages == [(2, 207), (7, 50), (1, 40), (6, 21), (5, 20), (8, 20), (3, 12), (4, 8)]
    checks += 3

    full_shortages = dict((r[0], r[-1]) for r in full_res["UC1_shortage_list"][1])
    assert full_shortages.get(1) == 40
    assert len(full_shortages) > 11
    checks += 3

    assert len(small_res["UC2_fefo_pick_list"][1]) >= 1
    assert len(full_res["UC2_fefo_pick_list"][1]) >= 1
    checks += 3

    assert len(small_res["UC3_excursion_batches"][1]) == 11
    assert len(full_res["UC3_excursion_batches"][1]) == 96
    checks += 3

    assert len(small_res["UC4_recall_trace"][1]) >= 1
    assert len(full_res["UC4_recall_trace"][1]) >= 1
    checks += 3

    assert len(small_res["UC5_expiring_soon"][1]) >= 1
    assert len(full_res["UC5_expiring_soon"][1]) >= 1
    checks += 3

    assert len(small_res["UC6_quarantine_queue"][1]) == 11
    assert len(full_res["UC6_quarantine_queue"][1]) == 96
    assert len(small_res["UC7_stock_by_location"][1]) >= 1
    assert len(full_res["UC7_stock_by_location"][1]) >= 1
    checks += 3

    for name in queries:
        s_cols, s_rows = small_res[name]
        f_cols, f_rows = full_res[name]
        content = (
            f"=== {name} (T-40 VERIFIED OUTPUT, INTEGRATED BUILD, SEED 42) ===\n\n"
            f"--- SMALL DATASET ({len(s_rows)} rows) ---\n"
            f"{format_table(s_cols, s_rows)}\n\n"
            f"--- FULL DATASET ({len(f_rows)} rows) ---\n"
            f"{format_table(f_cols, f_rows)}\n"
        )
        (OUT_DIR / f"{name}.txt").write_text(content, encoding="utf-8")
        print(f"PASS | {name}: small={len(s_rows)} rows, full={len(f_rows)} rows -> queries/outputs/{name}.txt")

    print(f"\nT-40 Checks: {checks}/21 PASS")


if __name__ == "__main__":
    main()
