import os
import re
import sqlite3
import tempfile

import pandas as pd
import streamlit as st
from google import genai
from google.genai import types

MODEL = "gemini-3.5-flash-lite"
DB = "file:store.db?mode=ro"  # read-only

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"],
    http_options=types.HttpOptions(timeout=30000),
)


def clean(text):
    """Turn a file or column name into a safe SQL name."""
    name = re.sub(r"\W+", "_", str(text).strip().lower()).strip("_") or "col"
    return "t_" + name if name[0].isdigit() else name


def build_db(files):
    """Load each uploaded CSV into its own table in a temporary database."""
    path = os.path.join(tempfile.mkdtemp(), "upload.db")
    conn = sqlite3.connect(path)
    tables = set()
    for f in files:
        df = pd.read_csv(f)
        columns = []
        for c in df.columns:
            name, n = clean(c), 2
            while name in columns:
                name, n = f"{clean(c)}_{n}", n + 1
            columns.append(name)
        df.columns = columns
        base = clean(f.name.rsplit(".", 1)[0])
        table, n = base, 2
        while table in tables:
            table, n = f"{base}_{n}", n + 1
        tables.add(table)
        df.to_sql(table, conn, index=False)
    conn.close()
    return f"file:{path}?mode=ro"


def get_schema():
    """Table definitions, plus real values if the user allows it."""
    conn = sqlite3.connect(DB, uri=True)
    tables = conn.execute(
        "SELECT name, sql FROM sqlite_master WHERE type='table'").fetchall()
    lines = []
    for table, sql in tables:
        lines.append(sql)
        if not SHARE_VALUES:
            continue
        for col in conn.execute(f'PRAGMA table_info("{table}")').fetchall():
            column, kind = col[1], col[2]
            if kind != "TEXT":
                continue
            values = [str(r[0]) for r in conn.execute(
                f'SELECT DISTINCT "{column}" FROM "{table}" '
                f'WHERE "{column}" IS NOT NULL LIMIT 16')]
            if len(values) <= 15:  # only short category-like columns
                lines.append(f"-- {table}.{column} values: {', '.join(values)}")
    conn.close()
    return "\n".join(lines)


def ask_model(question, error=""):
    prompt = f"""You write SQLite SELECT queries using only these tables:
{get_schema()}

Question: {question}
{error}
Return only the SQL. If the question is ambiguous, reply instead:
CLARIFY: <one short question>"""
    reply = client.models.generate_content(model=MODEL, contents=prompt)
    return reply.text.replace("```sql", "").replace("```", "").strip()


def run_sql(sql):
    if not sql.lower().startswith("select"):
        raise ValueError("Only SELECT queries are allowed.")
    conn = sqlite3.connect(DB, uri=True)
    try:
        cur = conn.execute(sql)
        columns = [c[0] for c in cur.description]
        return pd.DataFrame(cur.fetchall(), columns=columns)
    finally:
        conn.close()


def show_chart(result):
    """Bar chart for results with labels and numbers."""
    if not 2 <= len(result) <= 30 or result.columns.duplicated().any():
        return
    numbers = [c for c in result.select_dtypes("number").columns
               if not (str(c).lower() == "id" or str(c).lower().endswith("_id"))]
    labels = result.select_dtypes(exclude="number").columns
    if numbers and len(labels):
        # simple names, because SUM(x) style names can break the chart
        data = pd.DataFrame({"label": result[labels[0]].astype(str),
                             "value": result[numbers[0]]})
        st.caption(f"{numbers[0]} by {labels[0]}")
        st.bar_chart(data, x="label", y="value")


def answer(question):
    error = ""
    for _ in range(3):  # self-correction
        sql = ask_model(question, error)
        if sql.startswith("CLARIFY:"):
            st.info(sql.replace("CLARIFY:", "").strip()
                    + " Add this detail to your question and ask again.")
            return
        try:
            result = run_sql(sql)
        except sqlite3.Error as e:
            error = f"This query failed: {sql}\nError: {e}\nFix it."
            continue
        st.code(sql, language="sql")
        st.dataframe(result)
        show_chart(result)
        return
    st.error("Could not get a working query.")


st.title("Ask your data")

files = st.file_uploader("Upload CSV files (or use the sample store)",
                         type="csv", accept_multiple_files=True)
if files:
    try:
        DB = build_db(files)
    except Exception as e:
        st.error(f"Could not read the CSV: {e}")
        st.stop()
    conn = sqlite3.connect(DB, uri=True)
    for (table,) in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'").fetchall():
        st.caption(f"Table: {table}")
        st.dataframe(pd.read_sql(f'SELECT * FROM "{table}" LIMIT 5', conn))
    conn.close()

SHARE_VALUES = st.checkbox(
    "Send sample text values to Gemini (improves accuracy)",
    value=not files, key="share_upload" if files else "share_sample")
question = st.text_input("Your question",
                         placeholder="Type a question about your data")

if st.button("Ask") and question:
    try:
        with st.spinner("Thinking..."):
            answer(question)
    except Exception as e:
        st.error(f"Something went wrong: {e}")