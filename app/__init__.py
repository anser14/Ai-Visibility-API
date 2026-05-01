from __future__ import annotations

import os

from flask import Flask, jsonify, request
from flask_cors import CORS
from dotenv import load_dotenv

from app.config import Config
from app.extensions import db, migrate
from app.extensions_limiter import limiter
from app.utils.errors import ApiError, error_response
from app import models


def create_app(config_object: type[Config] = Config) -> Flask:
    load_dotenv()

    app = Flask(__name__)
    app.config.from_object(config_object)

    if config_object is Config:
        app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", app.config.get("SQLALCHEMY_DATABASE_URI"))
        app.config["OPENAI_API_KEY"] = os.getenv("OPENAI_API_KEY", app.config.get("OPENAI_API_KEY"))
        app.config["ANTHROPIC_API_KEY"] = os.getenv("ANTHROPIC_API_KEY", app.config.get("ANTHROPIC_API_KEY"))
        app.config["DATAFORSEO_LOGIN"] = os.getenv("DATAFORSEO_LOGIN", app.config.get("DATAFORSEO_LOGIN"))
        app.config["DATAFORSEO_PASSWORD"] = os.getenv("DATAFORSEO_PASSWORD", app.config.get("DATAFORSEO_PASSWORD"))
        app.config["ALLOW_MOCK_SERVICES"] = os.getenv("ALLOW_MOCK_SERVICES", "0") == "1"
        app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", app.config.get("SECRET_KEY"))

    CORS(app)

    db.init_app(app)
    migrate.init_app(app, db)
    limiter.init_app(app)

    from app.api import register_routes

    app.register_blueprint(register_routes())

    @app.get("/openapi.json")
    def openapi_json():
        from app.api.profiles import CreateProfileRequest
        from app.schemas.pipeline import PipelineRunResponse
        from app.schemas.profiles import ProfileCreateResponse, ProfileGetResponse
        from app.schemas.queries import QueryListResponse, QueryRecheckResponse
        from app.schemas.recommendations import RecommendationListResponse

        models = [
            CreateProfileRequest,
            ProfileCreateResponse,
            ProfileGetResponse,
            PipelineRunResponse,
            QueryListResponse,
            QueryRecheckResponse,
            RecommendationListResponse,
        ]

        components_schemas: dict[str, dict] = {}
        for m in models:
            schema = m.model_json_schema(ref_template="#/components/schemas/{model}")
            name = schema.get("title") or m.__name__
            schema.pop("title", None)
            components_schemas[name] = schema

        error_response_schema = {
            "type": "object",
            "properties": {
                "error": {
                    "type": "object",
                    "properties": {
                        "code": {"type": "string"},
                        "message": {"type": "string"},
                        "details": {},
                    },
                    "required": ["code", "message"],
                    "additionalProperties": True,
                }
            },
            "required": ["error"],
            "additionalProperties": False,
        }

        spec = {
            "openapi": "3.0.3",
            "info": {"title": "AI Visibility API", "version": "1.0.0"},
            "servers": [{"url": request.host_url.rstrip("/")}],
            "paths": {
                "/api/v1/profiles": {
                    "post": {
                        "summary": "Create a business profile",
                        "requestBody": {
                            "required": True,
                            "content": {
                                "application/json": {
                                    "schema": {"$ref": "#/components/schemas/CreateProfileRequest"}
                                }
                            },
                        },
                        "responses": {
                            "201": {
                                "description": "Created",
                                "content": {
                                    "application/json": {
                                        "schema": {"$ref": "#/components/schemas/ProfileCreateResponse"}
                                    }
                                },
                            },
                            "400": {
                                "description": "Validation error",
                                "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ErrorResponse"}}},
                            },
                        },
                    }
                },
                "/api/v1/profiles/{profile_uuid}": {
                    "get": {
                        "summary": "Get a business profile",
                        "parameters": [
                            {
                                "name": "profile_uuid",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "string"},
                            }
                        ],
                        "responses": {
                            "200": {
                                "description": "OK",
                                "content": {
                                    "application/json": {
                                        "schema": {"$ref": "#/components/schemas/ProfileGetResponse"}
                                    }
                                },
                            },
                            "404": {
                                "description": "Not found",
                                "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ErrorResponse"}}},
                            },
                        },
                    }
                },
                "/api/v1/profiles/{profile_uuid}/run": {
                    "post": {
                        "summary": "Run the AI pipeline for a profile",
                        "parameters": [
                            {
                                "name": "profile_uuid",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "string"},
                            }
                        ],
                        "responses": {
                            "200": {
                                "description": "OK",
                                "content": {
                                    "application/json": {
                                        "schema": {"$ref": "#/components/schemas/PipelineRunResponse"}
                                    }
                                },
                            },
                            "404": {
                                "description": "Not found",
                                "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ErrorResponse"}}},
                            },
                            "429": {
                                "description": "Rate limited",
                                "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ErrorResponse"}}},
                            },
                        },
                    }
                },
                "/api/v1/profiles/{profile_uuid}/queries": {
                    "get": {
                        "summary": "List discovered queries for a profile",
                        "parameters": [
                            {
                                "name": "profile_uuid",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "string"},
                            },
                            {"name": "min_score", "in": "query", "required": False, "schema": {"type": "number"}},
                            {
                                "name": "status",
                                "in": "query",
                                "required": False,
                                "schema": {"type": "string", "enum": ["visible", "not_visible", "unknown"]},
                            },
                            {"name": "page", "in": "query", "required": False, "schema": {"type": "integer", "default": 1}},
                            {"name": "per_page", "in": "query", "required": False, "schema": {"type": "integer", "default": 20}},
                        ],
                        "responses": {
                            "200": {
                                "description": "OK",
                                "content": {
                                    "application/json": {
                                        "schema": {"$ref": "#/components/schemas/QueryListResponse"}
                                    }
                                },
                            },
                            "400": {
                                "description": "Validation error",
                                "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ErrorResponse"}}},
                            },
                            "404": {
                                "description": "Not found",
                                "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ErrorResponse"}}},
                            },
                        },
                    }
                },
                "/api/v1/profiles/{profile_uuid}/recommendations": {
                    "get": {
                        "summary": "List recommendations for a profile",
                        "parameters": [
                            {
                                "name": "profile_uuid",
                                "in": "path",
                                "required": True,
                                "schema": {"type": "string"},
                            }
                        ],
                        "responses": {
                            "200": {
                                "description": "OK",
                                "content": {
                                    "application/json": {
                                        "schema": {"$ref": "#/components/schemas/RecommendationListResponse"}
                                    }
                                },
                            },
                            "404": {
                                "description": "Not found",
                                "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ErrorResponse"}}},
                            },
                        },
                    }
                },
                "/api/v1/queries/{query_uuid}/recheck": {
                    "post": {
                        "summary": "Recheck scoring for a query",
                        "parameters": [
                            {"name": "query_uuid", "in": "path", "required": True, "schema": {"type": "string"}}
                        ],
                        "responses": {
                            "200": {
                                "description": "OK",
                                "content": {
                                    "application/json": {
                                        "schema": {"$ref": "#/components/schemas/QueryRecheckResponse"}
                                    }
                                },
                            },
                            "404": {
                                "description": "Not found",
                                "content": {"application/json": {"schema": {"$ref": "#/components/schemas/ErrorResponse"}}},
                            },
                        },
                    }
                },
            },
            "components": {"schemas": {**components_schemas, "ErrorResponse": error_response_schema}},
        }

        return jsonify(spec)

    @app.get("/docs")
    def swagger_ui():
        html = f"""<!DOCTYPE html>
<html lang=\"en\">
  <head>
    <meta charset=\"UTF-8\" />
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
    <title>AI Visibility API Docs</title>
    <link rel=\"stylesheet\" href=\"https://unpkg.com/swagger-ui-dist@5/swagger-ui.css\" />
  </head>
  <body>
    <div id=\"swagger-ui\"></div>
    <script src=\"https://unpkg.com/swagger-ui-dist@5/swagger-ui-bundle.js\"></script>
    <script>
      window.ui = SwaggerUIBundle({{
        url: '{request.host_url.rstrip('/')}/openapi.json',
        dom_id: '#swagger-ui',
      }});
    </script>
  </body>
</html>"""
        return html, 200, {"Content-Type": "text/html"}

    @app.errorhandler(ApiError)
    def _handle_api_error(exc: ApiError):
        return error_response(
            message=exc.message,
            status_code=exc.status_code,
            code=exc.code,
            details=exc.details,
        )

    @app.errorhandler(404)
    def _handle_404(_):
        return error_response(message="Not found", status_code=404, code="not_found")

    @app.errorhandler(405)
    def _handle_405(_):
        return error_response(message="Method not allowed", status_code=405, code="method_not_allowed")

    @app.errorhandler(500)
    def _handle_500(_):
        return error_response(message="Internal server error", status_code=500, code="internal_server_error")

    return app
