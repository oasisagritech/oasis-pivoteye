import numpy as np
import pytest

from pivoteye.thermal_window import band_radiance, correct, transmission


def test_band_radiance_rises_with_temperature():
    r = band_radiance(np.array([-20.0, 0.0, 25.0, 60.0]))
    assert np.all(np.diff(r) > 0)


def test_no_window_is_identity():
    t = np.array([[12.0, 30.0], [45.5, -5.0]], dtype=np.float32)
    assert np.allclose(correct(t, 1.0, 25.0), t)


def test_correct_inverts_the_window_model():
    true = np.array([18.0, 26.0, 34.0, 48.0])
    tau, win = 0.75, 30.0
    seen = band_radiance(true) * tau + (1 - tau) * band_radiance(np.array(win))
    # what the camera reports: the temperature whose radiance equals what it saw
    grid = np.linspace(-40, 150, 20001)
    observed = np.interp(seen, band_radiance(grid), grid)
    assert np.allclose(correct(observed, tau, win), true, atol=0.02)


def test_object_at_window_temperature_is_unchanged():
    assert correct(np.array([30.0]), 0.6, 30.0)[0] == pytest.approx(30.0, abs=0.01)


def test_transmission_from_open_and_film_readings():
    tau, win, target = 0.8, 24.0, 55.0
    seen = tau * band_radiance(np.array(target)) + (1 - tau) * band_radiance(np.array(win))
    grid = np.linspace(-40, 150, 20001)
    film_c = float(np.interp(seen, band_radiance(grid), grid))
    assert transmission(target, film_c, win) == pytest.approx(0.8, abs=0.005)


def test_transmission_needs_a_target_warmer_than_the_window():
    with pytest.raises(ValueError, match="warmer"):
        transmission(26.0, 25.8, 25.0)


def test_correct_rejects_bad_transmission():
    for bad in (0.0, -0.1, 1.2):
        with pytest.raises(ValueError, match="transmission"):
            correct(np.array([30.0]), bad, 25.0)


def test_window_check_offline(capsys):
    import importlib.util, pathlib
    spec = importlib.util.spec_from_file_location(
        "window_check", pathlib.Path(__file__).parents[1] / "scripts" / "window_check.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    tau, win, target = 0.8, 24.0, 60.0
    seen = tau * band_radiance(np.array(target)) + (1 - tau) * band_radiance(np.array(win))
    grid = np.linspace(-40, 150, 20001)
    film = float(np.interp(seen, band_radiance(grid), grid))
    mod.main(["--open", str(target), "--film", f"{film:.3f}", "--air", str(win)])
    out = capsys.readouterr().out
    assert "Film transmission: 0.800" in out and "thermal_window_transmission: 0.800" in out
    with pytest.raises(SystemExit):
        mod.main(["--open", "30", "--film", "29", "--air", "25"])


def test_transmission_rejects_non_finite_readings():
    for args in ((float("nan"), 50.0, 24.0), (60.0, float("nan"), 24.0), (60.0, 50.0, float("nan"))):
        with pytest.raises(ValueError, match="finite"):
            transmission(*args)


def test_suggest_offset():
    import importlib.util, pathlib
    spec = importlib.util.spec_from_file_location(
        "window_check", pathlib.Path(__file__).parents[1] / "scripts" / "window_check.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    corrected, offset = mod.suggest_offset(30.0, 1.0, 25.0, 28.8)
    assert corrected == pytest.approx(30.0) and offset == pytest.approx(-1.2)
