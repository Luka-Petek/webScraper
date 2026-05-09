import sys
import os
import streamlit as st
import pandas as pd
import requests

from scraper import scrape_url
from database import query, check_database
from datetime import datetime
from localLLM_Luka import poslji_v_ollamo

sys.path.append(os.path.dirname(__file__))
st.set_page_config(page_title="WebScraper Master", page_icon="🕷️", layout="wide")

st.markdown("""
    <style>
    .stMetric { background-color: #f8f9fa; padding: 15px; border-radius: 10px; border: 1px solid #eee; }
    .stTable { border: none !important; }
    .global-stats { background-color: #ffffff; padding: 20px; border-radius: 15px; border: 1px solid #e0e0e0; margin-bottom: 25px; }
    </style>
    """, unsafe_allow_html=True)

def fix_encoding(text):
    if not text:
        return ""
    try:
        return text.encode('latin-1').decode('utf-8')
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text
    
def prikazi_rezultate_analize(page_id, url_title):
    page_data = query("SELECT * FROM scraped_pages WHERE id = :id", {"id": page_id})[0]
    items = query("SELECT item_type, text, href FROM scraped_items WHERE page_id = :id", {"id": page_id})
    
    st.divider()
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.info(f"### 📋 Povzetek: {url_title}")
        st.write(f"**URL:** {page_data['url']}")
        st.write(f"**Čas:** {page_data['scraped_at']}")
        
        if items:
            df_items = pd.DataFrame(items)
            st.bar_chart(df_items['item_type'].value_counts())
            st.metric("Najdb na tej strani", len(items))

    with col2:
        st.success(f"### 🔍 Analiza vsebine")
        if items:
            df_items = pd.DataFrame(items)
            for it_type in df_items['item_type'].unique():
                with st.expander(f"Kategorija: {it_type} ({len(df_items[df_items['item_type']==it_type])})", expanded=True):
                    filtered = df_items[df_items['item_type'] == it_type][['text', 'href']].copy()
                    filtered['text'] = filtered['text'].apply(fix_encoding)
                    st.table(filtered)
        else:
            st.warning("Ni najdenih podatkov.")

with st.sidebar:
    st.title("🕷️ Scraper Menu")
    db_ok = check_database()
    if db_ok:
        st.success("Baza: Povezano")
        stats_count = query("SELECT COUNT(*) as c FROM scraped_pages")[0]['c']
        st.metric("Vseh arhiviranih strani", stats_count)
    else:
        st.error("Baza: Napaka")
    
    st.divider()
    if st.button("🔄 Osveži vmesnik", use_container_width=True):
        st.rerun()

st.title("Upravljanje s tarčami")
tab1, tab2, tab3, tab4 = st.tabs(["📊 Globalni Pregled & Arhiv", "🚀 Novo Skeniranje", "✍️ Ročni Vnos", "🤖 Ollama LLM assistant"])

# tab1 - analitika
with tab1:
    if db_ok:
        st.subheader("🌐 Globalna analitika baze")
        
        global_data = query("""
            SELECT p.title, i.item_type, i.text 
            FROM scraped_items i 
            JOIN scraped_pages p ON i.page_id = p.id
        """)
        
        if global_data:
            df_global = pd.DataFrame(global_data)
            
            m1, m2, m3 = st.columns(3)
            with m1:
                st.metric("Skupno vseh najdb", len(df_global))
            with m2:
                top_target = df_global['title'].value_counts().idxmax()
                st.metric("Najbolj bogata tarča", top_target)
            with m3:
                most_common_type = df_global['item_type'].value_counts().idxmax()
                st.metric("Najpogostejši tip", most_common_type)
            
            #Graficni prikaz 
            c1, c2 = st.columns(2)
            with c1:
                st.write("**Porazdelitev tipov podatkov (Globalno)**")
                st.bar_chart(df_global['item_type'].value_counts())
            with c2:
                st.write("**Število najdb na posamezno tarčo**")
                st.line_chart(df_global['title'].value_counts())
        else:
            st.info("Ni dovolj podatkov za globalno analitiko.")
        
        st.divider()
        
        st.subheader("📂 Posamični arhiv napadov")
        pages = query("SELECT id, title, url FROM scraped_pages ORDER BY scraped_at DESC")
        
        if pages:
            options = {f"{p['title']} - {p['url']}": p['id'] for p in pages}
            col_sel, col_del = st.columns([4, 1])
            
            with col_sel:
                selected_label = st.selectbox("Izberi specifičen zapis za podrobnosti:", ["-- Izberi iz arhiva --"] + list(options.keys()), label_visibility="collapsed")
            
            if selected_label != "-- Izberi iz arhiva --":
                page_id = options[selected_label]
                
                with col_del:
                    if st.button("🗑️ Izbriši", use_container_width=True):
                        query("DELETE FROM scraped_items WHERE page_id = :id", {"id": page_id})
                        query("DELETE FROM scraped_pages WHERE id = :id", {"id": page_id})
                        st.rerun()
                
                prikazi_rezultate_analize(page_id, selected_label)
        else:
            st.info("Arhiv je še prazen.")

