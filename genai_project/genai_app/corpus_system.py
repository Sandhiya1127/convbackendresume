"""
FIXED Corpus Storage System
============================
✅ Prevents duplicate storage
✅ Proper entity extraction
✅ Unique question detection
✅ Normalized matching with variations

TWO TYPES OF NORMALIZATION:
===========================
1. normalize_question_entities(question)
   - Replaces specific values with placeholders: "2024" -> "<YEAR>"
   - Used for: SEMANTIC MATCHING (finding similar questions)
   - Example: "FSL apps in 2024" -> "FSL apps in <YEAR>"
   
2. normalize_question(question)
   - Simple lowercase + trim + standardization
   - Used for: DUPLICATE DETECTION (exact same question)
   - Example: "FSL apps in 2024" -> "fsl apps in 2024"

WHY TWO FUNCTIONS?
==================
- normalize_question_entities(): Find "FSL apps in 2023" when user asks "FSL apps in 2024"
- normalize_question(): Prevent storing "FSL apps in 2024" twice with same entities
"""

import re
import json
import chromadb
from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime
from chromadb.config import Settings

# Initialize vector_db at module level
vector_db = chromadb.PersistentClient(
    path="./corpus_db",
    settings=Settings(
        anonymized_telemetry=False,
        allow_reset=True
    )
)

# ============================================================================
# ENTITY EXTRACTION (FIXED)
# ============================================================================

def extract_entities(question: str) -> Dict[str, Any]:
    """
    Extract entities from question - IMPROVED VERSION
    """
    entities = {}
    question_lower = question.lower()
    
    # Extract years (2020-2029)
    years = re.findall(r'\b(202[0-9])\b', question)
    if years:
        entities['year'] = years[0]
    
    # Extract "last year", "this year", "previous year"
    if 'last year' in question_lower or 'previous year' in question_lower:
        entities['year_relative'] = 'last_year'
    elif 'this year' in question_lower or 'current year' in question_lower:
        entities['year_relative'] = 'this_year'
    
    # Extract "last calendar year"
    if 'last calendar year' in question_lower or 'past calendar year' in question_lower:
        entities['time_period'] = 'last_calendar_year'
    
    # Extract months
    months = re.findall(r'\b(January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b', question, re.IGNORECASE)
    if months:
        entities['month'] = months[0].capitalize()
    
    # Extract quarters
    quarters = re.findall(r'\b(Q[1-4]|quarter [1-4])\b', question, re.IGNORECASE)
    if quarters:
        entities['quarter'] = quarters[0].upper()
    
    # Extract product types (FSL, auto, home, etc.)
    if 'fsl' in question_lower:
        entities['product_type'] = 'FSL'
    elif 'auto' in question_lower:
        entities['product_type'] = 'auto'
    elif 'home' in question_lower:
        entities['product_type'] = 'home'
    
    # Extract analysis types
    if 'trend' in question_lower:
        entities['analysis_type'] = 'trend'
    elif 'breakdown' in question_lower:
        entities['analysis_type'] = 'breakdown'
    elif 'comparison' in question_lower:
        entities['analysis_type'] = 'comparison'
    
    # Extract application types
    if 'application' in question_lower or 'apps' in question_lower:
        entities['data_type'] = 'applications'
    elif 'claim' in question_lower:
        entities['data_type'] = 'claims'
    
    # Extract states/regions
    states = re.findall(r'\b(California|Texas|New York|Florida|Illinois|Pennsylvania|Ohio|Georgia|North Carolina|Michigan|CA|TX|NY|FL|IL|PA|OH|GA|NC|MI)\b', question, re.IGNORECASE)
    if states:
        entities['state'] = states[0].upper()
    
    # Extract branches
    branches = re.findall(r'\bbranch[:\s]+([A-Z0-9]+)\b', question, re.IGNORECASE)
    if branches:
        entities['branch'] = branches[0].upper()
    
    # Extract customer segments
    segments = re.findall(r'\b(premium|standard|basic|vip|gold|silver|bronze)\s+(?:customer|client|member)s?\b', question, re.IGNORECASE)
    if segments:
        entities['customer_segment'] = segments[0].lower()
    
    return entities


