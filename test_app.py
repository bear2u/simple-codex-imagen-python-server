import base64
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient  # noqa: E402

import app  # noqa: E402


class ImageApiTest(unittest.TestCase):
    def test_generate_image_runs_codex_and_returns_file_base64(self):
        fake_codex = Mock()
        fake_thread = Mock()
        fake_codex.__enter__ = Mock(return_value=fake_codex)
        fake_codex.__exit__ = Mock(return_value=None)
        fake_codex.thread_start.return_value = fake_thread

        with tempfile.TemporaryDirectory() as tmp:
            old_output_root = app.output_root
            app.output_root = app.Path(tmp).resolve()

            def write_image(*args, **kwargs):
                image = app.Path(tmp) / "job-id" / "cube.png"
                image.parent.mkdir(parents=True, exist_ok=True)
                image.write_bytes(b"png")
                return SimpleNamespace(final_response="done")

            fake_thread.run.side_effect = write_image

            try:
                with (
                    patch.object(app.uuid, "uuid4", return_value=SimpleNamespace(hex="job-id")),
                    patch.object(app, "Codex", return_value=fake_codex),
                ):
                    response = TestClient(app.app).post(
                        "/images/generate",
                        json={
                            "prompt": "test image",
                            "folder": "products",
                            "filename": "cube.png",
                        },
                    )
                    copied_exists = (app.Path(tmp) / "products" / "cube.png").exists()
            finally:
                app.output_root = old_output_root

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["image_base64"], base64.b64encode(b"png").decode())
        self.assertTrue(copied_exists)
        self.assertEqual(response.json()["job_id"], "job-id")
        self.assertEqual(response.json()["filename"], "cube.png")
        self.assertEqual(response.json()["image_url"], "/images/files/products/cube.png")

    def test_rejects_unsafe_filename(self):
        response = TestClient(app.app).post(
            "/images/generate",
            json={"prompt": "test image", "filename": "../bad.png"},
        )

        self.assertEqual(response.status_code, 400)

    def test_rejects_relative_output_dir(self):
        response = TestClient(app.app).post(
            "/images/generate",
            json={"prompt": "test image", "output_dir": "tmp/images"},
        )

        self.assertEqual(response.status_code, 400)

    def test_generate_text_returns_codex_response(self):
        fake_codex = Mock()
        fake_thread = Mock()
        fake_codex.__enter__ = Mock(return_value=fake_codex)
        fake_codex.__exit__ = Mock(return_value=None)
        fake_codex.thread_start.return_value = fake_thread
        fake_thread.run.return_value = SimpleNamespace(final_response="hello")

        with patch.object(app, "Codex", return_value=fake_codex):
            response = TestClient(app.app).post(
                "/text/generate",
                json={"prompt": "say hello"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["text"], "hello")


if __name__ == "__main__":
    unittest.main()
