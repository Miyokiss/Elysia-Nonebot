import asyncio
import base64
import gzip
import json
import tempfile
import types
import unittest
from contextlib import asynccontextmanager
from io import BytesIO
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
import nonebot
from PIL import Image
from tortoise import Tortoise

try:
    nonebot.get_driver()
except ValueError:
    nonebot.init(log_level="WARNING")

from nonebot.adapters.qq import Message
from nonebot.adapters.qq.exception import ActionFailed, NetworkError
from nonebot.internal.driver import Response

from src.clover_image import image_generation as image_api
from src.clover_sqlite.models.image_generation import (
    DailyQuotaStatus,
    ImageGenerationUsage,
)
from src.plugins import image_generation as image_plugin


PNG_BYTES = b"\x89PNG\r\n\x1a\nimage-data"


def image_response(
    url: str = "https://api.test/v1/images/generations", *, content: bytes = PNG_BYTES
):
    return httpx.Response(
        200,
        json={"data": [{"b64_json": base64.b64encode(content).decode()}]},
        request=httpx.Request("POST", url),
    )


class FakePostClient:
    def __init__(self, responses=None):
        self.calls = []
        self.responses = list(responses or [image_response()])

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return None

    async def post(self, url, **kwargs):
        self.calls.append((url, kwargs))
        response = self.responses.pop(0)
        if isinstance(response, BaseException):
            raise response
        if response.request.url != httpx.URL(url):
            response.request = httpx.Request("POST", url)
        return response

    @asynccontextmanager
    async def stream(self, method, url, **kwargs):
        if method != "POST":
            raise AssertionError(f"unexpected method: {method}")
        yield await self.post(url, **kwargs)


class RoundRobinTests(unittest.TestCase):
    def test_models_rotate_without_advancing_for_fallback_candidates(self):
        balancer = image_api.RoundRobinModelBalancer(("model-a", "model-b"))

        self.assertEqual(balancer.next_order(), ("model-a", "model-b"))
        self.assertEqual(balancer.next_order(), ("model-b", "model-a"))
        self.assertEqual(balancer.next_order(), ("model-a", "model-b"))


