"""Build an honest, installable FiveM resource scaffold for 3EN Addons.

Only validated native game assets are placed in stream/. Browser-friendly audio is
exposed through a small NUI player. Preview images and editor-only values stay in
source_assets/ and data/; they are not mislabelled as game-ready RPF/YTD assets.
"""
from __future__ import annotations

from io import BytesIO
from pathlib import PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile
import json
import re


STREAM_EXTENSIONS = {".ydr", ".ydd", ".yft", ".ytd", ".ybn", ".ymap", ".ytyp", ".ycd"}
NATIVE_AUDIO_TYPES = {
    ".dat151.rel": "AUDIO_GAMEDATA",
    ".dat54.rel": "AUDIO_SOUNDDATA",
    ".dat10.rel": "AUDIO_SYNTHDATA",
    ".dat15.rel": "AUDIO_DYNAMIXDATA",
    ".dat4.rel": "AUDIO_SPEECHDATA",
}
WEATHER_MAP = {
    "EXTRAS": "EXTRASUNNY",
    "EXTRASUNNY": "EXTRASUNNY",
    "CLEAR": "CLEAR",
    "SMOGGY": "SMOG",
    "SMOG": "SMOG",
    "FOGGY": "FOGGY",
    "OVERCAST": "OVERCAST",
    "THUNDER": "THUNDER",
    "CLEARING": "CLEARING",
    "NEUTRAL": "NEUTRAL",
    "SNOW": "SNOW",
    "BLIZZARD": "BLIZZARD",
    "RAIN": "RAIN",
    "CLOUDS": "CLOUDS",
}


def _safe_name(name: str) -> str:
    name = PurePosixPath(str(name).replace("\\", "/")).name
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("._")
    return name[:100] or "asset.bin"


def _number(value, default, low, high):
    try:
        number = float(value)
    except (TypeError, ValueError):
        number = float(default)
    return max(low, min(high, number))


def _lua_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=True)


