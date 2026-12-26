"""Offline tests for help_images.py."""
import sys
import unittest
from unittest import mock
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills/research/scripts"))
import help_images as hi  # noqa: E402

PAGE = """<title>Use the list</title><header><img src="/brand.png"></header>
<h2>Add a patient</h2><p>Click <b>Add</b>:</p>
<img src="data:image/gif;base64,x" data-src="/a/step-1.png" alt="The form">
<img src="/small.png" srcset="/small.png 300w, /big.png 1200w">
<img src="/icon-ok.png"><img src="/x.png" width="24"><img src="/art.svg"><img src="/a/step-1.png">
<footer><img src="/foot.png"></footer>"""


class HelpImages(unittest.TestCase):
    def test_finds_feature_screens_and_skips_the_rest(self):
        article = hi.Article("https://help.example.com/x")
        article.feed(PAGE)
        self.assertEqual([i["url"] for i in article.images],
                         ["https://help.example.com/a/step-1.png", "https://help.example.com/big.png"])
        self.assertEqual(article.images[0]["heading"], "Add a patient")
        self.assertEqual(article.images[0]["text"], "Click Add:")
        self.assertEqual(article.images[0]["alt"], "The form")

    def read(self, page):
        article = hi.Article("https://help.example.com/x")
        article.feed(page)
        return [i["url"].rsplit("/", 1)[-1] for i in article.images], [i["url"].rsplit("/", 1)[-1] for i in article.skipped]

    def test_doubtful_images_are_listed_apart_not_dropped(self):
        self.assertEqual(self.read('<img src="/logout-dialog.png"><img src="/feature-flag.png"><img src="/tag-icons.png">'),
                         (["logout-dialog.png"], ["feature-flag.png", "tag-icons.png"]))
        self.assertEqual(self.read('<header><img src="/site.png"></header><article><header><img src="/first.png"></header></article>'),
                         (["first.png"], ["site.png"]))

    def test_compact_srcset_and_malformed_addresses(self):
        self.assertEqual(self.read('<img src="a.png" srcset="a.png 300w,b.png 1200w"><img src="http://[bad"><img src="/c.png">')[0],
                         ["b.png", "c.png"])

    def test_falls_back_to_the_plain_image(self):
        def get(url, limit):
            if "big" in url:
                raise hi.HelpError("gone")
            return b"ok", url, None
        with mock.patch.object(hi, "get", get):
            self.assertEqual(hi.download({"url": "https://a/big.png", "fallback": "https://a/small.png"}), b"ok")

    def test_redirects_follow_the_next_pages_robots_rules(self):
        def get(url, limit):
            return b"User-agent: *\nDisallow: /private/", url, None
        request = hi.urllib.request.Request("https://a.example/x")
        with mock.patch.object(hi, "get", get), mock.patch.object(hi, "check_url"):
            with self.assertRaises(hi.HelpError):
                hi.Redirects(True).redirect_request(request, None, 302, "", {}, "https://b.example/private/x")
            self.assertTrue(hi.Redirects(True).redirect_request(request, None, 302, "", {}, "https://b.example/open"))

    def test_permanent_redirects_work_on_older_python(self):
        opened = []
        handler = hi.Redirects()
        handler.parent = mock.Mock(open=lambda request, timeout=None: opened.append(request.full_url) or "page")
        request = hi.urllib.request.Request("https://a.example/x")
        request.timeout = 15
        with mock.patch.object(hi, "check_url") as check:
            self.assertEqual(handler.http_error_308(request, mock.Mock(), 308, "", {"location": "/y"}), "page")
            check.assert_called_once_with("https://a.example/y")
        self.assertEqual(opened, ["https://a.example/y"])

    def fail_with(self, error, modern=False):
        """The message for a page whose connection fails with this error."""
        opener = mock.Mock(open=mock.Mock(side_effect=error))
        with mock.patch.object(hi, "check_url"), mock.patch.object(hi.ssl, "HAS_TLSv1_3", modern), \
                mock.patch.object(hi.urllib.request, "build_opener", return_value=opener):
            with self.assertRaises(hi.HelpError) as caught:
                hi.get("https://a.example/x", 10)
        return str(caught.exception)

    def test_an_old_python_is_not_reported_as_a_refusal(self):
        old = hi.ssl.SSLError(1, "[SSL: TLSV1_ALERT_PROTOCOL_VERSION] tlsv1 alert protocol version (_ssl.c:1129)")
        for error in (old, hi.urllib.error.URLError(old)):
            self.assertIn("too old", self.fail_with(error))
        self.assertNotIn("too old", self.fail_with(old, modern=True))
        self.assertNotIn("too old", self.fail_with(hi.urllib.error.URLError("timed out")))
        certificate = hi.ssl.SSLCertVerificationError(1, "[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed")
        self.assertNotIn("too old", self.fail_with(hi.urllib.error.URLError(certificate)))

    def test_the_script_and_the_plugin_name_the_same_version(self):
        import json
        plugin = json.loads((Path(__file__).resolve().parent.parent / ".claude-plugin/plugin.json").read_text("utf-8"))
        self.assertIn(f'groundbrief/{plugin["version"].rsplit(".", 1)[0]})', hi.AGENT)

    def test_connects_only_to_a_checked_address(self):
        local = [(2, 1, 6, "", ("192.168.1.1", 0))]
        with mock.patch.object(hi.socket, "getaddrinfo", return_value=local), \
                mock.patch.object(hi.socket, "create_connection") as connect:
            with self.assertRaises(hi.HelpError):
                hi.connect_public(("a.example", 443), 15)
            connect.assert_not_called()

    def test_bad_addresses_give_a_message(self):
        for url in ("http://[::1", "http://", "mailto:a"):
            with self.assertRaises(hi.HelpError):
                hi.check_url(url)

    def test_refuses_local_addresses(self):
        for url in ("http://127.0.0.1/x", "http://[::1]/", "http://10.0.0.1/", "http://169.254.169.254/", "file:///etc/hosts"):
            with self.assertRaises(hi.HelpError):
                hi.check_url(url)

    def test_type_comes_from_the_file_not_its_name(self):
        self.assertEqual(hi.extension(b"\x89PNG\r\n\x1a\n"), ".png")
        self.assertIsNone(hi.extension(b"<svg onload=alert(1)>"))


if __name__ == "__main__":
    unittest.main()