def normalize_question_entities(question: str) -> str:
    """
    Replace specific entities with placeholders for matching
    This is for SEMANTIC MATCHING - same question with different entity values
    
    Args:
        question: Original question
        
    Returns:
        Normalized question with placeholders
    """
    normalized = question
    
    # Replace years
    normalized = re.sub(r'\b202[0-9]\b', '<YEAR>', normalized)
    
    # Replace months
    normalized = re.sub(r'\b(January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b', '<MONTH>', normalized, flags=re.IGNORECASE)
    
    # Replace quarters
    normalized = re.sub(r'\b(Q[1-4]|quarter [1-4])\b', '<QUARTER>', normalized, flags=re.IGNORECASE)
    
    # Replace dates
    normalized = re.sub(r'\d{4}-\d{2}-\d{2}', '<DATE>', normalized)
    
    # Replace states
    normalized = re.sub(r'\b(California|Texas|New York|Florida|Illinois|Pennsylvania|Ohio|Georgia|North Carolina|Michigan|CA|TX|NY|FL|IL|PA|OH|GA|NC|MI)\b', '<STATE>', normalized, flags=re.IGNORECASE)
    
    # Replace branches
    normalized = re.sub(r'\bbranch[:\s]+[A-Z0-9]+\b', 'branch <BRANCH>', normalized, flags=re.IGNORECASE)
    
    # Replace product types
    normalized = re.sub(r'\b(auto|home|life|health|property|casualty|commercial)\s+(insurance|policy|policies)\b', '<PRODUCT_TYPE> insurance', normalized, flags=re.IGNORECASE)
    
    # Replace customer segments
    normalized = re.sub(r'\b(premium|standard|basic|vip|gold|silver|bronze)\s+(customer|client|member)s?\b', '<CUSTOMER_SEGMENT> customers', normalized, flags=re.IGNORECASE)
    
    # Replace age ranges
    normalized = re.sub(r'\b(?:age|aged)\s+\d+\s*(?:to|-)\s*\d+\b', 'age <AGE_MIN> to <AGE_MAX>', normalized, flags=re.IGNORECASE)
    
    # Normalize whitespace
    normalized = ' '.join(normalized.split())
    
    return normalized


def normalize_question(question: str) -> str:
    """
    Simple normalization for duplicate detection
    - Lowercase
    - Remove extra whitespace
    - Standardize punctuation
    
    This is for DUPLICATE DETECTION - same question, same entities
    """
    normalized = question.lower()
    
    # Remove extra whitespace
    normalized = ' '.join(normalized.split())
    
    # Remove trailing punctuation
    normalized = normalized.rstrip('?.!')
    
    # Standardize common variations
    normalized = normalized.replace('applications', 'apps')
    normalized = normalized.replace('application', 'apps')
    
    return normalized


def create_question_signature(question: str, entities: Dict[str, Any]) -> str:
    """
    Create unique signature for question based on normalized text + entities
    This prevents exact duplicates
    
    Uses normalize_question() NOT normalize_question_entities()
    because we want to include the actual entity values in the signature
    """
    # Use simple normalization (lowercase, trim, etc.)
    normalized = normalize_question(question)
    
    # Sort entities to ensure consistent signature
    entity_str = json.dumps(entities, sort_keys=True)
    
    # Create hash-like signature
    signature = f"{normalized}|{entity_str}"
    
    return signature


# ============================================================================
# DUPLICATE DETECTION (NEW)
# ============================================================================

def find_duplicate_in_corpus(
    question: str,
    entities: Dict[str, Any],
    db_path: str = "corpus_db",
    collection_name: str = "query_corpus",
    threshold: float = 0.95
) -> Optional[Dict]:
    """
    Check if question already exists in corpus
    Returns existing entry if found, None otherwise
    """
    try:
        collection = initialize_corpus_collection(db_path, collection_name)
        
        # Check if corpus is empty
        if collection.count() == 0:
            return None
        
        # Create signature for new question
        new_signature = create_question_signature(question, entities)
        
        # Search for similar questions
        normalized = normalize_question(question)
        
        results = collection.query(
            query_texts=[normalized],
            n_results=5,  # Check top 5 matches
            include=["documents", "metadatas", "distances"]
        )
        
        if not results["ids"][0]:
            return None
        
        # Check each result
        for i, (doc_id, doc_str, meta, distance) in enumerate(zip(
            results["ids"][0],
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0]
        )):
            try:
                parsed = json.loads(doc_str)
                
                # Get existing signature
                existing_question = parsed.get("asked_question", "")
                existing_entities = parsed.get("entities", {})
                existing_signature = create_question_signature(existing_question, existing_entities)
                
                # Check for exact signature match
                if new_signature == existing_signature:
                    print(f"🚫 DUPLICATE FOUND (Exact Match)")
                    print(f"   Existing: {existing_question}")
                    print(f"   Entities: {existing_entities}")
                    return {
                        "id": doc_id,
                        "question": existing_question,
                        "entities": existing_entities,
                        "match_type": "exact"
                    }
                
                # Check for high similarity match
                similarity = 1.0 - (distance / 2.0)
                if similarity >= threshold:
                    # Compare entities
                    entity_overlap = calculate_entity_overlap(entities, existing_entities)
                    
                    if entity_overlap >= 0.8:  # 80% entity overlap
                        print(f"🚫 DUPLICATE FOUND (Similar Match)")
                        print(f"   Similarity: {similarity:.3f}")
                        print(f"   Entity overlap: {entity_overlap:.3f}")
                        print(f"   Existing: {existing_question}")
                        return {
                            "id": doc_id,
                            "question": existing_question,
                            "entities": existing_entities,
                            "similarity": similarity,
                            "match_type": "similar"
                        }
                        
            except Exception as e:
                print(f"⚠️ Error checking document {i}: {e}")
                continue
        
        return None
        
    except Exception as e:
        print(f"⚠️ Duplicate check failed: {e}")
        return None


