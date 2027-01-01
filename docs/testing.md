# Test it on the real machine

Ten minutes at the PC. Do these in order; each step tells you what a pass looks like.

## 1. Close the other RGB programs

Right-click each of these in the system tray and exit it: **MSI Center**, **Gigabyte Control
Center**, **iCUE**, **Armoury Crate**. Only one program can own a controller at a time, and these
grab the motherboard the moment Windows starts.

## 2. Install OpenRGB and switch on its server

1. Download OpenRGB from https://openrgb.org and install it.
2. Open it. If Windows asks about a driver or a device, allow it.
3. Go to the **Settings** tab, tick **Enable SDK Server**, leave the port at **6742**, click Apply.
4. Close OpenRGB and open it again.

**Pass:** the **Devices** tab lists your motherboard, the RAM, and anything else OpenRGB found.
Note the names - you will compare them in step 5.

If that tab is empty, stop here: the library cannot see what OpenRGB cannot see. Jump to
"Nothing detected" below.

## 3. Install Python and the package

Python 3.10 or newer. Then, in the folder you unpacked:

```bash
pip install -e .
```

**Pass:** no errors, and `python -c "import coconut_rgb; print(coconut_rgb.__version__)"` prints
`0.1.0`.

## 4. List what the library sees

```bash
python tools/check.py
```

**Pass:** it prints the same devices OpenRGB showed, with LED counts and zone names, and no error
line. It prints `nothing detected` and a reason if the server is not reachable.

## 5. Run an effect

```bash
python tools/check.py --effect rainbow --seconds 10
```

**Pass:** the case fans and any other OpenRGB-controlled lights run a rainbow for ten seconds, then
go dark. Try `--effect solid --color 00A0FF` for a steady colour.

---

## Nothing detected

Work down this list; each line rules out one cause.

1. **OpenRGB itself showed no devices.** Close MSI Center / GCC / iCUE / Armoury Crate again - they
   restart themselves and re-grab the board. Then run OpenRGB as administrator once. If it still
   shows nothing, check your exact board model on OpenRGB's supported-devices list; if it is not
   there, the board needs the vendor software instead and this library cannot help.
2. **OpenRGB shows devices, the library shows none.** The SDK server is off, or on another port.
   In OpenRGB: Settings, Enable SDK Server, port 6742, Apply, restart OpenRGB. To confirm from a
   terminal: `netstat -an | findstr 6742` should show something listening.
3. **The library lists devices but the lights do not change.** Another program is still holding the
   controller, or the device is sitting in a vendor mode. Close the vendor apps and try again. If a
   single device ignores you (usually the graphics card logo), OpenRGB does not cover that model -
   keep the vendor software for it and let OpenRGB drive everything else.
4. **It worked, then stopped.** Something restarted a vendor service. Close it, then call
   `runner.refresh()` again to reconnect.

## What to send back

The output of step 4 - device names, LED counts and zone names - and whether step 5 changed the
lights. That tells us what OpenRGB covers on your board and whether the model needs adjusting for
your fans.
