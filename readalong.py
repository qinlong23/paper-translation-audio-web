"""Local, English-only synchronized reading from reviewed English/Chinese rows.
Python 3.10+, standard library. Optional local speech and media tools.
"""
from __future__ import annotations
import argparse, base64, binascii, hashlib, html, json, math, os, re, shutil, subprocess, tempfile, wave
from array import array
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAX_AUDIO = 250 * 1024 * 1024
MAX_JSON = 16 * 1024 * 1024
HIDE = getattr(subprocess, "CREATE_NO_WINDOW", 0)
def require(ok, message):
    if not ok:
        raise ValueError(message)

def load(file):
    file=Path(file)
    require(file.stat().st_size <= MAX_JSON, "JSON exceeds 16 MiB; split the work into chapters.")
    return json.loads(file.read_text(encoding="utf-8-sig"))

def write(file, data):
    file.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

def valid(rows, timed=False):
    require(isinstance(rows, list) and 0 < len(rows) <= 8000, "Expected 1–8000 ordered records.")
    prev = 0
    for i, row in enumerate(rows, 1):
        require(isinstance(row, dict), f"Invalid record {i}")
        for k in ("en", "zh"):
            require(isinstance(row.get(k), str) and 0 < len(row[k].strip()) <= 8000, f"Invalid {k} at row {i}")
        require(row.get("kind", "p") in ("H", "p", "F"), f"Unknown kind at row {i}")
        for k in ("spoken", "note"):
            if k in row:
                require(isinstance(row[k], str), f"Invalid {k} at row {i}")
        if "page" in row:
            require(type(row["page"]) is int and row["page"] >= 1, f"Invalid page at row {i}")
        if row.get("kind") == "F":
            require(row.get("spoken","").strip(), f"Write English spoken wording for formula {i}")
        spoken = row.get("spoken") or row["en"]
        require(not re.search(r"[\u3400-\u9fff]", spoken), f"Non-English narration at row {i}")
        require(not re.search(r"[\x00-\x08\x0b-\x0c\x0e-\x1f]", spoken), f"Invalid control character at row {i}")
        if timed:
            a, b = row.get("start"), row.get("end")
            require(all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in (a,b))
                    and prev <= a < b, f"Invalid or overlapping timestamps at row {i}")
            prev = b

def audio_in(folder):
    choices = [folder / name for name in ("speech.mp3", "speech.wav") if (folder / name).is_file()]
    require(len(choices)==1, "Expected exactly one speech.mp3 or speech.wav")
    return choices[0]

def check(folder):
    rows = load(folder/"rows.json")
    valid(rows, True)
    audio = audio_in(folder)
    document = folder/"ReadAlong.html"
    require(0 < audio.stat().st_size <= MAX_AUDIO, "Missing audio or exceeds 250 MiB; split into chapters")
    with audio.open("rb") as f:
        header=f.read(12)
    if audio.suffix==".wav":
        with wave.open(str(audio),"rb") as w:
            duration = w.getnframes()/w.getframerate()
        require(rows[-1]["end"] <= duration+.03, "Timestamps end after the WAV")
    else:
        require(header[:3]==b"ID3" or header[0]==255 and header[1]&224==224, "Not an MP3 stream")
    expected = sha(audio)
    audit_path = folder / "audit.json"
    if audit_path.exists():
        audit = load(audit_path)
        require(audit.get("narration","").lower().startswith("en"), "Not a verified English track")
        for f in (audio, document, folder / "rows.json"):
            old = audit.get("files",{}).get(f.name,{}).get("sha256")
            if old:
                require(sha(f)==old, f"Changed since original audit: {f.name}; use a separate edited rows.json for --reuse")
    # Read the base64 payload in bounded blocks, including long single-file WAV pages.
    marker = b'data:audio/' + (b"mpeg" if audio.suffix==".mp3" else b"wav") + b";base64,"
    digest = hashlib.sha256()
    with document.open("rb") as f:
        head = bytearray()
        while True:
            b=f.read(65536)
            require(b, "Missing embedded audio")
            pos=(head[-len(marker):] + b).find(marker)
            if pos < 0:
                head.extend(b); continue
            offset = max(0, len(head)-len(marker)) + pos
            head.extend(b)
            f.seek(offset+len(marker))
            del head[offset:]
            break
        while True:
            b=f.read(4*65536)
            require(b, "Unterminated audio payload")
            end=b.find(b'"')
            digest.update(base64.b64decode(b[:end] if end>=0 else b,validate=True))
            if end>=0:
                head.extend(b[end:]); head.extend(f.read()); break
    require(digest.hexdigest()==expected, "Embedded audio differs from supplied track")
    ids=[int(n) for n in re.findall(rb'\bdata-i="(\d+)"',head)]
    require(ids==list(range(len(rows))), "HTML and rows have different segment order")
    times=re.search(rb'\b(?:const|let)\s+times=(\[[^]]*\])',head)
    require(times and json.loads(times[1])==[r["start"] for r in rows], "Player and rows have different timings")
    return {"rows":len(rows), "chapters":sum(r.get("kind")=="H" for r in rows), "lastSpeechEnd":rows[-1]["end"],
            "audio":audio.name,"audioSha256":expected}