def calculate_entity_overlap(entities1: Dict, entities2: Dict) -> float:
    """
    Calculate overlap between two entity dictionaries
    Returns: 0.0 to 1.0 (percentage of matching entities)
    """
    if not entities1 and not entities2:
        return 1.0  # Both empty = 100% match
    
    if not entities1 or not entities2:
        return 0.0  # One empty = 0% match
    
    all_keys = set(entities1.keys()) | set(entities2.keys())
    if not all_keys:
        return 1.0
    
    matching = 0
    for key in all_keys:
        if entities1.get(key) == entities2.get(key):
            matching += 1
    
    return matching / len(all_keys)


# ============================================================================
# IMPROVED STORAGE (NO DUPLICATES)
# ============================================================================

def initialize_corpus_collection(
    db_path: str = "corpus_db", 
    collection_name: str = "query_corpus"
) -> chromadb.Collection:
    """Initialize or get ChromaDB collection"""
    client = chromadb.PersistentClient(path=db_path)
    collection = client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"}
    )
    return collection


def store_in_corpus(
    question: str,
    sql: str,
    rows: List[Dict],
    summary: str,
    chart_config: Optional[Dict] = None,
    recommendations: Optional[List[str]] = None,
    narrative: Optional[Dict] = None,
    db_path: str = "corpus_db",
    collection_name: str = "query_corpus"
) -> Optional[str]:
    """
    Store query in corpus - PREVENTS DUPLICATES
    
    Returns:
        doc_id if stored, None if duplicate found
    """
    print(f"\n{'='*80}")
    print(f"📦 STORE IN CORPUS")
    print(f"{'='*80}")
    print(f"Question: {question}")
    
    # Extract entities (FIXED)
    entities = extract_entities(question)
    print(f"Entities: {entities}")
    
    # Check for duplicates BEFORE storing
    duplicate = find_duplicate_in_corpus(question, entities, db_path, collection_name)
    
    if duplicate:
        print(f"🚫 DUPLICATE DETECTED - NOT STORING")
        print(f"   Match Type: {duplicate['match_type']}")
        print(f"   Existing Question: {duplicate['question']}")
        print(f"   Existing ID: {duplicate['id']}")
        print(f"{'='*80}\n")
        return None  # Don't store
    
    # No duplicate found - proceed with storage
    print(f"✅ No duplicate found - proceeding with storage")
    
    # Normalize question for semantic search (with placeholders)
    normalized_with_placeholders = normalize_question_entities(question)
    
    # Simple normalization for display
    normalized_simple = normalize_question(question)
    
    # Create corpus entry
    corpus_entry = {
        "asked_question": question,
        "normalized_question": normalized_with_placeholders,  # For semantic matching
        "normalized_simple": normalized_simple,  # For display
        "entities": entities,
        "signature": create_question_signature(question, entities),
        "sql": sql,
        "summary": summary,
        "recommendations": recommendations or [],
        "chart_config": chart_config,
        "narrative": narrative or {},
        "row_count": len(rows),
        "timestamp": datetime.now().isoformat(),
        "stored_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    # Get collection
    collection = initialize_corpus_collection(db_path, collection_name)
    
    # Generate unique ID with counter to prevent collision
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    doc_id = f"corpus_{timestamp}"
    
    # Store in ChromaDB
    collection.add(
        ids=[doc_id],
        documents=[json.dumps(corpus_entry)],
        metadatas=[{
            "original_question": question,
            "normalized_question": normalized_with_placeholders,
            "entity_count": len(entities),
            "has_entities": len(entities) > 0,
            "timestamp": corpus_entry["timestamp"]
        }]
    )
    
    print(f"✅ STORED SUCCESSFULLY")
    print(f"   Doc ID: {doc_id}")
    print(f"   Entities: {entities}")
    print(f"   Normalized (placeholders): {normalized_with_placeholders}")
    print(f"   Normalized (simple): {normalized_simple}")
    print(f"{'='*80}\n")
    
    return doc_id


# ============================================================================
# IMPROVED QUERY (WITH VARIATIONS)
# ============================================================================

def query_corpus(
    question: str,
    user_entities: Optional[Dict] = None,
    n_results: int = 10,
    min_score: float = 0.50,
    db_path: str = "corpus_db",
    collection_name: str = "query_corpus"
) -> List[Dict]:
    """
    Query corpus with variation handling
    - Treats same question with different entities as separate entries
    - Returns exact matches first, then similar matches
    """
    print(f"\n{'='*80}")
    print(f"🔍 CORPUS QUERY")
    print(f"{'='*80}")
    print(f"Question: {question}")
    
    try:
        collection = initialize_corpus_collection(db_path, collection_name)
        
        count = collection.count()
        if count == 0:
            print("⚠️ Corpus is EMPTY")
            return []
        
        print(f"📊 Corpus has {count} entries")
        
        # Extract entities
        if user_entities is None:
            user_entities = extract_entities(question)
        
        print(f"🏷️ User entities: {user_entities}")
        
        # Normalize question for search
        normalized = normalize_question(question)
        print(f"📝 Normalized: {normalized}")
        
        # Search corpus
        results = collection.query(
            query_texts=[normalized],
            n_results=min(n_results, count),
            include=["documents", "metadatas", "distances"]
        )
        
        if not results["ids"][0]:
            print("❌ No results found")
            return []
        
        print(f"📥 Found {len(results['ids'][0])} candidates")
        
        matched_results = []
        
        for i, (doc_id, doc_str, meta, distance) in enumerate(zip(
            results["ids"][0],
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0]
        )):
            try:
                parsed = json.loads(doc_str)
                
                # Calculate similarity
                similarity = 1.0 - (distance / 2.0)
                
                print(f"\n{'─'*80}")
                print(f"Candidate #{i+1}: {doc_id}")
                print(f"Similarity: {similarity:.3f}")
                
                # Skip if too low
                if similarity < min_score:
                    print(f"❌ SKIP: Similarity too low")
                    continue
                
                # Get corpus entities
                corpus_entities = parsed.get("entities", {})
                corpus_question = parsed.get("asked_question", "")
                
                print(f"Corpus entities: {corpus_entities}")
                
                # Check entity compatibility
                entity_overlap = calculate_entity_overlap(user_entities, corpus_entities)
                print(f"Entity overlap: {entity_overlap:.3f}")
                
                # Accept if:
                # 1. High similarity + high entity overlap
                # 2. Very high similarity (even with different entities)
                accept = False
                match_reason = ""
                
                if entity_overlap >= 0.8 and similarity >= min_score:
                    accept = True
                    match_reason = "Exact match (same question, same entities)"
                elif similarity >= 0.90:
                    accept = True
                    match_reason = "High similarity match (same question, different entities)"
                elif entity_overlap >= 0.5 and similarity >= 0.70:
                    accept = True
                    match_reason = "Good match (similar question, similar entities)"
                
                if accept:
                    print(f"✅ ACCEPTED: {match_reason}")
                    
                    matched_results.append({
                        "id": doc_id,
                        "content": parsed,
                        "metadata": meta,
                        "display_question": corpus_question,
                        "similarity_score": similarity,
                        "entity_overlap": entity_overlap,
                        "user_entities": user_entities,
                        "corpus_entities": corpus_entities,
                        "match_reason": match_reason
                    })
                else:
                    print(f"❌ REJECTED: Insufficient match")
                
            except Exception as e:
                print(f"⚠️ Error processing candidate {i}: {e}")
                continue
        
        # Sort by similarity
        matched_results.sort(key=lambda x: x['similarity_score'], reverse=True)
        
        print(f"\n{'='*80}")
        print(f"✅ Returning {len(matched_results)} matches")
        print(f"{'='*80}\n")
        
        return matched_results
        
    except Exception as e:
        print(f"❌ Error in query_corpus: {e}")
        import traceback
        traceback.print_exc()
        return []


