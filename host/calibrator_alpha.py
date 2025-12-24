import time
from CapsuleSDK.Capsule import Capsule
from CapsuleSDK.DeviceLocator import DeviceLocator
from CapsuleSDK.DeviceType import DeviceType
from CapsuleSDK.Device import Device
from CapsuleSDK.Calibrator import Calibrator

PLATFORM = 'mac'

def simple_connect():
    if PLATFORM == 'win':
        capsuleLib = Capsule('./CapsuleClient.dll')
    else:
        capsuleLib = Capsule('./libCapsuleClient.dylib')
    loc = DeviceLocator(capsuleLib.get_lib())
    dev_holder = {'d': None}
    def on_dev_list(locator, info, r):
        if info:
            chosen = info[0]
            dev_holder['d'] = Device(locator, chosen.get_serial(), locator.get_lib())
    loc.set_on_devices_list(on_dev_list)
    loc.request_devices(device_type=DeviceType.Band, seconds_to_search=6)
    for _ in range(300):
        try: loc.update()
        except: pass
        if dev_holder['d'] is not None: break
        time.sleep(0.02)
    return loc, dev_holder['d']

def main():
    loc, device = simple_connect()
    if device is None:
        print('no device'); return
    device.connect(bipolarChannels=False)
    for _ in range(200):
        try: loc.update()
        except: pass
        time.sleep(0.01)
    calibrator = Calibrator(device, loc.get_lib())
    done = False
    def on_cal(c, data):
        print('Calibration finished: lower', data.lowerFrequency, 'upper', data.upperFrequency, 'individual', data.individualFrequency)
        nonlocal done
        done = True
    calibrator.set_on_calibration_finished(on_cal)
    print('Close eyes for calibration (25s)')
    calibrator.calibrate_quick()
    for _ in range(500):
        try: loc.update()
        except: pass
        if done: break
        time.sleep(0.05)
    try:
        data = calibrator.get_individual_nfb()
        print('Power info not always available in SDK; read from calibrator obj:', data)
    except Exception as e:
        print('Cannot read individual NFB data:', e)
    device.disconnect()

if __name__ == '__main__':
    main()