import sys
import os
import streamlit as st
import pandas as pd
import requests

sys.path.append(os.path.dirname(__file__))

from database import query, check_database
from scraper import scrape_url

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

tab1, tab2, tab3 = st.tabs(["📋 Pregled baze", "🚀 Zaženi Scraper", "✍️ Ročni vnos"])

with tab1:
    st.subheader("Zadnji vpisi v bazi")
    data = query("SELECT id, url, title, scraped_at FROM scraped_pages ORDER BY scraped_at DESC LIMIT 20")
    if data:
        st.dataframe(pd.DataFrame(data), use_container_width=True)
    else:
        st.info("Baza je trenutno prazna.")

# Avtomatsko pridobivanje podatkov (nena se dela)
with tab2:
    st.subheader("Avtomatsko pridobivanje podatkov")
    url_to_scrape = st.text_input("Vnesi celoten URL (npr. https://google.com):")
    if st.button("Skeniraj stran"):
        if url_to_scrape:
            with st.spinner("Delam..."):
                try:
                    res = scrape_url(url_to_scrape)
                    st.success(f"Uspeh! Shranjeno pod ID: {res.get('page_id')}")
                    st.rerun()
                except Exception as e:
                    st.error(f"Napaka: {e}")

# Rocni vnos podatkov
with tab3:
    st.subheader("Vnos podatkov neposredno v bazo")
    with st.form("manual_entry"):
        col1, col2 = st.columns(2)
        with col1:
            manual_url = st.text_input("URL strani:")
            manual_title = st.text_input("Naslov (Title):")
        with col2:
            manual_status = st.selectbox("HTTP Status:", [200, 404, 500, 301])
            manual_desc = st.text_area("Opis (Description):")
        
        submitted = st.form_submit_button("Shrani v bazo")
        
        if submitted:
            if manual_url and manual_title:
                insert_sql = """
                    INSERT INTO scraped_pages (url, title, description, http_status, scraped_at)
                    VALUES (:url, :title, :desc, :status, NOW())
                    RETURNING id
                """
                # Namesto (val1, val2), se posle seznam z enim slovarjem
                params = [{
                    "url": manual_url,
                    "title": manual_title,
                    "desc": manual_desc,
                    "status": manual_status
                }]
                
                try:
                    # Tukaj zdaj poslem params, ki je 'List of Dictionaries'
                    new_id = query(insert_sql, params)
                    st.success(f"Podatki shranjeni! Generiran ID: {new_id}")
                except Exception as e:
                    st.error(f"Napaka pri shranjevanju: {e}")
            else:
                st.warning("URL in Naslov sta obvezna!")

if st.button("🔄 Osveži vse"):
    st.rerun()