# app/routes/upload_routes.py

import os
import uuid
from flask import Blueprint, request, jsonify, current_app, render_template
from werkzeug.utils import secure_filename

from app.services.file_service import FileService
from app.services.normalization_service import NormalizationService
from app.services.chunking_service import ChunkingService
from app.services.embedding_service import EmbeddingService
from app.services.vector_service import VectorService

from app.repositories.document_repository import DocumentRepository
from app.repositories.chunk_repository import ChunkRepository


upload_bp = Blueprint("upload_bp", __name__)

ALLOWED_EXTENSIONS = {"txt"}


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def is_api_request():
    return request.accept_mimetypes.accept_json and not request.accept_mimetypes.accept_html


@upload_bp.route("/upload", methods=["GET", "POST"])
def upload_file():

    if request.method == "GET":
        return render_template("upload.html")

    if "file" not in request.files:
        error = "No file part in the request"
        return (
            jsonify({"error": error})
            if is_api_request()
            else render_template("upload.html", error=error),
            400,
        )

    file = request.files["file"]

    if file.filename == "":
        error = "No file selected"
        return (
            jsonify({"error": error})
            if is_api_request()
            else render_template("upload.html", error=error),
            400,
        )

    if not allowed_file(file.filename):
        error = "Only .txt files are supported"
        return (
            jsonify({"error": error})
            if is_api_request()
            else render_template("upload.html", error=error),
            400,
        )

    doc_repo = DocumentRepository()
    chunk_repo = ChunkRepository()

    try:

        # 1️ Save uploaded file

        filename = secure_filename(file.filename)

        upload_folder = current_app.config.get("UPLOAD_FOLDER", "storage/uploads")
        os.makedirs(upload_folder, exist_ok=True)

        file_service = FileService(upload_folder)

        saved_path = file_service.save_file(file, filename)

        # 2️ Create document record

        doc_id = str(uuid.uuid4())

        doc_repo.create(
            doc_id=doc_id,
            original_filename=filename,
            stored_path=saved_path,
            status="PROCESSING",
        )

        # 3️ Read text

        raw_text = file_service.read_text(saved_path)

        # 4️ Normalize

        normalizer = NormalizationService()
        norm_result = normalizer.normalize(raw_text)

        normalized_text = norm_result.text

        normalized_folder = current_app.config.get(
            "NORMALIZED_FOLDER", "storage/normalized"
        )
        os.makedirs(normalized_folder, exist_ok=True)

        normalized_path = file_service.save_normalized(
            normalized_text,
            doc_id,
            normalized_folder,
        )

        doc_repo.update_processing_artifacts(
            doc_id=doc_id,
            normalized_path=normalized_path,
            normalization_version=norm_result.version,
        )

        # 5️ Chunking

        chunker = ChunkingService()

        chunk_result = chunker.chunk_text(normalized_text, doc_id)
        chunks = chunk_result.chunks

        doc_repo.update_processing_artifacts(
            doc_id=doc_id,
            chunking_version=chunk_result.version,
        )

        # 6️ Embedding + Vector DB

        embedder = EmbeddingService()

        vector_db_path = current_app.config.get("VECTOR_DB_PATH", "vector_db")

        vector_service = VectorService(
            path=vector_db_path,
            collection_name="persian_docs",
        )


        for chunk in chunks:

            embedding = embedder.embed_text(chunk.text)

            chunk_repo.create(
                chunk_id=chunk.chunk_id,
                doc_id=chunk.doc_id,
                chunk_index=chunk.chunk_index,
                text=chunk.text,
                word_count=len(chunk.text.split()),
                start_word=chunk.start_word,
                end_word=chunk.end_word,
                chunking_version=chunk_result.version,
                normalization_version=norm_result.version,
                embedding_model="bge-small-fa",
                vector_id=chunk.chunk_id,
                metadata={
                    "source": filename
                }
            )

            vector_service.add_chunks(
                chunk_ids=[chunk.chunk_id],
                embeddings=[embedding],
                documents=[chunk.text],
                metadatas=[{
                    "doc_id": doc_id,
                    "chunk_id": chunk.chunk_id,
                    "chunk_index": chunk.chunk_index,
                    "source": filename,
                }],
            )


        # 7️ Mark document READY

        doc_repo.update_status(
            doc_id,
            "READY",
            embedding_status="COMPLETED",
        )

        success_data = {
            "message": "File uploaded and processed successfully",
            "document_id": doc_id,
            "chunks_count": len(chunks),
        }

        return (
            jsonify(success_data)
            if is_api_request()
            else render_template("upload.html", success=success_data)
        )

    except Exception as e:

        if "doc_id" in locals():
            doc_repo.update_status(doc_id, "FAILED")

        error_msg = f"Failed to process upload: {str(e)}"

        return (
            jsonify({"error": error_msg})
            if is_api_request()
            else render_template("upload.html", error=error_msg),
            500,
        )
