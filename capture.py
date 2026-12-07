"""Capture lifecycle for files and reconnectable camera streams."""
import time


def capture_frames(open_capture, report, *, live, retry_delay=1.0, clock=time.monotonic, sleep=time.sleep):
    """Yield a frame and whether it is the first frame after a disconnect."""
    outage_started = None
    while True:
        capture = open_capture()
        try:
            if capture.isOpened():
                while True:
                    ok, frame = capture.read()
                    if not ok:
                        break
                    recovered = outage_started is not None
                    if recovered:
                        report('online', (clock() - outage_started) * 1000)
                        outage_started = None
                    yield frame, recovered
                if not live:
                    report('ended', None)
                    return
            elif not live:
                raise OSError('Unable to open video file.')
        finally:
            capture.release()

        if outage_started is None:
            outage_started = clock()
            report('offline', None)
        sleep(retry_delay)
