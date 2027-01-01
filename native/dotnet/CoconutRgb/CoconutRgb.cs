using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Text;

namespace CoconutRgb;

/// <summary>Mirror of the native crgb_device struct.</summary>
[StructLayout(LayoutKind.Sequential)]
public unsafe struct CrgbDeviceNative
{
    public const int NameMax = 256;
    public int Index;
    public fixed byte Name[NameMax];
    public fixed byte Vendor[NameMax];
    public fixed byte Description[NameMax];
    public fixed byte Location[NameMax];
    public int ZoneCount;
    public int LedCount;
}

/// <summary>Mirror of the native crgb_zone struct.</summary>
[StructLayout(LayoutKind.Sequential)]
public unsafe struct CrgbZoneNative
{
    public int Index;
    public fixed byte Name[CrgbDeviceNative.NameMax];
    public int LedCount;
    public int Type;
    public int MatrixHeight;
    public int MatrixWidth;
}

public enum RgbZoneType
{
    Single = 0,
    Linear = 1,
    Matrix = 2,
    Segmented = 6,
}

public sealed record RgbZone(int Index, string Name, int LedCount, RgbZoneType Type, int MatrixWidth, int MatrixHeight);

public sealed record RgbDevice(int Index, string Name, string Vendor, string Description, string Location, int LedCount, IReadOnlyList<RgbZone> Zones);

public static class CoconutRgbLibrary
{
    private const string Lib = "coconutrgb";

    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    private static extern int crgb_init();

    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    private static extern int crgb_start_detection();

    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    private static extern int crgb_detection_done();

    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    private static extern int crgb_detection_percent();

    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    private static extern void crgb_shutdown();

    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    private static extern IntPtr crgb_last_error();

    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    private static extern int crgb_device_count();

    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    private static extern int crgb_get_device(int deviceIndex, out CrgbDeviceNative device);

    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    private static extern int crgb_zone_count(int deviceIndex);

    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    private static extern int crgb_get_zone(int deviceIndex, int zoneIndex, out CrgbZoneNative zone);

    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    private static extern int crgb_set_zone_color(int deviceIndex, int zoneIndex, byte r, byte g, byte b);

    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    private static extern int crgb_set_zone_colors(int deviceIndex, int zoneIndex, byte[] rgb, int count);

    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    private static extern int crgb_set_device_colors(int deviceIndex, byte[] rgb, int count);

    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    private static extern int crgb_apply(int deviceIndex);

    [DllImport(Lib, CallingConvention = CallingConvention.Cdecl)]
    private static extern int crgb_flash_zone(int deviceIndex, int zoneIndex, byte r, byte g, byte b);

    public static string LastError()
    {
        IntPtr p = crgb_last_error();
        return p == IntPtr.Zero ? string.Empty : Marshal.PtrToStringUTF8(p) ?? string.Empty;
    }

    private static void Check(int status, [CallerMemberName] string caller = "")
    {
        if (status < 0)
        {
            throw new CoconutRgbException($"{caller} failed ({status}): {LastError()}");
        }
    }

    /// <summary>Starts the core and runs device detection. Blocks for a few seconds.</summary>
    public static void Init() => Check(crgb_init());

    public static void StartDetection() => Check(crgb_start_detection());

    public static bool DetectionDone => crgb_detection_done() == 1;

    public static int DetectionPercent => crgb_detection_percent();

    public static void Shutdown() => crgb_shutdown();

    public static int DeviceCount => Math.Max(0, crgb_device_count());

    public static RgbDevice GetDevice(int deviceIndex)
    {
        Check(crgb_get_device(deviceIndex, out CrgbDeviceNative d));

        var zones = new List<RgbZone>();
        int zoneCount = crgb_zone_count(deviceIndex);
        for (int i = 0; i < zoneCount; i++)
        {
            Check(crgb_get_zone(deviceIndex, i, out CrgbZoneNative z));
            zones.Add(new RgbZone(z.Index, ReadString(z.Name, CrgbDeviceNative.NameMax), z.LedCount,
                (RgbZoneType)z.Type, z.MatrixWidth, z.MatrixHeight));
        }

        return new RgbDevice(d.Index, ReadString(d.Name, CrgbDeviceNative.NameMax),
            ReadString(d.Vendor, CrgbDeviceNative.NameMax),
            ReadString(d.Description, CrgbDeviceNative.NameMax),
            ReadString(d.Location, CrgbDeviceNative.NameMax),
            d.LedCount, zones);
    }

    public static IReadOnlyList<RgbDevice> GetDevices()
    {
        var list = new List<RgbDevice>(DeviceCount);
        for (int i = 0; i < DeviceCount; i++)
        {
            list.Add(GetDevice(i));
        }
        return list;
    }

    public static void SetZoneColor(int deviceIndex, int zoneIndex, byte r, byte g, byte b)
        => Check(crgb_set_zone_color(deviceIndex, zoneIndex, r, g, b));

    public static void SetZoneColors(int deviceIndex, int zoneIndex, byte[] rgb)
        => Check(crgb_set_zone_colors(deviceIndex, zoneIndex, rgb, rgb.Length / 3));

    public static void SetDeviceColors(int deviceIndex, byte[] rgb)
        => Check(crgb_set_device_colors(deviceIndex, rgb, rgb.Length / 3));

    public static void Apply(int deviceIndex) => Check(crgb_apply(deviceIndex));

    public static void FlashZone(int deviceIndex, int zoneIndex, byte r, byte g, byte b)
        => Check(crgb_flash_zone(deviceIndex, zoneIndex, r, g, b));

    private static unsafe string ReadString(byte* bytes, int max)
    {
        int len = 0;
        while (len < max && bytes[len] != 0)
        {
            len++;
        }
        return len == 0 ? string.Empty : Encoding.UTF8.GetString(bytes, len);
    }
}

public sealed class CoconutRgbException : Exception
{
    public CoconutRgbException(string message) : base(message) { }
}
