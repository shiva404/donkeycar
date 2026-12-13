from .setup import on_pi

from donkeycar.parts.actuator import PCA9685, PWMSteering, PWMThrottle
import pytest


class _FakePulseController:
    def __init__(self):
        self.pulses = []

    def set_pulse(self, pulse):
        self.pulses.append(pulse)


def test_pwm_throttle_forward_only_no_divzero():
    # ESC with reverse == stopped must not crash on zero/negative throttle
    ctrl = _FakePulseController()
    th = PWMThrottle(ctrl, max_pulse=410, min_pulse=380, zero_pulse=380)
    # init should only send neutral (not max/min blip)
    assert ctrl.pulses[0] == 380
    assert 410 not in ctrl.pulses
    th.run_threaded(0.0)
    assert th.pulse == 380
    th.run_threaded(-0.5)
    assert th.pulse == 380
    th.run_threaded(0.5)
    assert th.pulse == 395  # halfway 380..410
    th.run_threaded(None)
    assert th.pulse == 380
    th.running = False


@pytest.mark.skipif(on_pi() == False, reason='Not on RPi')
def test_PCA9685():
    c = PCA9685(0)

@pytest.mark.skipif(on_pi() == False, reason='Not on RPi')
def test_PWMSteering():
    c = PCA9685(0)
    s = PWMSteering(c, 300, 440)
