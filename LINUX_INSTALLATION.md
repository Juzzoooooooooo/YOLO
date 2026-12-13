# Linux Installation Guide (Raspberry Pi 4B)

This guide installs and runs the Traffic Control System on a Raspberry Pi 4B
running Raspberry Pi OS (64-bit, Bookworm or Bullseye).  It also works on
Debian/Ubuntu x86-64.

---

## 1. Install System Packages

Open a terminal and run:

```bash
sudo apt update
sudo apt install -y \
  python3 \
  python3-venv \
  python3-pip \
  nodejs \
  npm \
  git \
  i2c-tools \
  v4l-utils \
  libgl1 \
  libglib2.0-0 \
  libgstreamer1.0-0 \
  libgstreamer-plugins-base1.0-0 \
  xdg-utils \
  desktop-file-utils
```

> **Why these packages?**  
> `libgl1`, `libglib2.0-0`, `libgstreamer*` are required by
> `opencv-python-headless` on ARM64.  Without them, `import cv2` fails
> with a missing shared library error even after a successful pip install.

Check versions:

```bash
python3 --version   # must be 3.9 or newer
node --version      # must be 18 or newer
npm --version
```

If Node.js is older than 18, install the current LTS:

```bash
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt install -y nodejs
```

---

## 2. Configure Hardware Permissions

Add the current user to the `video`, `dialout`, and `i2c` groups:

```bash
sudo usermod -aG video,dialout,i2c "$USER"
```

**Restart the Raspberry Pi** to apply the new group membership:

```bash
sudo reboot
```

> Without these groups:  
> - `video` → cameras return "Permission denied"  
> - `dialout` → Pico serial port returns "Permission denied"  
> - `i2c` → MCP23017 I2C returns "Permission denied"

---

## 3. Enable I2C

```bash
sudo raspi-config
```

Select:

```
Interface Options → I2C → Enable
```

Restart if prompted.

---

## 4. Clone the Project

```bash
cd ~
git clone https://github.com/Juzzoooooooooo/YOLO.git
cd YOLO/YOLO
```

---

## 5. Run the One-Click Launcher

```bash
chmod +x launch-linux-app.sh
./launch-linux-app.sh
```

The launcher will automatically:

1. Create a Python virtual environment at `backend/.venv-linux`
2. Install Python packages using **piwheels.org** (pre-built ARM64 wheels —
   no source compilation needed, install takes ~2 minutes instead of 1+ hour)
3. Fall back to the system OpenCV if piwheels fails
4. Install frontend Node dependencies
5. Create the `backend/logs/` directory
6. Initialize the SQLite database
7. Start the FastAPI backend on `127.0.0.1:8000`
8. Start the React dashboard on `127.0.0.1:5173`
9. Open the dashboard in the browser

Keep the terminal window open while using the system.  
Press **Ctrl+C** to stop both servers.

> **First launch** will take a few minutes while packages download.  
> Subsequent launches start in under 10 seconds.

---

## 6. Install the Desktop Icon (Optional)

```bash
chmod +x install-linux-launcher.sh
./install-linux-launcher.sh
```

This creates a **Traffic Control System** shortcut on the desktop and in
the application menu.  Double-click it to launch without opening a terminal.

---

## 7. Verify Hardware

### MCP23017 GPIO Expanders

```bash
i2cdetect -y 1
```

Expected output — both expanders visible:

```
     0  1  2  3  4  5  6  7  8  9  a  b  c  d  e  f
20: 20 -- -- -- -- -- -- -- -- -- -- -- -- -- -- --
21: -- 21 -- -- -- -- -- -- -- -- -- -- -- -- -- --
```

### Raspberry Pi Pico

```bash
ls /dev/ttyACM*
```

A connected Pico normally shows as `/dev/ttyACM0`.

### USB Webcams

```bash
v4l2-ctl --list-devices
```

Each physical camera will show its `/dev/videoN` node. Note the index
numbers — these are what you enter in the Vehicle Detection page.

---

## 8. Access the Dashboard

| Service | URL |
|---|---|
| Dashboard | http://127.0.0.1:5173 |
| API | http://127.0.0.1:8000 |
| API docs | http://127.0.0.1:8000/docs |

To access from another device on the same network, replace `127.0.0.1`
with the Pi's IP address (run `hostname -I` to find it).

---

## Troubleshooting

### `import cv2` fails — missing shared library

```bash
sudo apt install -y libgl1 libglib2.0-0 libgstreamer1.0-0 libgstreamer-plugins-base1.0-0
```

Then delete the venv and re-run the launcher:

```bash
rm -rf backend/.venv-linux
./launch-linux-app.sh
```

### pip install fails / takes too long

The launcher uses piwheels.org for pre-built ARM64 wheels.  If that also
fails, install OpenCV via apt and let the launcher use the system package:

```bash
sudo apt install -y python3-opencv
./launch-linux-app.sh
```

### Camera not found / `cv2.VideoCapture` returns nothing

Check the camera is detected:

```bash
v4l2-ctl --list-devices
```

If `/dev/video0` is listed but the app says no camera, verify group membership:

```bash
groups   # must include 'video'
```

If `video` is missing, run `sudo usermod -aG video "$USER"` and reboot.

### Pico — `Permission denied` on `/dev/ttyACM0`

```bash
groups   # must include 'dialout'
sudo usermod -aG dialout "$USER"
sudo reboot
```

### I2C — `Remote I/O error` or `OSError: [Errno 121]`

- Confirm I2C is enabled: `sudo raspi-config → Interface Options → I2C`
- Confirm both MCP23017 boards are powered and address pins are wired correctly
- Run `i2cdetect -y 1` — both `0x20` and `0x21` must appear

### Windows venv was copied to the Pi

Do not use `backend/venv` — it was built for Windows x86-64 and will not
work on ARM64.  The launcher always uses `backend/.venv-linux`.

### Frontend `node_modules` was copied from Windows

```bash
cd frontend
rm -rf node_modules
npm install
```

### Backend starts but cameras show index 22 or similar

V4L2 creates metadata nodes alongside each physical camera
(e.g. `/dev/video0` = camera, `/dev/video1` = metadata node for the same
camera).  The app automatically probes only indexes 0–7 and skips any node
that does not deliver a real video frame, so ghost indexes like `/dev/video22`
are ignored automatically.
