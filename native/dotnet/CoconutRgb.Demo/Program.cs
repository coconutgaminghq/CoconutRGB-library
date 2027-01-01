using CoconutRgb;

Console.WriteLine("CoconutRGB device probe");
Console.WriteLine("=======================");

try
{
    CoconutRgbLibrary.Init();
}
catch (Exception ex)
{
    Console.WriteLine($"Init failed: {ex.Message}");
    return 1;
}

try
{
    int count = CoconutRgbLibrary.DeviceCount;
    Console.WriteLine($"Detected {count} device(s).\n");

    foreach (var device in CoconutRgbLibrary.GetDevices())
    {
        Console.WriteLine($"[{device.Index}] {device.Name}");
        Console.WriteLine($"     vendor:   {device.Vendor}");
        Console.WriteLine($"     desc:     {device.Description}");
        Console.WriteLine($"     location: {device.Location}");
        Console.WriteLine($"     LEDs:     {device.LedCount}, zones: {device.Zones.Count}");
        foreach (var zone in device.Zones)
        {
            string matrix = zone.Type == RgbZoneType.Matrix ? $" matrix {zone.MatrixWidth}x{zone.MatrixHeight}" : "";
            Console.WriteLine($"       zone {zone.Index}: {zone.Name} ({zone.Type}, {zone.LedCount} LEDs){matrix}");
        }
        Console.WriteLine();
    }

    if (args.Length >= 6 && args[0] == "flash"
        && int.TryParse(args[1], out int dev)
        && int.TryParse(args[2], out int zone)
        && byte.TryParse(args[3], out byte r)
        && byte.TryParse(args[4], out byte g)
        && byte.TryParse(args[5], out byte b))
    {
        Console.WriteLine($"Flashing device {dev} zone {zone} to RGB({r},{g},{b})...");
        CoconutRgbLibrary.FlashZone(dev, zone, r, g, b);
        Console.WriteLine("Sent. Check the case fans.");
    }
    else
    {
        Console.WriteLine("To light something up: CoconutRgb.Demo flash <device> <zone> <r> <g> <b>");
    }
}
catch (Exception ex)
{
    Console.WriteLine($"Error: {ex.Message}");
    return 1;
}
finally
{
    CoconutRgbLibrary.Shutdown();
}

return 0;
