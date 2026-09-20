import chromadb
from chromadb.config import Settings

def search_vector_db(query, collection_name='rust_wiki_structured', n_results=5, 
                     persist_directory='./chroma_db', filter_section=None):
    """
    Search the ChromaDB vector database with hybrid semantic + keyword matching
    
    :param query: The search query
    :param collection_name: Name of the ChromaDB collection (default: rust_wiki_structured)
    :param n_results: Number of results to return
    :param persist_directory: Path to ChromaDB storage
    :param filter_section: Optional section type filter (e.g., 'crafting', 'looted_from')
    
    Returns:
    Formatted string with search results to feed to LLM
    """
    try:
        # Connect to ChromaDB
        client = chromadb.PersistentClient(
            path=persist_directory,
            settings=Settings(anonymized_telemetry=False)
        )
        collection = client.get_collection(name=collection_name)
        
        # Get more results initially for reranking
        fetch_results = n_results * 3
        
        # Query the collection with optional section filter
        query_params = {
            'query_texts': [query],
            'n_results': fetch_results
        }
        
        if filter_section:
            query_params['where'] = {'section_type': filter_section}
        
        results = collection.query(**query_params)
        
        # Hybrid scoring: combine semantic similarity with keyword matching
        scored_results = []
        query_lower = query.lower()
        query_terms = set(query_lower.split())
        
        for i, (doc, metadata, distance) in enumerate(zip(
            results['documents'][0],
            results['metadatas'][0],
            results['distances'][0]
        )):
            # Semantic similarity score (0-1, higher is better)
            semantic_score = max(0, (2 - distance) / 2)
            
            # Keyword matching bonus based on item_name
            item_name = metadata.get('item_name', '').lower()
            item_terms = set(item_name.split())
            keyword_score = 0.0
            
            # Perfect exact match - huge bonus
            if query_lower == item_name:
                keyword_score = 1.0
            # Query is exact subset (e.g., "stone wall" in "stone wall low")
            elif query_lower in item_name:
                # Penalize if there are extra words
                extra_words = len(item_terms) - len(query_terms)
                if extra_words == 0:
                    keyword_score = 1.0  # Perfect match
                elif extra_words == 1:
                    keyword_score = 0.6  # One extra word (e.g., "Stone Wall Low")
                else:
                    keyword_score = 0.4  # Multiple extra words
            # Item name is subset of query (rare but possible)
            elif item_name in query_lower:
                keyword_score = 0.5
            # All query terms present in item name
            elif query_terms.issubset(item_terms):
                keyword_score = 0.3
            # Partial term overlap
            else:
                matching_terms = query_terms.intersection(item_terms)
                if matching_terms:
                    keyword_score = 0.15 * (len(matching_terms) / len(query_terms))
            
            # Combined score - HEAVILY weight keyword matching for exact matches
            # If keyword_score is high (0.9+), use 20/80 split favoring keywords
            # Otherwise use 50/50 split
            if keyword_score >= 0.9:
                hybrid_score = (0.2 * semantic_score) + (0.8 * keyword_score)
            else:
                hybrid_score = (0.5 * semantic_score) + (0.5 * keyword_score)
            
            scored_results.append({
                'doc': doc,
                'metadata': metadata,
                'distance': distance,
                'hybrid_score': hybrid_score,
                'semantic_score': semantic_score,
                'keyword_score': keyword_score
            })
        
        # Sort by hybrid score (descending)
        scored_results.sort(key=lambda x: x['hybrid_score'], reverse=True)
        
        # Take top n_results
        top_results = scored_results[:n_results]
        
        # Format results for LLM
        answer = ""
        
        for i, result in enumerate(top_results):
            doc = result['doc']
            metadata = result['metadata']
            hybrid_score = result['hybrid_score']
            
            answer += f"\n\n=== Source {i+1} (Relevance: {hybrid_score:.1%}) ===\n"
            answer += f"Item: {metadata.get('item_name', 'Unknown')}\n"
            answer += f"Section: {metadata.get('section_type', 'Unknown')}\n"
            answer += f"URL: {metadata.get('url', 'N/A')}\n"
            answer += f"Content:\n{doc[:800]}\n"  # Show more content for structured data
        
        return answer if answer else "No relevant information found."
        
    except Exception as e:
        print(f"Error querying ChromaDB: {e}")
        return f"Error searching database: {str(e)}"


def search_vector_db_raw(query, collection_name='rust_wiki', n_results=3, host='localhost', port=8000):
    """
    Search and return raw results for more control
    
    Returns:
    Dictionary with documents, metadatas, and distances
    """
    try:
        client = chromadb.HttpClient(host=host, port=port)
        collection = client.get_collection(name=collection_name)
        
        results = collection.query(
            query_texts=[query],
            n_results=n_results
        )
        
        return results
        
    except Exception as e:
        print(f"Error querying ChromaDB: {e}")
        return None
