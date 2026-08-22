import re
import math
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

import os

# Attempt to load sentence-transformers for true vector embeddings if available
try:
    if os.getenv("DISABLE_TRANSFORMERS") == "true":
        raise ImportError("Transformers disabled via environment variable")
    from sentence_transformers import SentenceTransformer
    HAS_SENTENCE_TRANSFORMERS = True
except ImportError:
    HAS_SENTENCE_TRANSFORMERS = False

class EmbeddingService:
    """
    Service for generating embeddings or falling back to a mathematical TF-IDF matching engine.
    """
    def __init__(self):
        self.model_name = "all-MiniLM-L6-v2"
        self.model = None
        
        if HAS_SENTENCE_TRANSFORMERS:
            try:
                logger.info(f"Loading SentenceTransformer: {self.model_name}")
                self.model = SentenceTransformer(self.model_name)
            except Exception as e:
                logger.error(f"Failed to load SentenceTransformer ({e}). Falling back to TF-IDF engine.")
                self.model = None
        else:
            logger.info("SentenceTransformers not found. Initializing pure Python TF-IDF fallback engine.")

    def compute_similarity(self, query: str, document_chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Computes relevance scores between query and all document chunks.
        Returns the chunks sorted by relevance score desc.
        """
        if HAS_SENTENCE_TRANSFORMERS and self.model:
            try:
                # Generate embeddings using SentenceTransformers
                query_emb = self.model.encode(query, convert_to_numpy=True)
                chunk_texts = [c["text"] for c in document_chunks]
                chunk_embs = self.model.encode(chunk_texts, convert_to_numpy=True)
                
                import numpy as np
                scored_chunks = []
                for idx, chunk in enumerate(document_chunks):
                    # Cosine similarity
                    q_norm = np.linalg.norm(query_emb)
                    c_norm = np.linalg.norm(chunk_embs[idx])
                    if q_norm > 0 and c_norm > 0:
                        sim = float(np.dot(query_emb, chunk_embs[idx]) / (q_norm * c_norm))
                    else:
                        sim = 0.0
                    
                    scored_chunks.append({
                        **chunk,
                        "relevance_score": sim
                    })
                return scored_chunks
            except Exception as e:
                logger.error(f"Error computing SentenceTransformer similarity: {e}. Falling back to TF-IDF.")
                
        # TF-IDF Cosine Similarity Fallback Engine
        return self._compute_tfidf_similarity(query, document_chunks)

    def _tokenize(self, text: str) -> List[str]:
        # Lowercase and split words
        return re.findall(r"\w+", text.lower())

    def _compute_tfidf_similarity(self, query: str, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Pure Python TF-IDF Vectorizer + Cosine Similarity computation.
        """
        query_words = self._tokenize(query)
        
        # 1. Build vocabulary and term frequencies for chunks
        chunk_vocab_tf = []
        all_words_in_corpus = set()
        
        for c in chunks:
            words = self._tokenize(c["text"])
            tf = {}
            for w in words:
                tf[w] = tf.get(w, 0) + 1
                all_words_in_corpus.add(w)
            chunk_vocab_tf.append(tf)

        # 2. Compute IDF for all terms
        num_docs = len(chunks)
        idf = {}
        for w in all_words_in_corpus:
            doc_freq = sum(1 for tf in chunk_vocab_tf if w in tf)
            idf[w] = math.log((1 + num_docs) / (1 + doc_freq)) + 1  # Standard smooth IDF

        # 3. Vectorize chunks (TF-IDF weights)
        chunk_vectors = []
        for tf in chunk_vocab_tf:
            vec = {}
            for w, count in tf.items():
                vec[w] = count * idf[w]
            chunk_vectors.append(vec)

        # 4. Vectorize query (TF weights)
        query_tf = {}
        for w in query_words:
            query_tf[w] = query_tf.get(w, 0) + 1
            
        query_vec = {}
        for w, count in query_tf.items():
            if w in idf:
                query_vec[w] = count * idf[w]

        # 5. Compute cosine similarities
        scored_chunks = []
        q_len = math.sqrt(sum(v**2 for v in query_vec.values()))

        for idx, chunk in enumerate(chunks):
            c_vec = chunk_vectors[idx]
            c_len = math.sqrt(sum(v**2 for v in c_vec.values()))
            
            # Dot product
            dot = 0.0
            for w, val in query_vec.items():
                if w in c_vec:
                    dot += val * c_vec[w]
                    
            if q_len > 0 and c_len > 0:
                sim = dot / (q_len * c_len)
            else:
                sim = 0.0

            scored_chunks.append({
                **chunk,
                "relevance_score": sim
            })

        return scored_chunks
