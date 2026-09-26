# Linux Installation Guide

This guide installs and runs the Traffic Control System on Raspberry Pi OS, Debian, Ubuntu, or a similar Linux distribution.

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
  xdg-utils \
  desktop-file-utils
```

Check the installed versions:

```bash
python3 --version
node --version
npm --version
```

The frontend requires Node.js 18 or newer.

## 2. Configure Hardware Permissions

Add the current Linux user to the video, serial, and I2C groups:

```bash
sudo usermod -aG video,dialout,i2c "$USER"
```

Restart the Raspberry Pi to apply the permissions:

```bash
sudo reboot
```

## 3. Enable I2C

Open the Raspberry Pi configuration utility:

```bash
sudo raspi-config
```

Select:

```text
Interface Options → I2C → Enable
```

Restart the Raspberry Pi if prompted.

## 4. Install the One-Click Desktop Launcher

Open a terminal in the project directory:

```bash
cd "/path/to/traffic-control-system"
chmod +x install-linux-launcher.sh
./install-linux-launcher.sh
```

This creates a **Traffic Control System** icon on the Linux desktop and an entry in the application menu.

Double-clicking the icon will:

- Create a Linux Python virtual environment.
- Install missing Python dependencies.
- Install missing frontend dependencies.
- Initialize the SQLite database.
- Start FastAPI on `127.0.0.1:8000`.
- Start the React dashboard on `127.0.0.1:5173`.
- Open the dashboard in the default browser.

Keep the launcher terminal window open while using the application. Closing it stops the backend and frontend.

The first launch can take several minutes because the dependencies must be installed. Later launches will be faster.

## 5. Check the Hardware

### MCP23017 GPIO Expanders

Run:

```bash
i2cdetect -y 1
```

The scan should show the configured addresses:

```text
20
21
```

These correspond to `0x20` and `0x21`.

### Raspberry Pi Pico or Pico 2

Connect the Pico through USB and run:

```bash
ls /dev/ttyACM*
```

A connected Pico normally appears as a device such as:

```text
/dev/ttyACM0
```

### USB Webcams

Connect the powered USB hub and webcams, then run:

```bash
v4l2-ctl --list-devices
```

Individual video devices can also be listed with:

```bash
ls /dev/video*
```

## 6. Open the Dashboard Manually

If the browser does not open automatically, visit:

```text
http://127.0.0.1:5173
```

The API documentation is available at:

```text
http://127.0.0.1:8000/docs
```

## 7. Optional Browser Installation

Raspberry Pi OS normally includes Chromium. If no browser is installed, run:

```bash
sudo apt install -y chromium
```

## Troubleshooting

### Windows Virtual Environment Was Copied to Linux

Do not use `backend/venv` if it was created on Windows. The Linux launcher creates a separate environment at:

```text
backend/.venv-linux
```

### Frontend Dependencies Were Copied from Windows

If npm reports platform-specific dependency errors, reinstall the frontend dependencies on Linux:

```bash
cd frontend
rm -rf node_modules
npm install
cd ..
```

### I2C Devices Are Not Detected

Check that I2C is enabled and that both MCP23017 boards have power, a common ground, and different hardware addresses.

### Pico Permission Denied

Confirm that the current user belongs to the `dialout` group:

```bash
groups
```

Log out and back in, or restart the Raspberry Pi, after changing group membership.

### Keep the Application Local

The one-click launcher binds both services to `127.0.0.1`, which limits access to the same Linux computer. Authentication and HTTPS should be added before exposing the backend to a network or the public internet.
