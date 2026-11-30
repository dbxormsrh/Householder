# 파일명: views.py
import streamlit as st
import pandas as pd
import plotly.express as px
import datetime
import numpy as np
import constants as C
from modules import DataHandler, LedgerLogic


'''
 평일 - 주말 구분, 점심-저녁-간식 등 상세 소비내용에 따른 통계 정리, 일회성 지출(ex. 여행 경비, 병원비, 물건 구매 등)과 유동비와 고정비의 성격을 모두 띄는 소비(ex. 식비, 가스비, 전기 등) 등 명확히 구분이 어려운 지출들에 대한 통계 확인

 고정비의 금액을 세목별로 지정해놓고, 값 입력 없이 등록을 누르면 해당 저장된 값이 등록되고, 값을 입력하고 등록할 경우 저장된 값이 바뀌면서 해입력 금액 등록
 작성 내용 수정 구현(카카오페이, 쿠팡 등도 함께 수정 필요)
 left budget에 대한 progress bar 작성
'''

# --- Helper: 콜백 및 유틸 ---
def save_pref_callback(key, widget_key):
    """설정 저장 콜백"""
    prefs = DataHandler.load_json(C.FILE_PREF, {})
    prefs[key] = st.session_state[widget_key]
    DataHandler.save_json(C.FILE_PREF, prefs)

def process_input_callback(date, t_type, asset_opts, config, current_balances):
    """입력 처리 콜백 wrapper"""
    asset_val = st.session_state.get('w_asset', asset_opts[0])
    af_val = st.session_state.get('w_af', asset_opts[0])
    at_val = st.session_state.get('w_at', asset_opts[0])
    main_val = st.session_state.get('w_main', C.LABEL_NO_SEL)
    sub_val = st.session_state.get('w_sub', "")
    desc = st.session_state.get('input_desc', "")
    amt = st.session_state.get('input_amt', 0)

    success, msg = LedgerLogic.add_transaction(
        date, t_type, asset_val, af_val, at_val, main_val, sub_val, desc, amt, config, current_balances
    )
    
    if success:
        st.session_state['input_desc'] = ""
        st.session_state['input_amt'] = 0
        st.toast(msg, icon="✅")
    else:
        st.error(msg)

# --- Tabs ---
def render_entry_tab(df, config, all_assets, current_balances):
    # 1. 입력 폼
    with st.expander("➕ 내역 추가", expanded=True):
        c1, c2, c3, c4 = st.columns(4)
        
        with c1:
            date = st.date_input("날짜", datetime.date.today())
            t_type = st.selectbox("구분", [C.TYPE_EXP, C.TYPE_INC, C.TYPE_TRF])
        
        with c2:
            if t_type == C.TYPE_TRF:
                st.selectbox("출금 자산", all_assets, key='w_af')
                st.selectbox("입금 자산", all_assets, key='w_at')
            else:
                st.selectbox("자산", all_assets, key='w_asset')
                main_opts = list(config['categories'].keys())
                if t_type == C.TYPE_INC: main_opts = [C.LABEL_NO_SEL] + main_opts
                st.selectbox("대분류", main_opts, key='w_main')

        with c3:
            current_main = st.session_state.get('w_main')
            sub_opts = []
            if t_type != C.TYPE_TRF and current_main and current_main != C.LABEL_NO_SEL:
                sub_opts = config['categories'].get(current_main, [])
            
            if sub_opts: st.selectbox("소분류", sub_opts, key='w_sub')
            else: st.text_input("소분류", key='w_sub')
            
            st.text_input("내용", key="input_desc")

        with c4:
            st.number_input("금액", step=1000, key="input_amt")
            st.write("")
            st.button("등록", type="primary", width='stretch',
                      on_click=process_input_callback,
                      args=(date, t_type, all_assets, config, current_balances))

    st.divider()

    # 2. 자산 현황
    active_sum = sum(current_balances.get(a, 0) for a in config['assets'])
    save_sum = sum(current_balances.get(a, 0) for a in config['savings_assets'])
    
    c_stat1, c_stat2 = st.columns(2)
    c_stat1.metric("💸 유동성 자산", f"{active_sum:,} 원")
    c_stat2.metric("🏦 저축/투자 자산", f"{save_sum:,} 원")
    
    with st.expander("자산 상세 보기"):
        ac1, ac2 = st.columns(2)
        with ac1:
            for a in config['assets']: st.caption(f"{a}: **{current_balances.get(a,0):,}**")
        with ac2:
            for a in config['savings_assets']: st.caption(f"{a}: **{current_balances.get(a,0):,}**")

    st.divider()

    # 3. 내역 조회
    fc1, fc2, fc3, fc4 = st.columns(4)
    with fc1: f_types = st.multiselect("구분", [C.TYPE_INC, C.TYPE_EXP, C.TYPE_TRF])
    with fc2: f_assets = st.multiselect("자산", all_assets)
    with fc3: f_mains = st.multiselect("대분류", list(config['categories'].keys()))
    with fc4: 
        all_subs = sorted(df[C.COL_SUB].unique()) if not df.empty else []
        f_subs = st.multiselect("소분류", all_subs)

    mask = [True] * len(df)
    if f_types: mask &= df[C.COL_TYPE].isin(f_types)
    if f_assets: mask &= df[C.COL_ASSET].isin(f_assets)
    if f_mains: mask &= df[C.COL_MAIN].isin(f_mains)
    if f_subs: mask &= df[C.COL_SUB].isin(f_subs)
    
    filtered_df = df[mask].sort_values(by=C.COL_DATE, ascending=False) if not df.empty else df

    event = st.dataframe(
        filtered_df,
        width='stretch',
        hide_index=True,
        on_select='rerun',
        selection_mode='multi-row',
        column_config={C.COL_AMT: st.column_config.NumberColumn(format="%d 원")}
    )

    if event.selection.get('rows'):
        if st.button("선택한 내역 삭제", type="primary"):
            ids = filtered_df.iloc[event.selection['rows']].index
            df = df.drop(ids)
            DataHandler.save_csv(df)
            st.toast("삭제 완료")
            st.rerun()

