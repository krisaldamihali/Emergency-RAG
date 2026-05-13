from flask import Blueprint, request, jsonify
from app.services.rag_chain import ask
from app.services.memory import get_memory

chat_bp = Blueprint("chat", __name__)

@chat_bp.route("/ask", methods=["POST"])
def chat():
    data = request.json
    if not data:
        return jsonify({"error": "No JSON data provided"}), 400
    
    question = data.get("question")
    session_id = data.get("session_id")
    top_k = data.get("top_k", 5)
    
    if not question:
        return jsonify({"error": "No question provided"}), 400
    
    try:
        response = ask(question, session_id=session_id, top_k=top_k)
        return jsonify(response)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@chat_bp.route("/clear", methods=["POST"])
def clear_chat():
    data = request.json
    session_id = data.get("session_id")
    if session_id:
        memory = get_memory()
        memory.clear_session(session_id)
        return jsonify({"message": f"Session {session_id} cleared"}), 200
    return jsonify({"error": "No session_id provided"}), 400
