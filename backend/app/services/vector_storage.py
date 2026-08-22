import os
import re
import logging
from typing import List, Dict, Any
from .embedding_service import EmbeddingService

logger = logging.getLogger(__name__)

class VectorStorage:
    """
    In-memory vector store that loads, chunks, and indexes markdown protocols.
    Supports similarity thresholds and customizable retrieval counts.
    """
    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.kb_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "knowledge_base"
        )
        
        # Load configurations from environment or default values
        self.top_k = int(os.getenv("RAG_TOP_K", "3"))
        self.chunk_size = int(os.getenv("RAG_CHUNK_SIZE", "400"))
        self.chunk_overlap = int(os.getenv("RAG_CHUNK_OVERLAP", "100"))
        self.similarity_threshold = float(os.getenv("RAG_SIMILARITY_THRESHOLD", "0.15"))
        
        self.chunks = []
        self._load_and_index_knowledge_base()

    def _load_and_index_knowledge_base(self):
        """
        Recursively scans the knowledge_base directory, reads markdown files,
        chunks text by sections, and indexes them.
        """
        if not os.path.exists(self.kb_dir):
            logger.warning(f"Knowledge base directory not found at: {self.kb_dir}")
            return

        logger.info(f"Indexing knowledge base from: {self.kb_dir}")
        for root, dirs, files in os.walk(self.kb_dir):
            for file in files:
                if file.endswith(".md"):
                    file_path = os.path.join(root, file)
                    category = os.path.basename(root)
                    self._parse_and_chunk_file(file_path, file, category)

        logger.info(f"Knowledge base indexing complete. Total chunks indexed: {len(self.chunks)}")

    def _parse_and_chunk_file(self, file_path: str, filename: str, category: str):
        """
        Splits markdown file into chunks by section headers where possible,
        or slides a character window based on chunk_size / overlap.
        """
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
        except Exception as e:
            logger.error(f"Failed to read file {file_path}: {e}")
            return

        # Split content by markdown section headers (e.g. ## Section 1: ...)
        sections = re.split(r"(^##\s+.*$)", content, flags=re.MULTILINE)
        
        current_section = "General"
        
        # Iterating through parts.
        # re.split returns matching headers as odd elements, and the text blocks as even elements
        for i in range(len(sections)):
            part = sections[i].strip()
            if not part:
                continue

            if part.startswith("##"):
                current_section = part.replace("##", "").strip()
                continue
            
            # Slide window on the section body if it is large
            text = part
            start = 0
            while start < len(text):
                end = start + self.chunk_size
                chunk_text = text[start:end].strip()
                
                self.chunks.append({
                    "document_name": filename,
                    "category": category,
                    "section": current_section,
                    "text": chunk_text
                })
                
                start += (self.chunk_size - self.chunk_overlap)

    def retrieve_relevant_chunks(
        self,
        query: str,
        limit: int = None,
        threshold: float = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieves top-K matching protocol chunks.
        Filters out matches that fall below the similarity threshold.
        """
        if not self.chunks:
            logger.warning("No knowledge chunks indexed. Search returned empty list.")
            return []

        search_limit = limit if limit is not None else self.top_k
        search_threshold = threshold if threshold is not None else self.similarity_threshold

        # Compute cosine similarity
        scored = self.embedding_service.compute_similarity(query, self.chunks)
        
        # Filter by threshold and sort by relevance score desc
        filtered = [c for c in scored if c.get("relevance_score", 0.0) >= search_threshold]
        sorted_results = sorted(filtered, key=lambda x: x.get("relevance_score", 0.0), reverse=True)
        
        return sorted_results[:search_limit]
