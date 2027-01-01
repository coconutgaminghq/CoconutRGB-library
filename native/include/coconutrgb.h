/*
 * coconutrgb.h - C surface over an embedded OpenRGB device core.
 *
 * This library links OpenRGB's device detection and controllers directly into the
 * caller's process: no OpenRGB program, no SDK server, no second process.
 *
 * Licence: GPL-2.0-or-later, because it is a derivative of OpenRGB
 * (https://gitlab.com/CalcProgrammer1/OpenRGB). Anything that links this DLL and is
 * distributed must be GPL-2.0-or-later as a whole.
 *
 * Threading: every function is safe to call from any thread, but calls are serialised
 * internally. Detection blocks; call crgb_init() from a worker thread, or use
 * crgb_start_detection() and poll crgb_detection_done().
 */

#ifndef COCONUTRGB_H
#define COCONUTRGB_H

#include <stdint.h>

#ifdef _WIN32
#  ifdef COCONUTRGB_BUILD
#    define CRGB_API __declspec(dllexport)
#  else
#    define CRGB_API __declspec(dllimport)
#  endif
#else
#  define CRGB_API __attribute__((visibility("default")))
#endif

#ifdef __cplusplus
extern "C" {
#endif

#define CRGB_NAME_MAX 256

typedef struct crgb_device
{
    int     index;
    char    name[CRGB_NAME_MAX];
    char    vendor[CRGB_NAME_MAX];
    char    description[CRGB_NAME_MAX];
    char    location[CRGB_NAME_MAX];
    int     zone_count;
    int     led_count;
} crgb_device;

typedef struct crgb_zone
{
    int     index;
    char    name[CRGB_NAME_MAX];
    int     led_count;
    int     type;           /* 0 single, 1 linear, 2 matrix, 6 segmented */
    int     matrix_height;  /* 0 when the zone has no matrix map          */
    int     matrix_width;
} crgb_zone;

typedef enum crgb_status
{
    CRGB_OK              =  0,
    CRGB_ERR_NOT_INIT    = -1,
    CRGB_ERR_BAD_INDEX   = -2,
    CRGB_ERR_BAD_ARG     = -3,
    CRGB_ERR_NO_DEVICE   = -4,
    CRGB_ERR_INTERNAL    = -5,
} crgb_status;

/* Lifecycle ---------------------------------------------------------------- */

/* Start the core and run detection synchronously. Returns the device count, or a
 * negative crgb_status. Safe to call twice; the second call is a no-op. */
CRGB_API int crgb_init(void);

/* Start detection on a background thread and return immediately. */
CRGB_API int crgb_start_detection(void);

/* 1 when the background detection finished, 0 while running, negative on error. */
CRGB_API int crgb_detection_done(void);

/* Detection progress 0-100, or -1 if unknown. */
CRGB_API int crgb_detection_percent(void);

/* Stop detection threads and release controllers. Safe to call twice. */
CRGB_API void crgb_shutdown(void);

/* Human-readable reason for the last failure, valid until the next call. */
CRGB_API const char *crgb_last_error(void);

/* Where settings and profiles are written. Call before crgb_init(). NULL resets
 * to the default OpenRGB location. */
CRGB_API int crgb_set_config_dir(const char *utf8_path);

/* Devices ------------------------------------------------------------------ */

CRGB_API int crgb_device_count(void);

/* Fill *out for device index. Returns CRGB_OK or a negative crgb_status. */
CRGB_API int crgb_get_device(int device_index, crgb_device *out);

CRGB_API int crgb_zone_count(int device_index);

CRGB_API int crgb_get_zone(int device_index, int zone_index, crgb_zone *out);

/* Colours ------------------------------------------------------------------ */

/* Fill a whole zone with one colour. Does not push to hardware until crgb_apply. */
CRGB_API int crgb_set_zone_color(int device_index, int zone_index,
                                 uint8_t red, uint8_t green, uint8_t blue);

/* Per-LED colours for a zone: rgb is count*3 bytes, interleaved R,G,B. */
CRGB_API int crgb_set_zone_colors(int device_index, int zone_index,
                                  const uint8_t *rgb, int count);

/* Whole-device colours: rgb is count*3 bytes, interleaved R,G,B. */
CRGB_API int crgb_set_device_colors(int device_index, const uint8_t *rgb, int count);

/* Push the colours set above to the hardware. */
CRGB_API int crgb_apply(int device_index);

/* Convenience: set one colour on one zone and push it immediately. */
CRGB_API int crgb_flash_zone(int device_index, int zone_index,
                             uint8_t red, uint8_t green, uint8_t blue);

#ifdef __cplusplus
}
#endif

#endif /* COCONUTRGB_H */
