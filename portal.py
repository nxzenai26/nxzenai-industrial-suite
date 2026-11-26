"""Local-only suite launchpad with bounded, read-only product health checks."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

PAGE = Path(__file__).with_name("index.html").read_bytes()
PRODUCTS = [
    ("docflow", "DocFlow", "Procurement evidence, matching and guarded approvals."),
    ("industrial-copilot", "Industrial Copilot", "Production KPIs, OEE, downtime and corrective actions."),
    ("inventoryiq", "InventoryIQ", "Stock ledger, demand, replenishment and integration reconciliation."),
    ("qualityvision", "QualityVision", "Reference-image comparison with independent human review."),
    ("knowledge-assistant", "Knowledge Assistant", "Lexical SOP retrieval with direct source evidence."),
    ("predictive-maintenance", "Predictive Maintenance", "Statistical machine-health anomalies, alerts and work orders."),
    ("energy-intelligence", "Energy Intelligence", "Meter intervals, demand, estimated cost and action tracking."),
    ("training-hub", "Industrial Training Hub", "Practical pathways, local evidence and competency review."),
]


def route_path(target):
    return target.partition("?")[0] or "/"


def product_ports():
    configured = os.getenv("NXZENAI_PRODUCT_PORTS", "")
    if configured:
        ports = [int(value.strip()) for value in configured.split(",")]
        if len(ports) != len(PRODUCTS):
            raise ValueError("NXZENAI_PRODUCT_PORTS must contain exactly eight ports")
        return ports
    return list(range(8101, 8109))


def product_status():
    host = os.getenv("NXZENAI_PRODUCT_HOST", "127.0.0.1")
    results = []
    for (product_id, name, description), port in zip(PRODUCTS, product_ports()):
        health_url = f"http://{host}:{port}/api/health"
        available = False
        try:
            request = Request(health_url, headers={"User-Agent": "NxZenAI-local-health/1.0"})
            with urlopen(request, timeout=0.45) as response:
                available = response.status == 200
        except (OSError, URLError, TimeoutError):
            pass
        results.append({
            "id": product_id,
            "name": name,
            "description": description,
            "port": port,
            "url": f"http://{host}:{port}",
            "available": available,
        })
    return {"products": results, "authentication": "Separate local accounts per product"}


class Handler(BaseHTTPRequestHandler):
    def send_content(self, content, content_type):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        path = route_path(self.path)
        if path in ("/", "/index.html"):
            self.send_content(PAGE, "text/html; charset=utf-8")
        elif path == "/health":
            self.send_content(b"OK", "text/plain; charset=utf-8")
        elif path == "/api/products":
            content = json.dumps(product_status(), separators=(",", ":")).encode()
            self.send_content(content, "application/json; charset=utf-8")
        else:
            self.send_error(404)

    def log_message(self, _format, *_args):
        return


if __name__ == "__main__":
    port = int(os.getenv("NXZENAI_PORTAL_PORT", "8100"))
    print(f"Suite launchpad: http://127.0.0.1:{port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
