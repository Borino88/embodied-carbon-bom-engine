"""Core package for embodied carbon and circular recovery calculations."""

from src.bom_carbon.catalog import MATERIAL_CATALOG, MaterialFactor
from src.bom_carbon.engine import BomLineInput, assess_bom

__all__ = ["MATERIAL_CATALOG", "MaterialFactor", "BomLineInput", "assess_bom"]
