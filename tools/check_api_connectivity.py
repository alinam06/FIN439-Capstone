"""Compare verified TLS API requests without printing secrets or response bodies."""

from argparse import ArgumentParser
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import socket
import ssl
import subprocess
import sys
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener, getproxies, proxy_bypass

ROOT = Path(__file__).resolve().parents[1]
PURDUE = "https://genai.rcac.purdue.edu/api"
ALPHA = "https://www.alphavantage.co/query"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def settings():
    wanted = ("GENAI_API_KEY", "GENAI_MODEL", "ALPHAVANTAGE_API_KEY", "ALPHA_VANTAGE_API_KEY")
    values = {key: os.getenv(key, "") for key in wanted}
    path = ROOT / ".env"
    if path.is_file():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            match = re.fullmatch(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*", line)
            if match and match[1] in values:
                values[match[1]] = match[2].strip("\"'")
    for key, value in values.items():
        if value and not re.fullmatch(r"[!-~]+", value):
            raise ValueError(f"{key} contains unsupported whitespace or characters.")
    return values


def error_types(error):
    """Traverse wrappers by type and numeric code. Never format an exception message."""
    seen, result = set(), []
    pending = [error]
    while pending:
        item = pending.pop(0)
        if not isinstance(item, BaseException) or id(item) in seen:
            continue
        seen.add(id(item))
        label = type(item).__name__
        for attr in ("errno", "verify_code"):
            value = getattr(item, attr, None)
            if type(value) is int:
                label += f" {attr}={value}"
        result.append(label)
        pending.extend((item.__cause__, item.__context__, getattr(item, "reason", None), *item.args))
    return " → ".join(result)


def summarize(label, status, content_type, raw, check):
    mime = str(content_type).split(";", 1)[0].strip().lower()
    kind = mime if mime in {"application/json", "text/html", "text/plain"} else "other/unknown"
    print(f"{label}: HTTP {status}; {kind}", end="")
    if status != 200:
        print()
        return False
    try:
        body = json.loads(raw)
    except (ValueError, UnicodeError, RecursionError):
        print("; no JSON API response")
        return False
    try:
        outcome = check(body)
    except (AttributeError, TypeError, KeyError, IndexError):
        print("; unexpected API response shape")
        return False
    print(f"; {outcome}")
    return True


def urllib_call(opener, url, headers, data, timeout):
    try:
        with opener.open(Request(url, data=data, headers=headers), timeout=timeout) as response:
            return response.status, response.headers.get("Content-Type"), response.read(1_000_000)
    except HTTPError as error:
        try:
            return error.code, error.headers.get("Content-Type"), b""
        finally:
            error.close()


def curl_call(curl, url, headers, data, timeout):
    # Feed credentials via stdin config. The URL and authorization stay out of argv.
    config = [f"url = {json.dumps(url)}", *(f"header = {json.dumps(f'{k}: {v}')}" for k, v in headers.items())]
    if data is not None:
        config.append(f"data = {json.dumps(data.decode())}")
    result = subprocess.run(
        [curl, "-q", "--silent", "--config", "-", "--max-time", str(timeout),
         "--max-filesize", "1000000", "--write-out", "\n%{http_code} %{content_type}"],
        input="\n".join(config).encode(), capture_output=True, timeout=timeout + 5, check=False,
    )
    if result.returncode:
        reasons = {5: "proxy DNS", 6: "host DNS", 7: "connection", 28: "timeout",
                   35: "TLS handshake", 60: "certificate trust", 77: "CA file"}
        print(f"curl transport exit {result.returncode} ({reasons.get(result.returncode, 'see curl exit codes')})")
        return None
    raw, status_line = result.stdout.rsplit(b"\n", 1)
    status, _, mime = status_line.partition(b" ")
    return int(status), mime.decode(errors="replace"), raw


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--completion", action="store_true", help="Also run one small Purdue completion if the model is listed.")
    args = parser.parse_args()
    try:
        env = settings()
    except (ValueError, OSError, UnicodeError) as error:
        print("Private settings could not be loaded safely:", type(error).__name__)
        return 1

    default_tls = ssl.create_default_context()
    paths = ssl.get_default_verify_paths()
    print("Python:", sys.executable, sys.version.split()[0], "venv:", sys.prefix != sys.base_prefix)
    print("TLS:", ssl.OPENSSL_VERSION, "| default CA file found:", bool(paths.cafile),
          "| CA directory found:", bool(paths.capath), "| initial loaded CAs:", default_tls.cert_store_stats()["x509_ca"])
    print("CA overrides set:", ", ".join(key for key in
          ("SSL_CERT_FILE", "SSL_CERT_DIR", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE") if os.getenv(key)) or "none")
    proxies = getproxies()
    print("Python proxy routes present:", ", ".join(key for key in ("http", "https", "all", "no") if key in proxies) or "none")
    print("Proxy environment names set:", ", ".join(sorted(key for key in os.environ if key.lower() in
          {"http_proxy", "https_proxy", "all_proxy", "no_proxy"})) or "none")
    for host in (urlsplit(PURDUE).hostname, urlsplit(ALPHA).hostname):
        try:
            socket.getaddrinfo(host, 443)
            dns = "resolves"
        except OSError as error:
            dns = error_types(error)
        print(f"{host}: DNS {dns}; Python proxy bypass {proxy_bypass(host)}")

    opener = build_opener(NoRedirect(), HTTPSHandler(context=default_tls))
    clients = {"urllib": lambda *request: urllib_call(opener, *request)}
    if importlib.util.find_spec("requests"):
        import requests

        def requests_call(url, headers, data, timeout):
            with requests.request("POST" if data is not None else "GET", url, headers=headers, data=data,
                                  timeout=timeout, allow_redirects=False, stream=True) as response:
                return response.status_code, response.headers.get("Content-Type"), response.raw.read(1_000_000, decode_content=True)

        print("Requests:", requests.__version__, "| default CA bundle exists:", Path(requests.certs.where()).is_file())
        clients["requests"] = requests_call
    else:
        print("Requests: unavailable in this interpreter")
    curl = shutil.which("curl")
    if curl:
        version = subprocess.run([curl, "--version"], capture_output=True, text=True, check=False)
        if version.returncode == 0 and version.stdout:
            print("curl:", version.stdout.splitlines()[0])
        clients["curl"] = lambda *request: curl_call(curl, *request)

    def probe(client, label, url, headers, checker, data=None, timeout=15):
        try:
            result = clients[client](url, headers, data, timeout)
            if result is not None:
                summarize(f"{client} {label}", *result, checker)
        except Exception as error:
            print(f"{client} {label}: {error_types(error)}")

    model, key = env["GENAI_MODEL"], env["GENAI_API_KEY"]
    listed_by = []
    alpha_key = env["ALPHAVANTAGE_API_KEY"] or env["ALPHA_VANTAGE_API_KEY"]
    headers = {"Authorization": f"Bearer {key}", "Accept": "application/json", "Content-Type": "application/json"}
    for client in clients:
        if key and model and key != model:
            def models(body):
                rows = body["data"]
                if not isinstance(rows, list):
                    raise TypeError
                available = any(isinstance(row, dict) and row.get("id") == model for row in rows)
                if available:
                    listed_by.append(client)
                return f"model list received; configured model available: {available}"

            probe(client, "Purdue models", PURDUE + "/models", headers, models)
        if alpha_key:
            url = ALPHA + "?" + urlencode({"function": "SYMBOL_SEARCH", "keywords": "NFLX", "apikey": alpha_key})

            def lookup(body):
                if isinstance(body.get("bestMatches"), list):
                    found = any(isinstance(row, dict) and row.get("1. symbol") == "NFLX" for row in body["bestMatches"])
                    return f"lookup accepted; NFLX match: {found}"
                return "provider notice or unexpected schema; lookup unverified"

            probe(client, "Alpha Vantage", url, {"Accept": "application/json"}, lookup)

    if not key or not model or key == model:
        print("Purdue: private key and distinct model ID required")
    if not alpha_key:
        print("Alpha Vantage: private key required")
    if args.completion and listed_by:
        payload = json.dumps({"model": model, "messages": [{"role": "user",
                              "content": "Reply with the single word READY."}], "stream": False}).encode()

        def completion(body):
            reply = body["choices"][0]["message"]["content"]
            return f"completion received; expected reply: {reply.strip().upper().rstrip('.') == 'READY'}"

        probe(listed_by[0], "Purdue completion", PURDUE + "/chat/completions", headers, completion,
              data=payload, timeout=60)
    elif args.completion:
        print("Purdue completion skipped: no client verified the configured model in an authenticated model list.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
