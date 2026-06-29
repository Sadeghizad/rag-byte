from flask import Blueprint, jsonify, render_template, request
from app.repositories.document_repository import DocumentRepository
from app.repositories.chat_repository import ChatRepository

document_bp = Blueprint("document", __name__)

@document_bp.route("/documents", methods=["GET"])
def list_documents():
    try:
        doc_repo = DocumentRepository()
        
        records = doc_repo.list_all()
        
        from dataclasses import asdict
        docs_list = [asdict(r) for r in records]
        
        if request.accept_mimetypes.accept_json and not request.accept_mimetypes.accept_html:
            return jsonify({"documents": docs_list}), 200
            
        return render_template("documents.html", documents=docs_list)
        
    except Exception as e:
        if request.accept_mimetypes.accept_json and not request.accept_mimetypes.accept_html:
            return jsonify({"error": f"Failed to list documents: {str(e)}"}), 500
        return f"Internal Server Error: Failed to list documents: {str(e)}", 500


@document_bp.route("/documents/<doc_id>", methods=["GET"])
def get_document_status(doc_id):
    try:
        doc_repo = DocumentRepository()
        doc = doc_repo.get(doc_id)
        
        return jsonify({
            "document_id": doc.doc_id,
            "filename": doc.original_filename,
            "status": doc.status,
            "created_at": doc.created_at
        }), 200
    except KeyError:
        return jsonify({"error": "Document not found"}), 404
    except Exception as e:
        return jsonify({"error": f"Error retrieving document: {str(e)}"}), 500


@document_bp.route("/documents/<doc_id>/history", methods=["GET"])
def get_document_chat_history(doc_id):
    doc_repo = DocumentRepository()
    try:
        doc = doc_repo.get(doc_id)
    except KeyError:
        return jsonify({"error": "Document not found"}), 404
        
    try:
        chat_repo = ChatRepository()
        session_id = chat_repo.get_session_by_document(doc_id)
        if not session_id:
            return jsonify({"messages": []}), 200
            
        messages = chat_repo.get_messages(session_id)
        return jsonify({"messages": messages}), 200
    except Exception as e:
        return jsonify({"error": f"Failed to retrieve chat history: {str(e)}"}), 500
