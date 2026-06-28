# Public-facing demo, shared over ngrok — keep it read-only and mock-data
# only: no API keys, no file/db downloads, no admin/reset controls, no
# real user data. Only ever render listings/backpack fields here.
import streamlit as st

st.set_page_config(page_title="Re-Trade", layout="wide")

st.title("Trade anything. Owe nothing.")
st.write("Demo marketplace for objects, services, and point exchanges.")

try:
    from core import storage
    listings = storage.load_listings()
except Exception as e:
    st.error(f"Could not load listings: {e}")
    listings = []

st.header("Available Trades")

if not listings:
    st.info("No listings loaded. Run `python data/seed_mock_data.py` first.")
else:
    cols = st.columns(3)

    for i, item in enumerate(listings[:30]):
        with cols[i % 3]:
            st.subheader(getattr(item, "name", "Unnamed item"))
            st.write(getattr(item, "description", "No description.") or "No description.")
            st.write(f"Category: {getattr(item, 'category', 'unknown')}")
            st.write(f"Points: {getattr(item, 'value_points', 0)}")

            if st.button("Propose trade", key=f"trade_{i}"):
                st.success(f"Trade proposed for {getattr(item, 'name', 'item')}")

st.header("Your Backpack")

try:
    backpack = storage.load_backpack()
    listings_by_id = {l.id: l for l in listings}
except Exception as e:
    st.error(f"Could not load backpack: {e}")
    backpack = []
    listings_by_id = {}

if not backpack:
    st.write("No backpack items yet.")
else:
    for b in backpack:
        item = listings_by_id.get(b.listing_id)
        if item:
            st.write(f"{item.name} — {item.value_points} pts ({item.category})")
        else:
            st.write(f"Unknown item ({b.listing_id})")
