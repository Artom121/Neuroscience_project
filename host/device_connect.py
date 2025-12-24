import time
from CapsuleSDK.Capsule import Capsule
from CapsuleSDK.DeviceLocator import DeviceLocator
from CapsuleSDK.DeviceType import DeviceType
from CapsuleSDK.Device import Device
from CapsuleSDK.Resistances import Resistances

PLATFORM = 'mac'  # 'mac' or 'win'
TARGET_SERIAL = None

class EventFiredState:
    def __init__(self): self._awake = False
    def is_awake(self): return self._awake
    def set_awake(self): self._awake = True
    def sleep(self): self._awake = False

device_locator = None
device = None

device_list_event = EventFiredState()
conn_event = EventFiredState()


def non_blocking_cond_wait(wake_event: EventFiredState, name: str, total_sleep_time: int):
    print(f"Waiting {name} up to {total_sleep_time}s...")
    steps = int(total_sleep_time * 50)
    for _ in range(steps):
        if device_locator is not None:
            try:
                device_locator.update()
            except Exception:
                pass
        if wake_event.is_awake():
            return True
        time.sleep(0.02)
    return False


def on_device_list(locator, info, fail_reason):
    global device
    if len(info) == 0:
        print("No devices found.")
        return
    chosen = info[0] if TARGET_SERIAL is None else None
    if TARGET_SERIAL is not None:
        for dev in info:
            if dev.get_serial() == TARGET_SERIAL:
                chosen = dev
                break
    if chosen is None:
        print("Target serial not found")
        return
    print("Connecting to:")
    print("Serial:", chosen.get_serial())
    print("Name:", chosen.get_name())
    print("FW:", chosen.get_firmware())
    print("Type:", chosen.get_type())
    device = Device(locator, chosen.get_serial(), locator.get_lib())
    device_list_event.set_awake()


def on_connection_status_changed(d, status):
    print("Connection status changed:", status)
    conn_event.set_awake()


def main():
    global device_locator, device
    if PLATFORM == 'win':
        capsuleLib = Capsule('./CapsuleClient.dll')
    else:
        capsuleLib = Capsule('./libCapsuleClient.dylib')

    device_locator = DeviceLocator(capsuleLib.get_lib())
    device_locator.set_on_devices_list(on_device_list)
    device_locator.request_devices(device_type=DeviceType.Band, seconds_to_search=8)

    if not non_blocking_cond_wait(device_list_event, 'device list', 12):
        print("No device discovered. Exiting.")
        return

    device.set_on_connection_status_changed(on_connection_status_changed)
    device.connect(bipolarChannels=False)

    if not non_blocking_cond_wait(conn_event, 'device connection', 20):
        print("Device failed to connect.")
        return

    device.start()

    try:
        info = device.get_info()
        print("Device info:")
        print(" serial:", info.get_serial())
        print(" name:", info.get_name())
        print(" firmware:", info.get_firmware())
        print(" type:", info.get_type())
    except Exception as e:
        print("Failed to get device info:", e)

    def on_resistances(dev, resistances_obj: Resistances):
        vals_ohm = [resistances_obj.get_value(i) for i in range(len(resistances_obj))]
        vals_kohm = [v/1000.0 for v in vals_ohm]
        print("Resistances (kOhm):", [round(v, 3) for v in vals_kohm])

    device.set_on_resistances(lambda d, r: on_resistances(d, r))

    print("Listening resistances for 6 seconds...")
    start = time.time()
    while time.time() - start < 6:
        try:
            device_locator.update()
        except Exception:
            pass
        time.sleep(0.05)

    device.stop()
    device.disconnect()
    print("Done")

if __name__ == '__main__':
    main()