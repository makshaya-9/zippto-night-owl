# Zippto Night Owl: are late-night orders making or losing money?

## Run in VS Code
1. Open this folder (File > Open Folder), then Terminal > New Terminal.
2. `pip install -r requirements.txt`
3. `python clean.py`  (12 answers -> outputs/answers.md)
4. `python analysis.py`  (margin and experiment -> outputs/analysis.md)
5. `streamlit run app.py`  (dashboard)

## Report
[Data quality](data_quality.md) · [12 answers](outputs/answers.md) · [Economics and experiment](outputs/analysis.md) · [CFO memo](CFO_memo.md) · [AI usage](AI_usage.md)

## Assumptions
- Margin = 22% of (GMV - discount) + delivery fee - rider - ₹7 packaging - night store cost. Refunds not deducted.
- Night store cost: 16 night stores x 56 nights x ₹2,300.
- Repeat = 2 or more orders.
