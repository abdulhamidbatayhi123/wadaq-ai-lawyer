"""
Vector Database Module
Handles embeddings and semantic search using NumPy and Gemini
Simple JSON-based storage - no external database needed
"""

import os
import sys
import json
import time
import hashlib
import numpy as np
import google.generativeai as genai
from dotenv import load_dotenv
from pathlib import Path

load_dotenv()

class VectorDatabase:
    def __init__(self, persist_directory="./vector_db"):
        # Initialize Gemini
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in environment variables")

        genai.configure(api_key=api_key)

        # Setup storage directory
        self.persist_directory = Path(persist_directory)
        self.persist_directory.mkdir(parents=True, exist_ok=True)

        self.index_file = self.persist_directory / "index.json"
        self.embeddings_file = self.persist_directory / "embeddings.npy"

        # Load existing data or initialize empty
        self.documents = []
        self.embeddings = None
        self._load()

        print(f"[OK] Database initialized with {len(self.documents)} documents")

    def _load(self):
        """Load existing index from disk"""
        if self.index_file.exists():
            with open(self.index_file, 'r', encoding='utf-8') as f:
                self.documents = json.load(f)

        if self.embeddings_file.exists():
            self.embeddings = np.load(self.embeddings_file)

    def _save(self):
        """Save index to disk"""
        with open(self.index_file, 'w', encoding='utf-8') as f:
            json.dump(self.documents, f, ensure_ascii=False, indent=2)

        if self.embeddings is not None:
            np.save(self.embeddings_file, self.embeddings)

    def get_embedding(self, text, retries=3):
        """Get embedding for text using Gemini with rate limiting"""
        # Truncate text if too long (Gemini limit)
        if len(text) > 10000:
            text = text[:10000]

        for attempt in range(retries):
            try:
                result = genai.embed_content(
                    model="models/gemini-embedding-001",
                    content=text,
                    task_type="retrieval_document"
                )
                return result['embedding']
            except Exception as e:
                error_str = str(e)
                if "429" in error_str:
                    # Rate limit - wait and retry
                    wait_time = (attempt + 1) * 10  # 10s, 20s, 30s
                    print(f"[RATE LIMIT] Waiting {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    print(f"[ERROR] Embedding error: {e}")
                    return None
        return None

    def get_query_embedding(self, query):
        """Get embedding for a search query"""
        try:
            result = genai.embed_content(
                model="models/gemini-embedding-001",
                content=query,
                task_type="retrieval_query"
            )
            return result['embedding']
        except Exception as e:
            print(f"[ERROR] Query embedding error: {e}")
            return None

    def add_documents(self, pages_data):
        """Add crawled pages to the database"""
        print(f"[INDEX] Adding {len(pages_data)} pages as chunks to database...")

        embeddings_list = []
        skipped_pages = 0
        indexed_chunks = 0

        for i, page in enumerate(pages_data):
            page_chunks = self.chunk_text(page.get('content', ''))

            # Skip if there are no meaningful chunks
            if not page_chunks:
                skipped_pages += 1
                continue

            for chunk_idx, chunk in enumerate(page_chunks):
                doc_text = (
                    f"{page.get('title', '')}\n"
                    f"{page.get('section', '')}\n"
                    f"{page.get('description', '')}\n"
                    f"{chunk}"
                )

                embedding = self.get_embedding(doc_text)

                # Small delay between requests to avoid rate limits
                time.sleep(0.4)

                if embedding is None:
                    continue

                doc_info = self.build_chunk_doc(page, chunk, chunk_idx)
                self.documents.append(doc_info)
                embeddings_list.append(embedding)
                indexed_chunks += 1

            if (i + 1) % 10 == 0:
                print(f"   Processed {i + 1}/{len(pages_data)} pages ({indexed_chunks} chunks indexed)")
                # Save periodically to avoid losing progress
                if embeddings_list:
                    new_embeddings = np.array(embeddings_list)
                    if self.embeddings is not None:
                        self.embeddings = np.vstack([self.embeddings, new_embeddings])
                    else:
                        self.embeddings = new_embeddings
                    embeddings_list = []
                    self._save()

        if embeddings_list:
            new_embeddings = np.array(embeddings_list)
            if self.embeddings is not None:
                self.embeddings = np.vstack([self.embeddings, new_embeddings])
            else:
                self.embeddings = new_embeddings

        self._save()
        print(f"[OK] Added {indexed_chunks} chunks to database (skipped {skipped_pages} pages)")

    def chunk_text(self, text, chunk_size=850, overlap=180):
        """Split long page content into overlapping chunks for better retrieval quality."""
        if not text or len(text.strip()) < 50:
            return []

        cleaned = " ".join(text.split())
        if len(cleaned) <= chunk_size:
            return [cleaned]

        chunks = []
        start = 0

        while start < len(cleaned):
            end = min(start + chunk_size, len(cleaned))

            # Prefer splitting on punctuation/space for readability
            if end < len(cleaned):
                split_mark = max(
                    cleaned.rfind(".", start, end),
                    cleaned.rfind("؟", start, end),
                    cleaned.rfind("!", start, end),
                    cleaned.rfind("،", start, end),
                    cleaned.rfind(" ", start, end),
                )
                if split_mark > start + 250:
                    end = split_mark + 1

            chunk = cleaned[start:end].strip()
            if len(chunk) >= 80:
                chunks.append(chunk)

            if end >= len(cleaned):
                break

            start = max(end - overlap, start + 1)

        return chunks

    def build_chunk_doc(self, page, chunk, chunk_idx):
        """Build stored metadata for a chunk."""
        page_url = page.get('url', '')
        source_id = hashlib.md5(page_url.encode('utf-8')).hexdigest()[:12] if page_url else "unknown"

        return {
            "id": f"{source_id}_c{chunk_idx}",
            "source_id": source_id,
            "chunk_id": chunk_idx,
            "url": page_url,
            "title": page.get('title', 'Untitled'),
            "section": page.get('section', 'General'),
            "description": page.get('description', '')[:500],
            "author": page.get('author', ''),
            "published_at": page.get('published_at', ''),
            "content": chunk,
            "content_preview": chunk[:220]
        }

    def search(self, query, n_results=5):
        """Search for relevant documents using cosine similarity"""
        if self.embeddings is None or len(self.documents) == 0:
            return []

        query_embedding = self.get_query_embedding(query)
        if query_embedding is None:
            return []

        query_vec = np.array(query_embedding)

        # Calculate cosine similarity
        # Normalize vectors
        query_norm = query_vec / np.linalg.norm(query_vec)
        embeddings_norm = self.embeddings / np.linalg.norm(self.embeddings, axis=1, keepdims=True)

        # Dot product for cosine similarity
        similarities = np.dot(embeddings_norm, query_norm)

        # Get top n results
        top_indices = np.argsort(similarities)[::-1][:n_results]

        # Format results as evidence chunks
        results = []
        for idx in top_indices:
            doc = self.documents[idx]
            results.append({
                "content": doc['content'],
                "content_preview": doc.get('content_preview', doc['content'][:220]),
                "url": doc['url'],
                "title": doc['title'],
                "section": doc['section'],
                "author": doc.get('author', ''),
                "published_at": doc.get('published_at', ''),
                "chunk_id": doc.get('chunk_id', 0),
                "source_id": doc.get('source_id', ''),
                "score": float(similarities[idx])
            })

        return results

    def clear(self):
        """Clear all documents from database"""
        self.documents = []
        self.embeddings = None

        # Remove files
        if self.index_file.exists():
            self.index_file.unlink()
        if self.embeddings_file.exists():
            self.embeddings_file.unlink()

        print("[OK] Database cleared")

    def count(self):
        """Return number of documents"""
        return len(self.documents)


def index_from_json(json_path="./data/crawled_data.json", db_path="./vector_db"):
    """Helper function to index data from JSON file"""
    db = VectorDatabase(persist_directory=db_path)

    with open(json_path, 'r', encoding='utf-8') as f:
        pages_data = json.load(f)

    db.add_documents(pages_data)
    return db


if __name__ == "__main__":
    # Test indexing
    if len(sys.argv) > 1 and sys.argv[1] == "--index":
        json_path = sys.argv[2] if len(sys.argv) > 2 else "./data/crawled_data.json"
        index_from_json(json_path)
    else:
        # Test search
        db = VectorDatabase()
        results = db.search("What is a sales contract?")
        print("\n[SEARCH] Results:")
        for r in results:
            print(f"\n[DOC] {r['title']}")
            print(f"   URL: {r['url']}")
            print(f"   Section: {r['section']}")
            print(f"   Score: {r['score']:.2f}")