class ImageRequestTests(unittest.TestCase):
    def setUp(self):
        self.reference = image_api.reference_image_from_bytes(PNG_BYTES)

    def make_client(self, models=("gpt-image-2", "doubao-seedream-test")):
        return image_api.ImageGenerationClient(
            base_url="https://api.test",
            api_key="test-key",
            models=models,
            size="1024x1024",
            seedream_size="2K",
            timeout_seconds=30,
        )

    def test_natural_generation_uses_json_generations_for_both_models(self):
        async def scenario():
            service = self.make_client()
            for model in service.balancer.models:
                fake = FakePostClient()
                await service._request_model(
                    fake,
                    provider=service.providers_by_model[model],
                    prompt="a landscape",
                    reference=None,
                )
                url, kwargs = fake.calls[0]
                self.assertTrue(url.endswith("/v1/images/generations"))
                self.assertEqual(kwargs["json"]["model"], model)
                expected_size = "2K" if model.startswith("doubao-seedream") else "1024x1024"
                self.assertEqual(kwargs["json"]["size"], expected_size)
                self.assertNotIn("image", kwargs["json"])
                self.assertNotIn("files", kwargs)

        asyncio.run(scenario())

    def test_gpt_reference_uses_multipart_edits(self):
        async def scenario():
            service = self.make_client()
            fake = FakePostClient()
            await service._request_model(
                fake,
                provider=service.providers_by_model["gpt-image-2"],
                prompt="change the lighting",
                reference=self.reference,
            )
            url, kwargs = fake.calls[0]
            self.assertTrue(url.endswith("/v1/images/edits"))
            self.assertEqual(kwargs["data"]["model"], "gpt-image-2")
            self.assertEqual(kwargs["files"]["image"][1], PNG_BYTES)
            self.assertNotIn("json", kwargs)

        asyncio.run(scenario())

    def test_gpt_multiple_references_use_ordered_multipart_parts(self):
        async def scenario():
            service = self.make_client()
            fake = FakePostClient()
            first = image_api.reference_image_from_bytes(PNG_BYTES + b"-first")
            second = image_api.reference_image_from_bytes(PNG_BYTES + b"-second")
            await service._request_model(
                fake,
                provider=service.providers_by_model["gpt-image-2"],
                prompt="use the first character with the second pose",
                reference=(first, second),
            )
            return fake.calls[0], first, second

        (url, kwargs), first, second = asyncio.run(scenario())

        self.assertTrue(url.endswith("/v1/images/edits"))
        self.assertEqual(
            [field_name for field_name, _ in kwargs["files"]],
            ["image[]", "image[]"],
        )
        self.assertEqual(
            [part[1] for _, part in kwargs["files"]],
            [first.content, second.content],
        )
        self.assertEqual(
            [part[0] for _, part in kwargs["files"]],
            ["reference-1.png", "reference-2.png"],
        )

    def test_seedream_reference_uses_generation_image_data_url(self):
        async def scenario():
            service = self.make_client()
            fake = FakePostClient()
            await service._request_model(
                fake,
                provider=service.providers_by_model["doubao-seedream-test"],
                prompt="change the lighting",
                reference=self.reference,
            )
            url, kwargs = fake.calls[0]
            self.assertTrue(url.endswith("/v1/images/generations"))
            self.assertTrue(kwargs["json"]["image"].startswith("data:image/png;base64,"))
            self.assertNotIn("files", kwargs)

        asyncio.run(scenario())

    def test_seedream_multiple_references_use_ordered_image_array(self):
        async def scenario():
            service = self.make_client()
            fake = FakePostClient()
            first = image_api.reference_image_from_bytes(PNG_BYTES + b"-first")
            second = image_api.reference_image_from_bytes(PNG_BYTES + b"-second")
            await service._request_model(
                fake,
                provider=service.providers_by_model["doubao-seedream-test"],
                prompt="use the first character with the second pose",
                reference=(first, second),
            )
            return fake.calls[0][1]["json"]["image"], first, second

        encoded_images, first, second = asyncio.run(scenario())

        self.assertIsInstance(encoded_images, list)
        self.assertEqual(
            [
                base64.b64decode(value.split(",", maxsplit=1)[1])
                for value in encoded_images
            ],
            [first.content, second.content],
        )

    def test_reference_count_limit_is_checked_before_http_request(self):
        async def scenario():
            service = self.make_client()
            references = (self.reference,) * (
                image_api.MAX_REFERENCE_IMAGE_COUNT + 1
            )
            with patch.object(image_api.httpx, "AsyncClient") as constructor:
                with self.assertRaisesRegex(
                    image_api.UnsupportedReferenceImageError,
                    "单次最多支持",
                ):
                    await service.generate("prompt", reference=references)
            return constructor

        constructor = asyncio.run(scenario())

        constructor.assert_not_called()

    def test_reference_total_size_limit_is_checked_before_http_request(self):
        async def scenario():
            service = self.make_client()
            first = image_api.reference_image_from_bytes(PNG_BYTES + b"-first")
            second = image_api.reference_image_from_bytes(PNG_BYTES + b"-second")
            total_limit = len(first.content) + len(second.content) - 1
            with (
                patch.object(
                    image_api,
                    "MAX_TOTAL_REFERENCE_IMAGE_BYTES",
                    total_limit,
                ),
                patch.object(image_api.httpx, "AsyncClient") as constructor,
            ):
                with self.assertRaisesRegex(
                    image_api.UnsupportedReferenceImageError,
                    "总大小不能超过",
                ):
                    await service.generate(
                        "prompt",
                        reference=(first, second),
                    )
            return constructor

        constructor = asyncio.run(scenario())

        constructor.assert_not_called()

    def test_independent_provider_urls_and_keys_do_not_mix(self):
        async def scenario():
            providers = (
                image_api.ImageGenerationProvider(
                    model="gpt-image-2",
                    kind=image_api.ImageGenerationProviderKind.GPT,
                    base_url="https://gpt.test",
                    api_key="gpt-provider-key",
                ),
                image_api.ImageGenerationProvider(
                    model="doubao-seedream-test",
                    kind=image_api.ImageGenerationProviderKind.SEEDREAM,
                    base_url="https://seedream.test",
                    api_key="seedream-provider-key",
                ),
            )
            service = image_api.ImageGenerationClient(providers=providers)
            calls = []
            for provider in providers:
                fake = FakePostClient()
                await service._request_model(
                    fake,
                    provider=provider,
                    prompt="prompt",
                    reference=None,
                )
                calls.append(fake.calls[0])
            return calls

        calls = asyncio.run(scenario())

        self.assertTrue(calls[0][0].startswith("https://gpt.test/"))
        self.assertEqual(
            calls[0][1]["headers"]["Authorization"],
            "Bearer gpt-provider-key",
        )
        self.assertTrue(calls[1][0].startswith("https://seedream.test/"))
        self.assertEqual(
            calls[1][1]["headers"]["Authorization"],
            "Bearer seedream-provider-key",
        )
        self.assertNotIn("seedream-provider-key", repr(calls[0][1]))
        self.assertNotIn("gpt-provider-key", repr(calls[1][1]))

    def test_retryable_status_falls_back_to_second_model(self):
        async def scenario():
            first = httpx.Response(
                503,
                json={"error": {"code": "no_available_channel"}},
                request=httpx.Request("POST", "https://api.test/first"),
            )
            fake = FakePostClient([first, image_response()])
            service = self.make_client(("model-a", "model-b"))
            with patch.object(image_api.httpx, "AsyncClient", return_value=fake):
                result = await service.generate("prompt")
            return result, fake

        result, fake = asyncio.run(scenario())

        self.assertEqual(result.model, "model-b")
        self.assertEqual(
            [call[1]["json"]["model"] for call in fake.calls],
            ["model-a", "model-b"],
        )

    def test_provider_auth_failure_falls_back_to_second_model(self):
        async def scenario():
            first = httpx.Response(
                403,
                json={"error": {"code": "permission_denied"}},
                request=httpx.Request("POST", "https://api.test/first"),
            )
            fake = FakePostClient([first, image_response()])
            service = self.make_client(("model-a", "model-b"))
            with patch.object(image_api.httpx, "AsyncClient", return_value=fake):
                result = await service.generate("prompt")
            return result, fake

        result, fake = asyncio.run(scenario())

        self.assertEqual(result.model, "model-b")
        self.assertEqual(len(fake.calls), 2)

    def test_all_provider_auth_failures_are_configuration_error(self):
        async def scenario():
            responses = [
                httpx.Response(
                    401,
                    json={"error": {"code": "invalid_api_key"}},
                    request=httpx.Request("POST", "https://api.test/first"),
                ),
                httpx.Response(
                    403,
                    json={"error": {"code": "permission_denied"}},
                    request=httpx.Request("POST", "https://api.test/second"),
                ),
            ]
            fake = FakePostClient(responses)
            service = self.make_client(("model-a", "model-b"))
            with patch.object(image_api.httpx, "AsyncClient", return_value=fake):
                await service.generate("prompt")

        with self.assertRaises(image_api.ImageGenerationConfigurationError):
            asyncio.run(scenario())

    def test_non_retryable_status_does_not_call_second_model(self):
        async def scenario():
            response = httpx.Response(
                400,
                json={"error": {"code": "content_policy_violation"}},
                request=httpx.Request("POST", "https://api.test/first"),
            )
            fake = FakePostClient([response])
            service = self.make_client(("model-a", "model-b"))
            with patch.object(image_api.httpx, "AsyncClient", return_value=fake):
                with self.assertRaises(image_api.ImageGenerationHTTPError):
                    await service.generate("prompt")
            return fake

        fake = asyncio.run(scenario())
        self.assertEqual(len(fake.calls), 1)

    def test_ambiguous_server_error_does_not_call_second_model(self):
        async def scenario():
            response = httpx.Response(
                503,
                json={"error": {"code": "upstream_error"}},
                request=httpx.Request("POST", "https://api.test/first"),
            )
            fake = FakePostClient([response])
            service = self.make_client(("model-a", "model-b"))
            with patch.object(image_api.httpx, "AsyncClient", return_value=fake):
                with self.assertRaises(image_api.ImageGenerationHTTPError):
                    await service.generate("prompt")
            return fake

        fake = asyncio.run(scenario())
        self.assertEqual(len(fake.calls), 1)

    def test_connect_failure_falls_back_but_read_timeout_does_not(self):
        async def connect_scenario():
            request = httpx.Request("POST", "https://api.test/first")
            fake = FakePostClient(
                [httpx.ConnectError("connect failed", request=request), image_response()]
            )
            service = self.make_client(("model-a", "model-b"))
            with patch.object(image_api.httpx, "AsyncClient", return_value=fake):
                result = await service.generate("prompt")
            return result, fake

        async def read_scenario():
            request = httpx.Request("POST", "https://api.test/first")
            fake = FakePostClient([httpx.ReadTimeout("read failed", request=request)])
            service = self.make_client(("model-a", "model-b"))
            with patch.object(image_api.httpx, "AsyncClient", return_value=fake):
                with self.assertRaisesRegex(
                    image_api.ImageGenerationError,
                    "结果未知",
                ):
                    await service.generate("prompt")
            return fake

        connect_result, connect_fake = asyncio.run(connect_scenario())
        read_fake = asyncio.run(read_scenario())

        self.assertEqual(connect_result.model, "model-b")
        self.assertEqual(len(connect_fake.calls), 2)
        self.assertEqual(len(read_fake.calls), 1)

    def test_total_generation_deadline_stops_a_slow_response(self):
        class SlowPostClient(FakePostClient):
            @asynccontextmanager
            async def stream(self, method, url, **kwargs):
                await asyncio.sleep(0.05)
                yield image_response(url)

        async def scenario():
            service = image_api.ImageGenerationClient(
                base_url="https://api.test",
                api_key="test-key",
                models=("model-a", "model-b"),
                size="1024x1024",
                seedream_size="2K",
                timeout_seconds=0.01,
            )
            with patch.object(
                image_api.httpx,
                "AsyncClient",
                return_value=SlowPostClient(),
            ):
                await service.generate("prompt")

        with self.assertRaisesRegex(
            image_api.ImageGenerationError,
            "结果未知",
        ):
            asyncio.run(scenario())

    def test_external_result_url_does_not_receive_api_authorization(self):
        async def scenario():
            service = self.make_client()
            with patch.object(
                image_api,
                "_download_image",
                new_callable=AsyncMock,
                return_value=(PNG_BYTES, "image/png"),
            ) as download:
                await service._download_generated_image("https://cdn.test/image.png")
            return download

        download = asyncio.run(scenario())
        self.assertIsNone(download.await_args.kwargs["headers"])

    def test_same_origin_result_uses_the_successful_provider_key(self):
        async def scenario():
            providers = (
                image_api.ImageGenerationProvider(
                    model="gpt-image-2",
                    kind=image_api.ImageGenerationProviderKind.GPT,
                    base_url="https://shared.test",
                    api_key="gpt-provider-key",
                ),
                image_api.ImageGenerationProvider(
                    model="doubao-seedream-test",
                    kind=image_api.ImageGenerationProviderKind.SEEDREAM,
                    base_url="https://shared.test",
                    api_key="seedream-provider-key",
                ),
            )
            service = image_api.ImageGenerationClient(providers=providers)
            with patch.object(
                image_api,
                "_download_image",
                new_callable=AsyncMock,
                return_value=(PNG_BYTES, "image/png"),
            ) as download:
                await service._download_generated_image(
                    "https://shared.test/image.png",
                    provider=providers[1],
                )
            return download

        download = asyncio.run(scenario())

        self.assertEqual(
            download.await_args.kwargs["headers"]["Authorization"],
            "Bearer seedream-provider-key",
        )


class GifGenerationTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.model = "Gateway/gpt-image-2.6"
        self.service = image_api.ImageGenerationClient(
            base_url="https://api.test",
            api_key="test-key",
            models=("doubao-seedream-test", "gpt-image-2", self.model),
        )
        with (
            BytesIO() as output,
            Image.new("RGB", (16, 16), "red") as first_frame,
            Image.new("RGB", (16, 16), "blue") as second_frame,
        ):
            first_frame.save(
                output,
                "GIF",
                save_all=True,
                append_images=[second_frame],
                duration=200,
                loop=0,
            )
            self.gif = output.getvalue()

    async def test_handler_routes_gif_to_gpt_and_sends_original_animation(self):
        fake = FakePostClient([image_response(content=self.gif)])
        matcher = types.SimpleNamespace(send=AsyncMock(), finish=AsyncMock())
        event = types.SimpleNamespace(get_user_id=lambda: "gif-user")

        prompt = "做一张小猫挥手的GIF动图"
        with (
            patch.object(image_plugin, "generate_image", matcher),
            patch.object(image_plugin, "image_generation_client", self.service),
            patch.object(image_api.httpx, "AsyncClient", return_value=fake),
            patch.object(image_plugin, "reserve_user_request", return_value=0),
            patch.object(
                image_plugin, "reserve_daily_generation_usage",
                AsyncMock(return_value=DailyQuotaStatus.ALLOWED),
            ),
            patch.object(
                image_plugin, "_remaining_daily_quota_text",
                AsyncMock(return_value="8 次"),
            ),
        ):
            await image_plugin.handle_generate_image(event, Message(f"512x512 {prompt}"))

        self.assertEqual(len(fake.calls), 1)
        url, kwargs = fake.calls[0]
        self.assertEqual(url, "https://api.test/v1/images/generations")
        self.assertEqual(
            kwargs["json"],
            {
                "model": self.model,
                "prompt": prompt,
                "size": "512x512",
                "output_format": "gif",
            },
        )
        attachment = matcher.send.await_args.args[0]
        self.assertEqual(attachment.type, "file_image")
        self.assertEqual(attachment.data["file_name"], "generated.gif")
        self.assertEqual(attachment.data["content"], self.gif)
        self.assertEqual(self.service.balancer.next_order()[0], "doubao-seedream-test")

    async def test_reference_gif_uses_multipart_edit_with_auto_size(self):
        response = httpx.Response(
            200, headers={"content-type": "image/gif"}, content=self.gif,
            request=httpx.Request("POST", "https://api.test/v1/images/edits"),
        )
        fake = FakePostClient([response])
        reference = image_api.reference_image_from_bytes(PNG_BYTES)
        with patch.object(image_api.httpx, "AsyncClient", return_value=fake):
            result = await self.service.generate(
                "做成GIF动图", reference=reference, animated_gif=True
            )

        url, kwargs = fake.calls[0]
        self.assertTrue(url.endswith("/v1/images/edits"))
        self.assertEqual(kwargs["data"]["model"], self.model)
        self.assertEqual(kwargs["data"]["output_format"], "gif")
        self.assertEqual(kwargs["data"]["size"], "auto")
        self.assertEqual(kwargs["files"]["image"][1], PNG_BYTES)
        self.assertEqual(result.content, self.gif)

    async def test_gif_rejects_static_result_without_fallback(self):
        fake = FakePostClient()
        with patch.object(image_api.httpx, "AsyncClient", return_value=fake):
            with self.assertRaisesRegex(image_api.ImageGenerationError, "未返回 GIF"):
                await self.service.generate("小猫挥手", animated_gif=True)
        self.assertEqual(len(fake.calls), 1)

    async def test_gif_requires_2_6_and_valid_dimensions_before_api_call(self):
        service = image_api.ImageGenerationClient(
            base_url="https://api.test", api_key="test-key", models=("gpt-image-2",),
        )
        with patch.object(image_api.httpx, "AsyncClient") as client:
            with self.assertRaisesRegex(
                image_api.ImageGenerationConfigurationError, "GPT Image 2.6"
            ):
                await service.generate("小猫挥手", animated_gif=True)
            with self.assertRaisesRegex(image_api.InvalidImageSizeError, "16px"):
                await self.service.generate(
                    "小猫挥手",
                    dimensions=image_api.ImageDimensions(500, 512),
                    animated_gif=True,
                )
        client.assert_not_called()


