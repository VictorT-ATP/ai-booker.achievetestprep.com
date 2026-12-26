import os
import signal
from concurrent import futures

import grpc

from service import aibooker_pb2, aibooker_pb2_grpc, worker

SOCKET_PATH = "/tmp/aibooker_service.sock"


class AIBooker(aibooker_pb2_grpc.AIBookerServicer):
    def GetStatus(self, request, context):
        return aibooker_pb2.StatusReply(
            status=1, message=f"Good status.  Agent received {request.agent_id}!"
        )

    def StartDialer(self, request, context):
        status = worker.start(
            interval_minutes=request.interval_minutes or worker.DEFAULT_INTERVAL_MINUTES,
            window_start=request.window_start or None,
            window_end=request.window_end or None,
        )
        return _dialer_status_reply(status, ok=True)

    def StopDialer(self, request, context):
        status = worker.stop()  # non-blocking
        return _dialer_status_reply(status, ok=True)

    def GetDialerStatus(self, request, context):
        status = worker.status()
        return _dialer_status_reply(status, ok=True)


def _dialer_status_reply(status: dict, ok: bool) -> aibooker_pb2.DialerStatusReply:
    return aibooker_pb2.DialerStatusReply(
        ok=ok,
        running=bool(status.get("running")),
        stopping=bool(status.get("stopping")),
        message=str(status.get("message") or ""),
        started_at=str(status.get("started_at") or ""),
        last_run_at=str(status.get("last_run_at") or ""),
        last_success_at=str(status.get("last_success_at") or ""),
        last_error=str(status.get("last_error") or ""),
        runs=int(status.get("runs") or 0),
        next_run_at=str(status.get("next_run_at") or ""),
        interval_minutes=int(status.get("interval_minutes") or 0),
        window_start=str(status.get("window_start") or ""),
        window_end=str(status.get("window_end") or ""),
    )


def serve():
    if os.path.exists(SOCKET_PATH):
        os.remove(SOCKET_PATH)
    # More than 1 worker so status/control RPCs are not blocked behind other requests.
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    aibooker_pb2_grpc.add_AIBookerServicer_to_server(AIBooker(), server)
    server.add_insecure_port(f"unix://{SOCKET_PATH}")
    os.chmod(SOCKET_PATH, 0o600)

    def _shutdown(*_args):
        worker.stop()
        server.stop(grace=5)

    signal.signal(signal.SIGTERM, _shutdown)
    signal.signal(signal.SIGINT, _shutdown)

    server.start()
    try:
        server.wait_for_termination()
    finally:
        worker.stop()


if __name__ == "__main__":
    serve()
