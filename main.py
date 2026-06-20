"""
Tool bypass URL shortener - universal unpacker
Support: bit.ly, tinyurl, goo.gl, ow.ly, is.gd, buff.ly, adf.ly, 
shorte.st, bc.vc, t.co, bitly, cut.ly, rebrandly, etc.
Method: HTTP GET + follow redirects + extract final URL from meta/JS
"""

import requests
import re
import sys
from urllib.parse import unquote, urlparse

class URLBypass:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        })
        self.timeout = 30
        self.max_redirects = 25

    def bypass(self, short_url):
        """Main method: return original URL or None if failed"""
        if not short_url.startswith(('http://', 'https://')):
            short_url = 'https://' + short_url

        # Stage 1: Direct HTTP redirect chain
        try:
            response = self.session.get(short_url, timeout=self.timeout, allow_redirects=True, max_redirects=self.max_redirects)
            final_url = response.url
            if final_url != short_url:
                return self._clean_url(final_url)
        except Exception as e:
            pass  # fallback to next methods

        # Stage 2: Parse HTML for meta refresh / JavaScript redirect
        try:
            resp = self.session.get(short_url, timeout=self.timeout, allow_redirects=False)
            html = resp.text
            # Meta refresh
            meta_match = re.search(r'<meta\s+http-equiv=["\']refresh["\']\s+content=["\']\d+;\s*url=([^"\']+)["\']', html, re.I)
            if meta_match:
                url = meta_match.group(1).strip()
                if url.startswith('/'):
                    base = f"{resp.url.scheme}://{resp.url.netloc}"
                    url = base + url
                return self._clean_url(unquote(url))
            # JavaScript location
            js_match = re.search(r'window\.location\.href\s*=\s*["\']([^"\']+)["\']', html)
            if js_match:
                return self._clean_url(unquote(js_match.group(1)))
            # iframe / frame src
            iframe_match = re.search(r'<iframe\s+src=["\']([^"\']+)["\']', html, re.I)
            if iframe_match:
                return self._clean_url(unquote(iframe_match.group(1)))
            # onclick redirect
            onclick_match = re.search(r'onclick=["\']location\.href=["\']([^"\']+)["\']', html)
            if onclick_match:
                return self._clean_url(unquote(onclick_match.group(1)))
        except:
            pass

        # Stage 3: Try to extract from 'window.location' or 'top.location' in <script>
        try:
            resp = self.session.get(short_url, timeout=self.timeout, allow_redirects=False)
            html = resp.text
            script_matches = re.findall(r'<script[^>]*>(.*?)</script>', html, re.DOTALL | re.I)
            for script in script_matches:
                for pattern in [r'location\.href\s*=\s*["\']([^"\']+)["\']', 
                               r'window\.location\.replace\(["\']([^"\']+)["\']\)',
                               r'top\.location\.href\s*=\s*["\']([^"\']+)["\']',
                               r'self\.location\s*=\s*["\']([^"\']+)["\']']:
                    match = re.search(pattern, script)
                    if match:
                        url = match.group(1)
                        if url.startswith('/'):
                            base = f"{resp.url.scheme}://{resp.url.netloc}"
                            url = base + url
                        return self._clean_url(unquote(url))
        except:
            pass

        # Stage 4: Extract from encoded data (base64, hex, etc) - common on adf.ly, shorte.st
        try:
            resp = self.session.get(short_url, timeout=self.timeout, allow_redirects=False)
            html = resp.text
            # find pattern like 'var x = "aHR0cHM6Ly..."'
            b64_match = re.search(r'var\s+\w+\s*=\s*["\']([A-Za-z0-9+/=]+)["\']', html)
            if b64_match:
                import base64
                decoded = base64.b64decode(b64_match.group(1)).decode('utf-8', errors='ignore')
                if decoded.startswith('http'):
                    return self._clean_url(decoded)
        except:
            pass

        return None

    def _clean_url(self, url):
        """Remove tracking parameters and normalize"""
        if not url.startswith(('http://', 'https://')):
            if url.startswith('//'):
                url = 'https:' + url
            else:
                url = 'https://' + url
        # Remove common tracking params (optional)
        parsed = urlparse(url)
        # if you want to clean query: return parsed._replace(query='').geturl()
        return url

def main():
    print("=== URL BYPASS TOOL v2.0 ===")
    print("Enter short URL (or 'exit' to quit):")
    bypasser = URLBypass()
    while True:
        url = input("\n>>> ").strip()
        if url.lower() in ('exit', 'quit', 'q'):
            break
        if not url:
            continue
        result = bypasser.bypass(url)
        if result:
            print(f"[✓] Original URL: {result}")
        else:
            print("[✗] Cannot unpack this link. Try manual method or check URL.")

if __name__ == "__main__":
    main()
