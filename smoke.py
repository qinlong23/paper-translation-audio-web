"""Synthetic smoke test; creates no persistent files and makes no network calls."""
from pathlib import Path
from array import array
import argparse, json, math, subprocess, sys, tempfile, wave

ROOT = Path(__file__).resolve().parent
SAMPLE = ROOT / "sample.json"
APP = ROOT / "readalong.py"

def require(ok, msg):
    if not ok:
        raise RuntimeError(msg)

def run(ok,*args):
    result=subprocess.run([sys.executable,"-X","utf8","-B",str(APP),*map(str,args)],
                          stdout=subprocess.PIPE,stderr=subprocess.PIPE,encoding="utf-8",timeout=180)
    if (result.returncode==0)!=ok:
        raise RuntimeError(result.stderr or result.stdout)
    return result

def write(path, d):
    path.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding="utf-8")

def smoke(tts):
    with tempfile.TemporaryDirectory(prefix="bilingual-readalong-smoke-") as d:
        p=Path(d)
        rows=json.loads(SAMPLE.read_text(encoding="utf-8"))
        wav=p/"synthetic.wav"
        for i,r in enumerate(rows):
            r.update(start=i*.5,end=i*.5+.4)
        with wave.open(str(wav),"wb") as f:
            f.setparams((1,2,8000,0,"NONE","not compressed"))
            f.writeframes(array("h",(int(5000*math.sin(2*math.pi*440*t/8000))
                                    for t in range(8000*3))).tobytes())
        records=p/"synthetic.json";write(records,rows)
        original=p/"first";run(True,"build",records,original,"--title","Synthetic & bilingual",
                               "--audio",wav)
        summary=json.loads(run(True,"check",original).stdout)
        require(summary["rows"]==5 and summary["chapters"]==2,"Missing rows or headings")
        page=(original/"ReadAlong.html").read_text(encoding="utf-8")
        require("Synthetic &amp; bilingual" in page,"Bad title escaping")
        require("式（1）" in page and "V₂" in page and "data:audio/wav;base64," in page,"Lost expected content")
        rows[1]["zh"]="合成数据示例：25 °C 时为 4.20 V。"
        write(records,rows); latest=p/"same audio"
        run(True,"build",records,latest,"--title","Translation-only correction","--reuse",original)
        latest_result=json.loads(run(True,"check",latest).stdout)
        require(latest_result["audioSha256"]==summary["audioSha256"],"Audio changed unexpectedly")
        require("合成数据示例" in (latest/"ReadAlong.html").read_text(encoding="utf-8"),"Translation not updated")
        rows[1]["en"]="Changed English is not compatible."
        write(records,rows)
        err=run(False,"build",records,p/"incompatible","--title","Mismatch","--reuse",original)
        require("changed" in err.stderr and not list((p/"incompatible").glob("ReadAlong.html")),"Changed English was accepted")
        rows[1]["start"]=5;write(records,rows)
        err=run(False,"build",records,p/"bad-times","--title","Invalid times","--audio",wav)
        require("timestamps" in err.stderr,"Bad times were not rejected")
        run(False,"build",records,original,"--title","Do not overwrite","--audio",wav)
        if tts:
            out=p/"actual speech"
            run(True,"build",SAMPLE,out,"--title","Local English synthetic demo","--tts",tts)
            require(json.loads(run(True,"check",out).stdout)["lastSpeechEnd"]>2,"Unexpectedly short generated speech")
        print("Synthetic read-along smoke checks passed" + (" (including local English speech)" if tts else ""))

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tts", nargs="?", const="auto", choices=("auto","sapi","espeak"),
                        help="Also test installed local speech; default smoke requires Python only")
    smoke(parser.parse_args().tts)
