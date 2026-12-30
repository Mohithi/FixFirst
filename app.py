"""Streamlit app for uploading and summarizing app reviews."""

import pandas as pd  # type: ignore[reportMissingImports]  # pylint: disable=import-error
import streamlit as st  # type: ignore[reportMissingImports]  # pylint: disable=import-error
from play_store import (
    COUNTRIES,
    PlayStoreFetchError,
    fetch_play_store_reviews,
    parse_app_identifier,
)
from themes import RULES, classify_review

REQUIRED = ["review_text", "rating", "date", "app_version"]

st.title("Review prioritiser")
source = st.radio("Review source", ["Play Store", "Upload CSV"], horizontal=True)

if source == "Play Store":
    app_link = st.text_input("Play Store app link or package ID")
    country_name = st.selectbox("Country", COUNTRIES)
    country = COUNTRIES[country_name]
    review_count = int(
        st.number_input("Reviews to fetch", min_value=1, max_value=1000, value=500, step=50)
    )
    fetch_column, refresh_column = st.columns(2)
    fetch_requested = fetch_column.button("Fetch reviews", type="primary")
    refresh_requested = refresh_column.button("Refresh")
    app_id = parse_app_identifier(app_link)
    request_key = (app_id, country, review_count)

    if fetch_requested or refresh_requested:
        if app_id is None:
            st.error("Enter a valid Play Store app link or package ID.")
            st.stop()
        st.session_state.pop("play_store_request", None)
        st.session_state.pop("play_store_reviews", None)
        try:
            fetched_reviews = fetch_play_store_reviews(
                app_id, country, review_count, refresh=refresh_requested
            )
        except PlayStoreFetchError:
            st.error(
                "Could not fetch reviews from Google Play. Check the app, country, "
                "and network connection, then try again."
            )
            st.stop()
        if not fetched_reviews:
            st.info("No English-language reviews were returned for this app and country.")
            st.stop()
        st.session_state["play_store_request"] = request_key
        st.session_state["play_store_reviews"] = fetched_reviews

    if st.session_state.get("play_store_request") != request_key:
        st.info("Enter a Play Store app link or package ID, then select Fetch reviews.")
        st.stop()
    reviews = pd.DataFrame(st.session_state["play_store_reviews"])
    st.caption(f"Loaded {len(reviews)} English reviews for {app_id} ({country.upper()}).")
else:
    file = st.file_uploader("Upload a CSV of reviews", type="csv")
    if file is None:
        st.info("Upload sample.csv to try it.")
        st.stop()

    try:
        reviews = pd.read_csv(file, dtype={"app_version": str})
    except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError) as error:
        st.error(f"Could not read this CSV: {error}")
        st.stop()

if reviews.empty:
    st.error("The CSV has a header but no review rows.")
    st.stop()

# Stop early if the file does not have the columns we need
missing = [c for c in REQUIRED if c not in reviews.columns]
if missing:
    st.error(f"Missing columns: {', '.join(missing)}")
    st.stop()

# Drop rows with missing text, invalid ratings, or unreadable dates
total = len(reviews)
reviews["review_text"] = reviews["review_text"].astype("string").str.strip()
reviews["review_text"] = reviews["review_text"].replace("", pd.NA)
reviews["rating"] = pd.to_numeric(reviews["rating"], errors="coerce")
reviews["date"] = pd.to_datetime(reviews["date"], errors="coerce")
valid_rows = (
    reviews["review_text"].notna()
    & reviews["rating"].between(1, 5)
    & reviews["date"].notna()
)
reviews = reviews[valid_rows]
reviews["theme"] = reviews["review_text"].map(classify_review)

left, right = st.columns(2)
left.metric("Reviews loaded", len(reviews))
right.metric("Average rating", round(reviews["rating"].mean(), 2))
if total > len(reviews):
    st.warning(f"Skipped {total - len(reviews)} incomplete rows.")

with st.expander("Edit theme severity"):
    severity_columns = st.columns(3)
    severities = {}
    for index, theme in enumerate(RULES["themes"]):
        with severity_columns[index % len(severity_columns)]:
            severities[theme] = st.number_input(
                theme.title(),
                min_value=1,
                max_value=3,
                value=2,
                step=1,
                key=f"severity_{theme}",
            )

complaints = reviews[reviews["theme"] != "none"]
summary_rows = []
for theme in RULES["themes"]:
    theme_reviews = complaints[complaints["theme"] == theme]
    count = len(theme_reviews)
    summary_rows.append(
        {
            "theme": theme,
            "count": count,
            "severity": severities[theme],
            "score": count * severities[theme],
            "average rating": round(float(theme_reviews["rating"].mean()), 2)
            if count
            else None,
        }
    )

summary = pd.DataFrame(summary_rows).sort_values(
    ["score", "count"], ascending=[False, False], kind="stable"
).reset_index(drop=True)
st.subheader("Priority ranking")
selection = st.dataframe(
    summary,
    hide_index=True,
    on_select="rerun",
    selection_mode="single-row",
    key="priority_ranking",
)

if selection.selection.rows:
    selected_theme = summary.iloc[selection.selection.rows[0]]["theme"]
    st.subheader(f"{selected_theme.title()} reviews")
    st.dataframe(
        reviews.loc[reviews["theme"] == selected_theme],
        hide_index=True,
    )