def identity(row):
    return (row["en"],row.get("spoken") or row["en"],row.get("kind","p"))

def reuse(folder, rows, dst):
    require((folder/"audit.json").is_file(), "Expected verified bundle with audit.json")
    check(folder)
    original = load(folder/"rows.json")
    require([identity(r) for r in original]==[identity(r) for r in rows],
            "English content/order or spoken wording changed. Generate fresh speech instead.")
    for old, row in zip(original, rows):
        row.update(start=old["start"], end=old["end"])
    old_audio = audio_in(folder)
    audio = dst / old_audio.name
    shutil.copyfile(old_audio, audio)
    require(sha(audio)==sha(old_audio), "Copy failed")
    return audio, "reused English speech"

def run(args, failure, seconds=120):
    try:
        p = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, timeout=seconds, creationflags=HIDE)
    except subprocess.TimeoutExpired as e:
        raise ValueError(failure + " (timed out)") from e
    if p.returncode:
        raise ValueError(failure + ":\n" + p.stderr.decode("utf8", errors="replace")[-900:])
    return p.stdout

def local_tts(rows, tmp, wanted):
    espeak = shutil.which("espeak-ng") or shutil.which("espeak")
    if wanted == "auto":
        wanted = "sapi" if os.name=="nt" else "espeak"
    if wanted == "espeak":
        require(espeak, "Install eSpeak NG locally or import a prepared recording using --audio.")
        for i, row in enumerate(rows):
            text=tmp/"utterance.txt"
            text.write_text(row.get("spoken") or row["en"], encoding="utf-8")
            run([espeak,"-b","1","-v","en-us","-f",str(text),"-w",str(tmp/f"{i:06}.wav")],
                f"Local English speech failed at unit {i+1}.")
        return "eSpeak English (US)"
    require(os.name=="nt", "SAPI is Windows-only; use eSpeak or import a prepared recording.")
    windows_ps = Path(os.environ.get("SystemRoot",r"C:\Windows"))/"System32/WindowsPowerShell/v1.0/powershell.exe"
    ps = shutil.which("pwsh.exe") or str(windows_ps)
    write(tmp/"input.json",rows)
    out=run([ps,"-NoLogo","-NoProfile","-NonInteractive","-File",str(HERE/"render-en.ps1"),
             str(tmp/"input.json"),str(tmp)],
            "Windows SAPI rendering failed. Check the desktop English voice and your execution policy. Use --audio instead if local scripts are blocked",
            max(180,len(rows)*12))
    return out.decode("utf8", errors="replace").strip()

def synthesize(rows, dst, args):
    with tempfile.TemporaryDirectory(prefix="speech-",dir=dst) as d:
        tmp=Path(d)
        voice=local_tts(rows,tmp,args.tts)
        raw=tmp/"speech.wav"
        frames=0
        with wave.open(str(raw),"wb") as result:
            for i,row in enumerate(rows):
                with wave.open(str(tmp/f"{i:06}.wav"),"rb") as part:
                    props=(part.getnchannels(),part.getsampwidth(),part.getframerate())
                    if i==0:
                        channels,width,rate=props
                        require(channels==1 and width==2, "Expected 16-bit mono audio from local voice")
                        result.setparams(part.getparams())
                    require(props==(channels,width,rate), "Inconsistent audio format across segments")
                    buf=part.readframes(part.getnframes())
                    samples = array("h"); samples.frombytes(buf)
                    require(len(samples)>=rate*.04 and max(map(abs,samples))>80, f"Silent or empty audio at row {i+1}")
                    row["start"]=round(frames/rate,6)
                    result.writeframesraw(buf)
                    frames+=len(samples)
                    row["end"]=round(frames/rate,6)
                    gap=round(rate*(.42 if row.get("kind")=="H" else .18))
                    result.writeframesraw(bytes(gap*channels*width))
                    frames+=gap
                    require(frames*width <= MAX_AUDIO, "Audio exceeds 250 MiB. Split into chapters.")
        if args.mp3:
            encoder=args.ffmpeg or shutil.which("ffmpeg")
            require(encoder, "--mp3 needs local FFmpeg on PATH or --ffmpeg.")
            audio=dst/"speech.mp3"
            run([str(encoder),"-v","error","-nostdin","-n","-i",str(raw),"-codec:a","libmp3lame",
                 "-b:a","96k","-write_xing","1",str(audio)], "MP3 encoding failed", 300)
        else:
            audio=dst/"speech.wav"
            raw.replace(audio)
    return audio, voice

