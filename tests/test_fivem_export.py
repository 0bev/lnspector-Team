import io
import unittest
import zipfile

from fivem_export import build_fivem_resource_archive


class FiveMExportTests(unittest.TestCase):
    def read_archive(self, archive):
        with zipfile.ZipFile(archive) as bundle:
            return {name: bundle.read(name) for name in bundle.namelist()}

    def test_builds_fivem_resource_and_audio_staging(self):
        settings = {
            "citizen_weather": "SMOGGY",
            "citizen_intensity": "75",
            "box_style": "crate",
            "box_color": "#b87942",
        }
        source_files = {
            "ambient": ("rain.wav", b"RIFF0000WAVE"),
            "ui": ("click.ogg", b"OggS"),
            "previews": {"sky-preview.png": b"preview"},
            "source_assets": {"cloud-preview.png": b"texture-preview"},
        }
        archive = build_fivem_resource_archive(
            settings,
            source_files,
            [("prop.ydr", b"compiled-model"), ("prop.ytd", b"compiled-texture")],
            [
                ("3en_game.dat151.rel", b"game-data"),
                ("3en_sounds.dat54.rel", b"sound-data"),
                ("3en.awc", b"wave-pack"),
            ],
        )
        files = self.read_archive(archive)

        self.assertIn("FiveM/3en_addons/fxmanifest.lua", files)
        self.assertIn("FiveM/3en_addons/client.lua", files)
        self.assertIn("FiveM/3en_addons/stream/prop.ydr", files)
        self.assertIn("FiveM/3en_addons/stream/prop.ytd", files)
        self.assertIn("FiveM/3en_addons/web/audio/ambient/rain.wav", files)
        self.assertIn("FiveM/3en_addons/web/audio/ui/click.ogg", files)
        self.assertIn("FiveM/3en_addons/audioconfig/3en_game.dat151.rel", files)
        self.assertIn("FiveM/3en_addons/sfx/dlc_3en_addons/3en.awc", files)
        self.assertIn("GTA-V-OpenIV/README.txt", files)
        self.assertIn(b"ensure 3en_addons", files["FiveM/server.cfg.example"])
        self.assertIn(b"SMOG", files["FiveM/3en_addons/config.lua"])
        self.assertIn(b"AUDIO_GAMEDATA", files["FiveM/3en_addons/fxmanifest.lua"])
        self.assertIn(b"AUDIO_SOUNDDATA", files["FiveM/3en_addons/fxmanifest.lua"])
        self.assertIn(b"AUDIO_WAVEPACK", files["FiveM/3en_addons/fxmanifest.lua"])

    def test_rejects_non_game_asset_extensions(self):
        with self.assertRaises(ValueError):
            build_fivem_resource_archive({}, {}, [("image.png", b"not a game asset")], [])

    def test_preserves_openiv_staging_without_claiming_rpf(self):
        archive = build_fivem_resource_archive(
            {},
            {"ambient": ("ambient.wav", b"RIFF0000WAVE")},
            [],
            [],
        )
        files = self.read_archive(archive)
        self.assertIn("GTA-V-OpenIV/audio-source/ambient/ambient.wav", files)
        self.assertIn(b"not an RPF archive", files["GTA-V-OpenIV/README.txt"])
        self.assertNotIn("GTA-V-OpenIV/dlc.rpf", files)
        self.assertIn(b'"rpf_created": false', files["manifest.json"])


if __name__ == "__main__":
    unittest.main()
