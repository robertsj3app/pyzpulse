pyzpulse is a Python wrapper for the PZ Pulse mod for Project Zomboid. It lets Python applications read the data exported by the PZ Pulse mod and turn it into structured, type-friendly objects that can be monitored and reacted to in real time.

This project is designed for developers who want to build tools, overlays, automations, dashboards, or utilities around Project Zomboid character data without manually parsing the exported data file.

## What this project is

PZ Pulse is a community-made Project Zomboid mod created by qwerto.

- Mod author: qwerto
- Mod link: https://steamcommunity.com/sharedfiles/filedetails/?id=3753700423

pyzpulse provides a Python layer on top of the data that PZ Pulse exports so you can work with it as Python objects rather than raw JSON or script content.

## What pyzpulse can do

The package currently provides:

- A `Pulse` class that continuously reads the PZ Pulse data file
- A `DefaultSchema` that maps the exported data into structured dataclasses
- Support for registering callbacks when the entire data set updates
- Support for registering callbacks when a specific schema path changes
- Easy access to character data such as:
  - info about the player
  - health status
  - encumbrance and carry weight
  - clothing and equipment
  - body temperature
  - needs, moodles, skills, and nutrition

This makes it useful for:

- game overlays
- monitoring scripts
- automation tools
- dashboards
- experiment tracking or event-driven logic

## Installation

Install from the repository checkout:

```bash
pip install -e .
```

Or install the package if it is available in your environment.

## Quick start

The simplest usage is to create a `Pulse` instance. Upon instantiation, a `Pulse` object spins up a daemon thread in the background that continuously monitors the PZ Pulse export file and updates the in-memory schema for you.

```python
from pyzpulse import Pulse

p = Pulse()
print(p.data.info.name)
```

By default, the package reads the PZ Pulse export file from the standard Project Zomboid path under your home directory.

If you need to access the daemon thread itself for any reason, you can access it with:
```python
p.heartbeat
```

## Working with the schema

The built-in schema exposes structured attributes such as:

```python
from pyzpulse import Pulse
from pyzpulse.schema import DefaultSchema

p = Pulse(DefaultSchema)

print(p.data.info.name)
print(p.data.health.overall)
print(p.data.encumbrance.ratio)
```

The `DefaultSchema` is populated from the exported JSON payload and mapped into dataclasses, so it is easier to inspect and reason about than the raw data.

## Registering callbacks

You can register callbacks that run every time the Pulse data is updated.

```python
from pyzpulse import Pulse
from pyzpulse.schema import DefaultSchema

p = Pulse(DefaultSchema)

@p.on_update
def on_every_update(pulse: Pulse):
    print("Pulse updated:", pulse.data.info.name)
```

You can also register callbacks for specific schema paths, including nested ones.

```python
from pyzpulse import Pulse
from pyzpulse.schema import DefaultSchema

p = Pulse(DefaultSchema)

@p.on_change(DefaultSchema.health.overall)
def on_health_change(pulse: Pulse, old_value, new_value):
    print(f"Health changed from {old_value} to {new_value}")
```

This callback is only invoked when the selected schema value changes.

### Registering a callback for an entire nested object

```python
from pyzpulse import Pulse
from pyzpulse.schema import DefaultSchema

p = Pulse(DefaultSchema)

@p.on_change(DefaultSchema.health)
def on_health_object_change(pulse: Pulse, old_value, new_value):
    print("Health object changed")
```

## Example: monitor zombie kills

```python
from pyzpulse import Pulse
from pyzpulse.schema import DefaultSchema

p = Pulse(DefaultSchema)

@p.on_change(DefaultSchema.info.zombieKills)
def on_kills_change(pulse: Pulse, old_value, new_value):
    print(f"Zombie kills changed: {old_value} -> {new_value}")
```

## Example: keep the main thread alive

The `Pulse` object starts a background thread for monitoring. Your main thread can simply sleep to keep the script alive while the background thread does its work.

```python
from time import sleep
from pyzpulse import Pulse
from pyzpulse.schema import DefaultSchema

p = Pulse(DefaultSchema)

while True:
    sleep(0.25)
```

## Project structure

The repository is organized as follows:

- `src/pyzpulse/` - package source code
- `src/pyzpulse/pulse.py` - the main `Pulse` class
- `src/pyzpulse/schema.py` - schema definitions and path support
- `src/pyzpulse/dataclasses.py` - dataclasses used to model the exported data
- `tests/` - unit tests for the callback and schema behavior
- `demo.py` - a simple example script

## Custom schemas

If your application does not need the full `DefaultSchema`, or if you are integrating with a plugin or custom PZ Pulse export that provides additional data, you can define your own schema.

`PZPulseSchema` is an abstract base class that can be subclassed to define the structure you want to populate from the exported payload. This makes it possible to build lightweight schemas for specific use cases, or to support custom plugin data without needing to use the full default model.

```python
from pyzpulse.schema import PZPulseSchema

class MySchema(PZPulseSchema):
    def parse_pulse(self, data):
        self.interval = data["interval"] / 1000
        self.some_value = data["some_value"]
```

You can then pass your custom schema into `Pulse`:

```python
from pyzpulse import Pulse

p = Pulse(MySchema)
```

It is highly recommended to use nested dataclasses for schemas to maintain proper static analysis support.

## Notes

- This package is a wrapper around the data exported by the PZ Pulse mod and is not a replacement for the mod itself.
- The upstream mod is maintained by qwerto; please support and credit that work when using this package.
- The package is intentionally lightweight and focused on making PZ Pulse data easy to consume from Python.

## License

This project is distributed as-is under the repository’s existing license terms.
