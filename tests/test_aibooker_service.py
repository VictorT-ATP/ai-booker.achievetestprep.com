"""Regression tests for the gRPC GetStatus servicer.

Run with:  .venv/bin/python -m unittest discover -s tests -v
"""

import unittest
from concurrent import futures

import grpc

from service import aibooker_pb2, aibooker_pb2_grpc
from service.aibooker import AIBooker


class GetStatusTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = grpc.server(futures.ThreadPoolExecutor(max_workers=1))
        aibooker_pb2_grpc.add_AIBookerServicer_to_server(AIBooker(), cls.server)
        port = cls.server.add_insecure_port("localhost:0")
        cls.server.start()
        cls.channel = grpc.insecure_channel(f"localhost:{port}")
        cls.stub = aibooker_pb2_grpc.AIBookerStub(cls.channel)

    @classmethod
    def tearDownClass(cls):
        cls.channel.close()
        cls.server.stop(0)
        cls.server.wait_for_termination()

    def test_get_status_returns_agent_id_from_request(self):
        reply = self.stub.GetStatus(
            aibooker_pb2.StatusRequest(agent_id="agent-123")
        )

        self.assertEqual(reply.status, 1)
        self.assertEqual(reply.message, "Good status.  Agent received agent-123!")
