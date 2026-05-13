from flask import Blueprint, jsonify
from app.services.memory import get_memory
from app.services.retriever import get_retriever

health_bp = Blueprint("health", __name__)

@health_bp.route("/health", methods=["GET"])
def health():
    memory = get_memory()
    retriever = get_retriever()
    
    status = {
        "status": "healthy",
        "memory": memory.stats(),
        "retriever": {
            "index_loaded": retriever.index is not None,
            "vector_count": retriever.index.ntotal if retriever.index else 0,
            "metadata_count": len(retriever.metadata)
        }
    }
    
    return jsonify(status), 200