class ImageResponseTests(unittest.TestCase):
    def test_base64_response_is_decoded(self):
        payload = image_api._extract_generation_payload(image_response())

        self.assertEqual(payload.content, PNG_BYTES)
        self.assertEqual(payload.media_type, "image/png")

    def test_result_url_is_preserved_for_bounded_download(self):
        response = httpx.Response(
            200,
            json={"data": [{"url": "https://cdn.test/image.png"}]},
            request=httpx.Request("POST", "https://api.test/v1/images/generations"),
        )

        payload = image_api._extract_generation_payload(response)

        self.assertEqual(payload.url, "https://cdn.test/image.png")
        self.assertIsNone(payload.content)

    def test_invalid_base64_is_rejected_without_echoing_body(self):
        response = httpx.Response(
            200,
            json={"data": [{"b64_json": "private-invalid-value"}]},
            request=httpx.Request("POST", "https://api.test/v1/images/generations"),
        )

        with self.assertRaises(image_api.ImageGenerationError) as raised:
            image_api._extract_generation_payload(response)

        self.assertNotIn("private-invalid-value", str(raised.exception))

    def test_gzip_response_is_decoded_once_and_parsed(self):
        payload = json.dumps(
            {
                "data": [
                    {"b64_json": base64.b64encode(PNG_BYTES).decode("ascii")}
                ]
            }
        ).encode()

        async def scenario():
            response = httpx.Response(
                200,
                headers={"Content-Encoding": "gzip"},
                content=gzip.compress(payload),
                request=httpx.Request("POST", "https://api.test/image"),
            )
            fake = FakePostClient([response])
            return await image_api._bounded_post(
                fake,
                "https://api.test/image",
                json={},
            )

        response = asyncio.run(scenario())
        generation = image_api._extract_generation_payload(response)

        self.assertNotIn("Content-Encoding", response.headers)
        self.assertEqual(generation.content, PNG_BYTES)

    def test_streamed_response_is_stopped_at_size_limit(self):
        async def scenario():
            response = httpx.Response(
                200,
                content=b"123456789",
                request=httpx.Request("POST", "https://api.test/image"),
            )
            fake = FakePostClient([response])
            with patch.object(image_api, "MAX_RESPONSE_BYTES", 8):
                with self.assertRaisesRegex(
                    image_api.ImageGenerationError,
                    "超过大小限制",
                ):
                    await image_api._bounded_post(fake, "https://api.test/image")

        asyncio.run(scenario())

    def test_unsupported_reference_format_is_rejected_explicitly(self):
        with self.assertRaisesRegex(
            image_api.UnsupportedReferenceImageError,
            "PNG、JPEG 或 WebP",
        ):
            image_api.reference_image_from_bytes(b"GIF89aimage-data")


class PluginParsingTests(unittest.TestCase):
    def attachment(self, content_type="image/png", url="https://qq.test/image"):
        return types.SimpleNamespace(content_type=content_type, url=url)

    def test_plain_prompt_selects_natural_mode(self):
        request = image_plugin.parse_generation_request("樱花树下的少女")

        self.assertEqual(request.mode, image_plugin.ImageGenerationMode.NATURAL)
        self.assertEqual(request.prompt, "樱花树下的少女")

    def test_gif_keyword_stays_in_prompt(self):
        for command, prompt, animated_gif in (
            ("512x512 做成小猫挥手的 gif", "做成小猫挥手的 gif", True),
            ("512x512 做成小猫挥手的 GIF", "做成小猫挥手的 GIF", True),
            ("做成GIF动图，小猫挥手", "做成GIF动图，小猫挥手", True),
            ("画一个 gift box", "画一个 gift box", False),
        ):
            with self.subTest(command=command):
                request = image_plugin.parse_generation_request(command)
                self.assertEqual(request.prompt, prompt)
                self.assertEqual(request.animated_gif, animated_gif)
        selfie = image_plugin.parse_generation_request("自拍 GIF")
        self.assertTrue(selfie.animated_gif)
        self.assertEqual(selfie.mode, image_plugin.ImageGenerationMode.SELFIE)
        self.assertEqual(selfie.prompt, "GIF")

    def test_attached_image_implicitly_selects_reference_mode(self):
        request = image_plugin.parse_generation_request(
            "改成夜景",
            has_reference_image=True,
        )

        self.assertEqual(request.mode, image_plugin.ImageGenerationMode.REFERENCE)

    def test_selfie_mode_takes_precedence_over_attached_image(self):
        request = image_plugin.parse_generation_request(
            "自拍：在海边",
            has_reference_image=True,
        )

        self.assertEqual(request.mode, image_plugin.ImageGenerationMode.SELFIE)
        self.assertEqual(request.prompt, "在海边")

    def test_current_image_has_priority_over_quoted_image(self):
        event = types.SimpleNamespace(
            attachments=[self.attachment(url="https://qq.test/current")],
            reply=types.SimpleNamespace(
                attachments=[self.attachment(url="https://qq.test/reply")]
            ),
            msg_elements=None,
        )

        self.assertEqual(
            image_plugin.find_reference_image_url(event),
            "https://qq.test/current",
        )

    def test_current_multiple_images_keep_order_and_hide_quoted_images(self):
        event = types.SimpleNamespace(
            attachments=[
                self.attachment("audio/mpeg", "https://qq.test/audio"),
                self.attachment(url="https://qq.test/character"),
                self.attachment(url="https://qq.test/pose"),
            ],
            reply=types.SimpleNamespace(
                attachments=[self.attachment(url="https://qq.test/reply")]
            ),
            msg_elements=None,
        )

        self.assertEqual(
            image_plugin.find_reference_image_urls(event),
            (
                "https://qq.test/character",
                "https://qq.test/pose",
            ),
        )

    def test_quoted_multiple_images_keep_order_without_duplicates(self):
        reply = types.SimpleNamespace(
            attachments=[
                self.attachment(url="https://qq.test/character"),
                self.attachment(url="https://qq.test/character"),
                self.attachment(url="https://qq.test/pose"),
            ]
        )
        event = types.SimpleNamespace(
            attachments=[self.attachment("audio/mpeg", "https://qq.test/audio")],
            reply=reply,
            msg_elements=[reply],
        )

        self.assertEqual(
            image_plugin.find_reference_image_urls(event),
            (
                "https://qq.test/character",
                "https://qq.test/pose",
            ),
        )

    def test_msg_elements_multiple_images_keep_order_without_reply_alias(self):
        event = types.SimpleNamespace(
            attachments=None,
            reply=None,
            msg_elements=[
                types.SimpleNamespace(
                    attachments=[
                        self.attachment(url="https://qq.test/character"),
                        self.attachment(url="https://qq.test/pose"),
                    ]
                )
            ],
        )

        self.assertEqual(
            image_plugin.find_reference_image_urls(event),
            (
                "https://qq.test/character",
                "https://qq.test/pose",
            ),
        )

    def test_forwarded_images_have_priority_over_msg_elements(self):
        event = types.SimpleNamespace(
            attachments=None,
            reply=None,
            _elysia_forwarded_image_urls=(
                "https://qq.test/forwarded-character",
                "https://qq.test/forwarded-pose",
            ),
            msg_elements=[
                types.SimpleNamespace(
                    attachments=[
                        self.attachment(url="https://qq.test/msg-element")
                    ]
                )
            ],
        )

        self.assertEqual(
            image_plugin.find_reference_image_urls(event),
            (
                "https://qq.test/forwarded-character",
                "https://qq.test/forwarded-pose",
            ),
        )

    def test_raw_referenced_context_keeps_all_nested_images(self):
        event = types.SimpleNamespace(
            attachments=None,
            reply=types.SimpleNamespace(
                attachments=[self.attachment(url="https://qq.test/preview")]
            ),
            _elysia_referenced_image_urls=(
                "https://qq.test/character",
                "https://qq.test/pose",
            ),
            msg_elements=None,
        )

        self.assertEqual(
            image_plugin.find_reference_image_urls(event),
            (
                "https://qq.test/character",
                "https://qq.test/pose",
            ),
        )

    def test_current_images_hide_forwarded_images(self):
        event = types.SimpleNamespace(
            attachments=[self.attachment(url="https://qq.test/current")],
            reply=None,
            _elysia_forwarded_image_urls=("https://qq.test/forwarded",),
            msg_elements=None,
        )

        self.assertEqual(
            image_plugin.find_reference_image_urls(event),
            ("https://qq.test/current",),
        )

    def test_non_action_multi_image_prompt_uses_neutral_roles(self):
        prompt = image_plugin._prompt_with_ordered_reference_roles(
            "融合两张图的色彩和氛围",
            2,
        )

        self.assertIsNotNone(prompt)
        self.assertIn("以参考图 1 为主要参考", prompt)
        self.assertIn("其余图片按顺序作为补充参考", prompt)
        self.assertNotIn("参考图 2 作为动作", prompt)

    def test_multi_image_prompt_over_limit_is_rejected_explicitly(self):
        prompt = image_plugin._prompt_with_ordered_reference_roles(
            "动作" + "画" * image_api.MAX_PROMPT_LENGTH,
            2,
        )

        self.assertIsNone(prompt)

    def test_quoted_image_is_found_and_non_images_are_ignored(self):
        event = types.SimpleNamespace(
            attachments=[self.attachment("audio/mpeg", "https://qq.test/audio")],
            reply=types.SimpleNamespace(
                attachments=[self.attachment(url="https://qq.test/reply")]
            ),
            msg_elements=None,
        )

        self.assertEqual(
            image_plugin.find_reference_image_url(event),
            "https://qq.test/reply",
        )

    def test_guild_attachment_without_content_type_is_accepted(self):
        event = types.SimpleNamespace(
            attachments=[types.SimpleNamespace(url="https://qq.test/guild-image")],
            reply=None,
            msg_elements=None,
        )

        self.assertEqual(
            image_plugin.find_reference_image_url(event),
            "https://qq.test/guild-image",
        )


