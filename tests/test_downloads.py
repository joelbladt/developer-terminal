import hashlib
import io
import sys
import tarfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from downloads import (  # noqa: E402
    RestrictedRedirect,
    download,
    load_manifest,
    require_https,
    starship_binary,
    validate_theme,
)


class Response(io.BytesIO):
    def __init__(self, data, url):
        super().__init__(data)
        self.url = url
        self.headers = {}

    def geturl(self):
        return self.url


class Opener:
    def __init__(self, data, url="https://github.com/test"):
        self.data = data
        self.url = url

    def open(self, request, timeout):
        return Response(self.data, self.url)


def entry(data):
    return {
        "url": "https://github.com/test",
        "sha256": hashlib.sha256(data).hexdigest(),
        "size": len(data),
        "max_bytes": 100,
    }


def archive(name, data, kind=tarfile.REGTYPE):
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as output:
        member = tarfile.TarInfo(name)
        member.type = kind
        member.size = len(data)
        output.addfile(member, io.BytesIO(data))
    return buffer.getvalue()


class DownloadTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(download(entry(b"abc"), Opener(b"abc")), b"abc")

    def test_wrong_hash(self):
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            download(entry(b"abc"), Opener(b"abd"))

    def test_short_and_oversized(self):
        for data in (b"ab", b"abcd"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                download(entry(b"abc"), Opener(data))

    def test_url_policy(self):
        for url in (
            "http://github.com/test",
            "https://github.com.example.com/test",
            "https://user@github.com/test",
            "https://github.com:444/test",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                require_https(url)

    def test_redirect_policy(self):
        handler = RestrictedRedirect()
        with self.assertRaises(ValueError):
            handler.redirect_request(None, None, 302, "", {}, "http://github.com/test")
        with self.assertRaises(ValueError):
            download(entry(b"abc"), Opener(b"abc", "https://example.com/test"))

    def test_archive_layout(self):
        binary = b"\x7fELFexample"
        self.assertEqual(starship_binary(archive("starship", binary)), binary)
        for name in ("../starship", "/starship", "other"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                starship_binary(archive(name, binary))
        with self.assertRaises(ValueError):
            starship_binary(archive("starship", b"not ELF"))
        with self.assertRaises(ValueError):
            starship_binary(archive("starship", b"", tarfile.SYMTYPE))

    def test_theme_without_xml_declaration(self):
        theme = (
            b'<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
            b'"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
            b'<plist version="1.0"><dict><key>name</key>'
            b"<string>Tokyo Night</string></dict></plist>"
        )
        validate_theme(theme)
        with self.assertRaises(ValueError):
            validate_theme(b'<plist version="1.0"><array/></plist>')

    def test_manifest(self):
        for name, item in load_manifest().items():
            with self.subTest(name=name):
                require_https(item["url"])
                self.assertRegex(item["sha256"], r"^[a-f0-9]{64}$")
                self.assertLessEqual(item["size"], item["max_bytes"])


if __name__ == "__main__":
    unittest.main()
