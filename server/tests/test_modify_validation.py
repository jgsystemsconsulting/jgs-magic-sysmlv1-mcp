"""Empty unit id returns a status, never a bridge call (live run 2026-12-19)."""
from conftest import call_tool


def test_set_value_type_unit_empty_unit_id_is_status(srv, fake):
    out = call_tool(srv, "set_value_type_unit", {"element_id": "vt1", "unit_id": ""})
    assert out["status"] == "invalid_input"
    assert fake.methods_called("set_value_type_unit") == []
