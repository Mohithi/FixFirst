# Review prioritiser

Ranks app review complaints so a team knows what to fix first. Reviews can be
fetched from Google Play or loaded from a CSV.

## Setup and run

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python make_sample.py
.venv/bin/streamlit run app.py
```

Choose **Play Store** to enter a Play Store app link or Android package ID,
choose a country, and fetch 1–1,000 newest English-language reviews (default
500). The **Refresh** button fetches the same request again instead of using
the local cache. Only review text, rating, date, and app version are retained;
missing app versions are shown as `unknown`.

Choose **Upload CSV** to use a file with `review_text`, `rating`, `date`, and
`app_version` columns. `python make_sample.py` creates a made-up `sample.csv`
for trying this option.

Theme keywords are editable in `theme_rules.json`. Set each theme's severity
from 1 to 3 in the app; the ranking score is complaint count multiplied by
severity. Select a row in the ranking table to inspect its reviews.

Play Store responses are cached as JSON under `.review_cache/`. This directory
is ignored by Git. Fetching depends on Google's availability and the
`google-play-scraper` library; no usernames or profile photos are stored.

