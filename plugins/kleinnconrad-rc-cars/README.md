# RC cars

Three skills for people who build and tune RC cars: design parts as Python CAD code, set up a car for speedruns, and log telemetry with an ESP32. They come from a real project, a 1:10 Carten T410R for speeds above 100 km/h, with its measurements, broken parts and test reports.

## Skills

| Skill | What it does |
|:---|:---|
| `designing-rc-car-parts` | Designs chassis plates, mounts, trays and splitters with CadQuery. Asks for missing dimensions instead of inventing them, checks fit, tyre clearance, gearing and driveshaft speed, and writes STEP, STL and DXF files |
| `setting-up-rc-speedruns` | Gives starting values, finds the cause of instability or missing speed, checks setup sheets, and provides checklists and report templates |
| `building-esp32-rc-telemetry` | Wiring, firmware and tests for a logger with temperature, rpm, GPS and microSD card, and the evaluation of the logs |

## Examples

* "Make the motor window in my T410R plate longer for a 3660 motor and give me the DXF."
* "My car is stuck at 87 km/h on every run and the motor stays cold. Why?"
* "I want to log motor temperature, rpm and GPS speed with an ESP32. Give me the wiring and the code."

## Requirements

The instructions work without any installation. The scripts need Python 3.12 or newer with some packages, which you install once:

```
pip install cadquery ezdxf matplotlib numpy pandas pyyaml
```

For the telemetry firmware you also need the Arduino IDE or arduino-cli with the board package "esp32" by Espressif and the libraries TinyGPSPlus, OneWire and DallasTemperature.

## What the plugin runs, reads and sends

* Claude runs the Python scripts in `skills/*/scripts` on files that you name, and can compile the Arduino sketches. You can read all of them, nothing is compiled or hidden. Uploading to a board stays your step.
* The scripts write files only where you tell them to.
* Nothing is sent anywhere: no network access, no account, no keys. There are no hooks, no background processes and no MCP servers, and the plugin installs nothing by itself. "Telemetry" means the data logger in your RC car, which writes to its own memory card.
* Telemetry logs contain GPS positions. The evaluation leaves them out of its tables unless you ask for them.
* `evals` holds test prompts. They are not used when the skills run.

## Safety and limits

The data comes from one measured car. Make a test print and check it on your car before you order a part. The telemetry firmware has been compiled and simulated, but not yet run on hardware. Fast RC cars can injure people: drive only on a closed area, with a tested fail-safe.

## License

[MIT](LICENSE). Not affiliated with Carten or any other manufacturer named here. Source and questions: [kleinnconrad/utilities.skills](https://github.com/kleinnconrad/utilities.skills).
