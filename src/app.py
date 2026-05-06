import sys
import os
import streamlit as st
import pandas as pd
import requests
from scraper import scrape_url
from database import query, check_database

sys.path.append(os.path.dirname(__file__))

st.set_page_config(page_title="WebScraper Master", page_icon="🕷️", layout="wide")

with st.sidebar:
    st.title("🕷️ WebScraper")
    
    # Izpis ce baza vreji dela
    db_ok = False
    try:
        if check_database():
            st.success("Baza: Povezano")
            db_ok = True
    except:
        st.error("Baza: Napaka")
    
    st.divider()
    st.markdown("### API Dostop")
    st.markdown("[Odpri Swagger UI (Docs)](http://localhost:8000/docs)")
    st.caption("Za testiranje POST/GET zahtevkov")

st.title("Upravljanje s podatki")

tab1, tab2, tab3 = st.tabs(["📋 Pregled Baze", "🚀 Scraper", "✍️ Ročni vnos"])

with tab1:
    st.subheader("Zadnji vpisi v bazi")
    data = query("SELECT id, url, title, scraped_at FROM scraped_pages ORDER BY scraped_at DESC LIMIT 20")
    if data:
        st.dataframe(pd.DataFrame(data), use_container_width=True)
    else:
        st.info("Baza je trenutno prazna.")

# Scraper z Regex analizo
with tab2:
    st.subheader("Analiza tarče")
    url_to_scrape = st.text_input("Vnesi URL za analizo (npr. lokalni demo):")
    if st.button("Sproži globoko skeniranje"):
        if url_to_scrape:
            with st.spinner("Ekstrakcija kritičnih informacij..."):
                try:
                    res = scrape_url(url_to_scrape)
                    st.success(f"Skeniranje končano! Najdenih {res['found_items']} vektorjev napada.")
                    
                    items = query("SELECT item_type, text, href FROM scraped_items WHERE page_id = :id", {"id": res['page_id']})
                    st.table(pd.DataFrame(items))
                except Exception as e:
                    st.error(f"Napaka: {e}")

# Ročni vnos
with tab3:
    st.subheader("Ročno dodajanje informacij")
    with st.form("manual_entry"):
        m_url = st.text_input("URL:")
        m_title = st.text_input("Ime tarče:")
        m_desc = st.text_area("Opombe (npr. ugotovljeno geslo):")
        if st.form_submit_button("Shrani"):
            query("INSERT INTO scraped_pages (url, title, description, scraped_at) VALUES (:u, :t, :d, now())",
                  {"u": m_url, "t": m_title, "d": m_desc})
            st.success("Shranjeno.")

if st.button("🔄 Osveži vse"):
    st.rerun()