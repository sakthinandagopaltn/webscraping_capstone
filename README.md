Weather Web Scraping Capstone

This project scrapes current weather data from timeanddate.com using Selenium, cleans it with pandas, and saves it to CSV files and a SQLite database. A Streamlit dashboard will be added in a later stage.

What the project does

Scraping (scraper.py). Opens the Weather Around The World page and collects two datasets. The first is the Local Time and Weather in Capitals table, which is reached by clicking the Capitals link. For each capital it collects the city, country, local time, conditions, temperature, scrape time and page link. The second is a city search. It types Raleigh into the search box, opens the Raleigh, North Carolina result, and collects temperature, conditions, visibility, pressure, humidity and dew point. Page loading uses retries with increasing wait times. Missing elements are handled by returning blank values instead of stopping the program. Raw data is saved to CSV files.

Cleaning (clean_data.py). Loads each raw CSV into a pandas DataFrame and prints the data before and after cleaning, including shape, missing values and data types. It converts blank values to true missing values, removes duplicate rows, drops rows with no temperature or an invalid temperature unit, converts temperatures to both Fahrenheit and Celsius, turns text such as 69% into numbers, splits the search query into city and state, and tidies country names. Cities that have no weather data on the site are removed during cleaning. The clean data is saved to CSV files.

Database (main.py). Loads each of the four CSV files into its own table in a SQLite database named weather.db.

The database also contains a view named temperature_bands, which uses a SQL GROUP BY to count the cleaned capitals in four temperature ranges (below freezing, cool, warm and hot) and gives the average Fahrenheit temperature for each range.

Output files

raw_capitals.csv and raw_raleigh.csv hold the raw scraped data.
clean_capitals.csv and clean_raleigh.csv hold the cleaned data.
weather.db holds four tables: raw_capitals, raw_raleigh, clean_capitals and clean_raleigh.

Each run replaces the CSV files and rebuilds the database tables from the new data.

Dependencies

selenium
webdriver-manager
pandas
streamlit
plotly

Project structure

scraper.py contains the Selenium scraping code.
clean_data.py contains the cleaning and transformation code.
main.py runs the full project and loads the database.
requirements.txt lists the dependencies.
streamlit_app.py is the dashboard
weather.db is the SQLite database.
raw_capitals.csv and raw_raleigh.csv hold the raw scraped data.
clean_capitals.csv and clean_raleigh.csv hold the cleaned data.
README.md describes the project.

The dashboard opens in your browser at http://localhost:8501. If weather.db is missing, run main.py first.
otherwise use service url- https://weather-capitals-city.streamlit.app/

Dashboard Screenshot

![Dashboard1](dashboard_screenshots/dashboard_1.png)
![Dashboard2](dashboard_screenshots/dashboard_2.png)
![Dashboard3](dashboard_screenshots/dashboard_3.png)