def render_stats_tab(df, config, all_assets):
    prefs = DataHandler.load_json(C.FILE_PREF, {})
    
    s_date = prefs.get('s_date', str(datetime.date.today().replace(day=1)))
    e_date = prefs.get('e_date', str(datetime.date.today()))
    agg_type = prefs.get('agg', C.STAT_AGG_DAYS)
    
    st.subheader("📊 통계 및 그래프 분석")

    # 1. 컨트롤 패널
    c1, c2, c3, c4 = st.columns(4)
    d_start = c1.date_input("시작", datetime.datetime.strptime(s_date, "%Y-%m-%d"), key='pd_s', on_change=save_pref_callback, args=('s_date', 'pd_s'))
    d_end = c2.date_input("종료", datetime.datetime.strptime(e_date, "%Y-%m-%d"), key='pd_e', on_change=save_pref_callback, args=('e_date', 'pd_e'))
    agg = c3.radio("기준", [C.STAT_AGG_DAYS, C.STAT_AGG_MONTHS, C.STAT_AGG_YEARS, C.STAT_AGG_CUM], index=0, horizontal=True, key='pd_a', on_change=save_pref_callback, args=('agg', 'pd_a'))
    use_log = c4.checkbox("로그 스케일", prefs.get('log', False), key='pd_l', on_change=save_pref_callback, args=('log', 'pd_l'))

    # 2. 상세 분석 필터 (사용자 요청: 복원됨)
    with st.expander("🔎 상세 분석 필터 (자산/분류 선택)", expanded=False):
        fc1, fc2, fc3 = st.columns(3)
        with fc1: sel_assets = st.multiselect("자산 선택", all_assets)
        with fc2: sel_mains = st.multiselect("대분류 선택", list(config['categories'].keys()))
        with fc3:
            unique_subs = sorted(df[C.COL_SUB].unique()) if not df.empty else []
            sel_subs = st.multiselect("소분류 선택", unique_subs)

    # 3. 데이터 필터링
    mask = (df[C.COL_DATE] >= str(d_start)) & (df[C.COL_DATE] <= str(d_end)) & (df[C.COL_TYPE] != C.TYPE_TRF)
    
    if sel_assets: mask &= df[C.COL_ASSET].isin(sel_assets)
    if sel_mains: mask &= df[C.COL_MAIN].isin(sel_mains)
    if sel_subs: mask &= df[C.COL_SUB].isin(sel_subs)

    pdf = df[mask].copy()
    
    if pdf.empty:
        st.warning("선택한 조건에 해당하는 데이터가 없습니다.")
        return

    # 4. 요약 지표
    inc = pdf[pdf[C.COL_TYPE] == C.TYPE_INC][C.COL_AMT].sum()
    exp = pdf[pdf[C.COL_TYPE] == C.TYPE_EXP][C.COL_AMT].sum()
    net = inc - exp
    
    m1, m2, m3 = st.columns(3)
    m1.metric("총 수입", f"{inc:,} 원")
    m2.metric("총 지출", f"{exp:,} 원")
    m3.metric("순손익", f"{net:,} 원", delta=f"{net:,} 원")

    st.divider()

    # 5. 차트 데이터 가공
    pdf[C.COL_DATE] = pd.to_datetime(pdf[C.COL_DATE])
    fmt_map = {C.STAT_AGG_DAYS: '%Y-%m-%d', C.STAT_AGG_MONTHS: '%Y-%m', C.STAT_AGG_YEARS: '%Y'}
    
    if agg in fmt_map:
        pdf['G_DATE'] = pdf[C.COL_DATE].dt.strftime(fmt_map[agg])
    else:
        pdf['G_DATE'] = pdf[C.COL_DATE]

    grouped = pdf.groupby(['G_DATE', C.COL_TYPE])[C.COL_AMT].sum().reset_index()

    # --- 메인 차트: 흐름 분석 ---
    # 사용자 요청: 수입(파랑), 지출(빨강)
    color_map = {C.TYPE_INC: '#2980b9', C.TYPE_EXP: '#c0392b'} 

    if agg == C.STAT_AGG_CUM:
        grouped = grouped.sort_values('G_DATE')
        grouped[C.COL_AMT] = grouped.groupby(C.COL_TYPE)[C.COL_AMT].cumsum()
        fig = px.line(grouped, x='G_DATE', y=C.COL_AMT, color=C.COL_TYPE, markers=True, log_y=use_log,
                      color_discrete_map=color_map)
    else:
        fig = px.bar(grouped, x='G_DATE', y=C.COL_AMT, color=C.COL_TYPE, barmode='group', log_y=use_log,
                     text_auto=',.0f', color_discrete_map=color_map)
        
        # 사용자 요청: 툴팁 디자인 개선
        fig.update_traces(
            hovertemplate=(
                "<b>%{x}</b><br>"
                "구분: %{fullData.name}<br>"
                "금액: <b>%{y:,.0f} 원</b>"
                "<extra></extra>"
            )
        )

    st.plotly_chart(fig, width='stretch')

    # --- 상세 차트: 지출 분석 ---
    exp_df = pdf[pdf[C.COL_TYPE] == C.TYPE_EXP]
    if not exp_df.empty:
        c_pie, c_sun = st.columns(2)
        
        # 파이 차트
        with c_pie:
            pie_df = exp_df.groupby(C.COL_MAIN)[C.COL_AMT].sum().reset_index()
            fig_pie = px.pie(pie_df, values=C.COL_AMT, names=C.COL_MAIN, hole=0.4, title="대분류 비중")
            fig_pie.update_traces(
                textposition='inside', 
                textinfo='percent+label',
                hovertemplate="<b>%{label}</b><br>%{value:,.0f} 원<br>(%{percent})"
            )
            st.plotly_chart(fig_pie, width='stretch')

        with c_sun:
            # 1. 썬버스트 차트
            exp_df[C.COL_SUB] = exp_df[C.COL_SUB].replace("", "기타")
            
            fig_sun = px.sunburst(exp_df, path=[C.COL_MAIN, C.COL_SUB], values=C.COL_AMT, title="상세 계층 분석")
            fig_sun.update_traces(
                textinfo="label+percent entry",
                hovertemplate=(
                    "<span style='font-size: 18px'><b>%{label}</b></span><br>"
                    "<span style='color: gray'>%{parent}</span><br><br>"
                    "💸 <b>%{value:,.0f} 원</b><br>"
                    "📊 비중: <b>%{percentEntry:.1%}</b>"
                    "<extra></extra>"
                )
            )
            st.plotly_chart(fig_sun, width='stretch', selection_mode="points", key="sunburst_chart")

            st.divider()

            # 2. 상세 내역 조회 필터
            st.caption("🔽 상세 거래 내역 조회")
            tf1, tf2 = st.columns(2)
            
            with tf1:
                unique_mains = sorted(exp_df[C.COL_MAIN].unique())
                t_mains = st.multiselect("대분류", unique_mains, key='tbl_f_main', label_visibility="collapsed", placeholder="대분류 선택")
            
            with tf2:
                if t_mains:
                    unique_subs = sorted(exp_df[exp_df[C.COL_MAIN].isin(t_mains)][C.COL_SUB].unique())
                else:
                    unique_subs = sorted(exp_df[C.COL_SUB].unique())
                t_subs = st.multiselect("소분류", unique_subs, key='tbl_f_sub', label_visibility="collapsed", placeholder="소분류 선택")

            # 3. 데이터 필터링 및 가공
            tbl_data = exp_df.copy()
            
            if t_mains:
                tbl_data = tbl_data[tbl_data[C.COL_MAIN].isin(t_mains)]
            if t_subs:
                tbl_data = tbl_data[tbl_data[C.COL_SUB].isin(t_subs)]

            # 날짜 포맷 변경 (시간 제거)
            tbl_data[C.COL_DATE] = tbl_data[C.COL_DATE].dt.strftime('%Y-%m-%d')

            # 정렬
            tbl_data = tbl_data.sort_values(by=C.COL_DATE, ascending=False)

            # 컬럼 정의
            cols = [C.COL_DATE, C.COL_ASSET, C.COL_MAIN, C.COL_SUB, C.COL_DESC, C.COL_AMT]

            st.dataframe(
                tbl_data[cols],
                hide_index=True,
                column_config={
                    C.COL_DATE: "날짜",
                    C.COL_ASSET: "자산",
                    C.COL_MAIN: "대분류",
                    C.COL_SUB: "소분류",
                    C.COL_DESC: "내용",
                    C.COL_AMT: st.column_config.NumberColumn("금액", format="%d 원")
                },
                width='stretch'
            )

