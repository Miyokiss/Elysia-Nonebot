import json
from io import BytesIO
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

import httpx
import nonebot
from PIL import Image

try:
    nonebot.get_driver()
except ValueError:
    nonebot.init(log_level="WARNING")

from src.providers.llm.Dify import Dify_API as dify


class DifyChatImageTests(IsolatedAsyncioTestCase):
    async def post_chat(self, handle_request, **kwargs):
        client = httpx.AsyncClient(transport=httpx.MockTransport(handle_request))
        with (
            patch.object(dify, "dify_base_url", "https://dify.test/v1/"),
            patch.object(dify, "dify_api_key", "test-key"),
            patch.object(dify.httpx, "AsyncClient", return_value=client),
        ):
            return await dify.DifyAPI.Post_chat_api(
                user_id="chat-user", memory_id="memory", session_id="session", **kwargs
            )

    async def test_chat_uploads_qq_images_and_sends_ids_in_order(self):
        image = BytesIO()
        Image.new("RGB", (2, 2)).save(image, format="PNG")
        upload_ids = ["first-image", "second-image"]
        requests = []

        def handle_request(request):
            requests.append(request.url.path)
            if request.method == "GET":
                self.assertEqual(request.url.host, "gchat.qpic.cn")
                self.assertNotIn("Authorization", request.headers)
                return httpx.Response(200, content=image.getvalue())
            self.assertEqual(request.headers["Authorization"], "Bearer test-key")
            if request.url.path == "/v1/files/upload":
                self.assertIn(b'name="user"\r\n\r\nchat-user', request.content)
                self.assertIn(b'filename="qq-image.png"', request.content)
                self.assertIn(image.getvalue(), request.content)
                return httpx.Response(201, json={"id": upload_ids.pop(0)})
            payload = json.loads(request.content)
            self.assertEqual(payload["user"], "chat-user")
            self.assertEqual(payload["conversation_id"], "session")
            self.assertEqual(payload["query"], "看图")
            self.assertEqual(payload["files"], [
                {"type": "image", "transfer_method": "local_file", "upload_file_id": upload_id}
                for upload_id in ("first-image", "second-image")
            ])
            return httpx.Response(200, text='data: {"event":"message","answer":"看到了"}\n\n')

        result = await self.post_chat(
            handle_request,
            content="看图",
            image_urls=("gchat.qpic.cn/first", "//gchat.qpic.cn/second"),
        )

        self.assertEqual(result, {"session_id": "session", "content": "看到了", "error": None})
        self.assertEqual(requests, [
            "/first", "/v1/files/upload", "/second", "/v1/files/upload", "/v1/chat-messages",
        ])

    async def test_invalid_image_does_not_send_a_chat_request(self):
        def handle_request(request):
            self.assertEqual(request.method, "GET")
            return httpx.Response(200, content=b"not an image")

        with self.assertRaises(dify.DifyChatImageError):
            await self.post_chat(handle_request, image_urls=("https://gchat.qpic.cn/image",))

    async def test_text_chat_omits_files_and_reports_failed_workflow(self):
        def handle_request(request):
            self.assertEqual(request.url.path, "/v1/chat-messages")
            self.assertNotIn("files", json.loads(request.content))
            return httpx.Response(
                200, text='data: {"event":"workflow_finished","data":{"status":"failed"}}\n\n'
            )

        result = await self.post_chat(handle_request, content="你好")

        self.assertEqual(result["error"], "workflow_failed")
