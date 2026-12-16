"""One city-level request. Run only after the current user chooses Allow."""
import json
import gi

gi.require_version("Geoclue", "2.0")
from gi.repository import Geoclue

client = Geoclue.Simple.new_sync("org.sysvoid.Welcome", Geoclue.AccuracyLevel.CITY, None)
location = client.get_location()
print(json.dumps(["Nearby", round(location.get_latitude(), 1), round(location.get_longitude(), 1)]))
