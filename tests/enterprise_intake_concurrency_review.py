"""Disposable CI PostgreSQL service only; no hosted connection or credentials."""
import concurrent.futures
import os
from pathlib import Path
import subprocess
import threading

container = os.environ["PG_CONTAINER"]
if not container:
    raise RuntimeError("Missing disposable service container")
command = ["docker", "exec", "-i", container, "psql", "-X", "-qAt",
           "-v", "ON_ERROR_STOP=1", "-U", "postgres", "-d", "postgres"]


def sql(source, *, check=True):
    return subprocess.run(command, input=source, text=True, capture_output=True,
                          timeout=35, check=check)


def main():
    fixture = Path(__file__).with_name("enterprise_intake_role_review.sql").read_text()
    prefix, rest = fixture.split("-- Prove the existing invoker design", 1)
    helper = rest.split("-- Evaluate a trigger-only helper", 1)[1]
    helper = helper[helper.index("GRANT SELECT"):helper.index("SET LOCAL ROLE")]
    # Reuse exact fixture and guard; commit only into the disposable service.
    sql(prefix + helper + "\nCOMMIT;\n")
    try:
        barrier = threading.Barrier(12)
        def attempt(i):
            email = " QA@example.invalid " if i % 2 else "qa@example.invalid"
            barrier.wait(timeout=15)
            return sql(
                "SET statement_timeout='20s'; SET ROLE review_intake_writer; "
                "BEGIN ISOLATION LEVEL READ COMMITTED; "
                "INSERT INTO review_intake.inquiries "
                "(organization,contact_email,buyer_type,agent_volume_band,use_case,consent_for_reply) "
                "VALUES ('Synthetic','" + email + "','other','exploring',"
                "'Fictional fixture for offline role verification.',true); "
                "COMMIT;", check=False)
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
            results = list(pool.map(attempt, range(12)))
        accepted = sum(r.returncode == 0 for r in results)
        denied = sum(r.returncode != 0 and "inquiry rate exceeded" in r.stderr
                     for r in results)
        if (accepted, denied) != (3, 9):
            raise AssertionError(f"expected 3 accepts and 9 rate refusals: {accepted}, {denied}")
        assert sql("SELECT count(*) FROM review_intake.inquiries;").stdout.strip() == "3"
        print("PASS: 12 independent psql sessions, 3 accepted and 9 rate denied")
        sql("SET ROLE review_intake_writer; "
            "INSERT INTO review_intake.inquiries "
            "(organization,contact_email,buyer_type,agent_volume_band,use_case,consent_for_reply) "
            "VALUES ('Synthetic','other@example.invalid','other','exploring',"
            "'Fictional fixture for offline role verification.',true);")
        assert sql("SELECT count(*) FROM review_intake.inquiries;").stdout.strip() == "4"
        print("PASS: independent email accepted after concurrent requests")
    finally:
        sql("DROP SCHEMA review_intake CASCADE; "
            "DROP ROLE review_intake_writer; DROP ROLE review_intake_guard;")
    assert sql("SELECT count(*) FROM pg_namespace WHERE nspname='review_intake';").stdout.strip() == "0"
    print("PASS: disposable concurrency fixture removed")


if __name__ == "__main__":
    main()
