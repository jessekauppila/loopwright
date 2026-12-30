import pi_setup

GOOD = {"model": "Raspberry Pi 3 Model A Plus Rev 1.0", "os": "Debian GNU/Linux 12 (bookworm)", "bits": "64",
        "memory_mb": "416", "free_gb": "24", "cameras": "Available cameras\n-----------------\n0 : imx219 [3280x2464]",
        "picamera2": "yes", "tailscale": "", "clock": "yes"}


def test_a_ready_pi_has_nothing_to_fix():
    assert pi_setup.problems(GOOD) == []


def test_each_thing_in_the_way_is_named_with_what_to_do():
    said = dict(pi_setup.problems(GOOD | {"cameras": "No cameras available!", "picamera2": "ModuleNotFoundError",
                                          "free_gb": "1"}))
    assert said["picamera2 is missing"] == "install"
    assert "reseat" in said["no camera found"] and "only 1 GB free" in said


def test_an_unreachable_pi_says_how_to_reach_it():
    class Failed:
        returncode, stdout = 255, ""
    try:
        pi_setup.look("jesse@nowhere", run=lambda *a, **k: Failed())
    except SystemExit as e:
        assert "ssh-copy-id jesse@nowhere" in str(e)
    else:
        raise AssertionError("should have stopped")
