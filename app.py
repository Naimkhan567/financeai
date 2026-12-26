import pandas as pd
import streamlit as st
import core

st.set_page_config(page_title="FinanceAI", layout="wide")
st.title("FinanceAI: Monthly Close Assistant")
st.caption("Sample data is fictional. Figures in BDT.")

up = st.sidebar.file_uploader("Journal CSV", type="csv")
bank_up = st.sidebar.file_uploader("Bank statement CSV", type="csv")
try:
    df = core.load(up or "journal.csv")
except Exception as e:
    st.error(str(e))
    st.stop()

months = sorted(df.date.dt.to_period("M").unique())
month = st.sidebar.selectbox("Month", months, index=len(months) - 1)
pl = core.income_statement(df, month)
bs = core.balance_sheet(df, month)
cf = core.cash_flow(df, month)

assets = bs[bs["type"] == "Asset"].amount.sum()
claims = bs[bs["type"] != "Asset"].amount.sum()
a, b, c = st.columns(3)
a.metric("Net profit", f"{pl.amount.iloc[-1]:,.0f}")
b.metric("Closing cash", f"{cf.amount.iloc[-1]:,.0f}")
c.metric("Total assets", f"{assets:,.0f}")
if abs(assets - claims) < 0.01:
    st.success("Balance sheet balances.")
else:
    st.error("Balance sheet does not balance.")

tabs = st.tabs(["Income statement", "Balance sheet", "Cash flow", "Bank reconciliation"])
for tab, table in zip(tabs, [pl, bs, cf]):
    tab.dataframe(table.style.format({"amount": "{:,.0f}"}), hide_index=True, width="stretch")

sheets = {"Income Statement": pl, "Balance Sheet": bs, "Cash Flow": cf}
with tabs[3]:
    src = bank_up or (None if up else "bank.csv")
    if src is None:
        st.info("Upload a bank statement to reconcile.")
    else:
        try:
            bank = pd.read_csv(src)
            upto = df[df.date.dt.to_period("M") <= month]
            bank = bank[pd.to_datetime(bank.date).dt.to_period("M") <= month]
            matched, only_book, only_bank = core.reconcile(upto, bank)
            st.write(f"Matched: {len(matched)}")
            st.subheader("In books, not in bank")
            st.dataframe(only_book, hide_index=True)
            st.subheader("In bank, not in books")
            st.dataframe(only_bank, hide_index=True)
            sheets |= {"Unmatched Books": only_book, "Unmatched Bank": only_bank}
        except Exception as e:
            st.error(f"Could not read bank statement: {e}")

st.download_button("Download Excel report", core.to_excel(sheets), f"report_{month}.xlsx")
