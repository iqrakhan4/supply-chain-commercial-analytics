"""Step 2 - run the SQL files in sql/transformations in order (staging -> marts -> quality checks)."""
from src.config import SQL_DIR
from src.db import pipeline_step, query, run_sql_file


def run():
    for path in sorted((SQL_DIR / "transformations").glob("*.sql")):
        with pipeline_step(f"sql:{path.name}") as info:
            run_sql_file(path)
    checks = query("SELECT check_name, failed_rows, passed FROM ops.data_quality_checks ORDER BY check_name")
    print(checks.to_string(index=False))
    failed = checks[~checks.passed]
    if len(failed):
        raise RuntimeError(f"{len(failed)} data quality checks failed - see ops.data_quality_checks")
    return checks


if __name__ == "__main__":
    run()
