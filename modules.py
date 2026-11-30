# 파일명: modules.py
import pandas as pd
import json
import os
import math
import datetime
import streamlit as st
import constants as C  # 상수 파일 임포트

# --- 1. 통합 데이터 핸들러 (File I/O 통합) ---
class DataHandler:
    @staticmethod
    def load_csv() -> pd.DataFrame:
        if not os.path.exists(C.FILE_DATA):
            return pd.DataFrame(columns=[C.COL_DATE, C.COL_TYPE, C.COL_ASSET, C.COL_MAIN, C.COL_SUB, C.COL_DESC, C.COL_AMT])
        
        try:
            df = pd.read_csv(C.FILE_DATA)
            # 전처리: 금액 콤마 제거 및 정수 변환
            if C.COL_AMT in df.columns:
                df[C.COL_AMT] = pd.to_numeric(df[C.COL_AMT].astype(str).str.replace(',', ''), errors='coerce').fillna(0).astype(int)
            
            # 결측치 처리
            str_cols = [C.COL_TYPE, C.COL_ASSET, C.COL_MAIN, C.COL_SUB, C.COL_DESC]
            for col in str_cols:
                if col in df.columns:
                    df[col] = df[col].fillna("")
            
            # 날짜 변환
            if C.COL_DATE in df.columns:
                df[C.COL_DATE] = pd.to_datetime(df[C.COL_DATE], errors='coerce').dt.strftime("%Y-%m-%d")
                df = df.dropna(subset=[C.COL_DATE])
                
            return df
        except Exception as e:
            st.error(f"데이터 로드 오류: {e}")
            return pd.DataFrame()

    @staticmethod
    def save_csv(df: pd.DataFrame):
        df.to_csv(C.FILE_DATA, index=False, encoding='utf-8-sig')

    @staticmethod
    def load_json(path, default_data):
        if os.path.exists(path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # config.json의 경우 필수 키 보장
                    if path == C.FILE_CONFIG and "savings_assets" not in data:
                        data["savings_assets"] = []
                    return data
            except:
                pass
        return default_data.copy()

    @staticmethod
    def save_json(path, data):
        # 날짜 객체 직렬화 처리
        def default_serializer(obj):
            if isinstance(obj, (datetime.date, datetime.datetime)):
                return obj.strftime("%Y-%m-%d")
            raise TypeError("Type not serializable")

        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4, default=default_serializer)

# --- 2. 비즈니스 로직 (계산 및 트랜잭션) ---
class LedgerLogic:
    @staticmethod
    def get_default_config():
        return {
            "assets": ["현금", "하나은행", "신한은행", "카카오페이", "네이버페이", "쿠팡"],
            "savings_assets": ["청약저축", "비상금통장"],
            "categories": {
                "식비": ["점심", "저녁", "회식", "간식", "카페"],
                "교통": ["택시", "버스/지하철", "기차", "주유비"],
                "쇼핑": ["의류", "전자기기", "생필품", "선물"],
                "주거/통신": ["월세", "관리비", "휴대폰요금", "인터넷"],
                "수입": ["월급", "보너스", "용돈", "금융소득"],
                "기타": ["경조사", "회비", "기부금"]
            }
        }

    @staticmethod
    def calculate_balances(df: pd.DataFrame, all_assets: list) -> dict:
        """
        자산별 잔액 계산 (기존 로직과 동일 결과 보장)
        Vectorization 대신 안전한 Iteration 사용하되 속도 최적화
        """
        balance_map = {asset: 0 for asset in all_assets}
        
        # itertuples는 iterrows보다 훨씬 빠름
        for row in df.itertuples(index=False):
            # getattr를 사용하여 동적 컬럼명 대응
            t_type = getattr(row, C.COL_TYPE)
            amt = getattr(row, C.COL_AMT)
            asset = getattr(row, C.COL_ASSET)
            main_cat = getattr(row, C.COL_MAIN) # 이체 시 타겟 자산

            if asset in balance_map:
                if t_type == C.TYPE_INC:
                    balance_map[asset] += amt
                elif t_type == C.TYPE_EXP:
                    balance_map[asset] -= amt
                elif t_type == C.TYPE_TRF:
                    balance_map[asset] -= amt
            
            # 이체 입금 처리
            if t_type == C.TYPE_TRF and main_cat in balance_map:
                balance_map[main_cat] += amt
                
        return balance_map

    @staticmethod
    def add_transaction(date, t_type, asset, asset_from, asset_to, main, sub, desc, amt, config, current_balances):
        """트랜잭션 추가 및 자동 충전 로직 (View에서 분리)"""
        if amt == 0 and desc == "":
            return False, "금액이나 내용을 입력해주세요."

        df = DataHandler.load_csv()
        new_rows = []

        # 1. 자동 충전 로직 (기존 기능 완전 보존)
        if t_type == C.TYPE_EXP and asset in ["네이버페이", "카카오페이", "쿠팡"]:
            cur_bal = current_balances.get(asset, 0)
            if cur_bal < amt:
                shortfall = amt - cur_bal
                charge = 0
                if asset in ["네이버페이", "카카오페이"]:
                    charge = 10000 if shortfall < 10000 else shortfall
                elif asset == "쿠팡":
                    # 10만원 단위 올림 충전
                    charge = math.ceil(shortfall / 100000) * 100000
                    charge = max(100000, charge)
                
                if charge > 0:
                    new_rows.append({
                        C.COL_DATE: date, C.COL_TYPE: C.TYPE_TRF, 
                        C.COL_ASSET: '하나은행', C.COL_MAIN: asset, # 하나은행 -> 페이
                        C.COL_SUB: '', C.COL_DESC: f'자동충전({asset})', C.COL_AMT: charge
                    })
                    st.toast(f"⚡ {asset} 잔액 부족! 하나은행에서 {charge:,}원 자동 충전.", icon="🔋")

        # 2. 본 거래 추가
        row = {
            C.COL_DATE: date, C.COL_TYPE: t_type, C.COL_ASSET: asset,
            C.COL_MAIN: main, C.COL_SUB: sub, C.COL_DESC: desc, C.COL_AMT: amt
        }
        
        if t_type == C.TYPE_TRF:
            if asset_from == asset_to: return False, "출금/입금 자산이 같습니다."
            row[C.COL_ASSET] = asset_from
            row[C.COL_MAIN] = asset_to # 이체 시 대분류가 입금자산
            row[C.COL_SUB] = ""
        
        new_rows.append(row)
        
        # 저장
        df = pd.concat([df, pd.DataFrame(new_rows)], ignore_index=True)
        DataHandler.save_csv(df)
        return True, "저장되었습니다."