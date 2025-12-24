import socket
import time
import numpy as np
from CapsuleSDK.Capsule import Capsule
from CapsuleSDK.DeviceLocator import DeviceLocator
from CapsuleSDK.DeviceType import DeviceType
from CapsuleSDK.Device import Device
from CapsuleSDK.EEGTimedData import EEGTimedData
from eeg_utils import RingBuffer, compute_psd_mne, integrate_band, SAMPLE_RATE

ESP32_IP = '192.168.0.61'
ESP32_PORT = 9999
ALPHA_THRESH = 1e-11
BETA_THRESH = 1e-11

WINDOW_SEC = 2.0
BUFFER_LEN = int(SAMPLE_RATE * WINDOW_SEC)
CHANNELS = 4

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

class EventFiredState:
    def __init__(self): self._awake = False
    def is_awake(self): return self._awake
    def set_awake(self): self._awake = True
    def sleep(self): self._awake = False


def connect_device(platform='mac'):
    if platform == 'win':
        capsuleLib = Capsule('./CapsuleClient.dll')
    else:
        capsuleLib = Capsule('./libCapsuleClient.dylib')
    loc = DeviceLocator(capsuleLib.get_lib())
    device_holder = {'device': None, 'found': False}
    def on_device_list(locator, info, fail_reason):
        if not info: return
        chosen = info[0]
        device_holder['device'] = Device(locator, chosen.get_serial(), locator.get_lib())
        device_holder['found'] = True
    loc.set_on_devices_list(on_device_list)
    loc.request_devices(device_type=DeviceType.Band, seconds_to_search=6)
    # poll
    for _ in range(300):
        try: loc.update()
        except: pass
        if device_holder['found']: break
        time.sleep(0.02)
    return loc, device_holder['device']


def main():
    loc, device = connect_device('mac')
    if device is None:
        print('device not found'); return
    ring = RingBuffer(n_channels=CHANNELS, maxlen=BUFFER_LEN)

    def on_eeg(d, eeg: EEGTimedData):
        samples = eeg.get_samples_count(); ch = eeg.get_channels_count()
        if samples<=0: return
        block = np.zeros((ch, samples))
        for i in range(samples):
            for c in range(ch):
                block[c,i] = eeg.get_processed_value(c,i)
        if block.shape[0] >= CHANNELS:
            ring.append_block(block[:CHANNELS, :])
        else:
            padded = np.zeros((CHANNELS, block.shape[1])); padded[:block.shape[0],:] = block
            ring.append_block(padded)

    device.set_on_eeg(on_eeg)
    device.connect(bipolarChannels=False)
    for _ in range(200):
        try: loc.update()
        except: pass
        time.sleep(0.01)
    device.start()
    print('stream started')

    try:
        while True:
            buf = ring.get()
            if buf.shape[1] >= BUFFER_LEN//2:
                freqs, psd = compute_psd_mne(buf, sfreq=SAMPLE_RATE, fmin=1, fmax=40, n_fft=int(SAMPLE_RATE*2))
                alpha = np.mean([integrate_band(freqs, psd[i,:], 8, 12) for i in range(min(psd.shape[0], CHANNELS))])
                beta = np.mean([integrate_band(freqs, psd[i,:], 13, 30) for i in range(min(psd.shape[0], CHANNELS))])
                if alpha > ALPHA_THRESH:
                    cmd = f'F,60\n'
                elif beta > BETA_THRESH:
                    cmd = f'F,40\n'
                else:
                    cmd = 'B,30\n'
                sock.sendto(cmd.encode('utf-8'), (ESP32_IP, ESP32_PORT))
                print('sent', cmd.strip(), 'alpha', alpha, 'beta', beta)
            time.sleep(0.2)
    except KeyboardInterrupt:
        pass
    finally:
        device.stop(); device.disconnect(); sock.close()

if __name__ == '__main__':
    main()