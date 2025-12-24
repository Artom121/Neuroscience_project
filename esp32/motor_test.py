from time import sleep
from MX1508 import *

motor_L = MX1508(2,4)
motor_R = MX1508(19,18)

Speed = 500
motor_L.stop(); motor_R.stop(); sleep(1)
motor_L.forward(Speed); motor_R.forward(Speed); sleep(3)
motor_L.stop(); motor_R.stop(); sleep(1)
motor_L.reverse(700); motor_R.reverse(700); sleep(5)
motor_L.forward(500); motor_R.forward(500); sleep(3)
motor_L.stop(); motor_R.stop()