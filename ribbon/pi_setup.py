"""Get a camera Pi ready from this computer, with nothing typed on the Pi but its password.

    python ribbon/pi_setup.py jesse@ribboncam            check it, install what is missing, then take.py --check
    python ribbon/pi_setup.py jesse@ribboncam --snap     also bring back one picture, to see what the camera sees

Before this, the card. In Raspberry Pi Imager (learned the hard way on the sunset cameras, May 2026):
  - OS: Raspberry Pi OS Lite (64-bit). It is under "Raspberry Pi OS (other)"; the one on the first menu is the
    desktop, which is too much for 512 MB.
  - Settings: hostname (ribboncam, ribboncam2, ...), user jesse, wifi AND its country (left blank, wifi fails with
    no message), SSH on with this computer's public key, so no password is asked over SSH.
Then plug the camera in with the power off, boot, wait two minutes, and run this.

Everything runs over SSH as single short commands: pasting many lines into a Pi's shell broke on the sunset cameras
(wrapped lines, heredocs that never ended), and so did nano from Ghostty (TERM=xterm-ghostty is unknown to the Pi).
The one step that needs the Pi's password is the install, and it asks for it itself.
"""
import argparse
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ASK = {"model": "tr -d '\\0' < /proc/device-tree/model",
       "os": ". /etc/os-release && echo $PRETTY_NAME",
       "bits": "getconf LONG_BIT",
       "memory_mb": "awk '/MemTotal/ {print int($2/1024)}' /proc/meminfo",
       "free_gb": "df -BG --output=avail $HOME | tail -1 | tr -dc 0-9",
       "cameras": "(rpicam-hello --list-cameras || libcamera-hello --list-cameras) 2>&1 | head -12",
       "picamera2": "python3 -c 'import picamera2' 2>&1 && echo yes",
       "tailscale": "(tailscale ip -4 2>/dev/null | head -1) || true",
       "clock": "timedatectl show -p NTPSynchronized --value 2>/dev/null"}


def over(pi, command, tty=False):
    return ["ssh", *(["-t"] if tty else ["-o", "BatchMode=yes"]), "-o", "ConnectTimeout=10", pi, command]


def look(pi, run=subprocess.run):
    """What the Pi says about itself: {name: text}. Raises SystemExit, with what to do, if it cannot be reached."""
    if run(over(pi, "true"), capture_output=True, text=True).returncode:
        raise SystemExit(f"Could not reach {pi} without a password. Is it on and on the wifi? Try:   ssh {pi}\n"
                         f"If that asks for a password, give it this computer's key once:   ssh-copy-id {pi}")
    return {k: run(over(pi, c), capture_output=True, text=True).stdout.strip() for k, c in ASK.items()}


def problems(seen):
    """What stands between this Pi and filming: [(what is wrong, what to do)]. An empty list means ready."""
    out = []
    if "desktop" in seen["os"].lower() or (seen["memory_mb"].isdigit() and int(seen["memory_mb"]) < 400):
        out.append(("very little memory free for filming", "use Raspberry Pi OS Lite"))
    if seen["bits"] != "64" and "Zero W" not in seen["model"]:
        out.append(("a 32-bit system", "re-flash with Raspberry Pi OS Lite (64-bit)"))
    if "Available cameras" not in seen["cameras"] or "No cameras" in seen["cameras"]:
        out.append(("no camera found", "power off, reseat the ribbon cable at both ends (contacts toward the "
                                       "board's contacts), and boot again"))
    if not seen["picamera2"].endswith("yes"):
        out.append(("picamera2 is missing", "install"))
    if seen["free_gb"].isdigit() and int(seen["free_gb"]) < 2:
        out.append((f"only {seen['free_gb']} GB free", "a bigger card, or clear ribbon-takes on the Pi"))
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("pi", help="as you would ssh to it: jesse@ribboncam")
    p.add_argument("--snap", action="store_true", help="bring back one picture to runs/")
    a = p.parse_args()
    seen = look(a.pi)
    print(f"{seen['model']}, {seen['os']} ({seen['bits']}-bit), {seen['memory_mb']} MB, {seen['free_gb']} GB free")
    print("  cameras: " + (seen["cameras"].replace("\n", "\n           ") or "none listed"))
    print(f"  clock set from the network: {seen['clock'] or 'unknown'};  tailscale: {seen['tailscale'] or 'not on it'}")
    bad = problems(seen)
    if any(fix == "install" for _, fix in bad):
        print("\nInstalling picamera2. The Pi will ask for its password.")
        subprocess.run(over(a.pi, "sudo apt-get update && sudo apt-get install -y python3-picamera2", tty=True))
        seen = look(a.pi)
        bad = problems(seen)
    for wrong, fix in bad:
        print(f"  NOT READY: {wrong}. {fix[0].upper() + fix[1:]}.")
    if bad:
        raise SystemExit(1)
    if a.snap:
        out = HERE / "runs" / f"{a.pi.split('@')[-1]}-snap.jpg"
        out.parent.mkdir(exist_ok=True)
        with open(out, "wb") as f:
            ok = subprocess.run(over(a.pi, "rpicam-still -n -t 800 --width 1280 --height 960 -o -"), stdout=f,
                                stderr=subprocess.DEVNULL).returncode == 0
        print(f"  picture: {out}" if ok and out.stat().st_size else "  the picture did not come back")
    print("\nReady. Now the camera program's own check:")
    sys.stdout.flush()
    raise SystemExit(subprocess.run([sys.executable, str(HERE / "take.py"), "--pi", a.pi, "--check"]).returncode)


if __name__ == "__main__":
    main()
