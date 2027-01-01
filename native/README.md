# CoconutRGB native library

A Windows DLL that puts OpenRGB's device core inside your own process, with a plain
C API that any language can call. No OpenRGB program, no SDK server, no second process.

- `include/coconutrgb.h` - the C surface (devices, zones, colours, apply).
- `src/coconutrgb.cpp` - implementation on top of OpenRGB's `ResourceManager` and `RGBController`.
- `dotnet/` - C# binding (`CoconutRgb`) and a console probe (`CoconutRgb.Demo`).
- `CMakeLists.txt` - builds `coconutrgb.dll` together with OpenRGB's controller sources.

## Licence

GPL-2.0-or-later. This library is a derivative work of
[OpenRGB](https://gitlab.com/CalcProgrammer1/OpenRGB), so anything that links it and is
distributed has to be GPL-2.0-or-later as a whole. Qt is not used or linked.

## Build (Windows x64, MSVC)

Requires Visual Studio 2022 Build Tools with "Desktop development with C++", CMake 3.21+
and the .NET 8 SDK.

```powershell
# once: put OpenRGB's sources next to this file (or let CMake fetch the pinned commit)
git clone --depth 1 https://gitlab.com/CalcProgrammer1/OpenRGB.git vendor/openrgb

cmake -S . -B build -G "Visual Studio 17 2022" -A x64
cmake --build build --config Release --parallel

dotnet build dotnet/CoconutRgb.Demo/CoconutRgb.Demo.csproj -c Release
```

`build/Release/` then holds `coconutrgb.dll`, `coconutrgb.lib`, `coconutrgb.h` and the three
runtime DLLs that have to ship next to it (`hidapi-hotplug.dll`, `libusb-1.0.dll`,
`PawnIOLib.dll`).

## Run the probe

```powershell
dotnet run --project dotnet/CoconutRgb.Demo -c Release
dotnet run --project dotnet/CoconutRgb.Demo -c Release -- flash 0 0 255 0 0
```

Run it as Administrator: the motherboard and SMBus controllers need the PawnIO driver,
which OpenRGB's own code loads.
