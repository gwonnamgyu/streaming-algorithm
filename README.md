# 과제 4 · 스트리밍 알고리즘 비교

Python 3.11 이상, 표준 라이브러리만 사용합니다. 이 폴더에서 실행합니다.

```powershell
python -m unittest -v
python stream.py
```

처음 실행할 때 [Tiny Shakespeare](https://github.com/karpathy/char-rnn/blob/master/data/tinyshakespeare/input.txt)를 내려받습니다.
오프라인에서는 원본 바이트 그대로 input.txt를 두세요. SHA-256을 검증합니다.
원본 한 줄씩 소문자로 바꾸고 영어 단어와 내부 아포스트로피를 추출합니다.
events.txt는 한 줄에 한 토큰인 재생용 파일입니다. 각 자료구조는 이를 한 번 순회합니다.

## 결과 열

results.csv는 다시 실행하면 갱신됩니다. 시간과 객체 크기는 환경에 따라 달라집니다.

- kind, a, b는 구조와 두 설정값입니다. Bloom은 비트 수와 해시 수, CMS는 폭과 깊이입니다.
- state_bytes는 완성된 구조의 객체 크기 합입니다. 공유 객체는 한 번만 셉니다.
- t1~t3는 초기화, 파일 읽기와 갱신에 걸린 초입니다. seconds는 중앙값이며 rate는 초당 레코드 수입니다.
- fp, fn, fpr, theory는 거짓 양성 수, 거짓 음성 수, 실측 거짓 양성률, 이론 근삿값입니다.
- mae, mre는 고유 키별 평균 절대오차와 평균 상대오차입니다. singleton과 frequent는 각각 실제 빈도 1과 100 이상 집단의 평균 상대오차입니다. exact는 정확히 추정한 키의 비율입니다.
- 비율은 백분율로 바꾸기 전 값입니다. 정확한 set과 dict는 별도 순회로 구성하며 근사 구조의 상태 크기에 포함하지 않습니다.

## 강의 자료의 CMS 오차 분석

`python bounds.py`를 추가로 실행하면 bounds.csv를 생성합니다.
epsilon_N은 eN/w, delta는 exp(−d)입니다. p99는 정렬한 오차의 99백분위(올림 순위), max는 최대 오차, exceedances는 기준 초과 키 수입니다.
이론은 적절한 무작위 해시 가정하에 고정 키 하나에 적용됩니다. 고정 SHAKE-256으로 관측한 초과 키 비율이 곧 실패 확률은 아닙니다.

참고 자료는 Sejin Chun의 Big Data Analytics 6주차 강의 PDF 7, 15~20, 24~29, 36, 40쪽입니다.
