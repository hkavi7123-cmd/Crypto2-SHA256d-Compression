/*
 * POWER PROFILE & PROCESSOR THROTTLE CONTROL MODULE
 * Manages documented Windows processor power management settings:
 * PROCTHROTTLEMAX, PROCTHROTTLEMIN, and Power Schemes.
 */

#define _CRT_SECURE_NO_WARNINGS 1
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <powrprof.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>

#pragma comment(lib, "powrprof.lib")

/* GUIDs for Processor Power Management */
static const GUID GUID_SUB_PROCESSOR = {
    0x54533251, 0x82be, 0x4824, {0x96, 0xc1, 0x47, 0xb6, 0x0b, 0x74, 0x0d, 0x00}
};

static const GUID GUID_PROCTHROTTLEMAX = {
    0xbc5038f7, 0x23e0, 0x4960, {0x96, 0xda, 0x33, 0xab, 0xaf, 0x59, 0x35, 0xec}
};

static const GUID GUID_PROCTHROTTLEMIN = {
    0x893dee8e, 0x2bef, 0x41e0, {0x89, 0xc6, 0xb5, 0x5d, 0x09, 0x29, 0x96, 0x4c}
};

typedef struct {
    bool on_ac_power;
    uint8_t battery_percent;
    uint32_t current_throttle_max;
    uint32_t current_throttle_min;
    char active_scheme_name[128];
} PowerStatusInfo;

__declspec(dllexport) bool query_power_status(PowerStatusInfo *info) {
    if (!info) return false;
    memset(info, 0, sizeof(*info));

    SYSTEM_POWER_STATUS sps;
    if (GetSystemPowerStatus(&sps)) {
        info->on_ac_power = (sps.ACLineStatus == 1);
        info->battery_percent = sps.BatteryLifePercent;
    }

    GUID *active_guid = NULL;
    if (PowerGetActiveScheme(NULL, &active_guid) == ERROR_SUCCESS && active_guid) {
        DWORD val = 0;
        if (PowerReadACValueIndex(NULL, active_guid, &GUID_SUB_PROCESSOR, &GUID_PROCTHROTTLEMAX, &val) == ERROR_SUCCESS) {
            info->current_throttle_max = val;
        }
        if (PowerReadACValueIndex(NULL, active_guid, &GUID_SUB_PROCESSOR, &GUID_PROCTHROTTLEMIN, &val) == ERROR_SUCCESS) {
            info->current_throttle_min = val;
        }

        UCHAR buf[256];
        DWORD buf_size = sizeof(buf);
        if (PowerReadFriendlyName(NULL, active_guid, NULL, NULL, buf, &buf_size) == ERROR_SUCCESS) {
            WideCharToMultiByte(CP_UTF8, 0, (LPCWCH)buf, -1, info->active_scheme_name, sizeof(info->active_scheme_name), NULL, NULL);
        }
        LocalFree(active_guid);
    }

    return true;
}

__declspec(dllexport) bool set_processor_throttle_max(uint32_t percent) {
    if (percent < 5 || percent > 100) return false;

    GUID *active_guid = NULL;
    if (PowerGetActiveScheme(NULL, &active_guid) != ERROR_SUCCESS || !active_guid) {
        return false;
    }

    DWORD status = PowerWriteACValueIndex(NULL, active_guid, &GUID_SUB_PROCESSOR, &GUID_PROCTHROTTLEMAX, percent);
    if (status == ERROR_SUCCESS) {
        PowerSetActiveScheme(NULL, active_guid);
    }
    LocalFree(active_guid);
    return (status == ERROR_SUCCESS);
}

__declspec(dllexport) bool set_processor_throttle_min(uint32_t percent) {
    if (percent > 100) return false;

    GUID *active_guid = NULL;
    if (PowerGetActiveScheme(NULL, &active_guid) != ERROR_SUCCESS || !active_guid) {
        return false;
    }

    DWORD status = PowerWriteACValueIndex(NULL, active_guid, &GUID_SUB_PROCESSOR, &GUID_PROCTHROTTLEMIN, percent);
    if (status == ERROR_SUCCESS) {
        PowerSetActiveScheme(NULL, active_guid);
    }
    LocalFree(active_guid);
    return (status == ERROR_SUCCESS);
}
