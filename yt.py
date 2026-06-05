import importlib.util
import os
import shlex
import shutil
import subprocess
import sys
import time
from dotenv import load_dotenv

load_dotenv()

DEBUG = False

links_path = os.getenv("LINKS_PATH", "links.txt").strip().strip('"')
output_path = os.getenv("OUTPUT_PATH", ".").strip().strip('"')
format_value = os.getenv("FORMAT", "1080").strip().strip('"')
continue_on_error = os.getenv("CONTINUE", "0").strip().strip('"')
use_cookies = os.getenv("USE_COOKIES", "0").strip().strip('"')

path = os.path.join(os.getcwd(), links_path)
output_path = os.path.abspath(output_path)


def command_usable(cmd):
    try:
        result = subprocess.run(
            cmd + ["--version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            shell=False,
        )
        return result.returncode == 0
    except (OSError, FileNotFoundError):
        return False


def get_yt_dlp_cmd():
    yt_dlp_path = shutil.which("yt-dlp")
    if yt_dlp_path and command_usable([yt_dlp_path]):
        return [yt_dlp_path]

    if importlib.util.find_spec("yt_dlp") is not None:
        return [sys.executable, "-m", "yt_dlp"]

    raise RuntimeError(
        "yt-dlp is not available in PATH and yt_dlp python module is not installed. "
        "Install yt-dlp with pip or add it to PATH."
    )


def get_ffmpeg_cmd():
    ffmpeg_path = shutil.which("ffmpeg")
    if ffmpeg_path and command_usable([ffmpeg_path]):
        return [ffmpeg_path]

    if importlib.util.find_spec("imageio_ffmpeg") is not None:
        import imageio_ffmpeg

        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        if ffmpeg_exe and command_usable([ffmpeg_exe]):
            return [ffmpeg_exe]

    raise RuntimeError(
        "ffmpeg is not available in PATH and imageio-ffmpeg is not installed. "
        "Install ffmpeg or imageio-ffmpeg."
    )


try:
    YTDLP_CMD = get_yt_dlp_cmd()
except RuntimeError as exc:
    raise SystemExit(exc)

try:
    FFMPEG_CMD = get_ffmpeg_cmd()
except RuntimeError:
    FFMPEG_CMD = None

if not os.path.isfile(path):
    raise FileNotFoundError(f"Links file not found: {path}")

if not os.path.isdir(output_path):
    os.makedirs(output_path, exist_ok=True)


def custom_print(*args, **kwargs):
    if DEBUG:
        print(*args, **kwargs)


def dwnldremover(url):
    global readz
    global readx

    custom_print("url removed")
    with open(path, "w", encoding="utf-8") as writes:
        new_content = readx.replace(url + "\n", "", 1)
        if new_content == readx:
            new_content = readx.replace(url, "", 1)
        writes.write(new_content)
    readx = new_content
    readz = [line for line in readx.splitlines() if line.strip()]
    return "Url Removed"


def run_command(command, use_shell=False):
    retry = 0
    max_retries = 5

    while retry < max_retries:
        try:
            process = subprocess.Popen(
                command,
                shell=use_shell,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            output = []
            for stdout_line in iter(process.stdout.readline, ""):
                custom_print(stdout_line, end="")
                output.append(stdout_line)

            process.wait()

            if process.returncode == 0:
                return "".join(output)
            raise Exception("Command failed with a non-zero exit code.")

        except Exception as e:
            retry += 1
            custom_print(
                f"Error occurred, retrying in 30 seconds ({retry}/{max_retries} attempts). Error: {e}"
            )
            time.sleep(30)

        finally:
            if process.stdout:
                process.stdout.close()

    raise Exception("Command failed after 5 retries.")


def dwnld(video_url):
    print(f"Downloading: {video_url}")
    target_bytes = 3200000000  # FAT32 limit (safe limit to 3.2 GB)

    try:
        height = int(format_value)
    except ValueError:
        height = 1080

    if not height:
        height = 1080

    # optionally include cookies.txt from current folder when enabled
    cookies_args = []
    if use_cookies == "1":
        cookies_path = os.path.join(os.getcwd(), "cookies.txt")
        if os.path.isfile(cookies_path):
            cookies_args = ["--cookies", cookies_path]
        else:
            custom_print(
                "USE_COOKIES enabled but cookies.txt not found; continuing without cookies"
            )

    info_cmd = (
        YTDLP_CMD
        + cookies_args
        + [
            "--no-warnings",
            "--no-playlist",
            "-f",
            f"bv*[height<={height}]+ba/best",
            "--print",
            "%(filesize,filesize_approx)s|%(duration)s|%(title)s",
            video_url,
        ]
    )

    result = subprocess.check_output(info_cmd, text=True).strip()
    filesize, duration, title = result.split("|", 2)

    filesize = int(filesize) if filesize != "NA" else None
    duration = int(duration) if duration != "NA" else None

    for c in r'\/:*?"<>|':
        title = title.replace(c, "_")

    custom_print("Selected format size:", filesize)

    if filesize and filesize <= target_bytes:
        custom_print("Direct download (no piping)")
        cmd = (
            YTDLP_CMD
            + cookies_args
            + [
                "-N",
                "10",
                "-f",
                f"bv*[height<={height}]+ba/best",
                "-o",
                f"{output_path}/{title}.%(ext)s",
                video_url,
            ]
        )
        run_command(cmd)
        return True

    if FFMPEG_CMD is None:
        raise RuntimeError(
            "ffmpeg is required for FAT32 split mode but could not be found. "
            "Install ffmpeg or imageio-ffmpeg."
        )

    custom_print("Using FAT32 split mode")

    if duration and filesize:
        bytes_per_second = filesize / duration
        segment_seconds = int(target_bytes / bytes_per_second)
        if segment_seconds < 5:
            segment_seconds = 900
    else:
        segment_seconds = 900

    custom_print("segment_time =", segment_seconds)

    download_cmd = subprocess.list2cmdline(
        YTDLP_CMD
        + cookies_args
        + [
            "-N",
            "10",
            "-f",
            f"bv*[height<={height}]+ba/best",
            "-o",
            "-",
            video_url,
        ]
    )
    ffmpeg_cmd = subprocess.list2cmdline(
        FFMPEG_CMD
        + [
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            "pipe:0",
            "-c",
            "copy",
            "-map",
            "0",
            "-f",
            "segment",
            "-segment_time",
            str(segment_seconds),
            "-reset_timestamps",
            "1",
            f"{output_path}/{title}_part%03d.mp4",
        ]
    )
    cmd = f"{download_cmd} | {ffmpeg_cmd}"
    run_command(cmd, use_shell=True)
    return True


def download_url(url):
    try:
        return dwnld(url)
    except Exception as e:
        custom_print(f"Error while downloading the video: {e}")
        time.sleep(600)
        try:
            return dwnld(url)
        except Exception:
            return False


with open(path, "r", encoding="utf-8") as reads:
    readx = reads.read()
readz = [line.strip() for line in readx.splitlines() if line.strip()]


if __name__ == "__main__":
    for url in list(readz):
        if not url or "http" not in url:
            custom_print(f"Skipping invalid URL: {url}")
            continue

        download = download_url(url)
        if download:
            dwnldremover(url)
        else:
            if continue_on_error == "1":
                continue
            break

    print("All videos downloaded successfully!!!")