def take_track(rows, dst, args):
    audio=args.audio.resolve()
    require(audio.is_file() and 0<audio.stat().st_size<=MAX_AUDIO, "Missing track or over 250 MiB.")
    ext=audio.suffix.lower()
    require(ext in (".mp3",".wav"), "Provide WAV or MP3.")
    valid(rows,True)
    if ext==".wav":
        with wave.open(str(audio),"rb") as f:
            duration=f.getnframes()/f.getframerate()
    else:
        executable=args.ffprobe or shutil.which("ffprobe")
        require(executable, "MP3 import requires local FFprobe; WAV import uses Python only.")
        with audio.open("rb") as f:
            magic=f.read(12)
        require(len(magic)==12 and (magic[:3]==b"ID3" or magic[0]==255 and magic[1]&224==224), "Not an MP3 track.")
        output=run([str(executable),"-v","error","-protocol_whitelist","file,pipe","-f","mp3","-show_entries",
                    "format=duration","-of","csv=p=0",str(audio)], "Could not inspect MP3 duration.")
        duration=float(output.strip())
    require(math.isfinite(duration) and 0<rows[-1]["end"]<=duration+.03,"A segment ends outside the track.")
    target=dst/("speech"+ext)
    shutil.copyfile(audio,target)
    return target,"supplied English recording"

def render(rows, dst, audio, title):
    esc=html.escape
    lines=[]
    for i,r in enumerate(rows):
        kind=r.get("kind","p")
        page=f'<span class="page">P. {esc(str(r["page"]))}</span>' if kind=="H" and r.get("page") else ""
        lines.append(f'<button class="pair {kind}" data-i="{i}">{page}<span class="en" lang="en">{esc(r["en"])}</span>'
                     f'<span class="zh" lang="zh-CN">{esc(r["zh"])}</span></button>')
        if r.get("note"):
            lines.append(f'<details><summary>译注</summary>{esc(r["note"])}</details>')
    template=(HERE/"player.html").read_text(encoding="utf8")
    start,end=template.split("@@SOUND@@")
    tokens={"TITLE":esc(title),"LINES":"\n".join(lines),"TIMES":json.dumps([r["start"] for r in rows]),
            "MIME":"audio/mpeg" if audio.suffix==".mp3" else "audio/wav"}
    def sub(part):
        return re.sub(r"@@([A-Z]+)@@",lambda m: tokens[m.group(1)],part).encode("utf8")
    with (dst/"ReadAlong.html").open("xb") as page, audio.open("rb") as media:
        page.write(sub(start))
        for chunk in iter(lambda:media.read(3*65536),b""):
            page.write(base64.b64encode(chunk))
        page.write(sub(end))

def build(args):
    rows=load(args.records)
    valid(rows)
    dst=args.folder.resolve()
    dst.mkdir(parents=True,exist_ok=True)
    require(not any(dst.iterdir()), "Output directory must be empty; preserve originals.")
    require(not args.mp3 or not (args.audio or args.reuse), "--mp3 is only for freshly synthesized speech.")
    with tempfile.TemporaryDirectory(prefix=".readalong-",dir=dst) as d:
        stage=Path(d)
        if args.reuse:
            audio,voice=reuse(args.reuse.resolve(),rows,stage)
        elif args.audio:
            audio,voice=take_track(rows,stage,args)
        else:
            audio,voice=synthesize(rows,stage,args)
        valid(rows,True)
        write(stage/"rows.json",rows)
        render(rows,stage,audio,args.title)
        report=check(stage)
        report.update({"title":args.title,"narration":"en-US","voice":voice,
                       "files":{f.name:{"bytes":f.stat().st_size,"sha256":sha(f)}
                                for f in (audio,stage/"ReadAlong.html",stage/"rows.json")}})
        write(stage/"audit.json",report)
        for f in stage.iterdir():
            # Exclusive create deliberately refuses overwrites even if a file arrived during processing.
            with f.open("rb") as source,(dst/f.name).open("xb") as dest:
                shutil.copyfileobj(source,dest)
    return report

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest="cmd",required=True)
    b=sub.add_parser("build")
    b.add_argument("records",type=Path)
    b.add_argument("folder",type=Path)
    b.add_argument("--title",required=True)
    source=b.add_mutually_exclusive_group()
    source.add_argument("--reuse",type=Path,help="Verified English bundle directory")
    source.add_argument("--audio",type=Path,help="Import a WAV/MP3 recording; rows must contain measured times")
    b.add_argument("--tts",choices=("auto","sapi","espeak"),default="auto")
    b.add_argument("--mp3",action="store_true",help="Compress freshly synthesized speech using local FFmpeg")
    b.add_argument("--ffmpeg",type=Path,help="Trusted local FFmpeg executable for --mp3")
    b.add_argument("--ffprobe",type=Path,help="Trusted local FFprobe executable for MP3 import")
    c=sub.add_parser("check"); c.add_argument("folder",type=Path)
    args=cli.parse_args()
    try:
        print(json.dumps(build(args) if args.cmd=="build" else check(args.folder),ensure_ascii=False,indent=2))
    except (ValueError, OSError, KeyError, wave.Error, binascii.Error, subprocess.CalledProcessError) as ex:
        cli.exit(1, f"ReadAlong: {ex}\n")
