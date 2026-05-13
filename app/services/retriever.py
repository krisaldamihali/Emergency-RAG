import json
import re
import numpy as np
import faiss
from app.config import VECTOR_STORE_PATH, TOP_K
from app.services.embedder import embed_query
from app.utils.chunker import chunk_documents
from app.utils.loader import load_documents


class Retriever:
    def __init__(self):
        self.index = None
        self.metadata = []
        self.local_chunks = []
        self._load()
        self._load_local_chunks()

    def _load(self):
        index_path = VECTOR_STORE_PATH / "index.faiss"
        metadata_path = VECTOR_STORE_PATH / "metadata.json"

        if not index_path.exists():
            print(f"Warning: FAISS index not found at {index_path}. Please run ingestion script.")
            return

        self.index = faiss.read_index(str(index_path))

        with open(metadata_path, "r", encoding="utf-8") as f:
            self.metadata = json.load(f)

        print(f"Retriever loaded: {self.index.ntotal} vectors, "
              f"{len(self.metadata)} chunks")

    def _load_local_chunks(self):
        documents = load_documents()
        if documents:
            self.local_chunks = chunk_documents(documents)

    def search(self, question: str, top_k: int = TOP_K) -> list[dict]:
        """
        Embed the question and find the top-k most relevant chunks.
        Returns a list of chunk dicts with an added 'score' key.
        """
        if self.index is None:
            return self._keyword_search(question, top_k=top_k)

        query_vector = np.array(
            [embed_query(question)],
            dtype=np.float32
        )
        faiss.normalize_L2(query_vector)

        distances, indices = self.index.search(query_vector, k=top_k)

        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx == -1:
                continue
            chunk = self.metadata[idx].copy()
            chunk["score"] = round(float(dist), 4)
            results.append(chunk)

        return results

    def _keyword_search(self, question: str, top_k: int = TOP_K) -> list[dict]:
        query_terms = set(_tokenize(question))
        topic_terms = _topic_terms(question)
        if not query_terms or not self.local_chunks:
            return []

        scored = []
        for chunk in self.local_chunks:
            searchable = f"{chunk['title']} {chunk['filename']} {chunk['content']}"
            chunk_terms = set(_tokenize(searchable))
            matches = query_terms & chunk_terms
            if not matches:
                continue

            title_terms = set(_tokenize(chunk["title"]))
            filename_terms = set(_tokenize(chunk["filename"]))
            content_terms = set(_tokenize(chunk["content"]))
            title_bonus = len(query_terms & title_terms) * 4
            filename_bonus = len(query_terms & filename_terms) * 5
            topic_bonus = len(topic_terms & (title_terms | filename_terms)) * 8
            score = len(matches) + title_bonus + filename_bonus + topic_bonus
            result = chunk.copy()
            result["score"] = round(score / max(len(query_terms), 1), 4)
            scored.append(result)

        scored.sort(key=lambda item: item["score"], reverse=True)
        return scored[:top_k]


