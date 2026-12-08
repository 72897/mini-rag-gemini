# Mini RAG

Upload a PDF or text file and ask questions about it. Each answer shows the parts of the file it came from.

## The problem it solves

Reading a long document to find one fact is slow, and searching for a word fails when the document uses a different one. A general chatbot answers anyway, even when it has never seen the document.

**What users run into**

- Word search misses the same idea in other words
- Chatbots make up answers that are not in the document
- Without a source, every answer has to be checked by hand
- Follow-up questions lose the context

## Features

- PDF and text files
- Search by meaning instead of by exact word
- Answers with the source passages
- Chat history for follow-up questions
- While the app runs, the same file is prepared only once

## Built with

- Python, Streamlit and LangChain 1
- Google Gemini
- Sentence Transformers (all-MiniLM-L6-v2) and FAISS

## Run it locally

You need Python 3.10 or newer.

```bash
git clone https://github.com/72897/mini-rag-gemini.git
cd mini-rag-gemini
python -m venv venv
venv\Scripts\activate        # Linux and Mac: source venv/bin/activate
pip install -r requirements.txt
```

```bash
cp .env.example .env        # then add your key
streamlit run app.py
```

Open http://localhost:8501.

## Settings

| Name | Meaning |
| --- | --- |
| `GEMINI_API_KEY` | Key from [Google AI Studio](https://aistudio.google.com) |
| `GEMINI_MODEL` | Model name, optional |

## How it works

1. The file is split into overlapping parts (`utils/chunker.py`).
2. Each part becomes a vector on your computer (`utils/embedder.py`).
3. FAISS finds the parts closest to the question (`utils/vector_store.py`).
4. Gemini answers from those parts only (`app.py`).

The passages that are found and the question are sent to Google. Do not upload documents that must stay private.

## Live demo

[mini-rag-gemini on Streamlit](https://mini-rag-gemini-3fabd7ffddttqhb9wdkrfk.streamlit.app/)

## Author

Kunal Singh, [github.com/72897](https://github.com/72897)
