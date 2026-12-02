
import os
import pandas as pd


BASE_DIR = os.path.dirname(os.path.abspath(__file__))

RAW_CAPITALS = os.path.join(BASE_DIR, 'raw_capitals.csv')
RAW_RALEIGH = os.path.join(BASE_DIR, 'raw_raleigh.csv')
CLEAN_RALEIGH = os.path.join(BASE_DIR, 'clean_raleigh.csv')
CLEAN_CAPITALS = os.path.join(BASE_DIR, 'clean_capitals.csv')


# Cleaning functions

def extract_number(series):
    text = series.astype('string')
    numbers = text.str.extract(r'(-?\d+(?:\.\d+)?)')[0]
    return pd.to_numeric(numbers, errors='coerce').astype(float)


def show_stage(title, df):
    print(f'\n{title}')
    print(f'Shape: {df.shape}')
    print(df.head())
    print('\nMissing values:')
    print(df.isna().sum())
    print('\nData types:')
    print(df.dtypes)


def clean_temperatures(df):
    df = df.replace(r'^\s*$', pd.NA, regex=True)
    df = df.drop_duplicates()
    df = df.dropna(subset=['temperature'])

    df['temp_value'] = extract_number(df['temperature'])

    df['temp_unit'] = (
        df['temperature']
        .astype('string')
        .str.extract(r'°\s*([FC])')[0]
    )

    df = df.dropna(subset=['temp_value'])
    df = df[df['temp_unit'].isin(['F', 'C'])].copy()

    is_f = df['temp_unit'] == 'F'

    df['temp_f'] = df['temp_value'].where(
        is_f,
        df['temp_value'] * 9 / 5 + 32
    ).round(1)

    df['temp_c'] = df['temp_value'].where(
        ~is_f,
        (df['temp_value'] - 32) * 5 / 9
    ).round(1)

    df['scraped_at'] = pd.to_datetime(
        df['scraped_at'], errors='coerce'
    )

    return df


def clean_capitals(df):
    df = clean_temperatures(df)

    df = df.dropna(subset=['city', 'url'])

    df['city'] = df['city'].astype('string').str.strip()

    df['country'] = (
        df['country']
        .astype('string')
        .str.replace('-', ' ', regex=False)
        .str.title()
    )

    df['conditions'] = (
        df['conditions']
        .astype('string')
        .str.strip()
    )

    df = df.drop_duplicates(
        subset=['city', 'country', 'scraped_at']
    )

    columns = [
        'city', 'country', 'local_time', 'conditions',
        'temp_f', 'temp_c', 'scraped_at', 'url'
    ]

    return df[columns]


def clean_city(df):
    df = clean_temperatures(df)

    if df.empty:
        return df

    df = df.dropna(subset=['query', 'url'])

    df['conditions'] = (
        df['conditions']
        .astype('string')
        .str.strip()
        .str.split('\n')
        .str[0]
    )

    parts = df['query'].astype('string').str.split(
        ',', n=1, expand=True
    )

    df['city'] = parts[0].str.strip()

    df['state'] = (
        parts[1].str.strip()
        if parts.shape[1] > 1
        else pd.NA
    )

    for col in ['visibility', 'pressure', 'humidity', 'dew_point']:
        df[col] = extract_number(df[col])

    df = df.rename(columns={'humidity': 'humidity_pct'})

    df = df.drop_duplicates(
        subset=['query', 'scraped_at']
    )

    columns = [
        'city', 'state', 'temp_f', 'temp_c', 'conditions',
        'humidity_pct', 'visibility', 'pressure', 'dew_point',
        'scraped_at', 'url'
    ]

    return df[columns]


def clean_file(raw_path, clean_path, cleaner, name):
    if not os.path.exists(raw_path):
        print(f'{name}: raw file not found, skipping')
        return None

    df = pd.read_csv(raw_path)

    # Before cleaning
    show_stage(f'{name}: BEFORE CLEANING', df)

    # Clean and transform
    df = cleaner(df)

    # After cleaning
    show_stage(f'{name}: AFTER CLEANING', df)

    df.to_csv(clean_path, index=False)
    print(f'Saved {clean_path}')

    return df


# Task 3: Clean capital cities

def clean_capitals_task():
    return clean_file(
        RAW_CAPITALS,
        CLEAN_CAPITALS,
        clean_capitals,
        'Capitals'
    )


# Task 4: Clean Raleigh

def clean_raleigh_task():
    return clean_file(
        RAW_RALEIGH,
        CLEAN_RALEIGH,
        clean_city,
        'Raleigh'
    )


# Run cleaning tasks

def clean_all():
    capitals = clean_capitals_task()
    city = clean_raleigh_task()
    return capitals, city


if __name__ == '__main__':
    clean_all()
