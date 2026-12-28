import pytest

from pc_builder.tools import check_compatibility
from pc_builder.models import CPU, PSU, RAM, SSD, Case, Component, Cooler, FormFactor, MemoryType, Motherboard, PSUFormFactor, Socket, SSDFormFactor
from pc_builder.validator import Catalog, load_catalog
from pc_builder.repository import InMemoryRepo

def _create_components() -> dict[str, Component]:
    return {
        "cpus": CPU(id="cpu", name="cpu", price=100, description="test", socket=Socket.AM5, memory_types=[MemoryType.DDR5], cores=8, threads=16, base_clock_ghz=4.0, tdp_w=120, has_integrated_graphics=True),
        "motherboards": Motherboard(id="mb", name="mb", price=100, description="test", socket=Socket.AM5, chipset="B650", form_factor=FormFactor.ATX, memory_type=MemoryType.DDR5, ram_slots=4, max_memory_gb=128, max_memory_speed_mhz=6000, m2_slots=1),
        "rams": RAM(id="ram", name="ram", price=100, description="test", memory_type=MemoryType.DDR5, module_capacity_gb=16, modules=2, speed_mhz=6000),
        "cases": Case(id="case", name="case", price=100, description="test", supported_motherboards=[FormFactor.ATX], max_gpu_length_mm=300, supported_psu=[PSUFormFactor.ATX], max_cooler_height_mm=160),
        "psus": PSU(id="psu", name="psu", price=100, description="test", wattage_w=650, form_factor=PSUFormFactor.ATX),
        "coolers": Cooler(id="cooler", name="cooler", price=30, description="test", supported_sockets=[Socket.AM5], max_tdp_w=120, height_mm=160),
        "ssds": SSD(id="ssd", name="ssd", price=50, description="test", capacity_gb=1000, form_factor=SSDFormFactor.M2, read_speed_mb_s=5000),
    }

def _check_changed(category: str | None = None, **changes) -> dict:
    components = _create_components()
    if category is not None:
        components[category] = components[category].model_copy(update=changes)
    repo = InMemoryRepo(Catalog(components={name: [component] for name, component in components.items()}))
    return check_compatibility(repository=repo, cpu_id="cpu", motherboard_id="mb", ram_id="ram", case_id="case", psu_id="psu", cooler_id="cooler", ssd_id="ssd")

def test_check_compatibility_normal() -> None:
    repo = InMemoryRepo(load_catalog())
    res = check_compatibility(repository=repo, cpu_id="cpu-13600k", motherboard_id="mb-b760m-ds3h-ddr4", ram_id="ram-lpx-ddr4-3200-16", case_id="case-h5-flow", psu_id="psu-rm850x", cooler_id="cooler-ak400", ssd_id="ssd-nv3-1tb", gpu_id="gpu-rx7800xt")
    assert res["compatible"] == True, "compatible, but in function non-compatible"
    assert len(res["problems"]) == 0, "there is no problems"
    assert res["total_price"] == 1221, "invalid total_price amount"

def test_check_compatibility_unknown_id() -> None:
    repo = InMemoryRepo(load_catalog())
    with pytest.raises(ValueError):
        check_compatibility(repository=repo, cpu_id="cpu-13600k", motherboard_id="mb-b760m-ds3h-ddr4", ram_id="ram-lpx-ddr4-3200-16", case_id="12345", psu_id="psu-rm850x", cooler_id="cooler-ak400", ssd_id="ssd-nv3-1tb", gpu_id="gpu-rx7800xt")

def test_check_compatibility_unrelated_components() -> None:
    repo = InMemoryRepo(load_catalog())
    res = check_compatibility(repository=repo, cpu_id="cpu-7800x3d", motherboard_id="mb-b760m-ds3h-ddr4", ram_id="ram-lpx-ddr4-3200-16", case_id="case-h5-flow", psu_id="psu-rm850x", cooler_id="cooler-ak400", ssd_id="ssd-nv3-1tb", gpu_id="gpu-rx7800xt")
    assert len(res["problems"]) == 2, "not enough problems, must be memory_type and sockets"

def test_check_compatibility_without_gpu() -> None:
    repo = InMemoryRepo(load_catalog())
    res = check_compatibility(repository=repo, cpu_id="cpu-13600k", motherboard_id="mb-b760m-ds3h-ddr4", ram_id="ram-lpx-ddr4-3200-16", case_id="case-h5-flow", psu_id="psu-rm850x", cooler_id="cooler-ak400", ssd_id="ssd-nv3-1tb")
    assert res["compatible"], "compatible, but in function non-compatible"

def test_check_compatibility_without_graphics() -> None:
    repo = InMemoryRepo(load_catalog())
    res = check_compatibility(repository=repo, cpu_id="cpu-5600x", motherboard_id="mb-b760m-ds3h-ddr4", ram_id="ram-lpx-ddr4-3200-16", case_id="case-h5-flow", psu_id="psu-rm850x", cooler_id="cooler-ak400", ssd_id="ssd-nv3-1tb")
    assert len(res["problems"]) == 2, "cpu without integrated graphics"

def test_check_compatibility_cooler_and_ssd_fit_exactly() -> None:
    res = _check_changed()
    assert res["compatible"], "limits equal to values must be compatible"
    assert res["total_price"] == 580, "cooler and ssd prices must be in total_price"

def test_check_compatibility_cooler_socket() -> None:
    res = _check_changed("coolers", supported_sockets=[Socket.AM4, Socket.LGA1700])
    assert not res["compatible"]
    assert any("cooler doesn't support cpu socket" in p and "AM5" in p and "AM4 LGA1700" in p for p in res["problems"])

def test_check_compatibility_cooler_tdp() -> None:
    res = _check_changed("coolers", max_tdp_w=119)
    assert not res["compatible"]
    assert any("cooler is too weak" in p and "119" in p and "120" in p for p in res["problems"])

def test_check_compatibility_cooler_height() -> None:
    res = _check_changed("coolers", height_mm=161)
    assert not res["compatible"]
    assert any("cooler is too tall" in p and "161" in p and "160" in p for p in res["problems"])

def test_check_compatibility_no_m2_slots() -> None:
    res = _check_changed("motherboards", m2_slots=0)
    assert not res["compatible"]
    assert any("no m.2 slot" in p and "M.2" in p and "slots: 0" in p for p in res["problems"])

def test_check_compatibility_sata_ssd_without_m2_slots() -> None:
    components = _create_components()
    components["motherboards"] = components["motherboards"].model_copy(update={"m2_slots": 0})
    components["ssds"] = components["ssds"].model_copy(update={"form_factor": SSDFormFactor.SATA_2_5})
    repo = InMemoryRepo(Catalog(components={name: [component] for name, component in components.items()}))
    res = check_compatibility(repository=repo, cpu_id="cpu", motherboard_id="mb", ram_id="ram", case_id="case", psu_id="psu", cooler_id="cooler", ssd_id="ssd")
    assert res["compatible"], "2.5 ssd doesn't need m.2 slot"
