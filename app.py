
import streamlit as st
import pandas as pd
import nltk
from nltk import tokenize
from bs4 import BeautifulSoup
import requests
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import io
import docx2txt
from PyPDF2 import PdfReader
import plotly.express as px
import time

# ---------------------- Setup ----------------------
nltk.download('punkt', quiet=True)

API_KEY = "YOUR_GOOGLE_API_KEY"        # 🔑 Replace with your Google API key
SEARCH_ENGINE_ID = "b3e3a5be1d2824349" # 🧭 Replace with your Programmable Search Engine ID (cx)

st.set_page_config(page_title="🧠 Satish Plagiarism Detector", layout="wide")

# ---------------------- Custom CSS ----------------------
st.markdown("""
<style>
body {
    background: linear-gradient(135deg, #1f1c2c, #928dab);
    color: white;
}
h1, h2, h3, h4, h5 {
    color: #FFD700 !important;
}
.sidebar .sidebar-content {
    background: linear-gradient(180deg, #1f1c2c, #928dab);
    color: white;
}
.stButton>button {
    background: #FFD700;
    color: black;
    border-radius: 10px;
    font-weight: bold;
}
.stButton>button:hover {
    background: #ffec80;
}
div[data-testid="stMarkdownContainer"] p {
    color: white !important;
}
table {
    color: white;
}
</style>
""", unsafe_allow_html=True)

# ---------------------- Helper Functions ----------------------
def get_url(sentence):
    try:
        url = "https://www.googleapis.com/customsearch/v1"
        params = {"key": API_KEY, "cx": SEARCH_ENGINE_ID, "q": sentence}
        r = requests.get(url, params=params, timeout=10)
        data = r.json()
        if "items" in data:
            for item in data["items"]:
                link = item.get("link", "")
                if link and "youtube" not in link.lower():
                    return link
        return None
    except:
        return None

def read_text(file): return file.read().decode("utf-8")
def read_docx(file): return docx2txt.process(file)
def read_pdf(file):
    text = ""
    reader = PdfReader(file)
    for page in reader.pages:
        text += page.extract_text() or ""
    return text

def extract_text(upload):
    if upload.type == "text/plain": return read_text(upload)
    elif upload.type == "application/pdf": return read_pdf(upload)
    elif upload.type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        return read_docx(upload)
    return ""

def get_sentences(text): return tokenize.sent_tokenize(text)

def get_text_from_web(url):
    try:
        res = requests.get(url, timeout=10, verify=False)
        soup = BeautifulSoup(res.text, 'html.parser')
        return " ".join(p.text for p in soup.find_all("p"))
    except:
        return ""

def get_similarity(t1, t2):
    cv = CountVectorizer().fit_transform([t1, t2])
    return cosine_similarity(cv)[0][1]

# ---------------------- UI Layout ----------------------
st.title("🧠 SATISH Plagiarism Detector")
st.write("### Check plagiarism or compare similarities using **NLP + AI Search**")

option = st.selectbox("Select Mode:", ["📝 Enter Text", "📂 Upload File", "📁 Compare Multiple Files"])

# ---------------------- Input Section ----------------------
if option == "📝 Enter Text":
    text = st.text_area("Enter your text:", height=200)
    files = []

elif option == "📂 Upload File":
    upload = st.file_uploader("Upload a file (.txt, .pdf, .docx):", type=["txt", "pdf", "docx"])
    text = extract_text(upload) if upload else ""
    files = [upload] if upload else []

else:
    uploads = st.file_uploader("Upload multiple files:", type=["txt", "pdf", "docx"], accept_multiple_files=True)
    texts, filenames = [], []
    for f in uploads:
        texts.append(extract_text(f))
        filenames.append(f.name)
    text = " ".join(texts)
    files = uploads

# ---------------------- Action Button ----------------------
if st.button("🚀 Run Plagiarism Check"):
    if not text.strip():
        st.warning("⚠️ Please enter or upload text first!")
        st.stop()

    progress = st.progress(0)
    if option == "📁 Compare Multiple Files":
        st.info("🔍 Comparing multiple files...")
        results = []
        for i in range(len(texts)):
            for j in range(i+1, len(texts)):
                sim = get_similarity(texts[i], texts[j])
                results.append((filenames[i], filenames[j], round(sim * 100, 2)))
                progress.progress(int(((i+1)/len(texts))*100))

        df = pd.DataFrame(results, columns=["File 1", "File 2", "Similarity (%)"])
        st.success("✅ Comparison Complete!")
        st.dataframe(df)

        fig = px.bar(df, x="File 1", y="Similarity (%)", color="File 2", title="📊 File Similarity Overview")
        st.plotly_chart(fig, use_container_width=True)

    else:
        st.info("🌐 Searching Google for similar content...")
        sentences = get_sentences(text)
        urls = [get_url(s) for s in sentences]
        urls = [u for u in urls if u]

        if not urls:
            st.success("✅ No plagiarism found online!")
        else:
            similarities = []
            for i, u in enumerate(urls):
                progress.progress(int((i+1)/len(urls)*100))
                content = get_text_from_web(u)
                sim = get_similarity(text, content)
                similarities.append((sentences[i][:60] + "...", u, round(sim * 100, 2)))

            df = pd.DataFrame(similarities, columns=["Sentence", "URL", "Similarity (%)"])
            df["URL"] = df["URL"].apply(lambda x: f'<a href="{x}" target="_blank">{x}</a>')
            st.success("✅ Plagiarism check complete!")
            st.write(df.to_html(escape=False), unsafe_allow_html=True)
