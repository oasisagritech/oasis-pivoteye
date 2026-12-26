"""The node drivers with the real Pi libraries (pyserial, smbus2) talking to modelled devices."""
import os
import sys
import threading
import time
from types import SimpleNamespace

import numpy as np
import pytest

from pivoteye.geo import bearing_deg
from pivoteye.node import hardware

CENTER = (30.0, 31.0)


def rmc(east_deg: float, status: str = "A") -> bytes:
    lon = CENTER[1] + east_deg
    return f"$GNRMC,120000.00,{status},3006.0000,N,{int(lon):03d}{(lon % 1) * 60:07.4f},E,0.0,0.0,010126,,,A*00\r\n".encode()


@pytest.fixture
def gps():
    pytest.importorskip("termios")  # Linux and macOS only
    pytest.importorskip("serial")
    master, slave = os.openpty()
    yield hardware.GpsAngle(*CENTER, port=os.ttyname(slave)), master
    os.close(slave)
    os.close(master)


def test_gps_angle_is_where_the_tower_is_now_not_an_old_queued_position(gps):
    # The agent asks about every 10 s; the GPS writes every second, so old positions pile up.
    device, master = gps
    for i in range(10):
        os.write(master, rmc(0.001 * i))
    time.sleep(0.1)
    threading.Timer(0.3, lambda: os.write(master, rmc(0.05))).start()
    assert device.angle() == pytest.approx(bearing_deg(*CENTER, 30.1, 31.05), abs=0.01)


def test_gps_without_a_fix_or_without_data_gives_no_angle(gps):
    device, master = gps
    threading.Timer(0.2, lambda: os.write(master, rmc(0.05, status="V"))).start()
    assert device.angle() is None
    start = time.monotonic()
    assert device.angle() is None  # unplugged: gives up after a few seconds
    assert time.monotonic() - start < 4


def crc8(data: bytes) -> int:
    crc = 0xFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc << 1 ^ 0x31 if crc & 0x80 else crc << 1) & 0xFF
    return crc


@pytest.mark.parametrize("damaged", [False, True])
def test_sht45_reading_through_smbus2(monkeypatch, damaged):
    if sys.platform != "linux":
        pytest.skip("I2C needs Linux")
    smbus2 = pytest.importorskip("smbus2")
    sent = []

    def ioctl(fd, request, data=0):
        if request != smbus2.smbus2.I2C_RDWR:
            return 0
        for i in range(data.nmsgs):
            msg = data.msgs[i]
            assert msg.addr == 0x44
            if msg.flags & 1:
                t, h = round((38.5 + 45) / 175 * 65535), round((22.0 + 6) / 125 * 65535)
                t, h = t.to_bytes(2, "big"), h.to_bytes(2, "big")
                reply = bytearray(t + bytes([crc8(t)]) + h + bytes([crc8(h)]))
                reply[0] ^= 0x10 if damaged else 0  # one wrong bit on the cable
                for k, byte in enumerate(reply):
                    msg.buf[k] = bytes([byte])
            else:
                sent.append(ord(msg.buf[0]))
        return 0

    monkeypatch.setattr(smbus2.smbus2, "ioctl", ioctl)
    monkeypatch.setattr(smbus2.smbus2.os, "open", lambda *a: os.dup(1))
    if damaged:
        with pytest.raises(OSError):
            hardware.SHT45().read()
        return
    air_c, humidity = hardware.SHT45().read()
    assert sent == [0xFD]
    assert air_c == pytest.approx(38.5, abs=0.01) and humidity == pytest.approx(22.0, abs=0.01)


def test_lepton_frame_from_a_stream_that_starts_mid_frame(monkeypatch):
    scene = 25 + np.arange(160)[None, :] * 0.05 + np.arange(120)[:, None] * 0.1
    raw = np.round((scene + 273.15) * 100).astype(">u2")

    def packets():
        yield from (bytes([0x0F, 0xFF]) + bytes(162) for _ in range(5))  # discard packets
        while True:
            for seg in (3, 4, 0, 0, 1, 2):  # 0: the camera repeats invalid segments
                for line in range(60):
                    row = (max(seg, 1) - 1) * 30 + line // 2
                    col = line % 2 * 80
                    head = bytes([(seg << 4) if line == 20 else 0, line, 0, 0])
                    yield head + raw[row, col:col + 80].tobytes()

    class SpiDev:
        def __init__(self):
            self.stream = packets()

        def open(self, bus, device):
            pass

        def readbytes(self, n):
            assert n == hardware.LEPTON_PKT and self.mode == 3 and self.max_speed_hz <= 20_000_000
            return list(next(self.stream))

    monkeypatch.setitem(sys.modules, "spidev", SimpleNamespace(SpiDev=SpiDev))
    np.testing.assert_allclose(hardware.Lepton().read_c(), scene, atol=0.006)
