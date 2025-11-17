import streamlit as st
import requests
import os
from PyPDF2 import PdfReader

# ========== CONFIG ==========
api_key = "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"
model = "tngtech/deepseek-r1t2-chimera:free"
PDF_FOLDER = "pdfs"

# ========== FUNCTIONS ==========

# Load and chunk PDFs into paragraphs
def load_and_chunk_pdfs(folder_path):
    paragraphs = []
    for filename in os.listdir(folder_path):
        if filename.endswith(".pdf"):
            reader = PdfReader(os.path.join(folder_path, filename))
            for page in reader.pages:
                text = page.extract_text()
                if text:
                    for p in text.split("\n"):
                        clean = p.strip()
                        if len(clean) > 50:
                            paragraphs.append(clean)
    return paragraphs

# Find relevant chunks based on word overlap
def find_relevant_chunks(question, chunks, max_results=5):
    results = []
    for chunk in chunks:
        score = sum(1 for word in question.lower().split() if word in chunk.lower())
        results.append((score, chunk))
    top_chunks = sorted(results, key=lambda x: x[0], reverse=True)[:max_results]
    return [chunk for score, chunk in top_chunks if score > 0]

# ========== STREAMLIT UI ==========
st.set_page_config(page_title="Law Chatbot")
st.title("⚖️ Pakistani Law Chatbot 🏛️")
query = st.text_input("Ask a question:")

if query:
    with st.spinner("Reading documents and thinking..."):
        # Step 1: Load all chunks
        chunks = load_and_chunk_pdfs(PDF_FOLDER)

        # Step 2: Find relevant chunks
        relevant_chunks = find_relevant_chunks(query, chunks)
        context = "\n\n".join(relevant_chunks)

        # Step 3: Build prompt
        prompt = f"""Answer the question ONLY using the information below.
If the answer is not present, say 'Not found in documents.'

Relevant Law Excerpts:
{context}

Question: {query}
"""

        # Step 4: Send to OpenRouter
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "HTTP-Referer": "http://localhost:8501",  # required
                "X-Title": "LawChatbot",
            },
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": "You are a helpful Pakistani legal assistant."},
                    {"role": "user", "content": prompt}
                ]
            }
        )

        if response.status_code == 200:
            result = response.json()
            st.write("**Response:**", result['choices'][0]['message']['content'])
        else:
            st.error("❌ Error: " + response.text)
