import os
from glob import glob
from dotenv import load_dotenv
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()

vector_db_name = "chroma"
embedding_model = "all-MiniLM-L6-v2"

embeddings = HuggingFaceEmbeddings(model_name=embedding_model)
vector_store = Chroma(embedding_function=embeddings, persist_directory=vector_db_name)

if vector_store._collection.count() == 0:
    folders = glob("documents/*")
    docs = []

    for folder in folders:
        doc_type = os.path.basename(folder)
        loader = DirectoryLoader(folder, glob="**/*.md", loader_cls=TextLoader, loader_kwargs={"encoding": "utf-8"})
        folder_docs = loader.load()
        for doc in folder_docs:
            doc.metadata["doc_type"] = doc_type
            docs.append(doc)

    text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=100)
    split_docs = text_splitter.split_documents(docs)
    vector_store.add_documents(split_docs)

retriever = vector_store.as_retriever()
