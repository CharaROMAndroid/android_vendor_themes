# crDroid Theme Repository

Online content for the crDroid Theme Store (`com.crdroid.themestore`). The Theme Store
downloads catalogs and files straight from this branch:

```
https://raw.githubusercontent.com/crdroidandroid/android_vendor_themes/17.0/
```

Anything pushed here reaches every device as soon as it lands.

## Layout

| Folder | Contents |
|---|---|
| `backgestures/` | Back gesture arrow styles |
| `batterystyles/` | Status bar battery styles |
| `charginganimations/` | Charging animations |
| `emoji/` | Emoji fonts (`.ttf`/`.otf`) |
| `iconpacks/` | Icon packs, with overlays for the framework and SystemUI |
| `signalicons/` | Mobile signal icons |
| `wifiicons/` | Wi-Fi icons |
| `udfpsicons/` | Under-display fingerprint icons |
| `udfpsanimations/` | Under-display fingerprint animations, with preview stills |
| `themes_v2.json` | Legacy catalog for older builds |

Each folder holds its files, a `<folder>.json` catalog and a `gen_<folder>_json.py` script
that builds it.

`themes_v2.json` is kept only for builds that still read it. Leave it unchanged and add new
content to the folders above.

## Catalogs

A catalog lists the folder's files with their size and SHA-256. The Theme Store refuses a
download that doesn't match, so never change a file without regenerating its catalog.

```json
{
  "version": 1,
  "udfpsicons": [
    {
      "id": "crdroid",
      "name": "crDroid",
      "package": "android.theme.customization.udfps_icon.crdroid",
      "versionCode": 1,
      "file": "UdfpsIconCrDroidOverlay.apk",
      "size": 29099,
      "sha256": "…"
    }
  ]
}
```

- The generator sets `id`; `name` is what users see. Keep both stable once published.
- `versionCode` drives updates: raise it in the overlay's manifest to offer the new copy to
  users who installed an older one.
- Icon packs list one entry per overlay under `overlays`. UDFPS animations add a `preview`
  image. Emoji entries have no `package` or `versionCode`.
- Keep `"version": 1`.

## Adding content

1. Build the overlay in the folder's category (for example
   `android.theme.customization.udfps_icon`), with a package name that follows the folder's
   existing naming.
2. Sign it with the crDroid release key. Updates must be signed with the same key as the
   copy users installed.
3. Name the file like the others in the folder, using only letters, digits, `.`, `_` and `-`.
   Overlays can be at most 16 MiB.
4. Copy it into the folder and run its generator from the repository root:

   ```bash
   AAPT2=/path/to/aapt2 python3 udfpsicons/gen_udfpsicons_json.py
   ```

   Generators check the overlay category and package name, fill in size and SHA-256, and keep
   names already in the catalog, so names can be edited by hand. The UDFPS animations
   generator also writes the preview stills and needs Pillow.
5. Commit the files together with the regenerated catalog.

To remove something, delete its file and run the generator again.

## License

Content is provided by its respective authors under their own licenses.
