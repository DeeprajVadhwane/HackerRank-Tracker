import streamlit as st
import pandas as pd
import requests
from bs4 import BeautifulSoup
import re
import time

# -------------------------------------------------
# PAGE CONFIG
# -------------------------------------------------

st.set_page_config(
    page_title="HackerRank Tracker",
    page_icon="📊",
    layout="wide"
)

st.title("📊 HackerRank  Performance Tracker")

# -------------------------------------------------
# SIDEBAR
# -------------------------------------------------

st.sidebar.header("Instructions")

st.sidebar.write("""
1️⃣ Upload Internship CSV  
2️⃣ Generate HackerRank Tracker  
3️⃣ Search interns instantly  
4️⃣ Download the tracker anytime
""")

headers = {"User-Agent": "Mozilla/5.0"}

COLUMNS_TO_KEEP = [
    "Timestamp",
    "Email Address",
    "Enter your unique Intern ID",
    "College Name (Please mention the full official name)"
]

NAME_COLUMN = "Full Name"
PROFILE_COLUMN = "Upload your HackerRank Profile"

# -------------------------------------------------
# BADGE SCRAPER
# -------------------------------------------------

def extract_badges(profile_url):

    badge_data = {
        "Problem Solving Medal": "None",
        "Problem Solving Stars": 0,
        "Python Medal": "None",
        "Python Stars": 0,
    }

    try:
        response = requests.get(profile_url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")

        badges = soup.find_all("svg")

        for badge in badges:

            title_tag = badge.find("text", class_="badge-title")

            if not title_tag:
                continue

            badge_name = title_tag.text.strip()

            medal = "None"

            path_tag = badge.find("path")

            if path_tag and path_tag.has_attr("fill"):

                fill = path_tag["fill"]

                match = re.search(r'badge-(\w+)-gradient', fill)

                if match:
                    medal = match.group(1).title()

            stars = len(badge.find_all("svg", class_="badge-star"))

            if badge_name == "Problem Solving":

                badge_data["Problem Solving Medal"] = medal
                badge_data["Problem Solving Stars"] = stars

            if badge_name == "Python":

                badge_data["Python Medal"] = medal
                badge_data["Python Stars"] = stars

    except:
        pass

    return badge_data


# -------------------------------------------------
# FILE UPLOAD
# -------------------------------------------------

uploaded_file = st.file_uploader("📂 Upload Internship CSV", type="csv")

if uploaded_file:

    df = pd.read_csv(uploaded_file)

    st.subheader("Uploaded Data Preview")

    st.dataframe(df.head())

    required_columns = COLUMNS_TO_KEEP + [NAME_COLUMN, PROFILE_COLUMN]

    missing = [c for c in required_columns if c not in df.columns]

    if missing:
        st.error(f"Missing columns: {missing}")

    else:

        if st.button("🚀 Generate HackerRank Tracker"):

            df = df[required_columns]

            results = []

            progress = st.progress(0)

            status = st.empty()

            total = len(df)

            for i, row in df.iterrows():

                url = row[PROFILE_COLUMN]

                status.write(f"Processing {i+1}/{total}")

                badge_info = extract_badges(url)

                results.append(badge_info)

                progress.progress((i+1)/total)

                time.sleep(2)

            badge_df = pd.DataFrame(results)

            final_df = pd.concat([df, badge_df], axis=1)

            final_df["Total Stars"] = (
                final_df["Problem Solving Stars"] +
                final_df["Python Stars"]
            )

            final_df = final_df.sort_values(
                by="Total Stars",
                ascending=False
            )

            final_df["Rank"] = range(1, len(final_df)+1)

            # STORE DATA IN SESSION
            st.session_state["tracker"] = final_df

            st.success("Tracker Generated and Stored Successfully!")

# -------------------------------------------------
# DISPLAY STORED DATA
# -------------------------------------------------

if "tracker" in st.session_state:

    final_df = st.session_state["tracker"]

    st.subheader("🏆 Intern Leaderboard")

    st.dataframe(
        final_df[["Rank", NAME_COLUMN, "Total Stars"]],
        use_container_width=True
    )

    st.subheader("📊 Full Tracker")

    st.dataframe(final_df, use_container_width=True)

    # -------------------------------------------------
    # SEARCH SECTION
    # -------------------------------------------------

    st.divider()

    st.subheader("🔎 Search Intern Records")

    search_column = st.selectbox(
        "Search based on column",
        final_df.columns
    )

    search_value = st.text_input(
        f"Enter value to search in '{search_column}'"
    )

    if search_value:

        filtered = final_df[
            final_df[search_column]
            .astype(str)
            .str.contains(search_value, case=False, na=False)
        ]

        st.write("Search Results")

        if len(filtered) > 0:
            st.dataframe(filtered, use_container_width=True)
        else:
            st.warning("No results found")

    # -------------------------------------------------
    # DOWNLOAD
    # -------------------------------------------------

    st.divider()

    csv = final_df.to_csv(index=False).encode("utf-8")

    st.download_button(
        "⬇ Download HackerRank Tracker",
        data=csv,
        file_name="HackerRank_Tracker.csv",
        mime="text/csv"
    )