class UsageLimitTests(unittest.TestCase):
    def test_capacity_rejects_excess_work_and_recovers_after_release(self):
        capacity = image_plugin.GenerationCapacity(1)

        self.assertTrue(capacity.try_acquire())
        self.assertFalse(capacity.try_acquire())
        capacity.release()
        self.assertTrue(capacity.try_acquire())

    def test_user_cooldown_returns_remaining_seconds(self):
        with (
            patch.object(image_plugin, "image_generation_user_cooldown", 60.0),
            patch.object(image_plugin, "_last_user_requests", {}),
        ):
            self.assertEqual(image_plugin.reserve_user_request("user", now=100.0), 0)
            self.assertEqual(image_plugin.reserve_user_request("user", now=101.0), 59)
            self.assertEqual(image_plugin.reserve_user_request("user", now=160.0), 0)

    def test_daily_usage_limits_are_persisted_in_database(self):
        async def scenario():
            with tempfile.TemporaryDirectory() as directory:
                database = Path(directory) / "quota.db"
                database_url = f"sqlite://{database.as_posix()}"
                await Tortoise.init(
                    config={
                        "connections": {
                            "default": database_url,
                            "second": database_url,
                        },
                        "apps": {
                            "models": {
                                "models": [
                                    "src.clover_sqlite.models.image_generation"
                                ],
                                "default_connection": "default",
                            }
                        },
                    }
                )
                await Tortoise.generate_schemas()
                try:
                    sequential = [
                        await ImageGenerationUsage.reserve_daily_usage(
                            "user-a", user_limit=2
                        ),
                        await ImageGenerationUsage.reserve_daily_usage(
                            "user-a", user_limit=2
                        ),
                        await ImageGenerationUsage.reserve_daily_usage(
                            "user-a", user_limit=2
                        ),
                        await ImageGenerationUsage.reserve_daily_usage(
                            "user-b", user_limit=2
                        ),
                    ]

                    await ImageGenerationUsage.all().delete()
                    concurrent = await asyncio.gather(
                        ImageGenerationUsage.reserve_daily_usage(
                            "concurrent-user", user_limit=1
                        ),
                        ImageGenerationUsage.reserve_daily_usage(
                            "concurrent-user",
                            user_limit=1,
                            connection_name="second",
                        ),
                    )

                    await ImageGenerationUsage.all().delete()
                    namespace_isolation = [
                        await ImageGenerationUsage.reserve_daily_usage(
                            "shared-user", user_limit=1
                        ),
                        await ImageGenerationUsage.reserve_daily_usage(
                            "shared-user",
                            user_limit=1,
                            namespace="prompt_assistant",
                        ),
                        await ImageGenerationUsage.reserve_daily_usage(
                            "shared-user", user_limit=1
                        ),
                        await ImageGenerationUsage.reserve_daily_usage(
                            "shared-user",
                            user_limit=1,
                            namespace="prompt_assistant",
                        ),
                    ]

                    await ImageGenerationUsage.all().delete()
                    unlimited = [
                        await ImageGenerationUsage.reserve_daily_usage(
                            "unlimited-user", user_limit=0
                        ),
                        await ImageGenerationUsage.reserve_daily_usage(
                            "unlimited-user",
                            user_limit=0,
                            namespace="prompt_assistant",
                        ),
                    ]
                    unlimited_row_count = await ImageGenerationUsage.all().count()
                    return (
                        sequential,
                        concurrent,
                        namespace_isolation,
                        unlimited,
                        unlimited_row_count,
                    )
                finally:
                    await Tortoise.close_connections()

        (
            sequential,
            concurrent,
            namespace_isolation,
            unlimited,
            unlimited_row_count,
        ) = asyncio.run(scenario())
        self.assertEqual(
            sequential,
            [
                DailyQuotaStatus.ALLOWED,
                DailyQuotaStatus.ALLOWED,
                DailyQuotaStatus.USER_LIMIT_REACHED,
                DailyQuotaStatus.ALLOWED,
            ],
        )
        self.assertCountEqual(
            concurrent,
            [DailyQuotaStatus.ALLOWED, DailyQuotaStatus.USER_LIMIT_REACHED],
        )
        self.assertEqual(
            namespace_isolation,
            [
                DailyQuotaStatus.ALLOWED,
                DailyQuotaStatus.ALLOWED,
                DailyQuotaStatus.USER_LIMIT_REACHED,
                DailyQuotaStatus.USER_LIMIT_REACHED,
            ],
        )
        self.assertEqual(
            unlimited,
            [DailyQuotaStatus.ALLOWED, DailyQuotaStatus.ALLOWED],
        )
        self.assertEqual(unlimited_row_count, 0)


