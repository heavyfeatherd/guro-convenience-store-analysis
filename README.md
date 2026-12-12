# 구로구 편의점 상권 분석 및 고객 세그멘테이션

구로구 편의점 주변 상권을 공공 집계 데이터로 유형화하고, 유형별 고객 프로파일과 매장 운영 가설을 제안하는 프로젝트입니다. 원자료를 확보·검증한 뒤에만 결과를 작성하며, 저장소에는 임의의 분석 결과가 없습니다.

## 목표
- 상권별 편의점 경쟁 환경과 추정매출·인구 특성 파악
- 고객 연령·성별·시간대·요일 지표를 이용한 상권 세그먼트 구성
- 관찰한 특성에 근거해 타깃 고객과 상품군·운영시간·프로모션 가설 제안

공개 집계 자료에는 개별 영수증의 상품 조합이 없습니다. 따라서 진짜 거래 단위 장바구니 분석(동시구매/연관규칙)은 불가능합니다. 상품 운영 제안은 집계 수요 패턴을 이용한 가설이며, 내부 POS 자료로 검증해야 합니다.

## 공식 데이터 출처
- [서울시 상권분석서비스 추정매출-상권](https://data.seoul.go.kr/dataList/OA-15572/S/1/datasetView.do)
- [점포-상권](https://data.seoul.go.kr/dataList/OA-15577/S/1/datasetView.do)
- [길단위인구-상권](https://data.seoul.go.kr/dataList/OA-15568/S/1/datasetView.do)
- [상주인구-상권](https://data.seoul.go.kr/dataList/OA-15584/S/1/datasetView.do)
- [추정매출-상권배후지](https://data.seoul.go.kr/dataList/OA-15573/S/1/datasetView.do)
- [서울 열린데이터광장](https://data.seoul.go.kr/) · [우리마을가게 상권분석서비스](https://golmok.seoul.go.kr/)

다운로드 파일·형식·이용조건·컬럼 정의·업종 코드는 수집 시점에 다시 확인해야 합니다. 상세 확인 목록은 [data/README.md](data/README.md)를 보세요. 2024년부터 공간 단위가 표준단위구역으로 바뀌었으므로 시계열 공간키·경계를 검증하고 다른 단위를 그대로 이어 붙이지 않습니다.

## 시작
Python 3.10 이상 권장.
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
jupyter lab
```
원자료는 이용조건 확인 후 `data/raw/`에 직접 놓으세요. 대용량 또는 재배포 제한 원자료와 분석 산출물은 커밋하지 않습니다.

## 분석 순서
1. `01_data_collection.ipynb`: 공식 출처 확인 및 로컬 파일 인벤토리
2. `02_data_quality_check.ipynb`: 컬럼·결측·중복·코드·기간·단위 점검
3. `03_trade_area_analysis.ipynb`: 데이터 범위·품질 탐색, 2025년 4분기 기초 비교와 예비 운영 가설
4. `04_customer_segmentation.ipynb`: 검증된 고객·소비 특성으로 세그먼트 구성
5. `05_store_strategy.ipynb`: 관찰된 세그먼트별 운영 가설 정리

세그먼트 유형·전략을 분석 전에 결과처럼 단정하지 않습니다. 탐색 노트북의 예비 관찰은 제한된 관측 표본으로 확인한 가설이며, 모델링과 POS 자료로 후속 검증합니다. 실제 컬럼명과 업종코드 매핑은 아직 검증해야 합니다. 추정매출은 개별 점포 POS 매출이 아니며, 집계 데이터는 개인 구매행동을 보여주지 않습니다.
