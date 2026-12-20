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

## What is in this plugin

Instructions, formulas with known results, limits, checklists, templates and measured data, as Markdown, JSON and YAML files. It contains no program files: Claude writes the calculations and the firmware for your case and tests them against the known results first.

For CAD parts, Claude needs an environment in which it can run Python with CadQuery, for example Claude Code on your computer. For the firmware you need the Arduino IDE or arduino-cli with the ESP32 board package. Claude asks before it installs anything.

The plugin itself runs nothing, sends nothing and stores nothing. There are no hooks, no background processes, no MCP servers, no accounts and no keys. "Telemetry" means the data logger in your RC car, which writes to its own memory card. Its logs contain GPS positions; the instructions tell Claude to leave them out of results unless you ask for them.

An edition with tested Python scripts and ready-made firmware is available in the source repository, [kleinnconrad/utilities.skills](https://github.com/kleinnconrad/utilities.skills). Install only one of the two editions.

## Safety and limits

The data comes from one measured car. Make a test print and check it on your car before you order a part. The telemetry design has been compiled and simulated, but has not run on hardware yet. Fast RC cars can injure people: drive only on a closed area, with a tested fail-safe.

## License

[MIT](LICENSE). Not affiliated with Carten or any other manufacturer named here. Source and questions: [kleinnconrad/utilities.skills](https://github.com/kleinnconrad/utilities.skills).
