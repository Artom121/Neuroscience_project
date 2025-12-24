import time
import threading
import numpy as np
import matplotlib
matplotlib.use('TkAgg')
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation

from CapsuleSDK.Capsule import Capsule
from CapsuleSDK.DeviceLocator import DeviceLocator
from CapsuleSDK.DeviceType import DeviceType
from CapsuleSDK.Device import Device
from CapsuleSDK.EEGTimedData import EEGTimedData

from eeg_utils import *

PLATFORM = 'mac'
SAMPLE_RATE = 250
EEG_WINDOW_SECONDS = 4.0
CHANNELS = 4
BUFFER_LEN = int(SAMPLE_RATE * EEG_WINDOW_SECONDS)

TARGET_SERIAL = None

class EventFiredState:
    def __init__(self): self._awake = False
    def is_awake(self): return self._awake
    def set_awake(self): self._awake = True
    def sleep(self): self._awake = False

device = None
device_locator = None

device_list_event = EventFiredState()
conn_event = EventFiredState()
eeg_event = EventFiredState()

ring = RingBuffer(n_channels=CHANNELS, maxlen=BUFFER_LEN)
channel_names = []


def on_device_list(locator, info, fail_reason):
    global device
    if not info:
        print('No devices')
        return
    chosen = info[0]
    print('Using device:', chosen.get_serial(), chosen.get_name())
    device = Device(locator, chosen.get_serial(), locator.get_lib())
    device_list_event.set_awake()


def on_connection_status_changed(d, status):
    global channel_names
    print('Connection status changed:', status)
    try:
        ch_obj = device.get_channel_names()
        channel_names = [ch_obj.get_name_by_index(i) for i in range(len(ch_obj))]
        print('Channel names:', channel_names)
    except Exception:
        channel_names = []
    conn_event.set_awake()


def on_eeg(d, eeg: EEGTimedData):
    samples = eeg.get_samples_count()
    ch = eeg.get_channels_count()
    if samples <= 0: return
    block = np.zeros((ch, samples), dtype=float)
    for i in range(samples):
        for c in range(ch):
            block[c, i] = eeg.get_processed_value(c, i)
    if block.shape[0] >= CHANNELS:
        ring.append_block(block[:CHANNELS, :])
    else:
        padded = np.zeros((CHANNELS, block.shape[1]))
        padded[:block.shape[0], :] = block
        ring.append_block(padded)
    if not eeg_event.is_awake():
        eeg_event.set_awake()

fig, (ax_eeg, ax_psd, ax_alpha) = plt.subplots(3,1, figsize=(10,9))
lines_eeg = [ax_eeg.plot([], [], label=f'Ch{i}')[0] for i in range(CHANNELS)]
lines_psd = [ax_psd.plot([], [], label=f'PSD Ch{i}')[0] for i in range(CHANNELS)]
lines_alpha = [ax_alpha.plot([], [], label=f'Alpha Ch{i}')[0] for i in range(CHANNELS)]

ax_eeg.set_title('EEG'); ax_eeg.set_ylabel('uV')
ax_psd.set_title('PSD'); ax_psd.set_xlim(0,40)
ax_alpha.set_title('Alpha power'); ax_alpha.set_xlabel('time (s)')


def update_plot(_):
    buf = ring.get()
    if buf.shape[1] == 0:
        return lines_eeg + lines_psd + lines_alpha
    t = np.linspace(-EEG_WINDOW_SECONDS, 0, buf.shape[1])
    for i in range(CHANNELS):
        lines_eeg[i].set_data(t, buf[i,:])
    freqs, psd = compute_psd_mne(buf, sfreq=SAMPLE_RATE, fmin=1, fmax=50, n_fft=int(SAMPLE_RATE*2))
    for i in range(min(CHANNELS, psd.shape[0])):
        lines_psd[i].set_data(freqs, psd[i,:])
        alpha_pow = integrate_band(freqs, psd[i,:], 8, 13)
        lines_alpha[i].set_data([0], [alpha_pow])
    ax_eeg.relim(); ax_eeg.autoscale_view()
    ax_psd.relim(); ax_psd.autoscale_view()
    return lines_eeg + lines_psd + lines_alpha


def main():
    global device_locator, device
    if PLATFORM == 'win':
        capsuleLib = Capsule('./CapsuleClient.dll')
    else:
        capsuleLib = Capsule('./libCapsuleClient.dylib')
    device_locator = DeviceLocator(capsuleLib.get_lib())
    device_locator.set_on_devices_list(on_device_list)
    device_locator.request_devices(device_type=DeviceType.Band, seconds_to_search=8)
    if not _wait(device_list_event, 'device list', 12):
        print('no device'); return
    device.set_on_connection_status_changed(on_connection_status_changed)
    device.set_on_eeg(on_eeg)
    device.connect(bipolarChannels=False)
    if not _wait(conn_event, 'connect', 20): print('conn fail'); return
    device.start()

    ani = FuncAnimation(fig, update_plot, interval=200)
    def updater():
        while plt.fignum_exists(fig.number):
            try: device_locator.update()
            except: pass
            time.sleep(0.01)
    t = threading.Thread(target=updater, daemon=True); t.start()
    plt.tight_layout(); plt.show()
    device.stop(); device.disconnect()


def _wait(ev, name, t):
    print(f'Waiting {name} up to {t}s')
    steps = int(t*50)
    for _ in range(steps):
        try: device_locator.update()
        except: pass
        if ev.is_awake(): return True
        time.sleep(0.02)
    return False

if __name__ == '__main__':
    main()