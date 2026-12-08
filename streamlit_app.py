import math
import os
import sqlite3

import pandas as pd
import plotly.express as px
import streamlit as st

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'weather.db')

st.set_page_config(page_title='World Capitals Weather', layout='wide')


# Data loading
@st.cache_data
def load_table(name):
    conn = sqlite3.connect(DB_PATH)
    try:
        return pd.read_sql_query(f'SELECT * FROM {name}', conn)
    finally:
        conn.close()


if not os.path.exists(DB_PATH):
    st.error('weather.db was not found. Run python main.py to build the database first.')
    st.stop()

capitals = load_table('clean_capitals')
raleigh = load_table('clean_raleigh')
raleigh_row = raleigh.iloc[0] if not raleigh.empty else None

capitals['condition'] = (
    capitals['conditions'].fillna('').str.split('.').str[0].str.strip().replace('', 'Unknown')
)


# Sidebar filters
st.sidebar.header('Filters')
unit = st.sidebar.radio('Temperature unit', ['Fahrenheit', 'Celsius'])
temp_col, unit_label = ('temp_f', '°F') if unit == 'Fahrenheit' else ('temp_c', '°C')

low = math.floor(capitals[temp_col].min())
high = math.ceil(capitals[temp_col].max())
temp_range = st.sidebar.slider(f'Temperature range ({unit_label})', low, high, (low, high))

condition = st.sidebar.selectbox('Main condition', ['All'] + sorted(capitals['condition'].unique()))
top_n = st.sidebar.slider('Cities in the ranking chart', 5, 25, 10)

filtered = capitals[capitals[temp_col].between(*temp_range)]
if condition != 'All':
    filtered = filtered[filtered['condition'] == condition]


# Title and instructions
st.title('Weather in World Capitals')
st.write(
    'Explore current temperatures and conditions in the capital cities of the world. '
    'Use the filters in the sidebar to change the temperature unit, narrow the temperature '
    'range, or focus on one type of weather. All charts update with the filters.'
)
st.caption(f"Data scraped from timeanddate.com on {capitals['scraped_at'].iloc[0]}")

if filtered.empty:
    st.warning('No capitals match the current filters. Widen the temperature range or choose All conditions.')
    st.stop()


# Summary metrics
hottest = filtered.loc[filtered[temp_col].idxmax()]
coldest = filtered.loc[filtered[temp_col].idxmin()]

m1, m2, m3, m4 = st.columns(4)
m1.metric('Capitals shown', len(filtered))
m2.metric('Average temperature', f'{filtered[temp_col].mean():.1f} {unit_label}')
m3.metric('Warmest capital', hottest['city'])
m3.caption(f'{hottest[temp_col]:.1f} {unit_label}')
m4.metric('Coldest capital', coldest['city'])
m4.caption(f'{coldest[temp_col]:.1f} {unit_label}')


# Chart 1: temperature distribution with Raleigh marked
col_a, col_b = st.columns(2)

with col_a:
    fig = px.histogram(
        filtered, x=temp_col, nbins=20,
        labels={temp_col: f'Temperature ({unit_label})'},
        title='How temperatures are distributed',
    )
    fig.update_layout(yaxis_title='Number of capitals')
    if raleigh_row is not None:
        fig.add_vline(x=raleigh_row[temp_col], line_dash='dash', annotation_text='Raleigh')
    st.plotly_chart(fig)

# Chart 2: warmest or coldest capitals
with col_b:
    order = st.radio('Ranking', ['Warmest', 'Coldest'], horizontal=True)
    ranked = filtered.nlargest(top_n, temp_col) if order == 'Warmest' else filtered.nsmallest(top_n, temp_col)
    ranked = ranked.assign(label=ranked['city'] + ', ' + ranked['country'])
    fig = px.bar(
        ranked, x=temp_col, y='label', orientation='h',
        labels={temp_col: f'Temperature ({unit_label})', 'label': ''},
        title=f'{order} {len(ranked)} capitals',
    )
    fig.update_yaxes(categoryorder='array', categoryarray=ranked['label'].tolist()[::-1])
    st.plotly_chart(fig)


# Chart 3: number of capitals by condition
counts = filtered['condition'].value_counts().head(10).reset_index()
counts.columns = ['condition', 'capitals']

col_c, col_d = st.columns(2)

with col_c:
    fig = px.bar(
        counts, x='condition', y='capitals',
        labels={'condition': 'Main condition', 'capitals': 'Number of capitals'},
        title='Most common conditions',
    )
    st.plotly_chart(fig)

# Chart 4: temperature spread for each condition
with col_d:
    fig = px.box(
        filtered[filtered['condition'].isin(counts['condition'])],
        x='condition', y=temp_col,
        labels={'condition': 'Main condition', temp_col: f'Temperature ({unit_label})'},
        title='Temperature range by condition',
    )
    st.plotly_chart(fig)


# Raleigh comparison
st.header('Raleigh, North Carolina')

if raleigh_row is None:
    st.info('No Raleigh data found in the database.')
else:
    average = capitals[temp_col].mean()
    dew_point = raleigh_row['dew_point'] if unit == 'Fahrenheit' else (raleigh_row['dew_point'] - 32) * 5 / 9

    r1, r2, r3, r4, r5 = st.columns(5)
    r1.metric(
        'Temperature', f'{raleigh_row[temp_col]:.1f} {unit_label}',
        f'{raleigh_row[temp_col] - average:+.1f} vs capitals average', delta_color='off',
    )
    r2.metric('Humidity', f"{raleigh_row['humidity_pct']:.0f}%")
    r3.metric('Visibility', f"{raleigh_row['visibility']:.0f} mi")
    r4.metric('Pressure', f"{raleigh_row['pressure']:.2f} inHg")
    r5.metric('Dew point', f'{dew_point:.0f} {unit_label}')
    st.write(f"Conditions: {raleigh_row['conditions']}")


# Data table
st.header('Capitals data')
table = filtered[['city', 'country', 'conditions', temp_col, 'local_time']].rename(columns={
    'city': 'City', 'country': 'Country', 'conditions': 'Conditions',
    temp_col: f'Temperature ({unit_label})', 'local_time': 'Local time',
})
st.dataframe(table, hide_index=True)