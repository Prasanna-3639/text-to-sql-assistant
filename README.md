# Text-to-SQL Assistant

Ask questions in plain English about a sample online store database or your own CSV files. Gemini writes the SQL, and the app runs it and shows the result.

## Features
- Upload CSV files and query them; each file becomes a table
- Draws a bar chart for results with 2 to 30 rows of labels and numbers
- Sends the table structure to the model, plus sample text values if the box is ticked (off by default for uploads)
- Runs only `SELECT` queries, on a read-only database connection
- Self-correction: a failed query and its error are sent back to the model (up to 3 tries)
- Asks a follow-up question when the request is ambiguous

## Tech stack
Python, SQLite, Google Gemini API, Streamlit

## Run it
```
pip install -r requirements.txt
python create_db.py
```
Set your API key, then start the app.

Windows (Command Prompt): `set GEMINI_API_KEY=your_key`

macOS/Linux: `export GEMINI_API_KEY=your_key`

```
streamlit run app.py
```

## Testing
13 questions were checked in a notebook version of the pipeline by comparing query results with hand-written SQL. The first set scored 5/5. The second scored 7/8, then 8/8 after adding real database values to the prompt. These are small tests, and the app's own prompt has not been scored yet.

## Limitations
- Messy CSV files may need cleaning first
- A query can run successfully and still answer the wrong question
- Follow-up answers must be added to the question and asked again
