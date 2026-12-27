import pytest

from pc_builder.tools import check_compatibility
from pc_builder.validator import load_catalog

def test_check_compatibility_normal() -> None:
    catalog = load_catalog()
    res = check_compatibility(catalog=catalog, cpu_id="cpu-13600k", motherboard_id="mb-b760m-ds3h-ddr4", ram_id="ram-lpx-ddr4-3200-16", case_id="case-h5-flow", psu_id="psu-rm850x", gpu_id="gpu-rx7800xt")
    assert res["compatible"] == True, "compatible, but in function non-compatible"
    assert len(res["problems"]) == 0, "there is no problems"
    assert res["total_price"] == 1124, "invalid total_price amount"

def test_check_compatibility_unknown_id() -> None:
    catalog = load_catalog()
    with pytest.raises(ValueError):
        check_compatibility(catalog=catalog, cpu_id="cpu-13600k", motherboard_id="mb-b760m-ds3h-ddr4", ram_id="ram-lpx-ddr4-3200-16", case_id="12345", psu_id="psu-rm850x", gpu_id="gpu-rx7800xt")

def test_check_compatibility_unrelated_components() -> None:
    catalog = load_catalog()
    res = check_compatibility(catalog=catalog, cpu_id="cpu-7800x3d", motherboard_id="mb-b760m-ds3h-ddr4", ram_id="ram-lpx-ddr4-3200-16", case_id="case-h5-flow", psu_id="psu-rm850x", gpu_id="gpu-rx7800xt")
    assert len(res["problems"]) == 2, "not enough problems, must be memory_type and sockets"

def test_check_compatibility_without_gpu() -> None:
    catalog = load_catalog()
    res = check_compatibility(catalog=catalog, cpu_id="cpu-13600k", motherboard_id="mb-b760m-ds3h-ddr4", ram_id="ram-lpx-ddr4-3200-16", case_id="case-h5-flow", psu_id="psu-rm850x")
    assert res["compatible"], "compatible, but in function non-compatible"

def test_check_compatibility_without_graphics() -> None:
    catalog = load_catalog()
    res = check_compatibility(catalog=catalog, cpu_id="cpu-5600x", motherboard_id="mb-b760m-ds3h-ddr4", ram_id="ram-lpx-ddr4-3200-16", case_id="case-h5-flow", psu_id="psu-rm850x")
    assert len(res["problems"]) == 2, "cpu without integrated graphics"