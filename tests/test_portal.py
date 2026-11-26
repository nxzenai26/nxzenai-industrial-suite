import json
from unittest.mock import MagicMock, patch

import portal


def test_root_route_ignores_browser_query_parameters():
    assert portal.route_path("/") == "/"
    assert portal.route_path("/?utm_source=chatgpt.com") == "/"
    assert portal.route_path("/api/products?refresh=1") == "/api/products"


def test_product_catalog_has_eight_products_and_separate_auth_disclosure():
    response = MagicMock(status=200)
    response.__enter__.return_value = response
    with patch.object(portal, "urlopen", return_value=response):
        result = portal.product_status()
    assert len(result["products"]) == 8
    assert all(item["available"] for item in result["products"])
    assert result["authentication"] == "Separate local accounts per product"


def test_unavailable_product_does_not_expose_internal_error():
    with patch.object(portal, "urlopen", side_effect=OSError("secret internal detail")):
        result = portal.product_status()
    serialized = json.dumps(result)
    assert all(not item["available"] for item in result["products"])
    assert "secret internal detail" not in serialized
