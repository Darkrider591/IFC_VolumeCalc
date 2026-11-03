"""
Tests for GOST profile database and mass calculator functions.
"""
import pytest
from src.core.gost_profiles import (
    GOST_PROFILES_DATABASE,
    get_profile_types,
    get_standards_for_type,
    get_profiles,
    calculate_profile_mass,
    calculate_plate_mass,
)


def test_database_structure():
    types = get_profile_types()
    assert len(types) > 0
    assert "Двутавр" in types
    assert "Швеллер" in types
    assert "Лист / Пластина" in types

    # Check standards for I-beams
    i_beam_stds = get_standards_for_type("Двутавр")
    assert len(i_beam_stds) >= 4
    assert any("57837-2017" in s for s in i_beam_stds)
    assert any("35087-2024" in s for s in i_beam_stds)
    assert any("СТО АСЧМ 20-93" in s for s in i_beam_stds)

    # Check profiles
    profiles = get_profiles("Двутавр", i_beam_stds[0])
    assert len(profiles) > 0
    first_profile = profiles[0]
    assert first_profile.mass_per_meter > 0


def test_calculate_profile_mass():
    # 20Б1 mass is 21.3 kg/m, length 12.0 m, count 2
    mass_one, mass_total = calculate_profile_mass(21.3, 12.0, quantity=2)
    assert mass_one == pytest.approx(255.6, rel=1e-3)
    assert mass_total == pytest.approx(511.2, rel=1e-3)


def test_calculate_plate_mass():
    # Plate: L=1000 mm, W=1000 mm, T=10 mm (1 m x 1 m x 10 mm = 0.01 m3)
    # Density 7850 kg/m3 -> 78.5 kg
    vol_m3, mass_one, mass_total = calculate_plate_mass(
        length_mm=1000.0,
        width_mm=1000.0,
        thickness_mm=10.0,
        quantity=1,
        density_kg_m3=7850.0,
    )
    assert vol_m3 == pytest.approx(0.01, rel=1e-5)
    assert mass_one == pytest.approx(78.5, rel=1e-3)
    assert mass_total == pytest.approx(78.5, rel=1e-3)

    # Multiple plates
    _, _, mass_total_5 = calculate_plate_mass(
        length_mm=1000.0,
        width_mm=1000.0,
        thickness_mm=10.0,
        quantity=5,
        density_kg_m3=7850.0,
    )
    assert mass_total_5 == pytest.approx(392.5, rel=1e-3)
