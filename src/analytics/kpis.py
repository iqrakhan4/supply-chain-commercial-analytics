"""Runs every SQL file in sql/analytical_queries and saves the results (CSV + one Excel workbook)."""
import pandas as pd

from src.config import PROCESSED_DIR, REPORTS_DIR, SQL_DIR
from src.db import pipeline_step, query


def run():
    results = {}
    with pipeline_step("analytical_queries") as info:
        for path in sorted((SQL_DIR / "analytical_queries").glob("*.sql")):
            df = query(path.read_text())
            name = path.stem[3:]
            df.to_csv(PROCESSED_DIR / f"{name}.csv", index=False)
            results[name] = df
        with pd.ExcelWriter(REPORTS_DIR / "analytical_findings.xlsx") as xl:
            for name, df in results.items():
                df.to_excel(xl, sheet_name=name[:31], index=False)
        info["rows"] = sum(len(d) for d in results.values())
    return results


if __name__ == "__main__":
    run()