def build_fivem_resource_archive(settings, source_files, stream_uploads, native_audio_uploads):
    """Return a ZIP containing FiveM resource + GTA V/OpenIV audio staging files."""
    settings = settings if isinstance(settings, dict) else {}
    weather_key = str(settings.get("citizen_weather", "EXTRAS")).upper()
    weather = WEATHER_MAP.get(weather_key, "EXTRASUNNY")
    cloud_opacity = _number(settings.get("citizen_intensity", 80), 80, 0, 100) / 100.0
    environment = {
        "sky": str(settings.get("env_sky", "clear"))[:24],
        "water": str(settings.get("env_water", "natural"))[:24],
        "intensity": _number(settings.get("env_intensity", 70), 70, 10, 100),
    }
    boxes = {
        "style": str(settings.get("box_style", "crate"))[:24],
        "color": str(settings.get("box_color", "#b87942"))[:16],
        "accent": str(settings.get("box_accent", "#e5c08a"))[:16],
        "preview_scale": _number(settings.get("box_scale", 100), 100, 60, 120),
        "note": "Editor preview settings only. A real streamed prop model is required.",
    }
    fences = {
        "color": str(settings.get("fence_color", "#8993a4"))[:16],
        "accent": str(settings.get("fence_accent", "#d6d9e2"))[:16],
        "preview_height": _number(settings.get("fence_height", 75), 75, 45, 100),
        "note": "Editor preview settings only. A real streamed prop model is required.",
    }
    citizen = {
        "weather": weather,
        "weather_source_value": weather_key,
        "cloud_opacity": cloud_opacity,
        "custom_colors": str(settings.get("citizen_custom", "true")).lower() in ("true", "1", "yes", "on"),
        "colors": [str(settings.get("citizen_c" + str(i), ""))[:16] for i in range(1, 13)],
        "note": "Color swatches are preserved as design metadata; FiveM weather natives do not apply these custom timecycle colors.",
    }

    entries = {}
    stream_names = []
    native_rel = []
    awc_names = []
    source_audio_names = []
    warnings = []

    for upload in stream_uploads:
        filename, data = upload
        safe = _safe_name(filename)
        suffix = PurePosixPath(safe.lower()).suffix
        if suffix not in STREAM_EXTENSIONS:
            raise ValueError("Unsupported FiveM stream asset: " + safe)
        if len(data) > 32 * 1024 * 1024:
            raise ValueError("Stream asset is larger than 32 MB: " + safe)
        path = "FiveM/3en_addons/stream/" + safe
        if path in entries:
            raise ValueError("Duplicate stream asset name: " + safe)
        entries[path] = data
        stream_names.append(safe)

    for upload in native_audio_uploads:
        filename, data = upload
        safe = _safe_name(filename)
        lower = safe.lower()
        if not any(lower.endswith(ext) for ext in (*NATIVE_AUDIO_TYPES.keys(), ".awc")):
            raise ValueError("Unsupported native audio asset: " + safe)
        if len(data) > 32 * 1024 * 1024:
            raise ValueError("Native audio asset is larger than 32 MB: " + safe)
        if lower.endswith(".awc"):
            path = "FiveM/3en_addons/sfx/dlc_3en_addons/" + safe
            awc_names.append(safe)
        else:
            path = "FiveM/3en_addons/audioconfig/" + safe
            native_rel.append(safe)
        if path in entries:
            raise ValueError("Duplicate native audio asset name: " + safe)
        entries[path] = data

    # Browser-playable audio is packaged as NUI audio. It is not falsely converted to AWC.
    for key, original_folder in (("ambient", "ambient"), ("ui_sound", "ui")):
        item = source_files.get(original_folder)
        if item:
            filename, data = item
            safe = _safe_name(filename)
            path = "FiveM/3en_addons/web/audio/" + original_folder + "/" + safe
            entries[path] = data
            source_audio_names.append((original_folder, safe))

    for path, data in source_files.get("previews", {}).items():
        entries["FiveM/3en_addons/source_assets/previews/" + _safe_name(path)] = data
    for path, data in source_files.get("source_assets", {}).items():
        entries["FiveM/3en_addons/source_assets/" + _safe_name(path)] = data

    if awc_names and not native_rel:
        warnings.append("AWC bank files were supplied without .rel metadata; native audio will not be fully registered.")
    if native_rel and not awc_names:
        warnings.append(".rel metadata was supplied without an AWC wavepack; native audio will be incomplete.")
    if awc_names or native_rel:
        warnings.append("Native audio pack identifiers inside .rel files must match the sfx/dlc_3en_addons wavepack folder. Binary .rel files are preserved, not rewritten.")
    if source_audio_names:
        warnings.append("MP3/WAV/OGG uploads are included as FiveM NUI audio and as OpenIV source material; they are not converted to native .awc banks.")

    audio_map = {folder: filename for folder, filename in source_audio_names}
    has_nui_audio = bool(audio_map)
    audio_config = {
        "ambient": bool(audio_map.get("ambient")),
        "ui": bool(audio_map.get("ui")),
    }

    config_lua = (
        "-- Generated by 3EN Addons. Edit values before use if needed.\n"
        "Config = {\n"
        f"    Weather = {_lua_string(weather)},\n"
        f"    CloudOpacity = {cloud_opacity:.3f},\n"
        "    ApplyWeatherOnStart = true,\n"
        f"    Audio = {{ ambient = {'true' if audio_config['ambient'] else 'false'}, ui = {'true' if audio_config['ui'] else 'false'} }},\n"
        "}\n"
    )
    client_lua = """local allowedWeather = {
    EXTRASUNNY=true, CLEAR=true, NEUTRAL=true, SMOG=true, FOGGY=true,
    OVERCAST=true, CLOUDS=true, CLEARING=true, RAIN=true, THUNDER=true,
    SNOW=true, BLIZZARD=true, SNOWLIGHT=true, XMAS=true, HALLOWEEN=true
}

local function applyWeather(weather)
    weather = string.upper(tostring(weather or Config.Weather))
    if not allowedWeather[weather] then
        print(('[3EN Addons] Unsupported weather preset: %s'):format(weather))
        return
    end
    ClearOverrideWeather()
    ClearWeatherTypePersist()
    SetWeatherTypeOvertimePersist(weather, 8.0)
    Wait(8000)
    SetWeatherTypePersist(weather)
    SetWeatherTypeNowPersist(weather)
    SetOverrideWeather(weather)
    SetCloudHatOpacity(tonumber(Config.CloudOpacity) or 0.8)
    print(('[3EN Addons] Weather applied: %s'):format(weather))
end

CreateThread(function()
    Wait(1500)
    if Config.ApplyWeatherOnStart then applyWeather(Config.Weather) end
end)

RegisterCommand('3enweather', function(_, args)
    local weather = args[1]
    if not weather then
        print('[3EN Addons] Usage: /3enweather CLEAR | EXTRASUNNY | FOGGY | RAIN | THUNDER')
        return
    end
    applyWeather(weather)
end, false)

RegisterCommand('3ensound', function(_, args)
    local key = string.lower(tostring(args[1] or 'ambient'))
    if key ~= 'ambient' and key ~= 'ui' then
        print('[3EN Addons] Usage: /3ensound ambient|ui')
        return
    end
    if not Config.Audio[key] then
        print(('[3EN Addons] No NUI audio uploaded for: %s'):format(key))
        return
    end
    SendNUIMessage({ action = 'play', key = key })
end, false)
"""
    index_html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>3EN Addons Audio</title></head>
