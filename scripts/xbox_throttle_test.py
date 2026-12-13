#!/usr/bin/env python3
"""
Minimal Xbox -> ESC throttle test (no web UI / full drive loop).
Run on the Pi with manage.py drive STOPPED:

  cd ~/mycar
  python ~/code/donkeycar/scripts/xbox_throttle_test.py

Right stick forward or RT should spin the motor; prints thr and PWM pulse.
Ctrl+C to stop at neutral.
"""
import os
import sys
import time
import fcntl
import argparse


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', default='/dev/input/js0')
    parser.add_argument('--config', default='./config.py')
    parser.add_argument('--myconfig', default='myconfig.py')
    args = parser.parse_args()

    import donkeycar as dk
    from donkeycar.parts import pins
    from donkeycar.parts.actuator import PulseController
    from donkeycar.parts.controller import (
        XboxOneJoystick, xbox_trigger_magnitude)

    cfg = dk.load_config(args.config, args.myconfig)
    dt = cfg.PWM_STEERING_THROTTLE
    zero = int(dt['THROTTLE_STOPPED_PWM'])
    fwd = int(dt['THROTTLE_FORWARD_PWM'])
    scale = float(getattr(cfg, 'JOYSTICK_MAX_THROTTLE', 1.0))
    tdir = float(getattr(cfg, 'JOYSTICK_THROTTLE_DIR', -1.0))

    pin = pins.pwm_pin_by_id(dt['PWM_THROTTLE_PIN'])
    pwm = PulseController(
        pwm_pin=pin,
        pwm_scale=float(dt.get('PWM_THROTTLE_SCALE', 1.0)),
        pwm_inverted=bool(dt.get('PWM_THROTTLE_INVERTED', False)))
    pwm.set_pulse(zero)
    print(f"ESC neutral {zero} on {dt['PWM_THROTTLE_PIN']}; "
          f"forward={fwd} scale={scale}")

    js = XboxOneJoystick(args.device)
    if not js.init():
        print(f"FAIL: cannot open {args.device}")
        return 1
    flags = fcntl.fcntl(js.jsdev, fcntl.F_GETFL)
    fcntl.fcntl(js.jsdev, fcntl.F_SETFL, flags | os.O_NONBLOCK)
    print(f"OK: {js.js_name}. Right stick / RT. Ctrl+C to stop.")

    last = None
    try:
        while True:
            while True:
                b, bs, a, av = js.poll()
                if b is None and a is None:
                    break
            stick = js.axis_states.get('right_stick_vert', 0.0)
            rt = xbox_trigger_magnitude(
                js.axis_states.get('right_trigger', 0.0))
            stick_thr = tdir * stick * scale
            # RT is absolute forward (ignore stick dir)
            thr = max(stick_thr, rt * scale)
            if thr < 0:
                thr = 0.0  # forward-only
            if thr > 0:
                pulse = int(zero + thr * (fwd - zero))
            else:
                pulse = zero
            pwm.set_pulse(pulse)
            line = (f"stick_y={stick:+.2f} RT={rt:.2f} "
                    f"thr={thr:+.2f} pulse={pulse}")
            if line != last:
                print(line)
                last = line
            time.sleep(0.05)
    except KeyboardInterrupt:
        print("\nneutral")
    finally:
        pwm.set_pulse(zero)
    return 0


if __name__ == '__main__':
    sys.exit(main())
