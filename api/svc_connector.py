import grpc

from service import aibooker_pb2, aibooker_pb2_grpc

SOCKET_PATH = "/tmp/aibooker_service.sock"


def _channel():
    return grpc.insecure_channel(f"unix://{SOCKET_PATH}")


def get_status_details(agent_id=""):
    with _channel() as channel:
        stub = aibooker_pb2_grpc.AIBookerStub(channel)
        return stub.GetStatus(aibooker_pb2.StatusRequest(agent_id=agent_id))


def start_dialer(interval_minutes=0, window_start="", window_end=""):
    with _channel() as channel:
        stub = aibooker_pb2_grpc.AIBookerStub(channel)
        return stub.StartDialer(
            aibooker_pb2.DialerControlRequest(
                interval_minutes=interval_minutes,
                window_start=window_start or "",
                window_end=window_end or "",
            )
        )


def stop_dialer():
    with _channel() as channel:
        stub = aibooker_pb2_grpc.AIBookerStub(channel)
        return stub.StopDialer(aibooker_pb2.DialerControlRequest())


def get_dialer_status():
    with _channel() as channel:
        stub = aibooker_pb2_grpc.AIBookerStub(channel)
        return stub.GetDialerStatus(aibooker_pb2.DialerControlRequest())
