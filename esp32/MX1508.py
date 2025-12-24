from machine import Pin, PWM

class MX1508(object):
    def __init__(self, in1, in2, freq=1000):
        self.freq = freq
        self.sp = 0
        self.p_in1 = PWM(Pin(in1, Pin.OUT), freq=self.freq)
        self.p_in2 = PWM(Pin(in2, Pin.OUT), freq=self.freq)
        self.stop()

    def stop(self):
        try:
            self.p_in1.duty(0)
            self.p_in2.duty(0)
        except Exception:
            pass

    def forward(self, s=None):
        if s is not None:
            self.sp = min(1023, max(0, int(s)))
        self.p_in2.duty(0)
        self.p_in1.duty(self.sp)

    def reverse(self, s=None):
        if s is not None:
            self.sp = min(1023, max(0, int(s)))
        self.p_in1.duty(0)
        self.p_in2.duty(self.sp)

    def speed(self, s=None):
        if s is None:
            return self.sp
        else:
            self.sp = min(1023, max(0, int(s)))