def render_settings_tab(config, all_assets):
    def _render_list_manager(title, item_list, move_target_list=None):
        st.markdown(f"###### {title}")
        for item in item_list:
            c1, c2 = st.columns([4, 1])
            c1.text(f"- {item}")
            
            if c2.button("삭제/이동", key=f"del_{title}_{item}"):
                item_list.remove(item)
                if move_target_list is not None:
                    move_target_list.append(item)
                DataHandler.save_json(C.FILE_CONFIG, config)
                st.rerun()

    c1, c2 = st.columns(2)
    
    with c1:
        st.subheader("🏦 자산 설정")
        new_asset = st.text_input("새 자산 이름", key="new_asset_in")
        atype = st.radio("유형", ["일반", "저축"], horizontal=True)
        if st.button("추가", key="add_asset_btn"):
            target = config['assets'] if atype == "일반" else config['savings_assets']
            if new_asset and new_asset not in all_assets:
                target.append(new_asset)
                DataHandler.save_json(C.FILE_CONFIG, config)
                st.rerun()

        st.divider()
        _render_list_manager("일반 자산", config['assets'], config['savings_assets'])
        st.write("")
        _render_list_manager("저축 자산", config['savings_assets'], config['assets'])

    with c2:
        st.subheader("📂 분류 설정")
        new_main = st.text_input("새 대분류", key="new_main_in")
        if st.button("추가", key="add_main_btn"):
            if new_main and new_main not in config['categories']:
                config['categories'][new_main] = []
                DataHandler.save_json(C.FILE_CONFIG, config)
                st.rerun()
        
        st.divider()
        target_cat = st.selectbox("소분류 관리할 대분류", list(config['categories'].keys()))
        if target_cat:
            new_sub = st.text_input("새 소분류", key="new_sub_in")
            if st.button("소분류 추가"):
                if new_sub not in config['categories'][target_cat]:
                    config['categories'][target_cat].append(new_sub)
                    DataHandler.save_json(C.FILE_CONFIG, config)
                    st.rerun()
            
            _render_list_manager(f"'{target_cat}' 소분류", config['categories'][target_cat])
            
            if st.button(f"🚨 '{target_cat}' 대분류 삭제"):
                del config['categories'][target_cat]
                DataHandler.save_json(C.FILE_CONFIG, config)
                st.rerun()