# django-kiosk

The infoscreen slideshow app used by F-Klubben's stregsystem. `KioskItem` rows
hold an image, a video or a website url, an ordering and an optional active
window; the included page asks the app for the next item and displays it in a
browser running in fullscreen kiosk mode.

## Install

```
pip install django-kiosk
```

Or, from a checkout while developing:

```
pip install -e .
```

## Wire it into a project

```python
INSTALLED_APPS = [
    ...
    "kiosk",
]

urlpatterns = [
    ...
    re_path(r"^kiosk/", include("kiosk.urls")),
]
```

Uploaded slides are written to `MEDIA_ROOT/kiosk/`, and the page is served at
`/kiosk/` (the url prefix is the host's choice). Items are managed in the Django
admin.

## Tests

```
./manage.py test
```

`tests/settings.py` is a minimal project holding the app, so the suite runs
without a surrounding site.

## Releasing

Published from the `release` branch; see [RELEASING.md](RELEASING.md).
