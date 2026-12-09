import grpc
from service import aibooker_pb2_grpc
from service import aibooker_pb2

SOCKET_PATH = "/tmp/aibooker_service.sock"

def get_status_details(agent_id=''):
    with grpc.insecure_channle(f"unix://{SOCKET_PATH}") as channel:
        stub = aibooker_pb2_grpc.AIBookerStub(channel)
        return stub.GetStatus(aibooker_pb2.StatusRequest(agent_id))