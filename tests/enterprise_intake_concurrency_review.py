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
                "'Fictional fixture for offline role verification. Case " + str(i) + "',true); "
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
        # A real restricted login in the disposable container, not SET ROLE
        # beneath a superuser session. Password is synthetic and never used elsewhere.
        sql("ALTER ROLE review_intake_writer LOGIN PASSWORD 'synthetic-review-only-not-a-secret';")
        login_cmd = ["docker", "exec", "-i", "-e",
                     "PGPASSWORD=synthetic-review-only-not-a-secret", container,
                     "psql", "-X", "-qAt", "-v", "ON_ERROR_STOP=1",
                     "-h", "127.0.0.1", "-U", "review_intake_writer", "-d", "postgres"]
        def restricted(source):
            return subprocess.run(login_cmd, input=source, text=True, capture_output=True,
                                  timeout=20, check=False)
        identity = restricted("SELECT session_user || ':' || current_user;")
        assert identity.returncode == 0 and identity.stdout.strip() == "review_intake_writer:review_intake_writer"
        insert = restricted(
            "INSERT INTO review_intake.inquiries "
            "(organization,contact_email,buyer_type,agent_volume_band,use_case,consent_for_reply) "
            "VALUES ('Synthetic','login@example.invalid','other','exploring',"
            "'Fictional fixture for offline role verification.',true);")
        assert insert.returncode == 0, "restricted login could not insert"
        duplicate = restricted(
            "INSERT INTO review_intake.inquiries "
            "(organization,contact_email,buyer_type,agent_volume_band,use_case,consent_for_reply) "
            "VALUES ('Synthetic',' LOGIN@example.invalid ','other','exploring',"
            "' Fictional fixture for offline role verification. ',true);")
        assert duplicate.returncode != 0 and "enterprise_inquiries_duplicate_guard" in duplicate.stderr
        print("PASS: real restricted login cannot duplicate a normalized inquiry")
        for statement in (
            "SELECT contact_email FROM review_intake.inquiries;",
            "SELECT marker FROM review_intake.payment_sentinel;",
            "UPDATE review_intake.inquiries SET organization='changed';",
            "DELETE FROM review_intake.inquiries;",
            "SET ROLE review_intake_guard;",
            "SET ROLE postgres;",
        ):
            denied_result = restricted(statement)
            assert denied_result.returncode != 0 and "permission denied" in denied_result.stderr, statement
        for level in ("READ UNCOMMITTED", "REPEATABLE READ", "SERIALIZABLE"):
            rejected = restricted(
                "BEGIN ISOLATION LEVEL " + level + "; "
                "INSERT INTO review_intake.inquiries "
                "(organization,contact_email,buyer_type,agent_volume_band,use_case,consent_for_reply) "
                "VALUES ('Synthetic','isolation@example.invalid','other','exploring',"
                "'Fictional isolation review case only.',true); COMMIT;")
            assert rejected.returncode != 0 and "unsupported intake transaction isolation" in rejected.stderr, level
        print("PASS: restricted login rejects all non-READ-COMMITTED transaction modes")
        assert sql("SELECT count(*) FROM review_intake.inquiries;").stdout.strip() == "5"
        print("PASS: authenticated restricted writer inserts but cannot read, modify, delete, or assume privileged roles")
    finally:
        sql("DROP SCHEMA review_intake CASCADE; "
            "DROP ROLE review_intake_writer; DROP ROLE review_intake_guard;")
    assert sql("SELECT count(*) FROM pg_namespace WHERE nspname='review_intake';").stdout.strip() == "0"
    print("PASS: disposable concurrency fixture removed")


if __name__ == "__main__":
    main()
