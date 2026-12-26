import io
import pandas as pd

COLS = ["date", "voucher", "account", "type", "activity", "debit", "credit"]
TYPES = ["Asset", "Liability", "Equity", "Income", "Expense"]
CASH = ["Bank", "Cash"]

def load(src):
    df = pd.read_csv(src)
    df.columns = df.columns.str.strip().str.lower()
    missing = set(COLS) - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")
    df["date"] = pd.to_datetime(df["date"])
    df[["debit", "credit"]] = df[["debit", "credit"]].fillna(0).astype(float)
    bad = set(df["type"]) - set(TYPES)
    if bad:
        raise ValueError(f"Unknown account types: {bad}")
    diff = df.groupby("voucher")[["debit", "credit"]].sum()
    off = diff[(diff.debit - diff.credit).abs() > 0.005]
    if len(off):
        raise ValueError(f"Unbalanced vouchers: {', '.join(map(str, off.index))}")
    return df

def _net(df):
    g = df.groupby(["type", "account"], as_index=False)[["debit", "credit"]].sum()
    sign = g["type"].isin(["Asset", "Expense"]).map({True: 1, False: -1})
    g["amount"] = (g.debit - g.credit) * sign
    return g[["type", "account", "amount"]]

def income_statement(df, month):
    d = _net(df[df.date.dt.to_period("M") == month])
    d = d[d["type"].isin(["Income", "Expense"])].sort_values("type", ascending=False)
    profit = d[d["type"] == "Income"].amount.sum() - d[d["type"] == "Expense"].amount.sum()
    d.loc[len(d) + 1000] = ["Result", "Net profit", profit]
    return d.reset_index(drop=True)

def balance_sheet(df, month):
    d = _net(df[df.date.dt.to_period("M") <= month])
    inc = d[d["type"] == "Income"].amount.sum() - d[d["type"] == "Expense"].amount.sum()
    d = d[d["type"].isin(["Asset", "Liability", "Equity"])].copy()
    d.loc[len(d) + 1000] = ["Equity", "Retained earnings", inc]
    return d.sort_values("type").reset_index(drop=True)

def cash_flow(df, month):
    period = df.date.dt.to_period("M")
    m = df[period == month]
    cash_v = m[m.account.isin(CASH)].voucher
    other = m[m.voucher.isin(cash_v) & ~m.account.isin(CASH)].copy()
    other["amount"] = other.credit - other.debit
    d = other.groupby(["activity", "account"], as_index=False).amount.sum()
    before = df[(period < month) & df.account.isin(CASH)]
    opening = before.debit.sum() - before.credit.sum()
    rows = [["Cash", "Opening balance", opening], ["Cash", "Net change", d.amount.sum()],
            ["Cash", "Closing balance", opening + d.amount.sum()]]
    return pd.concat([d, pd.DataFrame(rows, columns=d.columns)], ignore_index=True)

def reconcile(df, bank, days=3):
    """Match ledger 'Bank' lines to bank statement lines by amount and date."""
    book = df[df.account == "Bank"].copy()
    book["amount"] = book.debit - book.credit
    bank = bank.copy()
    bank.columns = bank.columns.str.strip().str.lower()
    bank["date"] = pd.to_datetime(bank["date"])
    used, matched = set(), []
    for i, b in book.sort_values("date").iterrows():
        c = bank[~bank.index.isin(used) & ((bank.amount - b.amount).abs() < 0.005)
                 & ((bank.date - b.date).abs().dt.days <= days)]
        if len(c):
            j = (c.date - b.date).abs().idxmin()
            used.add(j)
            matched.append(i)
    return (book.loc[matched, ["date", "voucher", "amount"]],
            book.drop(matched)[["date", "voucher", "amount"]],
            bank.drop(list(used)))

def to_excel(sheets):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        for name, d in sheets.items():
            d.to_excel(w, sheet_name=name, index=False)
            w.sheets[name].column_dimensions["B"].width = 28
            w.sheets[name].column_dimensions["C"].width = 16
    return buf.getvalue()
