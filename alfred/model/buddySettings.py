## Buddy's global settings file (settings.conf): keys, default values and file
#  text. The settings are not part of a set.
#  Keys and defaults follow core/settings.c of Buddy (the source code wins over
#  Buddy's README).
#

settingsFileType = "Buddy Settings"
settingsFileVersion = 1

# All keys in the order Buddy writes them, with Buddy's default values.
settingsDefaults = {
    "FeedbackSound": True,
    "FeedbackVibration": True,
    "FeedbackLed": True,
    "ShowClock": True,
    "ShowSeconds": False,
    "RunStartup": True,
    "RunShutdown": True,
    "RealtimeCockpit": True,
    "CockpitAtStart": False,
    "ConfirmDelete": True,
    "ConfirmTimer": True,
    "RunChargingOn": True,
    "RunChargingOff": True,
    "RunChargingFull": True,
    "KeysEverywhere": False,
    "RunKeys": True,
    "ModuleIr": True,
    "ModuleClock": True,
    "ModuleBattery": True,
    "ModuleIdle": True,
    "ModuleSystem": True,
    "ModuleSubGhz": False,
}


## Creates the text of a settings file in Flipper format, as Buddy writes it.
#  Keys missing in values get their default value; unknown keys are ignored.
#  @param  values   dict key -> bool; None = all default values
#  @return str      the file text (header and all keys), ending with a newline
#
def formatSettings(values=None):
    values = values or {}
    lines = [f"Filetype: {settingsFileType}", f"Version: {settingsFileVersion}"]
    for key, default in settingsDefaults.items():
        value = values.get(key, default)
        lines.append(f"{key}: {'true' if value else 'false'}")
    return "\n".join(lines) + "\n"
