"""Streamlit entry point for the Christmas campaign."""
import os
from datetime import timedelta

import streamlit as st

import service
import chat_storage

st.set_page_config(page_title="RBO Cinema Guide", page_icon="🎭", layout="centered")
api_key = os.environ.get("ZHIPU_API_KEY")
if not api_key:
    try:
        api_key = st.secrets.get("ZHIPU_API_KEY")
    except FileNotFoundError:
        api_key = None

# Session state initialization — only create a session once per browser session
chat_storage.cleanup_empty_sessions()
if "current_session_id" not in st.session_state:
    # Reuse the most recent session if one exists, otherwise create new
    sessions = chat_storage.list_sessions()
    if sessions:
        st.session_state.current_session_id = sessions[0]["session_id"]
        saved = chat_storage.load_session(sessions[0]["session_id"])
        st.session_state.history = saved["messages"] if saved else []
    else:
        st.session_state.current_session_id = chat_storage.create_session()
        st.session_state.history = []
if "trace" not in st.session_state:
    st.session_state.trace = []

st.title("RBO Cinema Guide")
st.caption("Christmas in cinemas · University campaign prototype")
st.write("New to ballet? In **The Nutcracker**, a Christmas present comes to life. "
         "Clara's journey from her family party to the Kingdom of Sweets is easy to follow through the dancing.")
st.markdown("[Find The Nutcracker in cinemas](https://cinemas.rbo.org.uk/?title=the-nutcracker)")

with st.expander("Explore a production"):
    title = st.selectbox("Production", [f["title_en"] for f in service.FILMS])
    film = service.get_film_info(title)["film"]
    st.caption(f"{film['company']} · {film['type']}")
    st.write(film["synopsis"])
    st.write(film["runtime"])
    st.write(film["creative"])
    st.write(film["age"])
    if film["warnings"]:
        st.write(" ".join(film["warnings"]))
    st.caption(film["broadcast"])
    st.markdown(f"[Production details]({film['source']}) · [Find local screenings]({film['finder']})")

with st.expander("Find a screening"):
    with st.form("screening-search"):
        mode = st.radio("Schedule", ["Cinema listings", "Campaign demo"], horizontal=True)
        chosen = st.selectbox("Which production?", [f["title_en"] for f in service.FILMS])
        location = st.text_input("UK town or postcode", placeholder="e.g. London, Colchester or Oxford")
        left, right = st.columns(2)
        people = left.number_input("People in total", 1, 100, 2)
        children = right.number_input("Children in the group", 0, 100, 0)
        first = left.date_input("From", service.today())
        last = right.date_input("Until", service.today() + timedelta(days=14))
        period = st.selectbox("Preferred start time", ["Any time", "Before noon", "Afternoon", "Evening"])
        submitted = st.form_submit_button("Find screenings")
    if submitted:
        after, before = {"Any time": ("", ""), "Before noon": ("", "11:59"),
                         "Afternoon": ("12:00", "17:59"), "Evening": ("18:00", "")}[period]
        args = dict(film=chosen, location=location, people=people, deadline=last.isoformat(),
                    start_date=first.isoformat(), earliest_time=after, latest_time=before)
        if children > people or not location.strip():
            st.info("Enter a location and check the group size.")
        elif mode == "Cinema listings":
            result = service.lookup_venue_listings(**args)
            if not result["ok"]:
                st.info(result["error"])
            else:
                st.caption(f"Selected venue listings checked {result['checked']}. Confirm seats for your group of "
                           f"{people} and the final price with the cinema.")
                for row in result["results"]:
                    label = "Open this screening" if row["link_kind"] == "session" else "Check times and seats"
                    st.markdown(f"**{row['venue']}** · {row['date']} at {row['time']}  \n"
                                f"[{label}]({row['booking_url']})")
                if not result["results"]:
                    st.write("No matching local screening in this guide. Check the full listings for your area.")
                st.markdown(f"[Search all cinemas for {chosen}]({result['finder']})")
        else:
            result = service.search_screenings(**args, children=children)
            st.caption("Fictional campaign examples. Distances are between city centres. Prices are estimates.")
            if not result["ok"] or not result["results"]:
                st.info(result.get("error") or result.get("message"))
            for row in result.get("results", []):
                st.write(f"**{row['venue']}** · {row['distance_km']} km · £{row['estimated_total_gbp']:.2f} for your group")
                st.write(" · ".join(f"{s['date']} at {s['time']}" for s in row["screenings"]))
            st.markdown(f"[Check real screenings for {chosen}]({service.find_film(chosen)['finder']})")

st.subheader("Ask the cinema guide")
if api_key:
    st.caption("Tell me what you enjoy, who's coming, and when and where you'd like to go.")
else:
    st.info("Use the production guide and screening search above. Free-text chat requires a configured GLM key.")

# Sidebar: chat history management
with st.sidebar:
    st.header("About the guide")
    st.write("The Christmas programme features The Nutcracker. Ask about other productions by name.")
    st.caption("Venue listings cover selected performances in Sidcup (London) and Colchester. "
               "The campaign demo uses fictional screenings and prices.")

    st.divider()
    st.header("Chat history")

    # New conversation button
    if st.button("New conversation", use_container_width=True):
        st.session_state.current_session_id = chat_storage.create_session()
        st.session_state.history = []
        st.session_state.trace = []
        st.rerun()

    # Clear current chat
    if st.button("Clear current chat", use_container_width=True):
        st.session_state.history = []
        st.session_state.trace = []
        chat_storage.save_messages(st.session_state.current_session_id, [])
        st.rerun()

    # List saved sessions — filter out empty ones
    sessions = chat_storage.list_sessions()
    sessions = [s for s in sessions if s["message_count"] > 0]
    if sessions:
        st.caption(f"{len(sessions)} saved conversation(s)")
        for s in sessions:
            col_title, col_del = st.columns([4, 1])
            is_current = s["session_id"] == st.session_state.current_session_id
            label = s["title"]
            if is_current:
                label = f"▶ {label}"
            if col_title.button(label, key=f"load_{s['session_id']}", use_container_width=True):
                loaded = chat_storage.load_session(s["session_id"])
                if loaded:
                    st.session_state.current_session_id = s["session_id"]
                    st.session_state.history = loaded["messages"]
                    st.session_state.trace = []
                    st.rerun()
            if col_del.button("🗑", key=f"del_{s['session_id']}"):
                chat_storage.delete_session(s["session_id"])
                if is_current:
                    st.session_state.current_session_id = chat_storage.create_session()
                    st.session_state.history = []
                    st.session_state.trace = []
                st.rerun()
            col_title.caption(f"{s['message_count']} messages · {s['updated_at'][:16]}")
    else:
        st.caption("No saved conversations yet.")

# Display chat messages
for message in st.session_state.history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
if prompt := st.chat_input("e.g. Two of us in London this Sunday afternoon. We love fairy tales.", disabled=not api_key):
    st.session_state.history.append({"role": "user", "content": prompt})
    chat_storage.save_messages(st.session_state.current_session_id, st.session_state.history)
    with st.chat_message("user"):
        st.write(prompt)
    with st.spinner("Checking the guide…"):
        reply, trace = service.run_chat(st.session_state.history, api_key)
    st.session_state.history.append({"role": "assistant", "content": reply})
    st.session_state.trace = trace
    chat_storage.save_messages(st.session_state.current_session_id, st.session_state.history)
    st.rerun()
