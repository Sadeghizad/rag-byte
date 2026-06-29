from flask import Flask

def create_app():
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY="change-me",
    )

    # Import blueprints
    from app.routes.main_routes import main_bp
    from app.routes.upload_routes import upload_bp
    from app.routes.chat_routes import chat_bp
    from app.routes.document_routes import document_bp

    # Register blueprints
    app.register_blueprint(main_bp)
    app.register_blueprint(upload_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(document_bp)

    return app