def _tokenize(text: str) -> list[str]:
    normalized = _normalize_albanian(text)
    terms = re.findall(r"[a-zA-Z]+", normalized.lower())
    stopwords = {
        "a", "an", "and", "are", "based", "for", "help", "how", "i", "in",
        "is", "me", "of", "on", "or", "person", "response", "steps", "the",
        "to", "what", "with", "your",
    }
    synonyms = {
        "unconscious": ["unconscious", "ndjenja"],
        "humbur": ["humbur", "ndjenja", "unconscious"],
        "ndjenjat": ["ndjenjat", "ndjenja", "unconscious"],
        "ndjenja": ["ndjenja", "unconscious"],
        "pavetdije": ["pavetdije", "ndjenja", "unconscious"],
        "bleeding": ["bleeding", "gjakderdhjes"],
        "gjak": ["gjak", "gjakderdhje", "gjakderdhjes", "hemorrhage", "bleeding"],
        "gjaku": ["gjak", "gjakderdhje", "gjakderdhjes", "hemorrhage", "bleeding"],
        "gjakderdhje": ["gjakderdhje", "gjakderdhjes", "hemorrhage", "bleeding"],
        "gjakderdhjes": ["gjakderdhjes", "gjakderdhje", "hemorrhage", "bleeding"],
        "hemoragji": ["hemoragji", "hemorrhage", "gjakderdhje", "gjakderdhjes", "bleeding"],
        "hemorragji": ["hemorragji", "hemorrhage", "gjakderdhje", "gjakderdhjes", "bleeding"],
        "hemorrhage": ["hemorrhage", "bleeding", "gjakderdhje", "gjakderdhjes"],
        "severe": ["severe", "bleeding"],
        "earthquake": ["earthquake", "termetit"],
        "termet": ["termet", "termetit", "earthquake"],
        "termetit": ["termetit", "earthquake"],
        "safety": ["safety", "evacuation"],
        "flood": ["flood", "evacuation", "water"],
        "permbytje": ["permbytje", "flood", "water"],
        "fire": ["fire", "evacuation", "smoke"],
        "zjarr": ["zjarr", "fire", "evacuation"],
        "smoke": ["smoke", "inhalation", "fire"],
        "wildfire": ["wildfire", "fire"],
        "burn": ["burn", "treatment", "first", "aid"],
        "djegie": ["djegie", "burn", "treatment"],
        "fracture": ["fracture", "sprain", "first", "aid"],
        "fractured": ["fracture", "sprain", "first", "aid"],
        "broken": ["fracture", "broken", "bone", "first", "aid"],
        "bone": ["fracture", "broken", "bone", "first", "aid"],
        "sprain": ["sprain", "fracture", "first", "aid"],
        "cpr": ["cpr", "resuscitation", "breathing"],
        "refugee": ["refugee", "registration", "protection", "camp"],
        "refugjat": ["refugjat", "refugee", "registration"],
        "shelter": ["shelter", "camp", "refugee"],
        "strehim": ["strehim", "shelter", "camp"],
        "food": ["food", "distribution", "ration"],
        "ushqim": ["ushqim", "food", "distribution"],
        "triage": ["triage", "casualty", "medical"],
        "hospital": ["hospital", "medical", "setup"],
        "infection": ["infection", "prevention", "hygiene"],
        "pandemic": ["pandemic", "outbreak", "medical"],
        "outbreak": ["outbreak", "pandemic", "infection"],
        "camp": ["camp", "management", "refugee", "shelter"],
        "kit": ["kit", "checklist", "supplies"],
        "documents": ["documents", "papers"],
    }

    expanded = []
    for term in terms:
        if term not in stopwords:
            expanded.append(term)
            expanded.extend(synonyms.get(term, []))
    return expanded


def _topic_terms(text: str) -> set[str]:
    terms = set(_tokenize(text))
    topics = set()
    if terms & {"hemoragji", "hemorragji", "hemorrhage", "gjak", "gjaku", "gjakderdhje", "gjakderdhjes", "bleeding"}:
        topics.update({"severe", "bleeding", "gjakderdhje", "gjakderdhjes"})
    if terms & {"ndjenja", "ndjenjat", "pavetdije", "unconscious"}:
        topics.update({"unconscious", "ndjenja"})
    if terms & {"termet", "termetit", "earthquake"}:
        topics.update({"earthquake", "termetit"})
    if terms & {"flood", "permbytje"}:
        topics.update({"flood", "water", "evacuation"})
    if terms & {"fire", "zjarr", "smoke", "wildfire"}:
        topics.update({"fire", "smoke", "evacuation"})
    if terms & {"fracture", "fractured", "broken", "bone", "sprain"}:
        topics.update({"fracture", "broken", "bone", "sprain"})
    if terms & {"refugee", "refugjat", "registration", "protection", "camp", "shelter", "strehim"}:
        topics.update({"refugee", "registration", "protection", "camp", "shelter"})
    if terms & {"triage", "hospital", "infection", "pandemic", "outbreak", "medical"}:
        topics.update({"triage", "hospital", "infection", "pandemic", "medical"})
    return topics


def _normalize_albanian(text: str) -> str:
    return (
        text.replace("ë", "e")
        .replace("Ë", "E")
        .replace("ç", "c")
        .replace("Ç", "C")
    )


_retriever_instance = None


def get_retriever() -> Retriever:
    """
    Returns a singleton retriever.
    """
    global _retriever_instance
    if _retriever_instance is None:
        _retriever_instance = Retriever()
    return _retriever_instance
