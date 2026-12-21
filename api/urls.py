from urllib.parse import urlparse

from flask import Blueprint, abort, current_app, jsonify, request
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from service.aibooker_pb2 import StatusReply

from .elevenlabs_connector import get_agents
from .svc_connector import get_status_details

# Initialize Limiter with application-wide default limits
limiter = Limiter(
    get_remote_address,  # Identifies clients by their IP address
    app=current_app,
    default_limits=["200 per day", "50 per hour"],  # Applied globally to all routes
    storage_uri="memory://",  # Default in-memory backend
)

api_bp = Blueprint("api", __name__, url_prefix="/api/v1")


def _prepare_ok_response(payload):
    return jsonify({"status": "ok", "content": payload})


def _prepare_failed_response(message):
    return jsonify({"status": "failed", "error": message})


@api_bp.before_request
def access_validation():
    ALLOWED_HOSTS = str.split(current_app.config["ALLOWED_HOSTS"], ",")
    if urlparse(request.base_url).hostname not in ALLOWED_HOSTS:
        abort(403, description="Forbidden: Invalid Client")


@api_bp.route("/status-details")
@api_bp.route("/status-details/<agent_id>")
def get_status_details_endpoint(agent_id=None):
    status_response: StatusReply = get_status_details(agent_id)
    return {"status": status_response.status, "message": status_response.message}


@api_bp.route("/status")
def get_status_endpoint():
    return {"what": "yes"}


@api_bp.route("/agents")
def get_agents_endpoint():
    try:
        return _prepare_ok_response(get_agents())
    except Exception as ex:  # noqa: BLE001
        return _prepare_failed_response(str(ex)), 502
