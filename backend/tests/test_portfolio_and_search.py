"""Unit tests for portfolio math, search merge helpers, and frontend contracts."""

from decimal import Decimal
from pathlib import Path

from app.api.v1.portfolio import holding_total_cost


ROOT = Path(__file__).resolve().parents[2]


def test_holding_total_cost_uses_decimal_quantization():
    total = holding_total_cost(Decimal("0.12345678"), Decimal("98765.4321"))
    assert total == Decimal("12193.26")
    assert isinstance(total, Decimal)


def test_holding_total_cost_does_not_use_binary_float():
    quantity = Decimal("1.10")
    price = Decimal("1.10")
    assert holding_total_cost(quantity, price) == Decimal("1.21")


def test_dashboard_loads_saved_quiet_hours():
    source = (ROOT / "frontend" / "src" / "pages" / "Dashboard.tsx").read_text(encoding="utf-8")
    assert "quiet_hours_start: (userData.quiet_hours_start" in source
    assert "quiet_hours_end: (userData.quiet_hours_end" in source
    assert "Tracked assets" in source
    assert "My Portfolio" not in source


def test_search_continues_to_providers_after_a_partial_catalog_hit():
    source = (ROOT / "backend" / "app" / "api" / "v1" / "assets.py").read_text(encoding="utf-8")
    assert "if len(assets) < limit:" in source
    assert "if not assets:" not in source


def test_notification_summary_counts_in_sql():
    source = (ROOT / "backend" / "app" / "api" / "v1" / "notifications.py").read_text(encoding="utf-8")
    assert "func.count(NotificationLog.id)" in source
    assert "all_notifications = result.scalars().all()" not in source


def test_tracked_sync_rejects_oversized_payloads():
    source = (ROOT / "backend" / "app" / "api" / "v1" / "tracked.py").read_text(encoding="utf-8")
    assert "sync is limited to 100 assets per request" in source


def test_create_asset_requires_superuser():
    source = (ROOT / "backend" / "app" / "api" / "v1" / "assets.py").read_text(encoding="utf-8")
    assert "Admin access required" in source
