
import os
import sqlite3
import pandas as pd

from scraper import scrape_all
from clean_data import clean_all


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'weather.db')


# Task 5: Load CSV files into SQLite

def load_csvs_to_database(tables):
    conn = sqlite3.connect(DB_PATH)

    try:
        for name, path in tables.items():

            if not os.path.exists(path):
                print(f'Skipping {name}: file not found')
                continue

            df = pd.read_csv(path)

            df.to_sql(
                name,
                conn,
                if_exists='replace',
                index=False
            )

            print(f'Loaded {len(df)} rows into {name}')

        print('\nTables in the database:')

        print(
            pd.read_sql_query(
                "SELECT name FROM sqlite_master "
                "WHERE type = 'table'",
                conn
            ).to_string(index=False)
        )

    finally:
        conn.close()


def create_summary_views():
    conn = sqlite3.connect(DB_PATH)

    try:
        conn.execute('DROP VIEW IF EXISTS temperature_bands')
        conn.execute(
            """
            CREATE VIEW temperature_bands AS
            SELECT CASE
                       WHEN temp_f < 32 THEN '1. Below freezing'
                       WHEN temp_f < 60 THEN '2. Cool'
                       WHEN temp_f < 80 THEN '3. Warm'
                       ELSE '4. Hot'
                   END AS band,
                   COUNT(*) AS cities,
                   ROUND(AVG(temp_f), 1) AS avg_temp_f
            FROM clean_capitals
            GROUP BY band
            ORDER BY band
            """
        )
        conn.commit()

        print('\nTemperature bands:')
        print(
            pd.read_sql_query(
                'SELECT * FROM temperature_bands', conn
            ).to_string(index=False)
        )

    finally:
        conn.close()

# Run the complete project

def main():

    # Week 1: Scraping
    scrape_all()

    # Week 1: Cleaning
    clean_all()

    # Week 2: Database
    load_csvs_to_database({
        'raw_capitals': os.path.join(BASE_DIR, 'raw_capitals.csv'),
        'raw_raleigh': os.path.join(BASE_DIR, 'raw_raleigh.csv'),
        'clean_capitals': os.path.join(BASE_DIR, 'clean_capitals.csv'),
        'clean_raleigh': os.path.join(BASE_DIR, 'clean_raleigh.csv')
    })
    create_summary_views()

if __name__ == '__main__':
    main()
