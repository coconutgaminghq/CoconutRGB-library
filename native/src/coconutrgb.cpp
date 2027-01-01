/*
 * coconutrgb.cpp - the C surface over an embedded OpenRGB core.
 *
 * SPDX-License-Identifier: GPL-2.0-or-later
 *
 * What this does: it constructs OpenRGB's ResourceManager (the same object the GUI
 * uses), lets detection run, and exposes the resulting RGBControllers through a flat
 * C API so a host in another language (C# here) can drive them without the OpenRGB
 * application, the SDK server, or a second process.
 */

#include "coconutrgb.h"

#include <cstdio>
#include <cstring>
#include <mutex>
#include <string>
#include <vector>

#include "ResourceManager.h"
#include "ResourceManagerCallback.h"
#include "RGBController/RGBController.h"
#include "RGBController/RGBControllerInterface.h"
#include "SettingsManager.h"
#include "LogManager.h"

namespace
{
    std::mutex          g_mutex;
    ResourceManager*    g_manager           = nullptr;
    bool                g_detection_done    = false;
    bool                g_detection_started = false;
    std::string         g_last_error;
    std::string         g_config_dir;

    void set_error(const std::string& message)
    {
        g_last_error = message;
    }

    void copy_string(char* destination, size_t size, const std::string& source)
    {
        if(size == 0)
        {
            return;
        }

        std::snprintf(destination, size, "%s", source.c_str());
    }

    void resource_callback(void* /*arg*/, unsigned int reason)
    {
        if(reason == RESOURCEMANAGER_UPDATE_REASON_DETECTION_COMPLETE)
        {
            std::lock_guard<std::mutex> lock(g_mutex);
            g_detection_done = true;
        }
    }

    /* Caller must hold g_mutex. */
    RGBController* controller_at(int index)
    {
        if(g_manager == nullptr)
        {
            return nullptr;
        }

        std::vector<RGBController*>& controllers = g_manager->GetRGBControllers();

        if(index < 0 || static_cast<size_t>(index) >= controllers.size())
        {
            return nullptr;
        }

        return controllers[index];
    }

    RGBColor to_openrgb(uint8_t red, uint8_t green, uint8_t blue)
    {
        return ToRGBColor(red, green, blue);
    }
}

