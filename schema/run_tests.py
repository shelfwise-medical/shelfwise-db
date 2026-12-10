"""Run the constraint tests in schema/tests.sql against a fresh schema/schema.sql (T-06).

    uv run python schema/run_tests.py

Builds an in-memory database, loads the FIXTURE block, then runs each TEST inside a
savepoint that is rolled back, so every test starts from the same valid data.
Compares the SQLite result with the EXPECT line and writes schema/tests-output.txt.
Exit code 1 if any test does not match.
"""
import re
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCHEMA = HERE / "schema.sql"
TESTS = HERE / "tests.sql"
OUTPUT = HERE / "tests-output.txt"


def parse(text):
    fixture = text.split("-- FIXTURE", 1)[1].split("-- END FIXTURE", 1)[0]
    tests = []
    for block in re.split(r"^-- TEST: ", text, flags=re.M)[1:]:
        lines = block.splitlines()
        name = lines[0].strip()
        expect, sql, in_expect = [], [], False
        for line in lines[1:]:
            if line.startswith("-- EXPECT: "):
                expect.append(line[len("-- EXPECT: "):])
                in_expect = True
            elif in_expect and line.startswith("        "):   # continuation of a multi-line error
                expect.append(line)
            elif line.startswith("--") or not line.strip():
                in_expect = False
            else:
                in_expect = False
                sql.append(line)
        tests.append((name, "\n".join(expect), "\n".join(sql)))
    return fixture, tests


def main():
    fixture, tests = parse(TESTS.read_text(encoding="utf-8"))
    con = sqlite3.connect(":memory:", isolation_level=None)
    con.executescript(SCHEMA.read_text(encoding="utf-8"))
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(fixture)

    out = [f"Constraint tests: {len(tests)} (SQLite {sqlite3.sqlite_version})", ""]
    failed = 0
    for i, (name, expect, sql) in enumerate(tests, 1):
        con.execute("SAVEPOINT t")
        try:
            con.execute(sql)
            actual = "OK"
        except sqlite3.Error as e:
            actual = str(e)
        con.execute("ROLLBACK TO t")
        con.execute("RELEASE t")
        ok = actual == expect
        failed += not ok
        out.append(f"{'PASS' if ok else 'FAIL'}  {i:02d}  {name}")
        out.append(f"      {'accepted' if actual == 'OK' else 'error: ' + actual}")
        if not ok:
            out.append(f"      expected: {expect}")
    out += ["", f"Result: {len(tests) - failed} of {len(tests)} as expected" + ("" if not failed else f", {failed} FAILED")]
    OUTPUT.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
