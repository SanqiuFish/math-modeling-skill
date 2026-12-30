#!/usr/bin/env python3
"""按 DOI 从 Crossref 核验书目元数据。"""

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional


def _configure_stdio() -> None:
    for stream_name in ("stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except Exception:
                pass


_configure_stdio()


class CrossrefVerifier:
    """Crossref REST API 的最小 DOI 元数据核验器。"""

    def __init__(self, email: Optional[str] = None):
        self.email = email
        self.base_url = "https://api.crossref.org/works"

    @staticmethod
    def normalize_doi(doi: str) -> str:
        value = doi.strip()
        for prefix in ("https://doi.org/", "http://doi.org/", "doi:"):
            if value.lower().startswith(prefix):
                value = value[len(prefix):]
                break
        return value.strip()

    def verify(self, doi: str) -> Dict[str, Any]:
        normalized = self.normalize_doi(doi)
        if not normalized:
            raise ValueError("DOI 不能为空")
        encoded = urllib.parse.quote(normalized, safe="")
        params = {"mailto": self.email} if self.email else {}
        suffix = f"?{urllib.parse.urlencode(params)}" if params else ""
        req = urllib.request.Request(
            f"{self.base_url}/{encoded}{suffix}",
            headers={"User-Agent": self._user_agent()},
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"Crossref HTTP {exc.code}: {exc.reason}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Crossref 网络错误: {exc.reason}") from exc
        message = data.get("message")
        if not isinstance(message, dict):
            raise RuntimeError("Crossref 返回缺少 message 对象")
        return self._normalize_message(message)

    def _user_agent(self) -> str:
        if self.email:
            return f"MathModelingCrossrefVerifier/1.0 (mailto:{self.email})"
        return "MathModelingCrossrefVerifier/1.0"

    @staticmethod
    def _normalize_message(message: Dict[str, Any]) -> Dict[str, Any]:
        def first(key: str) -> Optional[str]:
            value = message.get(key)
            if isinstance(value, list):
                return str(value[0]) if value else None
            return str(value) if value not in (None, "") else None

        authors: List[str] = []
        for author in message.get("author") or []:
            if not isinstance(author, dict):
                continue
            name = " ".join(part for part in (author.get("given"), author.get("family")) if part)
            if name:
                authors.append(name)

        year = None
        for key in ("published-print", "published-online", "issued", "created"):
            parts = (message.get(key) or {}).get("date-parts") or []
            if parts and parts[0]:
                year = parts[0][0]
                break

        return {
            "verified_via": "crossref",
            "doi": CrossrefVerifier.normalize_doi(str(message.get("DOI") or "")),
            "title": first("title"),
            "authors": authors,
            "year": year,
            "container_title": first("container-title"),
            "volume": first("volume"),
            "issue": first("issue"),
            "pages": first("page"),
            "publisher": first("publisher"),
            "type": first("type"),
            "url": first("URL"),
        }


def main() -> int:
    parser = argparse.ArgumentParser(description="使用 Crossref 按 DOI 核验书目元数据")
    parser.add_argument("--doi", required=True, help="DOI 或 doi.org 链接")
    parser.add_argument("--email", help="联系邮箱（用于 Crossref polite pool）")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args()
    try:
        result = CrossrefVerifier(email=args.email).verify(args.doi)
    except (ValueError, RuntimeError) as exc:
        print(f"核验失败: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for key, value in result.items():
            print(f"{key}: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
