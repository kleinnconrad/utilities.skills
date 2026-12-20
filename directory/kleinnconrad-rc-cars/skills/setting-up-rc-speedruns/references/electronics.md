# Electronics

## Throttle calibration of the ESC

Repeat it after every change of the transmitter, the receiver or the throttle end points. If it is skipped, the ESC does
not reach full output at full trigger, and nothing else looks wrong.

Prepare the transmitter: throttle trim 0, end points for throttle and brake 100 %, no throttle curve, no ABS, no speed
limiter. Put the car on a stand with the wheels in the air.

The steps depend on the ESC, so use its manual. For the Hobbywing QuicRun WP 10BL120 G2:

1. Switch on the transmitter. Hold the SET button, switch on the ESC, release the button when the red LED flashes.
2. Trigger in neutral, press SET: the green LED flashes once.
3. Full throttle, hold, press SET: it flashes twice.
4. Full brake, hold, press SET: it flashes three times.
5. Release the trigger and wait for three seconds.

Then do the bench test. Afterwards set the throttle curve again, if one was used.

## Bench test with a tachometer

1. Car on a stand, fixed, nothing loose near the wheels. Nobody in the plane of the wheels: parts can be thrown out. In
   the project the O-rings of the cup joints slipped in this test and the pins flew out.
2. Reflector on the outside of one rear wheel. Full battery, note the voltage.
3. Tyres can come apart at this speed without load. Check the glue seams and the foam for cuts first, or take the wheels off and
   put the reflector on the hex hub.
4. Full throttle for a few seconds only.
5. Compare the axle speed with the calculated one ([calculations.md](calculations.md)): at least 95 %.

Reference: 11,200 rpm measured, 11,270 rpm calculated (3700 KV, 12.6 V, 43T/72T, internal ratio 2.47), so 99 %.

## Punch

Level 1 for a tall gearing, and push the car gently at the start. A sensorless motor with a tall gearing draws its
highest current when starting.

## Direction of the motor

If the car goes backward in the forward gear, swap two motor wires. Do not reverse the throttle channel instead: the ESC
then drives in its reverse gear, with less power and a bad start.

## Fail-safe

Set it so that the car brakes when the signal is lost. Test it with the wheels in the air: run slowly, switch the
transmitter off, the wheels must stop. Repeat after every change of the transmitter or the receiver.

## Gyro

- Mount it flat, parallel to the length of the car, with the tape that came with it, away from the motor.
- Between receiver and servo. The gain through a separate channel allows changes on the track.
- **Check the direction before driving:** turn the car by hand to the left, the front wheels must steer to the right. If
  not, reverse the gyro. A gyro in the wrong direction spins the car.
- Start with a low gain at low speed. 40 % worked in the project. The right gain falls with speed: if the steering
  oscillates on a fast run, reduce it.
- A gyro hides small faults of the geometry. Make the car run straight without it first.

## GPS

- On the front bumper or on top, not below carbon: carbon shields the signal.
- Wait for the fix before driving. Secure it with hook tape and a cable tie.
- 10 Hz or faster. Note the voltage next to each speed.
- To log rpm and temperatures as well, see the skill building-esp32-rc-telemetry.

## Temperature

Measure the motor and the ESC right after each run. Stop above approx. 80 °C at the motor. A cold motor after a full
speed run is a finding too: the motor did not get full power.
