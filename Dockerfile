FROM chromadb/chroma:latest

# Expose ChromaDB port
EXPOSE 8000

# Data will persist in /chroma/chroma
VOLUME /chroma/chroma

# Run ChromaDB server
CMD ["uvicorn", "chromadb.app:app", "--host", "0.0.0.0", "--port", "8000"]
