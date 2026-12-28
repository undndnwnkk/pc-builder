from enum import Enum

from pydantic import BaseModel, Field


class Socket(str, Enum):
    AM4 = "AM4"
    AM5 = "AM5"
    LGA1151 = "LGA1151"
    LGA1200 = "LGA1200"
    LGA1700 = "LGA1700"
    LGA1851 = "LGA1851"


class MemoryType(str, Enum):
    DDR4 = "DDR4"
    DDR5 = "DDR5"


class FormFactor(str, Enum):
    E_ATX = "E-ATX"
    ATX = "ATX"
    MICRO_ATX = "Micro-ATX"
    MINI_ITX = "Mini-ITX"


class PSUFormFactor(str, Enum):
    ATX = "ATX"
    SFX = "SFX"


class Component(BaseModel):
    id: str = Field(min_length=1, pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    name: str = Field(min_length=1)
    price: int = Field(gt=0)
    description: str


class CPU(Component):
    socket: Socket
    memory_types: list[MemoryType] = Field(min_length=1)
    cores: int = Field(ge=1)
    threads: int = Field(ge=1)
    base_clock_ghz: float = Field(gt=0, lt=20)
    tdp_w: int = Field(gt=0)
    has_integrated_graphics: bool


class Motherboard(Component):
    socket: Socket
    chipset: str
    form_factor: FormFactor
    memory_type: MemoryType
    ram_slots: int = Field(ge=1)
    max_memory_gb: int = Field(gt=0)
    max_memory_speed_mhz: int = Field(ge=1000)


class RAM(Component):
    memory_type: MemoryType
    module_capacity_gb: int = Field(gt=0)
    modules: int = Field(ge=1)
    speed_mhz: int = Field(ge=1000)

    @property
    def total_capacity_gb(self) -> int:
        return self.module_capacity_gb * self.modules


class GPU(Component):
    length_mm: int = Field(ge=100)
    tdp_w: int = Field(gt=0)
    recommended_psu_w: int = Field(gt=0)
    vram_gb: int = Field(gt=0)


class PSU(Component):
    wattage_w: int = Field(gt=0)
    form_factor: PSUFormFactor


class Case(Component):
    supported_motherboards: list[FormFactor] = Field(min_length=1)
    max_gpu_length_mm: int = Field(ge=100)
    supported_psu: list[PSUFormFactor] = Field(min_length=1)
