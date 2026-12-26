"""Fetch the makers' own 3D files for the frost rig into vendor/ (kept out of git: the camera files are 30 MB each).

    python hardware/frost-rig/fetch_vendor.py
"""
import hashlib
import io
import pathlib
import subprocess
import zipfile

VENDOR = pathlib.Path(__file__).resolve().parent / "vendor"
FILES = [
    # Raspberry Pi's own model of Camera Module 3, standard and wide; lens faces -z, centred at x 14.4, y 12.5 mm.
    ("https://datasheets.raspberrypi.com/camera/camera-module-3-step.zip", "camera-module-3-step.zip",
     "b2e2026ea5322bddf1ddcbae97c094822ee9e0ca92d7bc5c748f60a8b5ef6683"),
    # Adafruit's own model of its SHT45 board (product 5665), from github.com/adafruit/Adafruit_CAD_Parts.
    ("https://raw.githubusercontent.com/adafruit/Adafruit_CAD_Parts/main/5665%20SHT45%20Sensor/5665%20SHT45%20Sensor.step",
     "sht45.step", "f6f24bd429aa5997f6192d4b78d74701f1b3a1600a8e082a0b1f754c172f1420"),
    # Raspberry Pi's drawing of the Pi 3A+ (there is no official 3D file); the model's board follows it.
    ("https://www.raspberrypi.org/app/uploads/2018/11/Raspberry_Pi_3A_mechanical-drawing.pdf", "pi3a-drawing.pdf",
     "2ce125eb83818f94b0f472d64a2acd1459d987ddf67ff346eedc298c0d5b7fe5"),
]


def main():
    VENDOR.mkdir(exist_ok=True)
    for url, name, sha in FILES:
        path = VENDOR / name
        if not path.exists():
            # curl, not urllib: one of the sites turns Python's downloader away.
            data = subprocess.run(["curl", "-sSfL", url], capture_output=True, check=True).stdout
            if hashlib.sha256(data).hexdigest() != sha:
                raise SystemExit(f"{name}: not the file this was written for (checksum differs); check {url}")
            path.write_bytes(data)
        if name.endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(path.read_bytes())) as z:
                for member in z.namelist():
                    if member.endswith(".stp") and not member.startswith("__MACOSX") and not (VENDOR / member).exists():
                        (VENDOR / pathlib.Path(member).name).write_bytes(z.read(member))
        print(f"have {name}")


if __name__ == "__main__":
    main()
