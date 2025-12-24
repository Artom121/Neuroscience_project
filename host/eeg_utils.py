
import numpy as np
from collections import deque

SAMPLE_RATE = 250

class RingBuffer:
    def __init__(self, n_channels, maxlen):
        self.n = n_channels
        self.maxlen = int(maxlen)
        self._buf = deque(maxlen=self.maxlen)

    def append_block(self, block):
        for i in range(block.shape[1]):
            sample = block[:, i].astype(float)
            self._buf.append(sample)

    def get(self):
        if len(self._buf) == 0:
            return np.zeros((self.n, 0))
        arr = np.stack(self._buf, axis=1)
        if arr.shape[0] != self.n:
            pad = np.zeros((self.n - arr.shape[0], arr.shape[1]))
            arr = np.vstack([arr, pad])
        return arr


def compute_psd_mne(data, sfreq=250.0, fmin=1.0, fmax=50.0, n_fft=None):
    import mne
    if n_fft is None:
        n_fft = int(sfreq * 2)
    psd, freqs = mne.time_frequency.psd_array_welch(data, sfreq=sfreq, n_fft=n_fft, n_overlap=0, fmin=fmin, fmax=fmax, verbose=False)
    return freqs, psd


def integrate_band(freqs, psd_channel, low, high):
    idx = (freqs >= low) & (freqs <= high)
    if not idx.any():
        return 0.0
    return float(np.trapz(psd_channel[idx], freqs[idx]))


class RealTimeFilter:
    def __init__(self, sfreq, l_freq, h_freq, n_channels):
        from scipy import signal
        nyq = 0.5 * sfreq
        low = l_freq / nyq if l_freq is not None else None
        high = h_freq / nyq if h_freq is not None else None
        if low is None:
            b, a = signal.butter(4, high, btype='low')
        elif high is None:
            b, a = signal.butter(4, low, btype='high')
        else:
            b, a = signal.butter(4, [low, high], btype='band')
        self.b = b; self.a = a
        self.zi = None

    def apply(self, block):
        from scipy import signal
        if self.zi is None:
            self.zi = np.zeros((block.shape[0], max(len(self.a), len(self.b)) - 1))
        out = np.zeros_like(block)
        for ch in range(block.shape[0]):
            out[ch, :], self.zi[ch, :] = signal.lfilter(self.b, self.a, block[ch, :], zi=self.zi[ch, :])
        return out