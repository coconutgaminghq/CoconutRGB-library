# SUPPORT - what each RGB stack needs, does, and allows

This file is the "support files" part of the library: for every RGB stack on Windows, what has to be
installed on the machine, what it can and cannot control, the licence in one line, and the official
place to get it. No vendor binaries live in this repository, and none should ever be added.

Last checked: 1 January 2027. Links and versions go stale; the vendor's own page always wins.

---

## The two paths

**Path 1 - OpenRGB only (default).** One program the user installs, one socket to talk to. Covers
most motherboards, RAM, fans, coolers, keyboards, mice and many GPUs, from every brand, with no
vendor SDK in your app. This is what `CoconutRGB.OpenRGB` speaks, and it is the only path with no
licensing question at all.

**Path 2 - RGB.NET plus the vendor SDKs.** When a device is not in OpenRGB, or the user already runs
the vendor software and wants it respected, RGB.NET (LGPL-2.1) gives one .NET surface over the
vendor SDKs. Each provider needs that vendor's SDK DLL present on the machine.

Do not reimplement Path 2. RGB.NET is the library for it; this repo documents it and can hand a
frame to it, nothing more.

---

## The matrix

| Vendor / stack | What must be installed on the machine | What it covers | What it cannot do | Licence, one line | Official source |
|---|---|---|---|---|---|
| **OpenRGB** | OpenRGB 1.x, running, with **Enable SDK Server** ticked (Settings tab). Default `127.0.0.1:6742`. | 100+ controllers: MSI, ASUS, ASRock, Gigabyte motherboards, RAM, AIOs, fans, keyboards, mice, many GPUs, strips, DMX/E1.31. | Cannot touch a controller another program holds. Detection is per-device-model and occasionally misses new hardware. No vendor-specific effects (it sets colours and modes only). | GPL-2.0 (the app). Its SDK protocol is published for third-party clients, so a client library can carry any licence. | https://openrgb.org |
| **RGB.NET** | NuGet packages only: `RGB.NET.Core` plus the `RGB.NET.Devices.*` providers you want. | One surface + effects + layouts over Asus, Corsair (new and legacy), Cooler Master, Logitech, MSI, Razer, SteelSeries, OpenRGB, WLED, WS281X, DMX, Novation, Wooting, PicoPi. | It is a library, not a service: your app must reference each provider and handle the case where its vendor software is missing. Device lists for Logitech/Razer/SteelSeries are hardcoded, so unknown models need adding. | LGPL-2.1: use it as a dependency from closed code; publish changes you make to RGB.NET itself. | https://github.com/DarthAffe/RGB.NET |
| **ASUS Aura** | Armoury Crate / Aura with Lighting Service installed. Registers `Interop.AuraServiceLib.dll` in the GAC (RGB.NET's provider loads it from there). | Aura motherboards, keyboards, mice, GPUs. SDK v3.1 is COM-based with per-device HAL packages. | Only Aura devices. The SDK is installed, not shipped: a fresh PC with no Armoury Crate has nothing to talk to. | Proprietary, delivered as an installer. No redistribution grant published. | https://www.asus.com/microsite/aurareadydevportal/ |
| **Corsair iCUE** | iCUE 4.31 or newer, running. SDK DLLs from the iCUE SDK release (`iCUESDK_4.0.84.zip`, x64). | Corsair keyboards, mice, headsets, coolers, DRAM, fans, iCUE Link. Protocol v18. | Only Corsair devices, and only while iCUE is running. Third-party control must be allowed in iCUE's settings. | Proprietary EULA: royalty-free licence to **use**; "you may not transfer or assign all or any portion of the Software"; no reverse engineering. | https://github.com/CorsairOfficial/cue-sdk/releases and https://www.corsair.com/icue-dev |
| **MSI Mystic Light** | MSI Center / Mystic Light. SDK DLL `MysticLight_SDK.dll` (x64) next to your app. | MSI motherboards, GPUs, keyboards, mice, headsets. C++ and C#. | Only MSI devices. The reference document is v1.0.0.04 from September 2019, so newer devices are thinly documented. | Proprietary; the SDK reference document is stamped **Confidential**. | https://www.msi.com/Landing/mystic-light-rgb-gaming-pc/download (SDK zip: https://download.msi.com/uti_exe/Mystic_light_SDK.zip) |
| **Gigabyte RGB Fusion** | RGB Fusion / Gigabyte Control Center installed. | Motherboards, in Gigabyte's own words "the most advanced motherboard digital lighting system". RGB Fusion 2 also covers some GPUs, DRAM and coolers. | GPU support is not advertised and is unreliable through the SDK; community tools report it failing on graphics cards. The SDK page carries no version or date. | Proprietary, no published redistribution terms. | https://www.gigabyte.com/mb/rgb/sdk |
| **Logitech G (LIGHTSYNC)** | G HUB running. LED Illumination SDK 9.00 DLLs next to your app. | Logitech G keyboards, mice, headsets - but only models in the SDK's known list. | No device enumeration: the SDK cannot tell you what is connected, so you must know the model. Community reports compatibility problems between current G HUB and this SDK. | Proprietary, per Logitech's EULA; the SDK overview document is marked **Confidential**. | https://www.logitechg.com/en-us/innovation/developer-lab.html (zip: https://www.logitechg.com/sdk/LED_SDK_9.00.zip) |
| **Razer Chroma** | Razer Synapse 3 with Chroma apps enabled. The SDK lives inside Synapse and is not redistributed. | Razer peripherals plus 50+ "Chroma Connect" partner devices; also feeds Windows Dynamic Lighting. | Razer's own documentation now says the Chroma SDK is "no longer actively maintained", and developer.razer.com/chroma redirects to **WYVRN**, whose SDK is aimed at game studios and Razer Indie Lab. No device enumeration; known models only. | Proprietary. | https://doc.wyvrn.com/docs/chroma-sdk/ and https://www.wyvrn.com |
| **SteelSeries GameSense** | SteelSeries Engine / GG running. | SteelSeries keyboards, mice, headsets: illumination, OLED, haptics. | Nothing to link against - it is JSON over HTTP to the local Engine. Known zones only. | The docs repo carries no licence file; there is no binary to redistribute, so implementing the HTTP calls raises no licensing question. | https://github.com/SteelSeries/gamesense-sdk |
| **Cooler Master** | SDK DLLs (`SDKDLL.dll`, distributed as `CMSDK.dll` for x64). | Cooler Master keyboards, mice, coolers. | Only Cooler Master devices. The SDK download host (`templates.coolermaster.com`) did not respond when checked on 1 Jan 2027, so treat availability as unreliable. | Proprietary. | Cooler Master SDK page (currently unreachable) |
| **ASRock Polychrome** | Nothing: there is no public SDK. | Motherboard lighting, through OpenRGB, which drives Polychrome boards directly over SMBus (Nuvoton N76E885AT20 at 0x6A). | No official programmatic API exists; anything else is reverse engineering. | No SDK to license. | https://openrgb.org |
| **NZXT** | Nothing: there is no public SDK. | CAM controls NZXT devices; OpenRGB covers many of them. | No official API. Community libraries (NZXTSharp, NzxtRGB) are HID reverse engineering. | No SDK to license. | - |
| **HyperX** | Nothing: there is no public SDK. | NGENUITY controls HyperX devices; the USB protocol was reverse-engineered and merged into OpenRGB. | No official API. | No SDK to license. | - |
| **Windows Dynamic Lighting** | Windows 11, nothing else. Devices must implement the open HID LampArray standard. | Any LampArray-compliant keyboard, mouse, strip or accessory, through `Windows.Devices.Lights.LampArray` (WinRT). Razer advertises Dynamic Lighting support. | Only devices that implement LampArray. Most motherboards and RAM do not, so it complements OpenRGB rather than replacing it. | OS API, no licensing question at all. | https://learn.microsoft.com/en-us/windows/apps/develop/devices-sensors/lighting-dynamic-lamparray |
| **SignalRGB** | The SignalRGB app. | Its device plugins (JavaScript) add support inside SignalRGB. | Not a library: no public API for another app to drive it, and the app is closed source. | Proprietary. | https://docs.signalrgb.com/developer/ |

---

## The redistribution rule, plainly

Every vendor SDK above is proprietary. None of them grants the right to put its DLLs, headers or
documentation in a public repository. RGB.NET's own provider docs tell you to "pack the DLL with
your application" because that is what works technically; that is not the same as being allowed to.

The safe pattern, and what this library assumes:

1. Your repo contains only your own code.
2. At runtime you look for the vendor software the user already installed, and load its DLL from
   there. If it is absent, the adapter reports zero devices and a one-line reason. It never throws
   and never blocks the rest of the app.
3. You never commit a vendor DLL, header, SDK zip or copied document.
4. You keep vendor names out of your product name. Say "works with devices OpenRGB supports" and
   "optional adapters for installed vendor software".

---

## What to tell the user when a vendor is missing

Say which program to install and where to get it, from the table above. For the common cases:

- "Install OpenRGB and tick Enable SDK Server in its Settings tab."
- "For Corsair devices, iCUE has to be installed and running."
- "For Logitech, G HUB has to be running."
- "Only one program can hold a controller. Close MSI Center, Gigabyte Control Center or iCUE while
  OpenRGB is driving the board."
