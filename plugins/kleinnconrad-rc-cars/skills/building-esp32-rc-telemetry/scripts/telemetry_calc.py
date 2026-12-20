"""Check the design of a telemetry logger: rpm resolution, GPS rate, baud rate, forces on the magnet, memory.

Needs Python 3.12 or newer, no packages.

Usage:
    python telemetry_calc.py --max-rpm 30000 --interval-ms 100 --gps-hz 5 --module NEO-6M --baud 38400 --top-speed 130
    python telemetry_calc.py --max-rpm 30000 --magnets 2 --magnet-mass 0.1 --magnet-radius 4

Where to get the largest shaft speed: gearing.py of the skill designing-rc-car-parts, at full charge.
Lines start with ok, WARN (works with a limit that should be known) or FAIL. Exit code 1 if there is a FAIL.
"""
import argparse
import math
import sys

COUNTER_LIMIT = 30000        # pulses until the counter of the original firmware wraps
GLITCH_US = 12.7             # longest glitch filter of the ESP32 pulse counter
NMEA_BYTES = {"all": 480, "rmc+gga": 150}     # per position, roughly
RECORD_BYTES = 170           # one line of the log


def main():
    ap = argparse.ArgumentParser(description="Design check of an RC telemetry logger.")
    ap.add_argument("--max-rpm", type=float, required=True, help="largest speed of the shaft with the magnet")
    ap.add_argument("--magnets", type=int, default=1, help="pulses per revolution")
    ap.add_argument("--interval-ms", type=float, default=100, help="time between two records")
    ap.add_argument("--rpm-window", type=int, default=2, help="records over which the rpm is taken (RPM_WINDOW in config.h)")
    ap.add_argument("--gps-hz", type=float, default=1)
    ap.add_argument("--module", choices=["NEO-6M", "NEO-7M"], default="NEO-7M", help="sets the highest GPS rate: 5 or 10 Hz")
    ap.add_argument("--baud", type=int, default=9600, help="serial speed of the GPS module")
    ap.add_argument("--sentences", choices=NMEA_BYTES, default="rmc+gga", help="what the GPS module sends (default of the module: all)")
    ap.add_argument("--top-speed", type=float, help="km/h")
    ap.add_argument("--hold", type=float, default=2.0, help="seconds at top speed (default 2)")
    ap.add_argument("--magnet-mass", type=float, default=0.1, help="g (default 0.1: disc 4 x 1 mm)")
    ap.add_argument("--magnet-radius", type=float, default=4.0, help="mm from the shaft axis to the centre of the magnet")
    args = ap.parse_args()
    if min(args.max_rpm, args.magnets, args.interval_ms, args.gps_hz, args.baud, args.magnet_radius) <= 0:
        ap.error("all values must be greater than 0")
    failed = 0

    def say(level, text):
        nonlocal failed
        failed += level == "FAIL"
        print(f"{level:4} {text}")

    # rpm
    step = 60000 / args.interval_ms / args.rpm_window / args.magnets
    share = step / args.max_rpm
    say("ok" if share <= 0.01 else "WARN", f"rpm in steps of {step:.0f}, {share:.1%} of the largest speed"
        + ("" if share <= 0.01 else ". Finer: longer interval, a second magnet, or average afterwards"))
    hz = args.max_rpm / 60 * args.magnets
    pulse_us = 1e6 / hz * (4 / (2 * math.pi * args.magnet_radius))       # magnet about 4 mm wide
    say("ok" if pulse_us > 4 * GLITCH_US else "FAIL", f"{hz:.0f} pulses per second, each about {pulse_us:.0f} us long; "
        f"the glitch filter must stay well below (at most {GLITCH_US} us)")
    wrap = COUNTER_LIMIT / hz
    say("ok" if wrap > 3 * args.interval_ms / 1000 else "FAIL", f"the counter reaches {COUNTER_LIMIT} after {wrap:.0f} s at the earliest")

    # GPS
    need = args.gps_hz * NMEA_BYTES[args.sentences] * 10
    load = need / args.baud
    say("ok" if load < 0.7 else "FAIL", f"GPS needs about {need:.0f} of {args.baud} baud ({load:.0%})"
        + ("" if load < 0.7 else ". Fewer sentences, a higher baud rate or a lower rate"))
    limit = {"NEO-6M": 5, "NEO-7M": 10}[args.module]
    if args.gps_hz > limit:
        say("FAIL", f"the {args.module} gives at most {limit} positions per second")
    if args.top_speed:
        metres = args.top_speed / 3.6 / args.gps_hz
        values = args.hold * args.gps_hz
        say("ok" if values >= 8 else "WARN", f"{metres:.1f} m between two positions at {args.top_speed:g} km/h, about {values:.0f} speed values "
            f"in {args.hold:g} s at top speed" + ("" if values >= 8 else ". The real peak can be missed: higher GPS rate, or calculate it from the rpm"))
    if args.gps_hz > 1 and args.gps_hz * 1.5 > 1000 / args.interval_ms:
        say("WARN", f"{args.gps_hz:g} positions and {1000 / args.interval_ms:g} records per second: single positions can get lost. Log twice as often")

    # magnet
    omega = args.max_rpm * 2 * math.pi / 60
    force = args.magnet_mass / 1000 * omega ** 2 * args.magnet_radius / 1000
    say("WARN" if force > 1 else "ok", f"{force:.1f} N pull each magnet of {args.magnet_mass:g} g off the shaft ({force / (args.magnet_mass / 1000 * 9.81):.0f} times its "
        "weight). Sleeve or shrink tube over it, not only glue")
    if args.magnets == 1:
        say("WARN" if force > 0.5 else "ok", f"a single magnet is an imbalance of {force:.1f} N that turns with the shaft. Put a second one (or the same "
            "mass) on the opposite side")

    # memory
    hour = 3600 * 1000 / args.interval_ms * RECORD_BYTES / 1e6
    print(f"     about {hour:.1f} MB per hour; DS18B20: one new value per 0.75 s at most, whatever the log rate is")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
