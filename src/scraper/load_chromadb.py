import json
import chromadb
from chromadb.config import Settings
import os

def load_structured_to_chromadb(
    json_file='data/scraped_rust_structured.json',
    collection_name='rust_wiki_structured',
    persist_directory='./chroma_db'
):
    """
    Load structured Rust data into ChromaDB with separate documents per section.
    Each section becomes a searchable document with metadata for filtering.
    """
    
    print(f"Initializing ChromaDB at {persist_directory}...")
    client = chromadb.PersistentClient(
        path=persist_directory,
        settings=Settings(anonymized_telemetry=False)
    )
    
    # Delete and recreate collection
    try:
        client.delete_collection(name=collection_name)
        print(f"Deleted existing collection: {collection_name}")
    except:
        pass
    
    collection = client.create_collection(
        name=collection_name,
        metadata={"description": "Structured Rust wiki with categorized sections"}
    )
    print(f"Created collection: {collection_name}")
    
    # Load data
    with open(json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    print(f"Loaded {len(data)} pages")
    
    documents = []
    metadatas = []
    ids = []
    doc_id = 0
    
    # Create separate document for each section
    for page in data:
        title = page['title']
        url = page['url']
        
        for section_name, section_content in page['sections'].items():
            if not section_content or len(section_content.strip()) < 20:
                continue
            
            # Create document with clear structure
            doc_text = f"Item: {title}\n"
            doc_text += f"Section: {section_name.replace('_', ' ').title()}\n\n"
            doc_text += section_content
            
            # Truncate if too long (keep most important data)
            if len(doc_text) > 8000:
                doc_text = doc_text[:8000] + "\n... (truncated)"
            
            documents.append(doc_text)
            metadatas.append({
                'item_name': title,
                'section_type': section_name,
                'url': url,
                'source': 'rusthelp_structured'
            })
            ids.append(f"item_{doc_id}")
            doc_id += 1
    
    print(f"Created {len(documents)} section documents from {len(data)} pages")
    
    # Add in batches
    batch_size = 50
    total = len(documents)
    
    for i in range(0, total, batch_size):
        batch_end = min(i + batch_size, total)
        print(f"Adding documents {i+1}-{batch_end}/{total}...")
        
        try:
            collection.add(
                documents=documents[i:batch_end],
                metadatas=metadatas[i:batch_end],
                ids=ids[i:batch_end]
            )
        except Exception as e:
            print(f"ERROR: {e}")
            continue
    
    print(f"\nSuccessfully loaded {collection.count()} documents!")
    
    # Show section distribution
    sections = {}
    for meta in metadatas:
        section = meta['section_type']
        sections[section] = sections.get(section, 0) + 1
    
    print("\nDocuments per section type:")
    for section, count in sorted(sections.items(), key=lambda x: -x[1]):
        print(f"  {section}: {count}")
    
    return collection, client




if __name__ == "__main__":
    load_structured_to_chromadb()

