import argparse
import json
from pathlib import Path
from time import monotonic

import cv2

from .engine import Engine
from .media import inspect_image, inspect_video
from .stream import Options, Stream, annotate


def webcam(engine, options, camera, seconds):
    capture = cv2.VideoCapture(camera)
    if not capture.isOpened():
        capture.release()
        raise RuntimeError("Cannot open webcam; check camera index and OS permissions")
    try:
        stream = Stream(engine, options)
        started = monotonic()
        next_frame = started
        while monotonic() - started < seconds:
            success, frame = capture.read()
            if not success:
                raise RuntimeError("Webcam frame could not be read")
            now = monotonic()
            if now >= next_frame:
                payload = stream.process(frame, now - started)
                cv2.imshow("VIGILON", annotate(frame, payload, options.zones))
                for event in payload["events"]:
                    print(json.dumps(event), flush=True)
                next_frame = now + 1 / options.fps
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        capture.release()
        cv2.destroyAllWindows()


def main():
    parser = argparse.ArgumentParser(description="VIGILON local image, video and webcam inference")
    parser.add_argument("mode", choices=["image", "video", "webcam"])
    parser.add_argument("source", nargs="?")
    parser.add_argument("--device", choices=["auto", "cpu", "mps", "cuda"], default="auto")
    parser.add_argument("--no-accident", action="store_true")
    parser.add_argument("--options", type=Path, help="JSON inference options")
    parser.add_argument("--annotated", type=Path, help="Path to output JPEG or MP4")
    parser.add_argument("--json", type=Path, help="Path to JSON detections and events")
    parser.add_argument("--seconds", type=int, default=30)
    args = parser.parse_args()
    if args.seconds < 1 or args.seconds > 600:
        parser.error("--seconds must be between 1 and 600")
    if args.mode != "webcam" and not args.source:
        parser.error("Provide an image or video file")
    if args.mode == "webcam" and (args.annotated or args.json):
        parser.error("Webcam displays a live window and prints JSON events")
    if args.mode == "video" and args.annotated and args.annotated.suffix.lower() != ".mp4":
        parser.error("Annotated video output must use .mp4")
    if args.source and args.mode != "webcam":
        source = Path(args.source).resolve()
        if not source.is_file():
            parser.error("Source file does not exist")
        for output in (args.annotated, args.json):
            if output and output.resolve() == source:
                parser.error("Output must differ from source")
    options = Options.model_validate_json(args.options.read_text()) if args.options else Options()
    engine = Engine(args.device, accident=not args.no_accident)
    if args.mode == "webcam":
        webcam(engine, options, int(args.source or "0"), args.seconds)
        return
    if args.mode == "image":
        frame, payload = inspect_image(engine, source, options)
        if args.annotated and not cv2.imwrite(
            str(args.annotated), annotate(frame, payload, options.zones)
        ):
            raise RuntimeError("Cannot write annotation")
    else:
        payload = inspect_video(engine, source, options, args.seconds, args.annotated)
    result = json.dumps(payload, indent=2) + "\n"
    if args.json:
        args.json.write_text(result)
    else:
        print(result, end="")


if __name__ == "__main__":
    main()
