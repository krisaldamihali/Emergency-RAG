from app.services.retriever import get_retriever
from app.services.generator import generate_answer
from app.services.memory import get_memory
from app.config import TOP_K


def ask(question: str, session_id: str = None, top_k: int = TOP_K) -> dict:
    """
    Main entry point for the RAG system.
    """
    if not question or not question.strip():
        return {
            "question":   question,
            "answer":     "Please provide a valid question.",
            "sources":    [],
            "chunks":     [],
            "top_k":      top_k,
            "model":      None,
            "session_id": session_id,
        }

    question = question.strip()
    memory   = get_memory()

    if not session_id:
        session_id = memory.new_session_id()

    history  = memory.get_history(session_id)
    retriever = get_retriever()
    chunks   = retriever.search(question, top_k=top_k)
    result   = generate_answer(question, chunks, history=history)

    memory.add_turn(session_id, question, result["answer"])

    return {
        "question":   question,
        "answer":     result["answer"],
        "sources":    result["sources"],
        "chunks":     chunks,
        "top_k":      top_k,
        "model":      result["model"],
        "session_id": session_id,
    }