# tab2 - scanning
with tab2:
    st.subheader("Zagon nove analize")
    url_input = st.text_input("Vnesi URL tarče:", placeholder="http://")
    
    if st.button("Sproži skeniranje", use_container_width=True):
        if url_input:
            with st.spinner("Scraping v teku..."):
                try:
                    res = scrape_url(url_input)
                    st.toast("Skeniranje uspešno!", icon="✅")
                    prikazi_rezultate_analize(res['page_id'], url_input)
                except Exception as e:
                    st.error(f"Napaka: {e}")
        else:
            st.warning("Vnesi URL!")

with tab3:
    st.subheader("Ročni vnos")
    with st.form("manual_entry"):
        m_url = st.text_input("URL:")
        m_title = st.text_input("Ime:")
        m_desc = st.text_area("Opombe:")
        if st.form_submit_button("Shrani"):
            ts = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            query("INSERT INTO scraped_pages (url, title, description, scraped_at) VALUES (:u, :t, :d, :ts)",
                  {"u": m_url, "t": m_title, "d": m_desc, "ts": ts})
            st.success("Podatki shranjeni.")

# tab4 - AI OSINT KOPILOT
with tab4:
    st.subheader("🤖 Lokalni AI svetovalec (Ollama: Mistral-Nemo)")
    st.write("Izberi shranjeno tarčo iz baze in uporabi lokalni LLM za varnostno analizo njenih podatkov.")

    if db_ok:
        all_targets = query("SELECT id, title, url FROM scraped_pages ORDER BY scraped_at DESC")
        
        #llm lahko uporabis samo ce mas tarco v bazi
        if all_targets:
            target_options = {f"{t['title']} ({t['url']})": t['id'] for t in all_targets}
            selected_target_label = st.selectbox("Izberi tarčo za AI analizo:", list(target_options.keys()))
            target_id = target_options[selected_target_label]

            target_info = query("SELECT title, url FROM scraped_pages WHERE id = :id", {"id": target_id})[0]
            target_items = query("SELECT item_type, text FROM scraped_items WHERE page_id = :id", {"id": target_id})

            formatted_data = f"TARČA: {target_info['title']}\nURL: {target_info['url']}\n\nPRIDOBLJENI REZULTATI S SKENIRANJA:\n"
            if target_items:
                for idx, item in enumerate(target_items, 1):
                    formatted_data += f"{idx}. [{item['item_type']}] - {item['text']}\n"
            else:
                formatted_data += "Ni najdenih podatkov za to tarčo.\n"

            sistemski_prompt = f"""
            Si vrhunski strokovnjak za kibernetsko varnost in OSINT analitiko. Tvoja naloga je interpretirati varnostne podatke, pridobljene iz skeniranja spletnih strani.

            Spodaj so podatki o tarči, ki jih moraš analizirati:
            ---
            {formatted_data}
            ---

            Navodila za odziv:
            - Govori izključno v slovenščini.
            - Bodi kritičen, strokoven in jedrnat.
            - Opozori na resna varnostna tveganja (npr. izpostavljeni e-maili zaposlenih so lahka tarča za spear phishing).
            """

            with st.expander("Preglej surov sistemski prompt poslan LLM-ju", expanded=False):
                st.code(sistemski_prompt)

            st.divider()

            st.write("#### 🛠️ Kaj želite, da LLM stori s temi podatki?")
            
            c1, c2, c3 = st.columns(3)
            ai_action = None
            prompt_injection_text = ""

            #ta meni je samo podajanje razlicnih promptou ...
            with c1:
                if st.button("🔑 1. Grajenje Wordlista", use_container_width=True):
                    ai_action = "wordlist"
                    prompt_injection_text = "Izvleci vse osebne interese, hobije, imena in posebne besede ter na podlagi njih ustvari seznam vsaj 10 predlogov kompleksnih gesel (npr. z zamenjavo črk s številkami, kot je 'a' -> '4') za te zaposlene."
            with c2:
                if st.button("🎣 2. Simulacija Phishing Napada", use_container_width=True):
                    ai_action = "phishing"
                    prompt_injection_text = "Predlagaj scenarij ciljanega phishing (spear phishing) napada na zaposlene, ki izkorišča njihove odkrite vloge v podjetju ali hobije. Napiši primer prepričljivega e-maila v slovenščini."
            with c3:
                if st.button("👤 3. Profilacija in Tveganja", use_container_width=True):
                    ai_action = "profiling"
                    prompt_injection_text = "Naredi celovito varnostno oceno profilov teh zaposlenih. Katere osebe predstavljajo največjo varnostno grožnjo za podjetje glede na njihove vloge in zakaj?"

            st.write("---")
            custom_question = st.text_input("Ali pa zastavite poljubno vprašanje AI Kopilotu:", placeholder="Npr. Kakšno geslo bi imel Mitja glede na njegove hobije?")

            vnos_za_llm = ""
            if ai_action:
                vnos_za_llm = prompt_injection_text
            elif custom_question:
                if st.button("Pošlji vprašanje", use_container_width=True):
                    vnos_za_llm = custom_question

            if vnos_za_llm:
                with st.spinner("AI premišljuje in analizira podatke..."):
                    odgovor = poslji_v_ollamo(sistemski_prompt, vnos_za_llm)
                    
                    st.success("🤖 Odgovor AI Kopilota:")
                    st.markdown(odgovor)
                    
        else:
            st.info("V bazi nimaš še nobene uspešno poskenirane strani za analizo.")
    else:
        st.error("Baza podatkov ni dosegljiva.")