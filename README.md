# FinanceAI: Monthly Close Assistant
Turns a journal CSV into an income statement, balance sheet and cash flow statement, reconciles the bank, and exports to Excel.

## Run
    pip install -r requirements.txt
    streamlit run app.py

## Input
- Journal: date, voucher, account, type (Asset/Liability/Equity/Income/Expense), activity (Operating/Investing/Financing), debit, credit
- Bank statement: date, description, amount (money out is negative)
- Cash accounts must be named `Bank` or `Cash`.

## Limits
Learning project, not audited or a claim of IFRS compliance. No closing entries, tax or VAT logic. Contra accounts use type Asset.
