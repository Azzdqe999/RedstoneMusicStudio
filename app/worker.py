"""Run the frozen generator outside the GUI and its console."""
import json, sys, traceback
from pathlib import Path

def send(**event):
    print(json.dumps(event, ensure_ascii=False), flush=True)

def main():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'core'))
    from music import generate
    source, name, style, repeat, audio = sys.argv[1:]
    for attempt in range(2):
        try:
            folder, message = generate(Path(source), output_name=name or None, room_style=style,
                prefer_loop=repeat=='1', midi_only=audio=='1', status=lambda s:send(status=s))
            send(folder=str(folder), message=message)
            return
        except Exception as exc:
            traceback.print_exc()
            if not attempt and '3221225786' in str(exc) and 'ffmpeg' in str(exc).lower():
                send(status='音频进程中断，正在重新生成（仅重试一次）')
                continue
            send(error='试听音频进程被中断，请查看日志。' if '3221225786' in str(exc)
                 else str(exc).splitlines()[-1][:220] if str(exc) else '生成失败，请查看日志。')
            sys.exit(1)

if __name__=='__main__':
    main()
