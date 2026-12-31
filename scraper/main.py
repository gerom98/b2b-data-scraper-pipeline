import argparse
import asyncio
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

from scraper.pipelines.data_cleaner import DataCleaner
from scraper.spiders.b2b_portal import B2BPortalSpider


async def run_etl_pipeline(
    urls=None,
    output_csv: str = "output/leads_clean.csv",
    database_url: str | None = None,
) -> dict:
    load_dotenv()
    database_url = database_url or os.getenv("DATABASE_URL")

    spider = B2BPortalSpider(urls)
    raw_data = await spider.scrape()
    clean_data = DataCleaner().process(raw_data)
    df = pd.DataFrame(
        clean_data,
        columns=["company_name", "email", "phone", "website", "address", "description", "source_url"],
    )

    output_path = Path(output_csv)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)

    if database_url:
        engine = create_engine(database_url)
        df.to_sql("leads", engine, if_exists="append", index=False)

    return {"records_processed": len(clean_data), "output_csv": str(output_path)}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Scrape and clean B2B lead data.")
    parser.add_argument("urls", nargs="*", help="B2B portal URLs to scrape")
    parser.add_argument("--output", default="output/leads_clean.csv", help="CSV output path")
    parser.add_argument("--database-url", default=None, help="SQLAlchemy database URL")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    urls = args.urls or [
        url.strip()
        for url in os.getenv("B2B_URLS", "").split(",")
        if url.strip()
    ]
    result = asyncio.run(run_etl_pipeline(urls, args.output, args.database_url))
    print(f"Processed {result['records_processed']} records")


if __name__ == "__main__":
    main()