# ============================================================================
# UTILITY: Get corpus statistics
# ============================================================================

def get_corpus_statistics(
    db_path: str = "corpus_db",
    collection_name: str = "query_corpus"
) -> Dict:
    """Get corpus statistics with deduplication info"""
    try:
        collection = initialize_corpus_collection(db_path, collection_name)
        count = collection.count()
        
        if count == 0:
            return {
                "total_entries": 0,
                "unique_questions": 0,
                "recent_entries": [],
                "collection_name": collection_name
            }
        
        # Get all entries
        results = collection.get(
            limit=count,
            include=["documents", "metadatas"]
        )
        
        unique_signatures = set()
        questions = []
        
        for doc_str, meta in zip(results["documents"], results["metadatas"]):
            try:
                parsed = json.loads(doc_str)
                signature = parsed.get("signature", "")
                if signature:
                    unique_signatures.add(signature)
                
                questions.append({
                    "question": parsed.get("asked_question", ""),
                    "entities": parsed.get("entities", {}),
                    "timestamp": parsed.get("timestamp", "")
                })
            except:
                continue
        
        # Sort by timestamp (newest first)
        questions.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        
        return {
            "total_entries": count,
            "unique_questions": len(unique_signatures),
            "duplicate_count": count - len(unique_signatures),
            "recent_entries": [q["question"] for q in questions[:10]],
            "collection_name": collection_name,
            "entries_detail": questions[:20]  # Latest 20
        }
        
    except Exception as e:
        return {
            "error": str(e),
            "total_entries": 0
        }


