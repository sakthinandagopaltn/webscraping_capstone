
import os
from time import sleep
from urllib.parse import urlparse

import pandas as pd
from selenium import webdriver
from selenium.common.exceptions import (
    TimeoutException,
    WebDriverException,
    NoSuchElementException
)
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service as ChromeService
from webdriver_manager.chrome import ChromeDriverManager
from datetime import datetime


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HOME_URL = 'https://www.timeanddate.com/weather/'

RAW_CAPITALS = os.path.join(BASE_DIR, 'raw_capitals.csv')
RAW_RALEIGH = os.path.join(BASE_DIR, 'raw_raleigh.csv')

CAPITALS_LINK = 'a[href="/weather/?low=capitals"]'

CAPITAL_LINKS = (
    "//*[contains(normalize-space(text()), "
    "'Local Time and Weather in Capitals')]/following::table[1]"
    "//td/a[contains(@href, '/weather/')]"
)

SEARCH_INPUT = 'form.tad-hero-search__search input[name="query"]'
SEARCH_BUTTON = 'form.tad-hero-search__search button.tad-search__button'
CITY_LINKS = "//a[contains(@href, '/weather/usa/')]"


def create_driver():
    options = webdriver.ChromeOptions()
    options.page_load_strategy = 'eager'

    driver = webdriver.Chrome(
        service=ChromeService(ChromeDriverManager().install()),
        options=options
    )

    driver.set_page_load_timeout(30)
    return driver


def get_page_with_retries(driver, url, max_attempts=3):
    for attempt in range(1, max_attempts + 1):
        try:
            driver.get(url)
            return True

        except TimeoutException:
            print(f'Attempt {attempt} timed out: {url}')

            try:
                driver.execute_script('window.stop()')
            except WebDriverException:
                pass

            if attempt < max_attempts:
                wait = 2 * attempt
                print(f'Waiting {wait} seconds before retrying')
                sleep(wait)

        except WebDriverException as e:
            print(f'Attempt {attempt} failed: {type(e).__name__}')

            if attempt < max_attempts:
                sleep(2 * attempt)

    print(f'Giving up on {url}')
    return False


def cell_text(link, selector):
    row = link.find_element(By.XPATH, './ancestor::tr[1]')

    try:
        cell = row.find_element(By.CSS_SELECTOR, selector)
    except NoSuchElementException:
        return ''

    return (cell.text or cell.get_attribute('textContent') or '').strip()

def country_from_url(url):
    parts = urlparse(url).path.strip('/').split('/')
    return parts[1] if len(parts) > 1 else ''


def open_capitals(driver):
    try:
        link = WebDriverWait(driver, 20).until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, CAPITALS_LINK)
            )
        )

        link.click()

        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located(
                (By.XPATH, CAPITAL_LINKS)
            )
        )

        return True

    except TimeoutException:
        print('Capitals link or table not found')
        return False


def scrape_capitals(driver):
    scraped_at = datetime.now().isoformat(timespec='seconds')
    rows = []
    seen = set()

    links = driver.find_elements(By.XPATH, CAPITAL_LINKS)

    for link in links:
        url = link.get_attribute('href')

        if url in seen:
            continue

        seen.add(url)

        rows.append({
            'city': link.text.strip(),
            'country': country_from_url(url),
            'local_time': cell_text(
                link, 'td.tad-weather-table__time-cell'
            ),
            
            'conditions': cell_text(
                link, 'td.tad-weather-table__condition-cell '
                'span.tad-weather-table__conditions-text'
),
            'temperature': cell_text(
                link, 'td.tad-weather-table__temperature-cell'
            ),
            'scraped_at': scraped_at,
            'url': url
        })

    return rows


def search_city(driver, query):
    box = WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable(
            (By.CSS_SELECTOR, SEARCH_INPUT)
        )
    )

    box.clear()
    box.send_keys(query)

    sleep(1)

    driver.find_element(
        By.CSS_SELECTOR, SEARCH_BUTTON
    ).click()

    WebDriverWait(driver, 20).until(
        EC.presence_of_element_located(
            (By.XPATH, CITY_LINKS)
        )
    )

    print('After search:', driver.current_url)


def open_city_page(driver, city_name, state_name):
    try:
        links = WebDriverWait(driver, 20).until(
            EC.presence_of_all_elements_located(
                (By.XPATH, CITY_LINKS)
            )
        )

        for link in links:
            label = link.text.lower()

            if (
                city_name.lower() in label
                and (
                    state_name.lower() in label
                    or 'nc' in label
                )
            ):
                return get_page_with_retries(
                    driver, link.get_attribute('href')
                )

        print(f'{city_name}, {state_name} not found')
        return False

    except TimeoutException:
        print('No city links found in search results')
        return False


def get_text(driver, selector):
    try:
        return driver.find_element(
            By.CSS_SELECTOR, selector
        ).text.strip()

    except NoSuchElementException:
        return ''


def value_after_label(driver, label):
    xpath = (
        f"//th[starts-with(normalize-space(), '{label}')]"
        "/following-sibling::td[1]"
    )

    try:
        return driver.find_element(
            By.XPATH, xpath
        ).text.strip()

    except NoSuchElementException:
        return ''


def scrape_city(driver, query):
    return {
        'query': query,
        'url': driver.current_url,
        'temperature': get_text(driver, '#qlook .h2'),
        'conditions': get_text(driver, '#qlook p'),
        'visibility': value_after_label(driver, 'Visibility'),
        'pressure': value_after_label(driver, 'Pressure'),
        'humidity': value_after_label(driver, 'Humidity'),
        'dew_point': value_after_label(driver, 'Dew Point'),
        'scraped_at': datetime.now().isoformat(timespec='seconds')
    }


def save_raw(rows, path):
    if not rows:
        print(f'No data to save to {path}')
        return

    df = pd.DataFrame(rows)
    df.to_csv(path, index=False)
    print(f'Saved {len(df)} rows to {path}')


# Task 1: Scrape capital cities

def scrape_capitals_task(driver):
    capitals = []

    if get_page_with_retries(driver, HOME_URL):
        if open_capitals(driver):
            capitals = scrape_capitals(driver)
            print(f'Found {len(capitals)} capital cities')

    save_raw(capitals, RAW_CAPITALS)
    return capitals


# Task 2: Search and scrape Raleigh

def scrape_raleigh_task(driver):
    city = []

    if get_page_with_retries(driver, HOME_URL):
        search_city(driver, 'Raleigh')

        if open_city_page(driver, 'Raleigh', 'North Carolina'):
            city = [
                scrape_city(driver, 'Raleigh, North Carolina')
            ]

            print(pd.DataFrame(city).T)

    save_raw(city, RAW_RALEIGH)
    return city


# Run scraping tasks

def scrape_all():
    driver = create_driver()

    try:
        print('\nTASK 1: CAPITAL CITIES')
        capitals = scrape_capitals_task(driver)

        print('\nTASK 2: RALEIGH, NORTH CAROLINA')
        city = scrape_raleigh_task(driver)

        return capitals, city

    finally:
        driver.quit()


if __name__ == '__main__':
    scrape_all()