extern "C"
{

int crgb_set_config_dir(const char* utf8_path)
{
    std::lock_guard<std::mutex> lock(g_mutex);

    if(g_manager != nullptr)
    {
        set_error("crgb_set_config_dir must be called before crgb_init");
        return CRGB_ERR_NOT_INIT;
    }

    g_config_dir = utf8_path != nullptr ? utf8_path : "";
    return CRGB_OK;
}

int crgb_init(void)
{
    std::lock_guard<std::mutex> lock(g_mutex);

    if(g_manager != nullptr)
    {
        return static_cast<int>(g_manager->GetRGBControllers().size());
    }

    try
    {
        g_manager = new ResourceManager();

        if(g_manager == nullptr)
        {
            set_error("could not create the OpenRGB resource manager");
            return CRGB_ERR_INTERNAL;
        }

        if(!g_config_dir.empty())
        {
            g_manager->SetConfigurationDirectory(filesystem::path(g_config_dir));
        }

        g_manager->RegisterResourceManagerCallback(resource_callback, nullptr);

        g_detection_started = true;
        g_manager->WaitForDetection();
        g_detection_done = true;

        return static_cast<int>(g_manager->GetRGBControllers().size());
    }
    catch(const std::exception& error)
    {
        set_error(std::string("detection failed: ") + error.what());
        return CRGB_ERR_INTERNAL;
    }
    catch(...)
    {
        set_error("detection failed with an unknown error");
        return CRGB_ERR_INTERNAL;
    }
}

int crgb_start_detection(void)
{
    std::lock_guard<std::mutex> lock(g_mutex);

    if(g_manager == nullptr)
    {
        set_error("crgb_init has not been called");
        return CRGB_ERR_NOT_INIT;
    }

    if(g_detection_started)
    {
        return CRGB_OK;
    }

    g_detection_started = true;
    g_manager->RegisterResourceManagerCallback(resource_callback, nullptr);

    /* ResourceManager kicks detection off from its constructor; nothing else to do. */
    return CRGB_OK;
}

int crgb_detection_done(void)
{
    std::lock_guard<std::mutex> lock(g_mutex);
    return g_detection_done ? 1 : 0;
}

int crgb_detection_percent(void)
{
    std::lock_guard<std::mutex> lock(g_mutex);

    if(g_manager == nullptr)
    {
        return -1;
    }

    return static_cast<int>(g_manager->GetDetectionPercent());
}

void crgb_shutdown(void)
{
    std::lock_guard<std::mutex> lock(g_mutex);

    if(g_manager == nullptr)
    {
        return;
    }

    try
    {
        g_manager->UnregisterResourceManagerCallback(resource_callback, nullptr);
        g_manager->StopDeviceDetection();
        delete g_manager;
    }
    catch(...)
    {
        /* Never throw across the C boundary. */
    }

    g_manager           = nullptr;
    g_detection_done    = false;
    g_detection_started = false;
}

const char* crgb_last_error(void)
{
    return g_last_error.c_str();
}

int crgb_device_count(void)
{
    std::lock_guard<std::mutex> lock(g_mutex);

    if(g_manager == nullptr)
    {
        return CRGB_ERR_NOT_INIT;
    }

    return static_cast<int>(g_manager->GetRGBControllers().size());
}

int crgb_get_device(int device_index, crgb_device* out)
{
    if(out == nullptr)
    {
        set_error("crgb_get_device called with a null pointer");
        return CRGB_ERR_BAD_ARG;
    }

    std::lock_guard<std::mutex> lock(g_mutex);
    RGBController* controller = controller_at(device_index);

    if(controller == nullptr)
    {
        set_error("no device at that index");
        return CRGB_ERR_BAD_INDEX;
    }

    std::memset(out, 0, sizeof(*out));
    out->index       = device_index;
    out->zone_count  = static_cast<int>(controller->zones.size());
    out->led_count   = static_cast<int>(controller->GetLEDCount());

    copy_string(out->name,        CRGB_NAME_MAX, controller->name);
    copy_string(out->vendor,      CRGB_NAME_MAX, controller->vendor);
    copy_string(out->description, CRGB_NAME_MAX, controller->description);
    copy_string(out->location,    CRGB_NAME_MAX, controller->location);

    return CRGB_OK;
}

int crgb_zone_count(int device_index)
{
    std::lock_guard<std::mutex> lock(g_mutex);
    RGBController* controller = controller_at(device_index);

    if(controller == nullptr)
    {
        set_error("no device at that index");
        return CRGB_ERR_BAD_INDEX;
    }

    return static_cast<int>(controller->zones.size());
}

int crgb_get_zone(int device_index, int zone_index, crgb_zone* out)
{
    if(out == nullptr)
    {
        set_error("crgb_get_zone called with a null pointer");
        return CRGB_ERR_BAD_ARG;
    }

    std::lock_guard<std::mutex> lock(g_mutex);
    RGBController* controller = controller_at(device_index);

    if(controller == nullptr)
    {
        set_error("no device at that index");
        return CRGB_ERR_BAD_INDEX;
    }

    if(zone_index < 0 || static_cast<size_t>(zone_index) >= controller->zones.size())
    {
        set_error("no zone at that index");
        return CRGB_ERR_BAD_INDEX;
    }

    zone& source = controller->zones[zone_index];

    std::memset(out, 0, sizeof(*out));
    out->index      = zone_index;
    out->led_count  = static_cast<int>(source.leds_count);
    out->type       = static_cast<int>(source.type);

    if(source.matrix_map != nullptr)
    {
        out->matrix_height = static_cast<int>(source.matrix_map->height);
        out->matrix_width  = static_cast<int>(source.matrix_map->width);
    }

    copy_string(out->name, CRGB_NAME_MAX, source.name);

    return CRGB_OK;
}

int crgb_set_zone_color(int device_index, int zone_index, uint8_t red, uint8_t green, uint8_t blue)
{
    std::lock_guard<std::mutex> lock(g_mutex);
    RGBController* controller = controller_at(device_index);

    if(controller == nullptr)
    {
        set_error("no device at that index");
        return CRGB_ERR_BAD_INDEX;
    }

    if(zone_index < 0 || static_cast<size_t>(zone_index) >= controller->zones.size())
    {
        set_error("no zone at that index");
        return CRGB_ERR_BAD_INDEX;
    }

    controller->SetAllZoneColors(zone_index, to_openrgb(red, green, blue));
    return CRGB_OK;
}

int crgb_set_zone_colors(int device_index, int zone_index, const uint8_t* rgb, int count)
{
    if(rgb == nullptr || count <= 0)
    {
        set_error("crgb_set_zone_colors needs a buffer and a positive count");
        return CRGB_ERR_BAD_ARG;
    }

    std::lock_guard<std::mutex> lock(g_mutex);
    RGBController* controller = controller_at(device_index);

    if(controller == nullptr)
    {
        set_error("no device at that index");
        return CRGB_ERR_BAD_INDEX;
    }

    if(zone_index < 0 || static_cast<size_t>(zone_index) >= controller->zones.size())
    {
        set_error("no zone at that index");
        return CRGB_ERR_BAD_INDEX;
    }

    zone& target = controller->zones[zone_index];
    int   limit  = count < static_cast<int>(target.leds_count) ? count : static_cast<int>(target.leds_count);

    for(int led = 0; led < limit; led++)
    {
        controller->SetZoneColor(zone_index, led, to_openrgb(rgb[led * 3], rgb[led * 3 + 1], rgb[led * 3 + 2]));
    }

    return CRGB_OK;
}

int crgb_set_device_colors(int device_index, const uint8_t* rgb, int count)
{
    if(rgb == nullptr || count <= 0)
    {
        set_error("crgb_set_device_colors needs a buffer and a positive count");
        return CRGB_ERR_BAD_ARG;
    }

    std::lock_guard<std::mutex> lock(g_mutex);
    RGBController* controller = controller_at(device_index);

    if(controller == nullptr)
    {
        set_error("no device at that index");
        return CRGB_ERR_BAD_INDEX;
    }

    int total = static_cast<int>(controller->GetLEDCount());
    int limit = count < total ? count : total;

    for(int led = 0; led < limit; led++)
    {
        controller->SetColor(led, to_openrgb(rgb[led * 3], rgb[led * 3 + 1], rgb[led * 3 + 2]));
    }

    return CRGB_OK;
}

int crgb_apply(int device_index)
{
    std::lock_guard<std::mutex> lock(g_mutex);
    RGBController* controller = controller_at(device_index);

    if(controller == nullptr)
    {
        set_error("no device at that index");
        return CRGB_ERR_BAD_INDEX;
    }

    try
    {
        controller->UpdateLEDs();
        return CRGB_OK;
    }
    catch(...)
    {
        set_error("the device rejected the update");
        return CRGB_ERR_INTERNAL;
    }
}

int crgb_flash_zone(int device_index, int zone_index, uint8_t red, uint8_t green, uint8_t blue)
{
    int result = crgb_set_zone_color(device_index, zone_index, red, green, blue);

    if(result != CRGB_OK)
    {
        return result;
    }

    return crgb_apply(device_index);
}

} /* extern "C" */