# ============================================================================
# UTILITY: Clean duplicates from existing corpus
# ============================================================================

def clean_corpus_duplicates(
    db_path: str = "corpus_db",
    collection_name: str = "query_corpus"
) -> Dict:
    """
    Remove duplicate entries from corpus
    Keeps the most recent version of each unique question
    """
    try:
        collection = initialize_corpus_collection(db_path, collection_name)
        count = collection.count()
        
        if count == 0:
            return {"status": "empty", "removed": 0}
        
        print(f"🧹 Cleaning duplicates from {count} entries...")
        
        # Get all entries
        results = collection.get(
            limit=count,
            include=["documents", "metadatas"]
        )
        
        # Track unique signatures and their most recent entries
        signature_map = {}  # signature -> (doc_id, timestamp, data)
        
        for doc_id, doc_str, meta in zip(
            results["ids"],
            results["documents"],
            results["metadatas"]
        ):
            try:
                parsed = json.loads(doc_str)
                
                question = parsed.get("asked_question", "")
                entities = parsed.get("entities", {})
                timestamp = parsed.get("timestamp", "")
                
                signature = create_question_signature(question, entities)
                
                # Keep most recent for each signature
                if signature not in signature_map:
                    signature_map[signature] = (doc_id, timestamp, parsed)
                else:
                    existing_timestamp = signature_map[signature][1]
                    if timestamp > existing_timestamp:
                        signature_map[signature] = (doc_id, timestamp, parsed)
                        
            except Exception as e:
                print(f"⚠️ Error processing {doc_id}: {e}")
                continue
        
        # Find IDs to keep
        keep_ids = [data[0] for data in signature_map.values()]
        
        # Find IDs to remove
        all_ids = set(results["ids"])
        remove_ids = all_ids - set(keep_ids)
        
        if remove_ids:
            print(f"🗑️ Removing {len(remove_ids)} duplicate entries...")
            collection.delete(ids=list(remove_ids))
        
        print(f"✅ Cleanup complete")
        print(f"   Before: {count} entries")
        print(f"   After: {len(keep_ids)} unique entries")
        print(f"   Removed: {len(remove_ids)} duplicates")
        
        return {
            "status": "success",
            "before": count,
            "after": len(keep_ids),
            "removed": len(remove_ids),
            "unique_signatures": len(signature_map)
        }
        
    except Exception as e:
        print(f"❌ Cleanup failed: {e}")
        return {
            "status": "error",
            "error": str(e)
        }


if __name__ == "__main__":
    # Test duplicate detection
    print("Testing duplicate detection...")
    
    # First storage
    doc_id1 = store_in_corpus(
        question="how is the trend looking for FSL apps over the last calendar year.",
        sql="SELECT...",
        rows=[],
        summary="Test summary"
    )
    print(f"First storage: {doc_id1}")
    
    # Try to store same question again (should be blocked)
    doc_id2 = store_in_corpus(
        question="how is the trend looking for FSL apps over the last calendar year.",
        sql="SELECT...",
        rows=[],
        summary="Test summary"
    )
    print(f"Second storage: {doc_id2}")  # Should be None
    
    # Clean existing duplicates
    clean_result = clean_corpus_duplicates()
    print(f"\nCleanup result: {clean_result}")
    
    # Check stats
    stats = get_corpus_statistics()
    print(f"\nCorpus stats: {stats}")