class PluginHandlerTests(unittest.TestCase):
    def test_multiple_images_keep_order_and_add_reference_roles(self):
        async def scenario():
            first = image_api.reference_image_from_bytes(PNG_BYTES + b"-character")
            second = image_api.reference_image_from_bytes(PNG_BYTES + b"-pose")
            result = image_api.GeneratedImage(
                content=PNG_BYTES,
                media_type="image/png",
                filename="generated.png",
                model="gpt-image-2",
            )
            matcher = types.SimpleNamespace(
                send=AsyncMock(),
                finish=AsyncMock(),
            )
            event = types.SimpleNamespace(
                attachments=[
                    types.SimpleNamespace(
                        content_type="image/png",
                        url="https://qq.test/character",
                    ),
                    types.SimpleNamespace(
                        content_type="image/png",
                        url="https://qq.test/pose",
                    ),
                ],
                reply=types.SimpleNamespace(
                    attachments=[
                        types.SimpleNamespace(
                            content_type="image/png",
                            url="https://qq.test/ignored-reply",
                        )
                    ]
                ),
                msg_elements=None,
                get_user_id=lambda: "multi-image-user",
            )
            with (
                patch.object(image_plugin, "generate_image", matcher),
                patch.object(
                    image_plugin,
                    "_generation_capacity",
                    image_plugin.GenerationCapacity(1),
                ),
                patch.object(image_plugin, "reserve_user_request", return_value=0),
                patch.object(
                    image_plugin,
                    "download_reference_image",
                    new_callable=AsyncMock,
                    side_effect=[first, second],
                ) as download,
                patch.object(
                    image_plugin,
                    "reserve_daily_generation_usage",
                    new_callable=AsyncMock,
                    return_value=DailyQuotaStatus.ALLOWED,
                ),
                patch.object(
                    image_plugin.image_generation_client,
                    "generate",
                    new_callable=AsyncMock,
                    return_value=result,
                ) as generate,
                patch.object(
                    image_plugin,
                    "_send_progress_safely",
                    new_callable=AsyncMock,
                ),
                patch.object(
                    image_plugin,
                    "_remaining_daily_quota_text",
                    new_callable=AsyncMock,
                    return_value="8 次",
                ),
                patch.object(
                    image_plugin,
                    "_host_generated_image",
                    new_callable=AsyncMock,
                    return_value=image_plugin.HostedGeneratedImage(
                        "image-generation/test.png",
                        "https://img.test/generated.png?signature=test",
                        image_api.ImageDimensions(1024, 1024),
                    ),
                ),
                patch.object(image_plugin, "_schedule_hosted_image_cleanup"),
            ):
                await image_plugin.handle_generate_image(
                    event,
                    Message("让这个图做出这个图的动作"),
                )
            return first, second, download, generate, matcher

        first, second, download, generate, matcher = asyncio.run(scenario())

        self.assertEqual(
            [item.args[0] for item in download.await_args_list],
            ["https://qq.test/character", "https://qq.test/pose"],
        )
        prompt = generate.await_args.args[0]
        subject_role = "参考图 1 作为主体、角色身份和外观参考"
        action_role = "参考图 2 作为动作、姿势和构图参考"
        self.assertIn(subject_role, prompt)
        self.assertIn(action_role, prompt)
        self.assertLess(prompt.index(subject_role), prompt.index(action_role))
        self.assertIn("让这个图做出这个图的动作", prompt)
        self.assertEqual(
            generate.await_args.kwargs["reference"],
            (first, second),
        )
        matcher.finish.assert_awaited_once()

    def test_single_reference_keeps_original_prompt_and_object_shape(self):
        async def scenario():
            reference = image_api.reference_image_from_bytes(PNG_BYTES + b"-single")
            result = image_api.GeneratedImage(
                content=PNG_BYTES,
                media_type="image/png",
                filename="generated.png",
                model="gpt-image-2",
            )
            matcher = types.SimpleNamespace(
                send=AsyncMock(),
                finish=AsyncMock(),
            )
            event = types.SimpleNamespace(
                attachments=[
                    types.SimpleNamespace(
                        content_type="image/png",
                        url="https://qq.test/single",
                    )
                ],
                reply=None,
                msg_elements=None,
                get_user_id=lambda: "single-reference-user",
            )
            with (
                patch.object(image_plugin, "generate_image", matcher),
                patch.object(
                    image_plugin,
                    "_generation_capacity",
                    image_plugin.GenerationCapacity(1),
                ),
                patch.object(image_plugin, "reserve_user_request", return_value=0),
                patch.object(
                    image_plugin,
                    "download_reference_image",
                    new_callable=AsyncMock,
                    return_value=reference,
                ),
                patch.object(
                    image_plugin,
                    "reserve_daily_generation_usage",
                    new_callable=AsyncMock,
                    return_value=DailyQuotaStatus.ALLOWED,
                ),
                patch.object(
                    image_plugin.image_generation_client,
                    "generate",
                    new_callable=AsyncMock,
                    return_value=result,
                ) as generate,
                patch.object(
                    image_plugin,
                    "_send_progress_safely",
                    new_callable=AsyncMock,
                ),
                patch.object(
                    image_plugin,
                    "_remaining_daily_quota_text",
                    new_callable=AsyncMock,
                    return_value="8 次",
                ),
                patch.object(
                    image_plugin,
                    "_host_generated_image",
                    new_callable=AsyncMock,
                    return_value=None,
                ),
            ):
                await image_plugin.handle_generate_image(
                    event,
                    Message("改成夜景"),
                )
            return reference, generate

        reference, generate = asyncio.run(scenario())

        self.assertEqual(generate.await_args.args[0], "改成夜景")
        self.assertIs(generate.await_args.kwargs["reference"], reference)

    def test_reference_total_size_failure_does_not_reserve_quota(self):
        async def scenario():
            first = image_api.reference_image_from_bytes(PNG_BYTES + b"-first")
            second = image_api.reference_image_from_bytes(PNG_BYTES + b"-second")
            matcher = types.SimpleNamespace(
                send=AsyncMock(),
                finish=AsyncMock(),
            )
            event = types.SimpleNamespace(
                attachments=[
                    types.SimpleNamespace(
                        content_type="image/png",
                        url="https://qq.test/first",
                    ),
                    types.SimpleNamespace(
                        content_type="image/png",
                        url="https://qq.test/second",
                    ),
                ],
                reply=None,
                msg_elements=None,
                get_user_id=lambda: "oversized-multi-image-user",
            )
            total_limit = len(first.content) + len(second.content) - 1
            with (
                patch.object(image_plugin, "generate_image", matcher),
                patch.object(
                    image_plugin,
                    "_generation_capacity",
                    image_plugin.GenerationCapacity(1),
                ),
                patch.object(image_plugin, "reserve_user_request", return_value=0),
                patch.object(
                    image_plugin,
                    "MAX_TOTAL_REFERENCE_IMAGE_BYTES",
                    total_limit,
                ),
                patch.object(
                    image_plugin,
                    "download_reference_image",
                    new_callable=AsyncMock,
                    side_effect=[first, second],
                ),
                patch.object(
                    image_plugin,
                    "reserve_daily_generation_usage",
                    new_callable=AsyncMock,
                ) as reserve_quota,
                patch.object(
                    image_plugin.image_generation_client,
                    "generate",
                    new_callable=AsyncMock,
                ) as generate,
            ):
                await image_plugin.handle_generate_image(event, Message("修改画面"))
            return matcher, reserve_quota, generate

        matcher, reserve_quota, generate = asyncio.run(scenario())

        reserve_quota.assert_not_awaited()
        generate.assert_not_awaited()
        self.assertIn("参考图总大小不能超过", matcher.finish.await_args.args[0])

    def test_too_many_reference_images_are_rejected_before_reservation(self):
        async def scenario():
            matcher = types.SimpleNamespace(finish=AsyncMock())
            event = types.SimpleNamespace(
                attachments=[
                    types.SimpleNamespace(
                        content_type="image/png",
                        url=f"https://qq.test/image-{index}",
                    )
                    for index in range(image_api.MAX_REFERENCE_IMAGE_COUNT + 1)
                ],
                reply=None,
                msg_elements=None,
            )
            with (
                patch.object(image_plugin, "generate_image", matcher),
                patch.object(
                    image_plugin.image_generation_client,
                    "validate_request",
                ),
                patch.object(
                    image_plugin._generation_capacity,
                    "try_acquire",
                ) as acquire,
                patch.object(image_plugin, "reserve_user_request") as reserve,
                patch.object(
                    image_plugin,
                    "download_reference_image",
                    new_callable=AsyncMock,
                ) as download,
            ):
                await image_plugin.handle_generate_image(event, Message("修改画面"))
            return matcher, acquire, reserve, download

        matcher, acquire, reserve, download = asyncio.run(scenario())

        self.assertIn("单次最多支持 4 张", matcher.finish.await_args.args[0])
        acquire.assert_not_called()
        reserve.assert_not_called()
        download.assert_not_awaited()

    def test_too_many_forwarded_images_are_rejected_before_reservation(self):
        async def scenario():
            matcher = types.SimpleNamespace(finish=AsyncMock())
            event = types.SimpleNamespace(
                attachments=None,
                reply=None,
                _elysia_forwarded_image_urls=tuple(
                    f"https://qq.test/forwarded-{index}"
                    for index in range(image_api.MAX_REFERENCE_IMAGE_COUNT + 1)
                ),
                msg_elements=None,
            )
            with (
                patch.object(image_plugin, "generate_image", matcher),
                patch.object(
                    image_plugin.image_generation_client,
                    "validate_request",
                ),
                patch.object(
                    image_plugin._generation_capacity,
                    "try_acquire",
                ) as acquire,
                patch.object(image_plugin, "reserve_user_request") as reserve,
                patch.object(
                    image_plugin,
                    "download_reference_image",
                    new_callable=AsyncMock,
                ) as download,
            ):
                await image_plugin.handle_generate_image(event, Message("修改画面"))
            return matcher, acquire, reserve, download

        matcher, acquire, reserve, download = asyncio.run(scenario())

        self.assertIn("单次最多支持 4 张", matcher.finish.await_args.args[0])
        acquire.assert_not_called()
        reserve.assert_not_called()
        download.assert_not_awaited()

    def test_second_reference_download_failure_aborts_the_whole_request(self):
        async def scenario():
            first = image_api.reference_image_from_bytes(PNG_BYTES + b"-first")
            matcher = types.SimpleNamespace(
                send=AsyncMock(),
                finish=AsyncMock(),
            )
            event = types.SimpleNamespace(
                attachments=[
                    types.SimpleNamespace(
                        content_type="image/png",
                        url="https://qq.test/first",
                    ),
                    types.SimpleNamespace(
                        content_type="image/png",
                        url="https://qq.test/second",
                    ),
                ],
                reply=None,
                msg_elements=None,
                get_user_id=lambda: "failed-multi-image-user",
            )
            with (
                patch.object(image_plugin, "generate_image", matcher),
                patch.object(
                    image_plugin,
                    "_generation_capacity",
                    image_plugin.GenerationCapacity(1),
                ),
                patch.object(image_plugin, "reserve_user_request", return_value=0),
                patch.object(
                    image_plugin,
                    "download_reference_image",
                    new_callable=AsyncMock,
                    side_effect=[
                        first,
                        image_api.ImageGenerationError("参考图下载失败"),
                    ],
                ) as download,
                patch.object(
                    image_plugin,
                    "reserve_daily_generation_usage",
                    new_callable=AsyncMock,
                ) as reserve_quota,
                patch.object(
                    image_plugin.image_generation_client,
                    "generate",
                    new_callable=AsyncMock,
                ) as generate,
            ):
                await image_plugin.handle_generate_image(event, Message("修改画面"))
            return matcher, download, reserve_quota, generate

        matcher, download, reserve_quota, generate = asyncio.run(scenario())

        self.assertEqual(download.await_count, 2)
        reserve_quota.assert_not_awaited()
        generate.assert_not_awaited()
        self.assertIn("第 2 张参考图处理失败", matcher.finish.await_args.args[0])

    def test_selfie_mode_uses_sender_avatar_and_cleans_it_up(self):
        async def scenario():
            reference = image_api.reference_image_from_bytes(PNG_BYTES)
            result = image_api.GeneratedImage(
                content=PNG_BYTES,
                media_type="image/png",
                filename="generated.png",
                model="gpt-image-2",
            )
            matcher = types.SimpleNamespace(
                send=AsyncMock(),
                finish=AsyncMock(),
            )
            event = types.SimpleNamespace(
                attachments=[
                    types.SimpleNamespace(
                        content_type="image/png",
                        url=f"https://qq.test/ignored-selfie-{index}",
                    )
                    for index in range(image_api.MAX_REFERENCE_IMAGE_COUNT + 1)
                ],
                reply=None,
                msg_elements=None,
                get_user_id=lambda: "user-openid",
            )
            with (
                patch.object(image_plugin, "generate_image", matcher),
                patch.object(
                    image_plugin,
                    "download_qq_image",
                    new_callable=AsyncMock,
                    return_value="avatar.jpg",
                ) as download_avatar,
                patch.object(
                    image_plugin,
                    "read_reference_image",
                    new_callable=AsyncMock,
                    return_value=reference,
                ),
                patch.object(
                    image_plugin.image_generation_client,
                    "generate",
                    new_callable=AsyncMock,
                    return_value=result,
                ) as generate,
                patch.object(
                    image_plugin,
                    "_send_progress_safely",
                    new_callable=AsyncMock,
                ),
                patch.object(
                    image_plugin,
                    "reserve_daily_generation_usage",
                    new_callable=AsyncMock,
                    return_value=DailyQuotaStatus.ALLOWED,
                ),
                patch.object(
                    image_plugin,
                    "_remaining_daily_quota_text",
                    new_callable=AsyncMock,
                    return_value="9 次",
                ),
                patch.object(
                    image_plugin,
                    "_host_generated_image",
                    new_callable=AsyncMock,
                    return_value=image_plugin.HostedGeneratedImage(
                        "image-generation/test.png",
                        "https://img.test/generated.png?signature=test",
                        image_api.ImageDimensions(1024, 1024),
                    ),
                ),
                patch.object(
                    image_plugin,
                    "_schedule_hosted_image_cleanup",
                ) as schedule_cleanup,
                patch.object(
                    image_plugin,
                    "delete_file",
                    new_callable=AsyncMock,
                ) as delete,
            ):
                await image_plugin.handle_generate_image(
                    event,
                    Message("自拍"),
                )
            return download_avatar, generate, delete, matcher, schedule_cleanup

        download_avatar, generate, delete, matcher, schedule_cleanup = asyncio.run(
            scenario()
        )

        download_avatar.assert_awaited_once_with("user-openid", size=640)
        prompt = generate.await_args.args[0]
        self.assertIn(image_plugin.SELFIE_PROMPT_PREFIX, prompt)
        self.assertIn(image_plugin.DEFAULT_SELFIE_PROMPT, prompt)
        self.assertEqual(generate.await_args.kwargs["reference"].content, PNG_BYTES)
        delete.assert_awaited_once_with("avatar.jpg")
        matcher.send.assert_not_awaited()
        matcher.finish.assert_awaited_once()
        completion = matcher.finish.await_args.args[0]
        self.assertEqual(
            [segment.type for segment in completion],
            ["markdown", "keyboard"],
        )
        markdown = completion["markdown"][0].data["markdown"].content
        self.assertIn("<@user-openid>", markdown)
        self.assertIn("生图完成", markdown)
        self.assertIn("自拍", markdown)
        self.assertIn("9 次", markdown)
        self.assertIn("https://img.test/generated.png?signature=test", markdown)
        self.assertIn("**版本**：2", markdown)
        self.assertNotIn("gpt-image-2", markdown)
        schedule_cleanup.assert_called_once_with("image-generation/test.png")

    def test_image_send_failure_gets_text_fallback(self):
        async def scenario():
            result = image_api.GeneratedImage(
                content=PNG_BYTES,
                media_type="image/png",
                filename="generated.png",
                model="gpt-image-2",
            )
            send_failure = ActionFailed(
                Response(
                    400,
                    content='{"code": 40034006, "message": "upload failed"}',
                )
            )
            matcher = types.SimpleNamespace(
                send=AsyncMock(side_effect=send_failure),
                finish=AsyncMock(),
            )
            event = types.SimpleNamespace(
                attachments=None,
                reply=None,
                msg_elements=None,
                get_user_id=lambda: "send-failure-user",
            )
            with (
                patch.object(image_plugin, "generate_image", matcher),
                patch.object(
                    image_plugin.image_generation_client,
                    "generate",
                    new_callable=AsyncMock,
                    return_value=result,
                ),
                patch.object(
                    image_plugin,
                    "_send_progress_safely",
                    new_callable=AsyncMock,
                ),
                patch.object(
                    image_plugin,
                    "reserve_daily_generation_usage",
                    new_callable=AsyncMock,
                    return_value=DailyQuotaStatus.ALLOWED,
                ),
                patch.object(
                    image_plugin,
                    "_host_generated_image",
                    new_callable=AsyncMock,
                    return_value=None,
                ),
                patch.object(
                    image_plugin,
                    "_remaining_daily_quota_text",
                    new_callable=AsyncMock,
                    return_value="6 次",
                ),
            ):
                await image_plugin.handle_generate_image(event, Message("landscape"))
            return matcher

        matcher = asyncio.run(scenario())

        matcher.send.assert_awaited_once()
        matcher.finish.assert_awaited_once()
        self.assertIn("发送失败", matcher.finish.await_args.args[0])

    def test_generation_markdown_network_failure_falls_back_to_result(self):
        async def scenario():
            result = image_api.GeneratedImage(
                content=PNG_BYTES,
                media_type="image/png",
                filename="generated.png",
                model="gpt-image-2",
            )
            markdown_failure = NetworkError("connection lost")
            matcher = types.SimpleNamespace(
                send=AsyncMock(),
                finish=AsyncMock(side_effect=[markdown_failure, None]),
            )
            event = types.SimpleNamespace(
                attachments=None,
                reply=None,
                msg_elements=None,
                get_user_id=lambda: "markdown-failure-user",
            )
            with (
                patch.object(image_plugin, "generate_image", matcher),
                patch.object(
                    image_plugin.image_generation_client,
                    "generate",
                    new_callable=AsyncMock,
                    return_value=result,
                ),
                patch.object(
                    image_plugin,
                    "_send_progress_safely",
                    new_callable=AsyncMock,
                ),
                patch.object(
                    image_plugin,
                    "reserve_daily_generation_usage",
                    new_callable=AsyncMock,
                    return_value=DailyQuotaStatus.ALLOWED,
                ),
                patch.object(
                    image_plugin,
                    "_remaining_daily_quota_text",
                    new_callable=AsyncMock,
                    return_value="7 次",
                ),
                patch.object(
                    image_plugin,
                    "_host_generated_image",
                    new_callable=AsyncMock,
                    return_value=image_plugin.HostedGeneratedImage(
                        "image-generation/test.png",
                        "https://img.test/generated.png?signature=test",
                        image_api.ImageDimensions(1024, 1024),
                    ),
                ),
            ):
                await image_plugin.handle_generate_image(
                    event,
                    Message("landscape"),
                )
            return matcher

        matcher = asyncio.run(scenario())

        matcher.send.assert_awaited_once()
        self.assertEqual(matcher.finish.await_count, 2)
        native_reply = matcher.finish.await_args_list[0].args[0]
        self.assertEqual(
            [segment.type for segment in native_reply],
            ["markdown", "keyboard"],
        )
        fallback = matcher.finish.await_args_list[1].args[0]
        self.assertIsInstance(fallback, Message)
        self.assertEqual(fallback[0].type, "mention_user")
        self.assertEqual(
            fallback[0].data["user_id"],
            "markdown-failure-user",
        )
        fallback_text = fallback.extract_plain_text()
        self.assertIn("版本：2", fallback_text)
        self.assertNotIn("gpt-image-2", fallback_text)
        self.assertIn("7 次", fallback_text)


if __name__ == "__main__":
    unittest.main()
