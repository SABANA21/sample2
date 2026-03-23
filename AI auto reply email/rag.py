import os
import faiss
import numpy as np
from pypdf import PdfReader
from openai import OpenAI
from openai_key import OPENAI_API_KEY

os.environ["OPENAI_API_KEY"] = OPENAI_API_KEY


client = OpenAI()

# 🔹 1. Load PDF
reader = PdfReader("Algoacademy Knowledge Base.pdf")

text = ""
for page in reader.pages:
    page_text = page.extract_text()
    if page_text:
        text += page_text

# 🔹 2. Split text manually
chunks = []
chunk_size = 500

for i in range(0, len(text), chunk_size):
    chunks.append(text[i:i+chunk_size])

# 🔹 3. Create embeddings
embeddings = []

for chunk in chunks:
    response = client.embeddings.create(
        model="text-embedding-3-small",
        input=chunk
    )
    embeddings.append(response.data[0].embedding)

embeddings = np.array(embeddings).astype("float32")

# 🔹 4. Store in FAISS
dimension = len(embeddings[0])
index = faiss.IndexFlatL2(dimension)
index.add(embeddings)


# 🔥 RAG FUNCTION
def generate_reply(email_text):

    # Embed email
    response = client.embeddings.create(
        model="text-embedding-3-small",
        input=email_text
    )

    query_vector = np.array(
        [response.data[0].embedding]
    ).astype("float32")

    # Search similar chunks
    distances, indices = index.search(query_vector, k=3)

    context = ""
    for i in indices[0]:
        context += chunks[i] + "\n"

    # Final LLM call
    prompt = f"""
    Answer this email professionally using the context.

    Context:
    {context}

    Email:
    {email_text}
    """

    chat = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}]
    )

    return chat.choices[0].message.content