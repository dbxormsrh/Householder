# Simple Ledger

개인 소비 패턴 분석 및 간편한 거래 기록을 위한 웹 기반 가계부 애플리케이션

## 1. Overview

개인 소비 패턴을 파악하고 개선하기 위해 개발한 가계부 애플리케이션이다.

기존 가계부 애플리케이션의 복잡한 기능 구성과 입력 과정은 소비 발생 시점의 즉각적인 기록을 어렵게 할 수 있다. 기록이 지연될 경우 소비 내역이 누락되거나 부정확하게 기록되어 소비 패턴 분석의 정확도에 영향을 미칠 수 있다.

이를 개선하기 위해 다음 두 가지 목적을 중심으로 개발하였다.

- 웹 기반 접근과 간결한 인터페이스를 통한 즉각적인 수입·지출 기록
- 통계 및 데이터 시각화를 통한 개인 소비 패턴 분석

Gemini를 활용하여 약 1~2일간 초기 개발을 진행하였으며, 이후 수개월간 실제 개인 가계부로 활용하였다.

## 2. Key Features

### 거래 기록 및 자산 관리

- 수입, 지출 및 자산 간 이체 기록
- 거래 유형, 자산 및 분류별 내역 조회 및 삭제
- 거래 내역을 기반으로 자산별 잔액 계산
- 유동성 자산과 저축·투자 자산 구분
- 간편결제 수단의 잔액 부족 시 가계부 내 충전(이체) 기록 자동 생성

### 소비 패턴 분석

- 일별, 월별, 연별 및 누적 수입·지출 분석
- 기간, 자산 및 소비 분류 기반 데이터 필터링
- Bar Chart 및 Line Chart를 활용한 수입·지출 추세 시각화
- Donut Chart를 활용한 대분류별 지출 비중 분석
- Sunburst Chart를 활용한 대분류·소분류 기반 계층적 지출 분석

### 사용자 정의 설정

- 자산 추가 및 유형 관리
- 소비 대분류 및 소분류 관리
- 통계 조회 환경 및 사용자 설정 저장

## 3. Screenshots

### Transaction & Asset Management

거래 내역 입력 및 자산 현황 조회

![거래 입력 및 자산 관리 화면](assets/transaction.png)

### Income & Expense Analysis

조회 기간 및 집계 기준 설정, 수입·지출 통계 확인

![수입 및 지출 통계 화면](assets/statistics.png)

기간별 수입·지출 추세와 소비 분류별 지출 비중 시각화

![소비 패턴 시각화 화면](assets/visualization.png)

### Settings

사용자별 자산 및 소비 분류 설정

![자산 및 소비 분류 설정 화면](assets/settings.png)

## 4. Tech Stack

| Category | Technology |
| --- | --- |
| Language | Python |
| Web Framework | Streamlit |
| Data Processing | Pandas |
| Data Visualization | Plotly |
| Data Storage | CSV, JSON |
| AI-assisted Development | Gemini |

## 5. Project Structure

| File / Directory | Description |
| --- | --- |
| `main.py` | 애플리케이션 진입점 및 화면 구성 |
| `views.py` | 사용자 인터페이스 및 데이터 시각화 |
| `modules.py` | 데이터 입출력, 자산 잔액 계산 및 거래 처리 로직 |
| `constants.py` | 공통 상수 정의 |
| `config.json` | 자산 및 소비 분류 설정 |
| `preferences.json` | 사용자 환경 설정 |
| `requirements.txt` | 프로젝트 의존성 |
| `assets/` | README에 사용되는 실행 화면 이미지 |

거래 내역은 로컬의 `household_data.csv`에 저장되며, 개인 금융 데이터 보호를 위해 해당 파일은 Git 저장소에서 제외하였다. 파일이 없는 경우 빈 거래 내역으로 시작하며, 거래 등록 시 CSV 파일이 생성된다.

## 6. Getting Started

프로젝트 루트 디렉터리에서 다음 명령어를 실행한다.

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Run Application

```bash
streamlit run main.py
```

실행 후 브라우저에서 `http://localhost:8501`로 접속한다.

## 7. Future Improvements

- 기존 거래 내역 수정 기능
- 반복적인 고정비 입력 간소화
- 평일 및 주말 소비 패턴 비교
- 고정비 및 변동비 상세 분석
- 예산 설정 및 잔여 예산 시각화

현재 주요 기능이 구현된 상태이며, 위 항목은 추가 개발을 고려했던 기능이다.
