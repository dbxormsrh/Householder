# 파일명: main.py
import streamlit as st
from modules import DataHandler, LedgerLogic
from views import render_entry_tab, render_stats_tab, render_settings_tab
import constants as C

def main():
    st.set_page_config(page_title="Simple Ledger", layout="wide", page_icon="💰")
    
    # 1. 데이터 및 설정 로드
    df = DataHandler.load_csv()
    config = DataHandler.load_json(C.FILE_CONFIG, LedgerLogic.get_default_config())
    
    all_assets = config['assets'] + config['savings_assets']
    current_balances = LedgerLogic.calculate_balances(df, all_assets)

    st.title("💰 나만의 웹 가계부")
    
    t1, t2, t3 = st.tabs(["📝 입력/조회", "📊 통계", "⚙️ 설정"])
    
    with t1: render_entry_tab(df, config, all_assets, current_balances)
    with t2: render_stats_tab(df, config, all_assets)
    with t3: render_settings_tab(config, all_assets)

if __name__ == "__main__":
    main()