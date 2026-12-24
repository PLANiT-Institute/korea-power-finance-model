# korea-power-finance-model

[English](README.md)

한국 전력 시스템과 그 비용을 내는 기관들의 재무를 함께 다루는 공개 모형입니다. 묻는 것은 하나입니다. 반도체와
데이터센터 같은 큰 전력 수요가 새로 들어올 때, 정책 묶음에 따라 **무엇이 지어지고, 비용이 얼마나 들고, CO2가 얼마나
나오고, 누가 부담하는지**가 어떻게 달라지는가?

모형은 두 단계입니다.

1. **전력 시스템.** 선형 최적화(PyPSA, HiGHS)로 17개 시도의 신규 발전소, 배터리, 전력망 확충과 운전을 2027년, 2030년,
   2035년에 대해 정합니다.
2. **장부.** 그 결과를 2026~2035년 연도별 장부로 옮깁니다. 한국전력(단일 구매자), 정부, 정책은행, 전기 소비자가 대상이고
   한전채와 법정 발행 한도도 계산합니다.

## 재현할 수 있는 것과 없는 것

| | 이 저장소만으로 |
|---|---|
| **가상 예시** 전력망으로 모든 시나리오 실행 | 됩니다. 숫자에 의미는 없고, 모형이 돌아가는 것을 보여 줍니다 |
| 모든 가정값 확인과 변경 | 됩니다. [`data/inputs/assumptions.yaml`](data/inputs/assumptions.yaml) |
| [`reference/`](reference/SOURCE.md) 결과표 재현 | **안 됩니다.** 다시 배포할 수 없는 시도별 전력망 자료가 필요합니다. 그 자료가 있으면 `pytest tests/regression`이 모든 숫자를 대조합니다 |
| 자기 전력망 자료로 실행 | 됩니다. 파일 8개이며 형식은 [`docs/network_data.md`](docs/network_data.md)에 있습니다 |

## 빠른 시작

Python 3.12 이상이 필요합니다.

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

kpfm list                            # 시나리오 목록
kpfm run --ids REF,S1,K0,K3 --workers 4   # 탄소가격을 정하는 K0_cap도 함께 풉니다
kpfm analyze                         # output/tables 에 결과표
pytest tests/unit                    # 빠른 점검
```

다섯 건을 푸는 데 코어 4개로 5분쯤 걸립니다. 한 건(3개 연도)은 코어 하나로 2~4분, 대표일이 25일인 실행은 10분쯤 걸립니다. 입력값, 전력망 자료, 시나리오가 그대로면 저장된 결과를 다시 씁니다.

## 정책 묶음

| 묶음 | K0과 다른 점 |
|---|---|
| K0 | 현행 제도 |
| K1 | 투자 보조금과 이자 지원 |
| K2 | 정책 대출과 신용 보증 |
| K3 | 신규 태양광·풍력에 장기 고정가격 계약 |
| K4 | K3 + 투자 보조금과 이자 지원 |
| K5 | K3 + 전력망 확충비를 정부가 부담 |
| K6 | K3 + 배출권거래제 개편과 해외 자본 |
| K7 | K6 + 원가 반영 요금과 에너지다소비 업종 환급 |

주 비교에서는 모든 묶음에 같은 탄소가격을 적용하고 배출 상한은 두지 않습니다. 그래서 결과 차이는 묶음에서 나옵니다.
58개 시나리오는 [`docs/scenarios.md`](docs/scenarios.md)에 있습니다.

## 결과를 쓰기 전에

기록된 입력값 144개 가운데 105개가 가정이고, 그중 88개는 출처가 없습니다. 영향이 큰 것은 전력망 확충 단가, 정책별
자본비용, 정부가 전력망에 돈을 댈 때의 금리 4.5%입니다. 결과는 이 가정 아래에서 각 부분이 어떻게 맞물리는지를 보여 줄 뿐
전망이 아닙니다. [`docs/limitations.md`](docs/limitations.md)와 [`docs/known_issues.md`](docs/known_issues.md)를 먼저 읽어 주세요.

방법 설명은 [`docs/methodology.ko.md`](docs/methodology.ko.md)에 있습니다. 나머지 문서는 영어입니다.

## 라이선스

코드는 MIT, 문서와 입력값과 결과표는 CC BY 4.0, 가상 예시는 CC0입니다. [`LICENSE`](LICENSE),
[`LICENSE-DATA.md`](LICENSE-DATA.md)를 보세요. 인용 정보는 [`CITATION.cff`](CITATION.cff)에 있습니다.

코드는 AI 코딩 도구의 도움을 받아 작성했습니다.
