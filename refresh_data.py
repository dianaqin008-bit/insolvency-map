"""Download the sources and rebuild the tables in data/processed/.

Run with:  python refresh_data.py            (reuses files already in data/raw/)
           python refresh_data.py --force    (downloads everything again)

New insolvency figures come out about once a month. Use --force then.
The first run downloads about 60 MB for the Labour Force Survey table.
"""

import argparse

from insolvency_map import dataset, osb, statcan, valet
from insolvency_map.regions import CANADA


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--force", action="store_true", help="download again even if cached")
    force = parser.parse_args().force

    print("Insolvencies: Office of the Superintendent of Bankruptcy workbook...")
    insolvencies = osb.load_consumer_insolvencies(force=force)

    print("Population: Statistics Canada table 17-10-0009...")
    population = statcan.read_population(
        statcan.download_table(statcan.POPULATION_TABLE, force=force)
    )

    print("Unemployment: Statistics Canada table 14-10-0287 (large, be patient)...")
    unemployment = statcan.read_unemployment(
        statcan.download_table(statcan.LABOUR_TABLE, force=force)
    )

    print("Policy rate: Bank of Canada Valet...")
    policy_rate = valet.month_end_values(valet.fetch_policy_rate(force=force))

    table = dataset.build_table(insolvencies, population, unemployment)
    dataset.save_table(table)
    dataset.save_policy_rate(policy_rate)

    latest = table[table["region"] == CANADA].sort_values("month").iloc[-1]
    print(
        f"Saved {len(table):,} rows to {dataset.TABLE_PATH.name}. "
        f"Latest month: {latest['month']:%B %Y}. "
        f"Canada, last 12 months: {latest['t12m_per_100k']:.1f} consumer "
        "insolvencies per 100,000 residents."
    )


if __name__ == "__main__":
    main()