<body><script src="app.js"></script></body></html>"""
    app_js = "const audioFiles = " + json.dumps(audio_map, ensure_ascii=True) + r""";
const active = new Map();
window.addEventListener('message', (event) => {
  const data = event.data || {};
  if (data.action !== 'play' || !audioFiles[data.key]) return;
  const previous = active.get(data.key);
  if (previous) { previous.pause(); previous.currentTime = 0; }
  const player = new Audio('audio/' + data.key + '/' + audioFiles[data.key]);
  player.volume = 0.85;
  active.set(data.key, player);
  player.play().catch((error) => console.warn('[3EN Addons] NUI audio playback failed', error));
});
"""
    fx_lines = [
        "fx_version 'cerulean'",
        "game 'gta5'",
        "lua54 'yes'",
        "author '3EN Addons'",
        "description 'Weather, streamed assets and optional audio resource generated by 3EN Addons'",
        "version '1.0.0'",
        "",
        "shared_script 'config.lua'",
        "client_script 'client.lua'",
    ]
    manifest_files = []
    if has_nui_audio:
        fx_lines.extend(["", "ui_page 'web/index.html'"])
        manifest_files.extend(["web/index.html", "web/app.js"])
        manifest_files.extend(
            "web/audio/" + folder + "/" + filename
            for folder, filename in source_audio_names
        )
    if stream_names:
        fx_lines.append("")
        fx_lines.append("-- Binary game assets are automatically streamed from stream/.")
    if native_rel or awc_names:
        manifest_files.extend("audioconfig/" + name for name in sorted(native_rel))
        manifest_files.extend("sfx/dlc_3en_addons/" + name for name in sorted(awc_names))
    if manifest_files:
        fx_lines.extend(["", "files {"])
        fx_lines.extend("    '" + path + "'," for path in manifest_files)
        fx_lines.append("}")
    if native_rel or awc_names:
        for name in sorted(native_rel):
            lower = name.lower()
            kind = next((v for ext, v in NATIVE_AUDIO_TYPES.items() if lower.endswith(ext)), None)
            if kind:
                manifest_path = re.sub(r"\.dat(151|54|10|15|4)\.rel$", ".dat", name, flags=re.I)
                fx_lines.append("data_file '" + kind + "' 'audioconfig/" + manifest_path + "'")
        if awc_names:
            fx_lines.append("data_file 'AUDIO_WAVEPACK' 'sfx/dlc_3en_addons'")
    fx_lines.append("")

    readme = [
        "3EN ADDONS - FiveM Resource",
        "================================",
        "",
        "INSTALL (FiveM):",
        "1. Extract the folder named FiveM/3en_addons into your server's resources directory.",
        "2. Add this line to server.cfg: ensure 3en_addons",
        "3. Restart the resource/server and check the server console for [3EN Addons] messages.",
        "",
        "WEATHER:",
        "- The resource applies the selected built-in GTA weather preset and cloud opacity.",
        "- In-game command: /3enweather CLEAR (also supports EXTRASUNNY, FOGGY, RAIN, THUNDER, etc.).",
        "- The 12 color swatches are preserved as design metadata; FiveM weather natives do not apply those custom timecycle colors.",
        "",
        "STREAMED ASSETS:",
        "- Put supported compiled game asset files (.ydr, .ydd, .yft, .ytd, .ybn, .ymap, .ytyp, .ycd) in stream/.",
        "- The exporter checks file extensions only; it does not verify binary integrity, compilation, or in-game compatibility.",
        "- The editor does not convert PNG/JPEG into YTD, or create 3D models from the box/fence preview.",
        "- Boxes/fences JSON files are configuration/preview values only until matching model assets are supplied.",
        "",
        "AUDIO:",
        "- MP3/WAV/OGG uploads are included as NUI audio. Commands: /3ensound ambient and /3ensound ui.",
        "- Native audio needs a matching .awc wavepack and .dat151.rel/.dat54.rel (optional .dat10.rel etc.).",
        "- Native .rel files are binary and are not rewritten. Their internal DLC/wavepack name must match sfx/dlc_3en_addons; adjust the folder and fxmanifest if your pack uses another name.",
        "- A normal MP3/WAV is not a native AWC sound bank and is not automatically converted.",
        "",
        "GTA V / OPENIV AUDIO STAGING:",
        "- GTA-V-OpenIV/ contains audio source/staging files only, not a generated RPF archive.",
        "- OpenIV RPF containers are not created by this exporter. Import compatible game-native audio files into the appropriate OpenIV archive using your own verified backup.",
        "",
        "LIMITATIONS:",
        "- This package is a real FiveM resource scaffold, but game-native assets/audio still need to be valid compiled files.",
        "- Preview PNGs and editor JSON are source/reference material, not runtime game assets.",
    ]
    if warnings:
        readme.extend(["", "CHECK BEFORE USE:"] + ["- " + item for item in warnings])

    entries["FiveM/3en_addons/fxmanifest.lua"] = ("\n".join(fx_lines)).encode("utf-8")
    entries["FiveM/3en_addons/config.lua"] = config_lua.encode("utf-8")
    entries["FiveM/3en_addons/client.lua"] = client_lua.encode("utf-8")
    entries["FiveM/3en_addons/data/citizen.json"] = json.dumps(citizen, ensure_ascii=False, indent=2).encode("utf-8")
    entries["FiveM/3en_addons/data/environment.json"] = json.dumps(environment, ensure_ascii=False, indent=2).encode("utf-8")
    entries["FiveM/3en_addons/data/boxes.json"] = json.dumps(boxes, ensure_ascii=False, indent=2).encode("utf-8")
    entries["FiveM/3en_addons/data/fences.json"] = json.dumps(fences, ensure_ascii=False, indent=2).encode("utf-8")
    entries["FiveM/3en_addons/README.txt"] = ("\n".join(readme)).encode("utf-8")
    entries["FiveM/server.cfg.example"] = b"ensure 3en_addons\n"

    if has_nui_audio:
        entries["FiveM/3en_addons/web/index.html"] = index_html.encode("utf-8")
        entries["FiveM/3en_addons/web/app.js"] = app_js.encode("utf-8")

    # OpenIV staging: preserve originals and make no claim that an RPF was built.
    for key, folder in (("ambient", "ambient"), ("ui_sound", "ui")):
        item = source_files.get(folder)
        if item:
            filename, data = item
            entries["GTA-V-OpenIV/audio-source/" + folder + "/" + _safe_name(filename)] = data
    for upload in native_audio_uploads:
        filename, data = upload
        entries["GTA-V-OpenIV/native-audio/" + _safe_name(filename)] = data
    entries["GTA-V-OpenIV/README.txt"] = (
        "3EN Addons - GTA V / OpenIV audio staging\n"
        "This folder is not an RPF archive and is not ready to replace a game archive by itself.\n"
        "Only compatible game-native audio assets (.awc and matching .rel metadata) can be imported.\n"
        "MP3/WAV/OGG files are source audio and need a proper audio-bank build before native GTA V use.\n"
        "Use OpenIV with a verified backup and the correct target archive for your mod.\n"
    ).encode("utf-8")

    manifest = {
        "project": "3EN Addons",
        "format": "FiveM resource + GTA V OpenIV audio staging",
        "resource": "3en_addons",
        "weather": weather,
        "stream_assets": sorted(stream_names),
        "stream_asset_validation": "extension-only; binary integrity and in-game compatibility are not verified",
        "native_audio_rel": sorted(native_rel),
        "native_audio_awc": sorted(awc_names),
        "nui_audio": audio_map,
        "warnings": warnings,
        "rpf_created": False,
    }
    entries["manifest.json"] = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8")

    archive = BytesIO()
    with ZipFile(archive, "w", ZIP_DEFLATED) as bundle:
        for path, data in sorted(entries.items()):
            bundle.writestr(path, data)
    archive.seek(0)
    return archive
