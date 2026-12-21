import os
from concurrent import futures

import grpc

from service import aibooker_pb2, aibooker_pb2_grpc

SOCKET_PATH = "/tmp/aibooker_service.sock"


class AIBooker(aibooker_pb2_grpc.AIBookerServicer):
    def GetStatus(self, request, context):
        return aibooker_pb2.StatusReply(
            status=1, message=f"Good status.  Agent received {request.agent_id}!"
        )


def serve():
    if os.path.exists(SOCKET_PATH):
        os.remove(SOCKET_PATH)
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=1))
    aibooker_pb2_grpc.add_AIBookerServicer_to_server(AIBooker(), server)
    server.add_insecure_port(f"unix://{SOCKET_PATH}")
    os.chmod(SOCKET_PATH, 0o600)

    server.start()
    server.wait_for_termination()


if __name__ == "__main__":
    serve()
