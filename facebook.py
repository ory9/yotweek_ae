"""Facebook Page client (Graph API). The token goes in a header so it never reaches a URL or a log."""
from __future__ import annotations

import requests

from errors import Fatal, PostFailed, PostUncertain

TOKEN_CODES = {10, 102, 190, *range(200, 300)}  # bad or expired token, missing permission
BUSY_CODES = {4, 17, 32, 613, 80001}            # rate limits
SPAM_BLOCK = 368                                # Facebook has blocked the Page from posting for now


class Throttled(PostFailed):
    """Facebook asks us to stop for a while. Nothing was sent."""

    def __init__(self, message: str, hours: int):
        super().__init__(message)
        self.hours = hours


class FacebookPage:
    def __init__(self, page_id: str, token: str, version: str = "v27.0",
                 base_url: str = "https://graph.facebook.com"):
        self.page_id, self.token = page_id.strip(), token.strip()
        self.base = f"{base_url.rstrip('/')}/{version}"
        self.http = requests.Session()
        self.http.headers["Authorization"] = f"Bearer {self.token}"

    def _clean(self, text: str) -> str:
        return text.replace(self.token, "***") if self.token else text

    def _call(self, method: str, path: str, **kwargs) -> dict:
        try:
            r = self.http.request(method, f"{self.base}/{path}", timeout=(10, 60), **kwargs)
        except requests.ConnectTimeout as exc:
            raise PostFailed(self._clean(str(exc)))
        except requests.RequestException as exc:
            raise PostUncertain(self._clean(str(exc)))
        try:
            data = r.json()
            error = data.get("error")
        except (ValueError, AttributeError):
            raise PostUncertain(f"Unreadable answer, HTTP {r.status_code}")
        if not error:
            if not r.ok:
                raise PostUncertain(f"HTTP {r.status_code} without an error message")
            return data
        code = error.get("code")
        detail = self._clean(f"Facebook error {code}: {str(error.get('message'))[:300]}")
        if code == SPAM_BLOCK:
            raise Throttled(detail, 24)
        if code in BUSY_CODES:
            raise Throttled(detail, 6)
        if code in TOKEN_CODES:
            raise Fatal(detail)
        if r.status_code >= 500 or code in (1, 2):  # Facebook's own fault: it may have gone through
            raise PostUncertain(detail)
        raise PostFailed(detail)

    def check(self) -> str:
        """The Page's name. Fails if the token is invalid or is not this Page's own token."""
        me = self._call("GET", "me", params={"fields": "id,name"})
        if str(me.get("id")) != self.page_id:
            raise Fatal(f"The token belongs to '{me.get('name')}' (id {me.get('id')}), not Page {self.page_id}. "
                        "Use the Page access token and matching Page id.")
        return str(me.get("name"))

    def post(self, message: str, image: bytes | None = None, mimetype: str = "image/jpeg") -> str:
        """Publish a photo with caption, or text alone. Returns the post id."""
        if image:
            data = self._call("POST", f"{self.page_id}/photos", data={"caption": message},
                              files={"source": ("post." + mimetype.split("/")[-1], image, mimetype)})
        else:
            data = self._call("POST", f"{self.page_id}/feed", data={"message": message})
        ident = data.get("post_id") or data.get("id")
        if not ident:
            raise PostUncertain("Facebook did not return a post id")
        return str(ident)
