from flask import Blueprint, request, jsonify, current_app, render_template

from app.repositories.document_repository import DocumentRepository
from app.repositories.chat_repository import ChatRepository

from app.services.embedding_service import EmbeddingService
from app.services.vector_service import VectorService
from app.services.retrieval_service import RetrievalService
from app.services.chat_service import ChatService


chat_bp = Blueprint("chat_bp", __name__)


@chat_bp.route("/chat/<doc_id>", methods=["GET"])
def chat_page(doc_id):
    chat_repo = ChatRepository()
    session = chat_repo.get_or_create_session(doc_id)

    messages = chat_repo.list_messages(session.chat_id)

    return render_template(
        "chat.html",
        doc_id=doc_id,
        chat_id=session.chat_id,
        messages=[
            {
                "role": m.role,
                "content": m.content,
                "created_at": m.created_at,
                "metadata_json": m.metadata_json,
                "retrieval_snapshot_json": m.retrieval_snapshot_json,
            }
            for m in messages
        ],
    )


@chat_bp.route("/documents/<doc_id>/chat", methods=["POST"])
def chat_with_document(doc_id):
    data = request.get_json() or {}
    question = data.get("question")

    if not question:
        return jsonify({"error": "Question is required"}), 400

    doc_repo = DocumentRepository()

    try:
        doc = doc_repo.get(doc_id)
    except KeyError:
        return jsonify({"error": "Document not found"}), 404

    if doc.status != "READY":
        return jsonify({"error": f"Document not ready. Status: {doc.status}"}), 400

    try:
        vector_db_path = current_app.config.get("VECTOR_DB_PATH", "vector_db")

        embedding_service = EmbeddingService(
            model_name="text-embedding-3-large",
        )

        vector_service = VectorService(
            path=vector_db_path,
            collection_name="persian_docs",
        )

        retrieval_service = RetrievalService(
            embedding_service=embedding_service,
            vector_service=vector_service,
        )

        chat_service = ChatService(
            retrieval_service=retrieval_service,
            chat_model="gapgpt-qwen-3.6",
        )

        result = chat_service.answer(
            question=question,
            doc_id=doc_id,
            top_k=5,
        )

        sources = [
            {
                "chunk_id": chunk.chunk_id,
                "text": chunk.text,
                "metadata": chunk.metadata,
                "score": chunk.score,
            }
            for chunk in result.retrieved_chunks
        ]

        try:
            chat_repo = ChatRepository()
            session = chat_repo.get_or_create_session(doc_id)

            chat_repo.save_message(
                chat_id=session.chat_id,
                role="user",
                content=question,
            )
            chat_repo.save_message(
                chat_id=session.chat_id,
                role="assistant",
                content=result.answer,
                metadata={
                    "sources": sources,
                    "prompt_version": result.prompt_version,
                },
            )
        except Exception as chat_log_error:
            current_app.logger.warning(
                "Failed to save chat history: %s",
                chat_log_error,
            )

        return jsonify(
            {
                "answer": result.answer,
                "sources": sources,
                "prompt_version": result.prompt_version,
                "chat_id": session.chat_id,
            }
        ), 200

    except Exception as e:
        current_app.logger.exception("Chat request failed")
        return jsonify({"error": str(e)}), 500


@chat_bp.route("/documents/<doc_id>/chat/history", methods=["GET"])
def chat_history(doc_id):
    chat_repo = ChatRepository()
    session = chat_repo.get_or_create_session(doc_id)

    messages = chat_repo.list_messages(session.chat_id)

    return jsonify(
        {
            "chat_id": session.chat_id,
            "doc_id": doc_id,
            "messages": [
                {
                    "message_id": m.message_id,
                    "role": m.role,
                    "content": m.content,
                    "created_at": m.created_at,
                    "metadata_json": m.metadata_json,
                    "retrieval_snapshot_json": m.retrieval_snapshot_json,
                }
                for m in messages
            ],
        }
    ), 200
