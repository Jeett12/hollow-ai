import os
from langchain_community.document_loaders import DirectoryLoader, TextLoader, PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings


def create_vector_store():
    print("Loading Hollow AI knowledge base...")

    if not os.path.exists("data"):
        print("Error: 'data' folder not found!")
        return None

    documents = []

    # Load TXT files (skip data/images/ helper files)
    txt_loader = DirectoryLoader(
        "data",
        glob="*.txt",
        loader_cls=TextLoader,
        loader_kwargs={"encoding": "utf-8"}
    )
    txt_docs = txt_loader.load()
    documents.extend(txt_docs)
    print(f"Loaded {len(txt_docs)} TXT file(s)")

    # Load PDF files if present
    has_pdfs = any(
        f.lower().endswith(".pdf")
        for _, _, files in os.walk("data")
        for f in files
    )
    if has_pdfs:
        pdf_loader = DirectoryLoader(
            "data",
            glob="**/*.pdf",
            loader_cls=PyPDFLoader
        )
        pdf_docs = pdf_loader.load()
        documents.extend(pdf_docs)
        print(f"Loaded {len(pdf_docs)} PDF file(s)")

    print(f"Total documents: {len(documents)}")

    if not documents:
        print("Error: No documents found in 'data/'.")
        return None

    # Split text into chunks
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=550,
        chunk_overlap=80
    )
    texts = text_splitter.split_documents(documents)
    print(f"Total chunks created: {len(texts)}")

    print("Generating embeddings (all-MiniLM-L6-v2)...")
    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2"
    )

    vectorstore = FAISS.from_documents(texts, embeddings)
    vectorstore.save_local("faiss_index")

    print("Hollow AI FAISS vector store created successfully!")
    return vectorstore


if __name__ == "__main__":
    create_vector_store()